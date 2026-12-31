// 목업(SP_1-1_mockup.html)이 코드로 만든 집(2층 저택 + 현관 밖)을 통째로 뽑아낸다 → 유니티로 옮기기 위한 중간 파일.
// export.html이 목업을 연 뒤 이 스크립트를 붙여 실행한다. 결과(JSON)는 <pre id="spdump">에 들어가고, 크롬의 --dump-dom으로 파일에 받는다.
// 뽑는 것:
//   1) 평소의 집 (단계 '기상' 상태): 메시(물건별로 묶음, 문짝은 따로), 재질·질감(캔버스 그림 → PNG), 조명, 걷는 범위, 막힌 곳, 카메라 구역, 문, 조사 자리
//   2) 텅 빈 집 (단계 '텅 빈 집' 상태 = 누런 벽지, 가구 없음, 현관 밖은 선으로 그린 세계): 메시·조명·막힌 곳만 다시
//   3) 따로 움직이는 것들 (제자리 기준 좌표): 창밖의 눈, 괴물, 엄마, 미희
// 소희 방 구역은 목업에서 카메라가 따로(시점 전환용 CAMS) 있어서 그 구석 고정 카메라를 넣는다.
// 안 뽑는 것: x > 55에 있는 방들(살덩이 방·호텔·벽돌 복도·계단·연구소 — 블렌더 모델이 따로 있음), 소희, 숨겨진 것, 편집용 표시.
(function () {
  const sp = window.__sp, V3 = THREE.Vector3;
  let S = sp.OBJS[0].g; while (S.parent) S = S.parent;
  const b64 = buf => { const u = new Uint8Array(buf.buffer, buf.byteOffset, buf.byteLength); let s = ''; for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(s); };
  const r3 = v => Math.round(v * 1000) / 1000;
  const errs = [];
  const tryDo = (what, f) => { try { f(); } catch (e) { errs.push(what + ': ' + e.message); } };

  // 빼야 할 것: 인물·괴물·눈·편집용 표시·소희
  const skip = new Set();
  for (const k in sp.NPCS) skip.add(sp.NPCS[k].root);
  if (sp.mon && sp.mon.g) skip.add(sp.mon.g);
  if (sp.EYE && sp.EYE.g) skip.add(sp.EYE.g);
  for (const s of sp.spots) if (s.vis) for (const k in s.vis) if (s.vis[k] && s.vis[k].isObject3D) skip.add(s.vis[k]);
  S.updateMatrixWorld(true);
  for (const c of S.children) {          // 소희: 물건 목록에 없고, 지금 소희 자리에 있는 작은 묶음
    if (sp.OBJS.some(o => o.g === c) || skip.has(c)) continue;
    let n = 0; c.traverse(o => { if (o.isMesh) n++; }); if (!n) continue;
    const b = new THREE.Box3().setFromObject(c), ce = b.getCenter(new V3()), sz = b.getSize(new V3());
    if (Math.hypot(ce.x - sp.P.x, ce.z - sp.P.z) < 1.2 && Math.max(sz.x, sz.y, sz.z) < 2 && n > 15) skip.add(c);
  }

  const objOf = new Map(); sp.OBJS.forEach((o, i) => objOf.set(o.g, i));
  const doorOf = new Map(); sp.DOORS.forEach((d, i) => { if (d.leaf) doorOf.set(d.leaf, [i, 1]); if (d.leaf2) doorOf.set(d.leaf2, [i, 2]); });
  const mats = [], matIx = new Map(), texs = [], texIx = new Map();

  function texOf(map) {
    if (!map || !map.image || !map.image.toDataURL) return -1;
    if (!texIx.has(map.uuid)) { texIx.set(map.uuid, texs.length); texs.push({ w: map.image.width, h: map.image.height, nearest: map.magFilter === THREE.NearestFilter, png: map.image.toDataURL('image/png') }); }
    return texIx.get(map.uuid);
  }
  function matOf(m) {
    if (!matIx.has(m.uuid)) {
      matIx.set(m.uuid, mats.length);
      mats.push({ kind: m.type === 'MeshBasicMaterial' ? 'basic' : 'lit', color: '#' + m.color.getHexString(), tex: texOf(m.map), opacity: m.transparent ? r3(m.opacity) : 1,
                  alphaTest: m.alphaTest || 0, side: m.side === THREE.DoubleSide ? 'both' : m.side === THREE.BackSide ? 'back' : 'front',
                  emissive: m.emissive ? '#' + m.emissive.getHexString() : '#000000' });
    }
    return matIx.get(m.uuid);
  }
  // 메시 하나 → 숫자 묶음. base가 있으면 그 물건 기준 좌표로 (없으면 세계 좌표)
  function pack(o, base) {
    const m = o.material; if (!m || !m.color || m.type === 'ShaderMaterial') return null;
    const g = o.geometry, pa = g.attributes.position, na = g.attributes.normal, ua = g.attributes.uv, n = pa.count;
    const M = base ? (base.isMatrix4 ? base : new THREE.Matrix4().copy(base.matrixWorld).invert().multiply(o.matrixWorld)) : o.matrixWorld;
    const P = new Float32Array(n * 3), N = new Float32Array(n * 3), U = new Float32Array(n * 2), v = new V3(), nm = new THREE.Matrix3().getNormalMatrix(M);
    let cx = 0;
    const rep = m.map ? m.map.repeat : { x: 1, y: 1 }, off = m.map ? m.map.offset : { x: 0, y: 0 };
    for (let i = 0; i < n; i++) {
      v.fromBufferAttribute(pa, i).applyMatrix4(M); P[i * 3] = v.x; P[i * 3 + 1] = v.y; P[i * 3 + 2] = v.z; cx += v.x;
      if (na) { v.fromBufferAttribute(na, i).applyMatrix3(nm).normalize(); N[i * 3] = v.x; N[i * 3 + 1] = v.y; N[i * 3 + 2] = v.z; } else N[i * 3 + 1] = 1;
      if (ua) { U[i * 2] = ua.getX(i) * rep.x + off.x; U[i * 2 + 1] = ua.getY(i) * rep.y + off.y; }
    }
    const I = g.index ? Uint32Array.from(g.index.array) : Uint32Array.from({ length: n }, (_, i) => i);
    return { cx: cx / n, mat: matOf(m), n, P: b64(P), N: b64(N), U: b64(U), I: b64(I) };
  }

  // 지금 보이는 집 전체
  function snapshot() {
    S.updateMatrixWorld(true);
    const meshes = [], skipped = { far: 0, hidden: 0, shader: 0, person: 0 };
    function visit(o, top, hidden, door) {
      if (skip.has(o)) { skipped.person++; return; }
      hidden = hidden || !o.visible;
      if (doorOf.has(o)) door = doorOf.get(o);
      if (o.isMesh && o.geometry && o.geometry.attributes.position) {
        if (hidden) skipped.hidden++;
        else { const k = pack(o, null); if (!k) skipped.shader++; else if (k.cx > 55) skipped.far++; else { delete k.cx; meshes.push(Object.assign({ top: S.children.indexOf(top), obj: objOf.has(top) ? objOf.get(top) : -1, door: door || null }, k)); } }
      }
      for (const c of o.children) visit(c, top, hidden, door);
    }
    S.children.forEach(c => visit(c, c, false, null));
    // 선으로만 그린 것 (현관 밖의 선으로 그린 세계): 선분의 양 끝점들
    const lines = [];
    S.traverse(o => {
      if (!(o.isLine || o.isLineSegments) || !o.geometry || !o.geometry.attributes.position || !o.material || !o.material.color) return;
      for (let q = o; q; q = q.parent) if (!q.visible || skip.has(q)) return;
      const pa = o.geometry.attributes.position, ix = o.geometry.index, n = ix ? ix.count : pa.count, v = new V3(), pts = [];
      for (let i = 0; i < n; i++) { v.fromBufferAttribute(pa, ix ? ix.getX(i) : i).applyMatrix4(o.matrixWorld); pts.push([r3(v.x), r3(v.y), r3(v.z)]); }
      const seg = [];
      if (o.isLineSegments) for (let i = 0; i + 1 < pts.length; i += 2) seg.push(...pts[i], ...pts[i + 1]);
      else for (let i = 0; i + 1 < pts.length; i++) seg.push(...pts[i], ...pts[i + 1]);
      if (seg.length && seg[0] < 55) lines.push({ color: '#' + o.material.color.getHexString(), opacity: o.material.transparent ? r3(o.material.opacity) : 1, seg });
    });
    const lights = [];
    S.traverse(o => {
      if (!o.isLight || !o.visible) return; const p = o.getWorldPosition(new V3());
      if (o.isPointLight && (p.x > 55 || skip.has(o.parent))) return;
      lights.push({ type: o.type, color: '#' + o.color.getHexString(), intensity: r3(o.intensity), range: o.distance || 0, p: p.toArray().map(r3) });
    });
    return { meshes, lights, lines, skipped, solids: sp.SOL.filter(b => b[0] < 55).map(b => Array.from(b).map(r3)),
             background: S.background && S.background.getHexString ? '#' + S.background.getHexString() : '#000000' };
  }
  // 물건 하나를 제자리 기준 좌표로 (숨겨져 있어도)
  function local(obj) { obj.updateMatrixWorld(true); const out = []; obj.traverse(o => { if (o.isMesh && o.geometry && o.geometry.attributes.position) { const k = pack(o, obj); if (k) { delete k.cx; out.push(k); } } }); return out; }

  // 관절이 있는 것 (엄마·미희·괴물): 마디마다 따로 뽑는다 → 유니티에서 목업처럼 팔다리를 움직임.
  //   nodes = [[이름, 물체], …] (부모가 먼저). 결과 = [{name, parent, pos, quat, scale(부모 마디 기준, 쉬는 자세), meshes(그 마디 기준 좌표)}]
  //   마디가 메시 자체면(괴물의 팔다리 토막·입) 메시의 원래 모양을 그대로 뽑고, 크기는 scale에 따로 적는다.
  function rig(root, nodes) {
    root.updateMatrixWorld(true);
    const set = new Map(nodes.map(([n, o]) => [o, n])), I4 = new THREE.Matrix4();
    return nodes.map(([name, o]) => {
      let par = o.parent; while (par && par !== root && !set.has(par)) par = par.parent;
      const pm = par && set.has(par) ? par.matrixWorld : root.matrixWorld;
      const rel = new THREE.Matrix4().copy(pm).invert().multiply(o.matrixWorld), p = new V3(), q = new THREE.Quaternion(), s = new V3(); rel.decompose(p, q, s);
      const meshes = [], inv = new THREE.Matrix4().copy(o.matrixWorld).invert();
      const walk = x => { if (x !== o && set.has(x)) return;
        if (x.isMesh && x.geometry && x.geometry.attributes.position && !(x.material && x.material.transparent && x.material.opacity < 0.9)) {
          const k = pack(x, x === o ? I4 : new THREE.Matrix4().copy(inv).multiply(x.matrixWorld)); if (k) { delete k.cx; meshes.push(k); } }
        for (const c of x.children) walk(c); };
      walk(o);
      return { name, parent: par && set.has(par) ? set.get(par) : '', pos: p.toArray().map(r3), quat: q.toArray().map(v => Math.round(v * 1e5) / 1e5), scale: s.toArray().map(r3), meshes };
    });
  }
  function npcRig(c) {
    const joints = [...c.hips, ...c.knees, ...c.shoulders, ...c.elbows];
    for (const j of [...joints, c.pose, c.body]) j.rotation.set(0, 0, 0);
    c.size.position.y = 0;
    const nodes = [['Body', c.body]];
    c.hips.forEach((g, k) => nodes.push(['Hip_' + k, g])); c.knees.forEach((g, k) => nodes.push(['Knee_' + k, g]));
    c.shoulders.forEach((g, k) => nodes.push(['Shoulder_' + k, g])); c.elbows.forEach((g, k) => nodes.push(['Elbow_' + k, g]));
    const out = { nodes: rig(c.root, nodes), P: { hip: c.P.hip || 0, knee: c.P.knee || 0, armL: c.P.armL || 0, armR: c.P.armR || 0 } };
    c.apply(0); return out;
  }
  function monRig() {
    const monB = sp.mon.g.children[0], body = monB.children[0];
    if (monB.children.length !== 17) throw new Error('괴물 구조가 바뀜: ' + monB.children.length);
    const groups = body.children.filter(x => x.isGroup), torso = groups[0], neck = torso.children.filter(x => x.isGroup)[0], head = neck.children.filter(x => x.isGroup)[0];
    const mouth = head.children.filter(x => x.isMesh)[1];
    body.position.set(0, 0, 0); body.rotation.set(0, 0, 0); neck.rotation.set(0, 0, 0); head.rotation.set(0, 0, 0);
    const nodes = [['Base', monB], ['Body', body], ['Neck', neck], ['Head', head], ['Mouth', mouth]];
    for (let i = 0; i < 4; i++) { const b = 1 + i * 4; nodes.push(['Up_' + i, monB.children[b]], ['Lo_' + i, monB.children[b + 1]], ['J_' + i, monB.children[b + 2]], ['Hd_' + i, monB.children[b + 3]]); }
    return { nodes: rig(sp.mon.g, nodes) };
  }

  tryDo('goto wake', () => { sp.storyGoto(0); sp.frame(0.016); });
  const start = { x: sp.P.x, y: sp.P.y, z: sp.P.z, a: sp.P.a };
  const house = snapshot();
  const walks = sp.WALK.filter(w => w.x0 < 55).map(w => {
    const zm = (w.z0 + w.z1) / 2, xm = (w.x0 + w.x1) / 2, hz = [], hx = [];
    for (let i = 0; i <= 16; i++) { hz.push(r3(w.h(xm, w.z0 + (w.z1 - w.z0) * i / 16))); hx.push(r3(w.h(w.x0 + (w.x1 - w.x0) * i / 16, zm))); }
    return { x0: w.x0, z0: w.z0, x1: w.x1, z1: w.z1, hz, hx };
  });
  const lines = l => (l || []).map(x => typeof x === 'string' ? { t: x } : { t: x.t, w: x.w || x.who || '' });
  const out = {
    start, background: house.background,
    fog: S.fog ? { color: '#' + S.fog.color.getHexString(), near: S.fog.near, far: S.fog.far } : null,
    objs: sp.OBJS.map(o => ({ name: o.name, lib: o.lib || '', fixed: !!o.fixed, struct: !!o.struct, door: !!o.door })),
    meshes: house.meshes, lights: house.lights, solids: house.solids, skipped: house.skipped, walks,
    zones: sp.ZONES.filter(z => z.x0 < 55).map(z => ({ name: z.name, label: z.label || z.name, mod: z.mod ? (z.mod.id || '') : '', x0: z.x0, z0: z.z0, x1: z.x1, z1: z.z1, ymin: z.ymin, ymax: z.ymax, pts: z.pts || null, cam: z.cam || sp.CAMS[0].ref, tone: z.tone || null })),
    doors: sp.DOORS.map(d => ({ name: d.name, swing: d.swing, y: d.y, cx: d.cx, cz: d.cz, block: d.block, locked: !!d.locked, lines: lines(d.lines),
                                pivot: d.leaf.getWorldPosition(new V3()).toArray().map(r3), pivot2: d.leaf2 ? d.leaf2.getWorldPosition(new V3()).toArray().map(r3) : null })),
    spots: sp.spots.filter(s => s.x < 55).map(s => ({ id: s.id, kind: s.kind || 'inspect', group: s.group || '', obj: s.obj || '', x: s.x, y: s.y, z: s.z, r: s.r, on: s.on !== false, prompt: s.prompt || '', lines: lines(s.lines), secret: lines(s.secret) })),
    mon: { speed: sp.MON.speed, scale: sp.MON.scale, x: sp.MON.x, y: sp.MON.y, z: sp.MON.z },
    special: {},
  };
  out.rigs = {};
  tryDo('npc', () => { out.rigs.mom = npcRig(sp.NPCS.mom); out.rigs.mihee = npcRig(sp.NPCS.mihee); });
  tryDo('mon', () => { out.rigs.mon = monRig(); });
  tryDo('eye', () => { sp.storyGoto(sp.ST.indexOf('avoid')); sp.frame(0.016); out.special.eye = local(sp.EYE.g); out.eyeScale = sp.EYE.s; out.eyePos = sp.EYE.g.position.toArray().map(r3); });
  tryDo('empty house', () => { sp.storyGoto(sp.ST.indexOf('backrooms')); sp.frame(0.016); sp.frame(0.016); const e = snapshot(); out.empty = { meshes: e.meshes, lights: e.lights, lines: e.lines, solids: e.solids, skipped: e.skipped, background: e.background }; });
  // 목업에만 나오는 인물 (연구소의 엄마·아빠): 유니티로는 안 가고, 다듬은 모양을 목업에 되돌려 넣을 때만 쓴다. 재질 번호가 밀리지 않게 맨 끝에 뽑는다
  tryDo('npc extra', () => { out.rigsExtra = {}; for (const k of ['momMad', 'dadMad', 'dad']) if (sp.NPCS[k]) out.rigsExtra[k] = npcRig(sp.NPCS[k]); });
  // 서재의 아빠는 유니티에도 보낸다 (2026-12-31: 아침 인사·새 결말). 뽑는 순서는 위 그대로 두어 재질 번호가 안 밀리게 하고, 자리만 rigs로 옮긴다
  tryDo('dad to unity', () => { if (out.rigsExtra && out.rigsExtra.dad) { out.rigs.dad = out.rigsExtra.dad; delete out.rigsExtra.dad; } });
  // 이야기 글(LINES)과 거실 액자 그림 여덟 장(평소 넷 + 바뀐 뒤 넷) — Tools/MockupExport/extract_story.py가 유니티용 파일로 꺼낸다
  tryDo('story', () => { out.lines = sp.LINES; out.pics = {}; for (const k of ['famRich', 'famPoor', 'land1', 'land2', 'land3', 'real1', 'real2', 'real3']) out.pics[k] = sp.PICS[k].c.toDataURL(); });
  out.mats = mats; out.texs = texs; out.errors = errs;

  const pre = document.createElement('pre'); pre.id = 'spdump'; pre.textContent = btoa(unescape(encodeURIComponent(JSON.stringify(out)))); document.body.appendChild(pre);
  document.title = 'SPDUMP_DONE meshes ' + out.meshes.length + ' empty ' + (out.empty ? out.empty.meshes.length : -1) + ' errors ' + errs.length + ' ' + errs.join(' / ');
})();
