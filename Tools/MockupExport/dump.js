// 목업(SP_1-1_mockup.html)이 코드로 만든 집(2층 저택 + 현관 밖)을 통째로 뽑아낸다 → 유니티로 옮기기 위한 중간 파일.
// export.html이 목업을 연 뒤 이 스크립트를 붙여 실행한다. 결과(JSON)는 <pre id="spdump">에 들어가고, 크롬의 --dump-dom으로 파일에 받는다.
// 뽑는 것: 메시(물건별로 묶음, 문짝은 따로), 재질·질감(캔버스 그림 → PNG), 조명, 걷는 범위, 막힌 곳, 카메라 구역, 문, 조사 자리.
// 소희 방 구역은 목업에서 카메라가 따로(시점 전환용 CAMS) 있어서 그 구석 고정 카메라를 넣는다.
// 안 뽑는 것: x > 55에 있는 방들(살덩이 방·호텔·벽돌 복도·계단·연구소 — 블렌더 모델이 따로 있음), 인물·괴물, 숨겨진 것, 편집용 표시.
(function () {
  const sp = window.__sp, V3 = THREE.Vector3;
  let S = sp.OBJS[0].g; while (S.parent) S = S.parent;
  S.updateMatrixWorld(true);
  const b64 = buf => { const u = new Uint8Array(buf.buffer, buf.byteOffset, buf.byteLength); let s = ''; for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(s); };
  const r3 = v => Math.round(v * 1000) / 1000;

  // 빼야 할 것: 인물·괴물·편집용 표시
  const skip = new Set();
  for (const k in sp.NPCS) skip.add(sp.NPCS[k].root);
  if (sp.mon && sp.mon.g) skip.add(sp.mon.g);
  for (const s of sp.spots) if (s.vis) for (const k in s.vis) if (s.vis[k] && s.vis[k].isObject3D) skip.add(s.vis[k]);
  for (const c of S.children) {          // 소희: 물건 목록에 없고, 지금 소희 자리에 있는 작은 묶음
    if (sp.OBJS.some(o => o.g === c) || skip.has(c)) continue;
    let n = 0; c.traverse(o => { if (o.isMesh) n++; }); if (!n) continue;
    const b = new THREE.Box3().setFromObject(c), ce = b.getCenter(new V3()), sz = b.getSize(new V3());
    if (Math.hypot(ce.x - sp.P.x, ce.z - sp.P.z) < 1.2 && Math.max(sz.x, sz.y, sz.z) < 2 && n > 15) skip.add(c);
  }

  const objOf = new Map(); sp.OBJS.forEach((o, i) => objOf.set(o.g, i));
  const doorOf = new Map(); sp.DOORS.forEach((d, i) => { if (d.leaf) doorOf.set(d.leaf, [i, 1]); if (d.leaf2) doorOf.set(d.leaf2, [i, 2]); });
  const mats = [], matIx = new Map(), texs = [], texIx = new Map(), meshes = [], skipped = { far: 0, hidden: 0, shader: 0, person: 0 };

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

  function visit(o, top, hidden, door) {
    if (skip.has(o)) { skipped.person++; return; }
    hidden = hidden || !o.visible;
    if (doorOf.has(o)) door = doorOf.get(o);
    if (o.isMesh && o.geometry && o.geometry.attributes.position) {
      const m = o.material;
      if (hidden) skipped.hidden++;
      else if (!m || !m.color || m.type === 'ShaderMaterial') skipped.shader++;
      else {
        const g = o.geometry, pa = g.attributes.position, na = g.attributes.normal, ua = g.attributes.uv, n = pa.count;
        const P = new Float32Array(n * 3), N = new Float32Array(n * 3), U = new Float32Array(n * 2), v = new V3(), nm = new THREE.Matrix3().getNormalMatrix(o.matrixWorld);
        let cx = 0;
        const rep = m.map ? m.map.repeat : { x: 1, y: 1 }, off = m.map ? m.map.offset : { x: 0, y: 0 };
        for (let i = 0; i < n; i++) {
          v.fromBufferAttribute(pa, i).applyMatrix4(o.matrixWorld); P[i * 3] = v.x; P[i * 3 + 1] = v.y; P[i * 3 + 2] = v.z; cx += v.x;
          if (na) { v.fromBufferAttribute(na, i).applyMatrix3(nm).normalize(); N[i * 3] = v.x; N[i * 3 + 1] = v.y; N[i * 3 + 2] = v.z; } else N[i * 3 + 1] = 1;
          if (ua) { U[i * 2] = ua.getX(i) * rep.x + off.x; U[i * 2 + 1] = ua.getY(i) * rep.y + off.y; }
        }
        if (cx / n > 55) skipped.far++;
        else {
          const I = g.index ? Uint32Array.from(g.index.array) : Uint32Array.from({ length: n }, (_, i) => i);
          meshes.push({ top, obj: objOf.has(top) ? objOf.get(top) : -1, door: door || null, mat: matOf(m), n, P: b64(P), N: b64(N), U: b64(U), I: b64(I) });
        }
      }
    }
    for (const c of o.children) visit(c, top, hidden, door);
  }
  S.children.forEach((c, i) => visit(c, c, false, null));
  meshes.forEach(m => { m.top = S.children.indexOf(m.top); });

  const lights = [];
  S.traverse(o => {
    if (!o.isLight) return; const p = o.getWorldPosition(new V3());
    if (o.isPointLight && p.x > 55) return;
    lights.push({ type: o.type, color: '#' + o.color.getHexString(), intensity: r3(o.intensity), range: o.distance || 0, p: p.toArray().map(r3) });
  });
  const walks = sp.WALK.filter(w => w.x0 < 55).map(w => {
    const zm = (w.z0 + w.z1) / 2, xm = (w.x0 + w.x1) / 2, hz = [], hx = [];
    for (let i = 0; i <= 16; i++) { hz.push(r3(w.h(xm, w.z0 + (w.z1 - w.z0) * i / 16))); hx.push(r3(w.h(w.x0 + (w.x1 - w.x0) * i / 16, zm))); }
    return { x0: w.x0, z0: w.z0, x1: w.x1, z1: w.z1, hz, hx };
  });
  const lines = l => (l || []).map(x => typeof x === 'string' ? { t: x } : { t: x.t, w: x.w || x.who || '' , n: x.n || ''});
  const out = {
    stage: sp.STORY.stage, start: { x: sp.P.x, y: sp.P.y, z: sp.P.z, a: sp.P.a },
    background: S.background && S.background.getHexString ? '#' + S.background.getHexString() : '#000000',
    fog: S.fog ? { color: '#' + S.fog.color.getHexString(), near: S.fog.near, far: S.fog.far } : null,
    objs: sp.OBJS.map(o => ({ name: o.name, lib: o.lib || '', fixed: !!o.fixed })),
    mats, texs, meshes, lights, walks,
    solids: sp.SOL.filter(b => b[0] < 55).map(b => Array.from(b).map(r3)),
    zones: sp.ZONES.filter(z => z.x0 < 55).map(z => ({ name: z.name, label: z.label || z.name, x0: z.x0, z0: z.z0, x1: z.x1, z1: z.z1, ymin: z.ymin, ymax: z.ymax, cam: z.cam || sp.CAMS[0].ref, tone: z.tone || null })),
    doors: sp.DOORS.map(d => ({ name: d.name, swing: d.swing, y: d.y, cx: d.cx, cz: d.cz, block: d.block, locked: !!d.locked, lines: lines(d.lines),
                                pivot: d.leaf.getWorldPosition(new V3()).toArray().map(r3), pivot2: d.leaf2 ? d.leaf2.getWorldPosition(new V3()).toArray().map(r3) : null })),
    spots: sp.spots.filter(s => s.x < 55).map(s => ({ id: s.id, kind: s.kind || 'inspect', group: s.group || '', obj: s.obj || '', x: s.x, y: s.y, z: s.z, r: s.r, on: s.on !== false, prompt: s.prompt || '', lines: lines(s.lines), secret: lines(s.secret) })),
    skipped,
  };
  const pre = document.createElement('pre'); pre.id = 'spdump'; pre.textContent = btoa(unescape(encodeURIComponent(JSON.stringify(out)))); document.body.appendChild(pre);
  document.title = 'SPDUMP_DONE meshes ' + meshes.length;
})();
