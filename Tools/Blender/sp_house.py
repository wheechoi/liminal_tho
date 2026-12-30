# 「집」 (2층 저택 + 현관 밖) — 목업(SP_1-1_mockup.html)이 코드로 만든 집을 그대로 유니티로 옮긴다.
#   모양을 새로 만드는 게 아니라, 목업에서 뽑아낸 파일(Tools/MockupExport/export_house.sh → house_dump.html)을 읽어 FBX로 바꾼다.
#   집 모양을 고치려면: 목업을 고친다 → export_house.sh로 다시 뽑는다 → 이 스크립트를 다시 돌린다.
# 사용: <블렌더>\blender.exe -b --factory-startup --python Tools\Blender\sp_house.py -- --dump <house_dump.html> [--shade <크기|0>]
#   인물만 다시: … -- --dump <house_dump.html> --actors [--preview <폴더>]  → SP_DemoActors.fbx만 (--preview면 인물 그림만)
#   목업에 넣기: … -- --dump <house_dump.html> --mockup  → Docs/SurplusPerson/models/sp_remake.js (다듬은 가구·문·인물을 목업이 읽어 갈아 끼움)
#   모양만 확인: … -- --dump <house_dump.html> --preview <폴더> [--look 37,54,…] [--shot 카메라x,y,z,보는곳x,y,z]…  → 물건마다 그림 한 장 (파일은 안 건드림)
#   가구·소품 모양은 sp_furniture.py가 다시 만든다 (목업의 상자·원통 조합 → 다듬은 모양)
#   → Assets/_Project/Meshes/SP/Environment/SP_House.fbx       평소의 집
#   → Assets/_Project/Meshes/SP/Environment/SP_HouseEmpty.fbx  텅 빈 집 (누런 벽지, 가구 없음, 현관 밖은 선으로 그린 세계)
#   → Assets/_Project/Meshes/SP/Characters/SP_DemoActors.fbx   창밖의 눈(eye) + 관절별 조각: 괴물(mon__*)·엄마(mom__*)·미희(mihee__*) — 관절 자리는 json의 rigs
#   → SP_House.json (재질·조명·걷는 범위·카메라 구역·문·조사 자리 — 세 파일이 같이 씀), Assets/_Project/Textures/SP/House/T_SP_House_<번호>.png
#   조각 이름: o<물건 번호> (json의 objs 순서) / t<목업 최상위 번호> (물건 목록에 없는 것) + 문짝은 _d<문 번호>_<1|2> (원점 = 경첩)
#   좌표: 다른 방 모듈과 같다 — 유니티에서 목업의 (x, y, z)가 (x, y, -z)가 되도록 FBX를 Y축 180° 돌려 놓는다.
import bpy, bmesh, sys, os, re, json, base64, html, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sp_bake, sp_furniture, sp_actors
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
DUMP = ARGV[ARGV.index('--dump') + 1]
NAME = 'SP_House'
MESH_DIR = os.path.join(ROOT, 'Assets', '_Project', 'Meshes', 'SP', 'Environment'); TEX_DIR = os.path.join(ROOT, 'Assets', '_Project', 'Textures', 'SP', 'House')
CHAR_DIR = os.path.join(ROOT, 'Assets', '_Project', 'Meshes', 'SP', 'Characters')
for d in (MESH_DIR, TEX_DIR, CHAR_DIR): os.makedirs(d, exist_ok=True)
B = lambda x, y, z: Vector((x, -z, y))

raw = open(DUMP, encoding='utf-8', errors='ignore').read()
D = json.loads(base64.b64decode(html.unescape(re.search(r'<pre id="spdump">([^<]+)</pre>', raw).group(1))).decode('utf-8'))
print('DUMP meshes', len(D['meshes']), 'empty', len(D['empty']['meshes']), 'mats', len(D['mats']), 'texs', len(D['texs']), 'skipped', D['skipped'], D['empty']['skipped'], 'errors', D['errors'])

f32 = lambda s: struct.unpack('<%df' % (len(base64.b64decode(s)) // 4), base64.b64decode(s))
u32 = lambda s: struct.unpack('<%dI' % (len(base64.b64decode(s)) // 4), base64.b64decode(s))
used_mats = set()

def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)

def add(key, ms, pivot=Vector((0, 0, 0))):
    """메시 묶음 하나 → 블렌더 물체 하나 (재질별 칸). 목업의 법선 그대로 (상자는 각지게, 공·원통은 둥글게)"""
    verts, norms, uvs, faces, fmat, slots = [], [], [], [], [], []
    for m in ms:
        P, N, U, I = f32(m['P']), f32(m['N']), f32(m['U']), u32(m['I']); o = len(verts); used_mats.add(m['mat'])
        if m['mat'] not in slots: slots.append(m['mat'])
        for i in range(m['n']):
            verts.append(B(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]) - pivot); norms.append(B(N[i * 3], N[i * 3 + 1], N[i * 3 + 2])); uvs.append((U[i * 2], U[i * 2 + 1]))
        for i in range(0, len(I) - 2, 3):
            a, b, c = I[i] + o, I[i + 1] + o, I[i + 2] + o
            if a != b and b != c and a != c: faces.append((a, b, c)); fmat.append(slots.index(m['mat']))
    me = bpy.data.meshes.new(key); me.from_pydata(verts, [], faces)
    me.polygons.foreach_set('material_index', fmat)
    ul = me.uv_layers.new(name='UV'); ul.data.foreach_set('uv', [c for l in me.loops for c in uvs[l.vertex_index]])
    # 같은 자리의 꼭짓점을 하나로 합친다 (새로 만든 모양은 세모마다 꼭짓점이 따로라, 안 합치면 그늘 지도가 세모 단위로 잘게 쪼개진다)
    at = me.attributes.new('sp_n', 'FLOAT_VECTOR', 'CORNER'); at.data.foreach_set('vector', [c for l in me.loops for c in norms[l.vertex_index]])
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bm.to_mesh(me); bm.free()
    ln = [0.0] * (len(me.loops) * 3); me.attributes['sp_n'].data.foreach_get('vector', ln); me.attributes.remove(me.attributes['sp_n'])
    me.shade_smooth(); me.normals_split_custom_set([ln[i:i + 3] for i in range(0, len(ln), 3)])
    for s in slots: me.materials.append(bpy.data.materials.get('h%d' % s) or bpy.data.materials.new('h%d' % s))
    ob = bpy.data.objects.new(key, me); ob.location = pivot; bpy.context.scene.collection.objects.link(ob)
    return ob

def export(path):
    bpy.ops.export_scene.fbx(filepath=path, object_types={'MESH'}, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, mesh_smooth_type='OFF', bake_anim=False, path_mode='STRIP')

def house(meshes, name, lights, res):
    """집 한 벌: (물건, 문짝) 마다 조각 하나. 그늘 지도(T_<이름>_Shade.png)도 같이 굽는다"""
    clear(); groups = {}
    for m in meshes:
        key = ('o%d' % m['obj'] if m['obj'] >= 0 else 't%d' % m['top']) + ('_d%d_%d' % tuple(m['door']) if m['door'] else '')
        groups.setdefault(key, []).append(m)
    parts = []; still, doors, flat, glow = [], [], [], []
    points = [(B(*l['p']), l['intensity']) for l in lights if l['type'] == 'PointLight']
    for key, ms in groups.items():
        door = ms[0]['door']; pivot = Vector((0, 0, 0))
        if door: d = D['doors'][door[0]]; pivot = B(*(d['pivot'] if door[1] == 1 else d['pivot2']))
        if ms[0]['obj'] >= 0: ms = sp_furniture.remake(D['objs'][ms[0]['obj']], ms) or ms   # 도형을 이어 붙인 가구·소품을 다듬은 모양으로
        ob = add(key, ms, pivot); parts.append({'key': key, 'obj': ms[0]['obj'], 'door': door})
        if door: doors.append(ob); continue                                # 문짝은 움직이니까 그늘을 굽지 않는다
        still.append(ob)
        if ms[0]['obj'] >= 0 and not D['objs'][ms[0]['obj']]['struct']:
            lo = [min(v.co[i] for v in ob.data.vertices) for i in range(3)]; hi = [max(v.co[i] for v in ob.data.vertices) for i in range(3)]
            if min(hi[i] - lo[i] for i in range(3)) < .05: flat.append(ob)   # 러그·그림처럼 납작한 것: 밑에 그늘을 만들지 않게
            if any(all(lo[i] - .15 <= p[i] <= hi[i] + .15 for i in range(3)) for p, _ in points): glow.append(ob)   # 전등 자신은 그림자를 드리우지 않게
    if res:
        bpy.context.view_layer.update(); sp_bake.NO_LM = {'h%d' % i for i in sp_furniture.NOLM}
        sp_bake.unwrap(still, margin=3.5 / res); sp_bake.blank_uv(doors)
        for o in doors: o.hide_render = True
        sp_bake.bake(still, os.path.join(TEX_DIR, 'T_%s_Shade.png' % name), res=res, flat=flat, lights=points, no_shadow=glow)
        for o in doors: o.hide_render = False
    export(os.path.join(MESH_DIR, name + '.fbx'))
    print('FBX', name, 'parts', len(parts), 'tris', sum(len(o.data.polygons) for o in bpy.data.objects))
    return parts

def paint():
    """확인용 그림에서 재질 색이 보이게 (질감이 있으면 그 평균 색)"""
    for i, m in enumerate(D['mats']):
        bm = bpy.data.materials.get('h%d' % i)
        if not bm: continue
        c = [int(m['color'][k:k + 2], 16) / 255 for k in (1, 3, 5)]; tp = os.path.join(TEX_DIR, 'T_%s_%d.png' % (NAME, m['tex']))
        if m['tex'] >= 0 and os.path.exists(tp):
            im = bpy.data.images.load(tp); px = list(im.pixels); n = max(len(px) // 4, 1); c = [c[k] * sum(px[k::4]) / n for k in range(3)]; bpy.data.images.remove(im)
        bm.diffuse_color = (c[0] ** 2.2, c[1] ** 2.2, c[2] ** 2.2, 1)

def actors():
    """창밖의 눈 + 관절이 있는 것(괴물·엄마·미희): 마디마다 조각 하나 (<이름>__<마디>, 그 마디 기준 좌표). 모양은 sp_actors.py가 다듬는다"""
    clear(); rigs = {}
    for k, ms in D['special'].items(): add(k, sp_actors.remake(k, None, ms, D) or ms)
    for actor, r in D['rigs'].items():
        for nd in r['nodes']:
            ms = sp_actors.remake(actor, nd, nd['meshes'], D) or nd['meshes']
            if ms: add('%s__%s' % (actor, nd['name']), ms)
        rigs[actor] = {'P': r.get('P'), 'nodes': [{k: nd[k] for k in ('name', 'parent', 'pos', 'quat', 'scale')} for nd in r['nodes']]}
    return rigs

def preview_actors(folder):
    """확인용 그림: 인물마다 마디를 제자리에 조립해 앞·옆·뒤에서 본 그림 (a_<이름>_<방향>.png)"""
    from mathutils import Quaternion, Matrix
    folder = os.path.abspath(folder); os.makedirs(folder, exist_ok=True); sc = bpy.context.scene; paint()
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y = 700, 900; sc.render.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'Standard'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70; cam.data.clip_start = .05
    for o in bpy.data.objects:
        if o.type == 'MESH': o.hide_render = True
    for actor, r in D['rigs'].items():
        world = {}; shown = []
        for nd in r['nodes']:
            q = nd['quat']; s = nd['scale']; p = nd['pos']
            M = Matrix.Translation(B(*p)) @ Quaternion((q[3], q[0], -q[2], q[1])).to_matrix().to_4x4() @ Matrix.Diagonal((s[0], s[2], s[1], 1))
            world[nd['name']] = (world[nd['parent']] @ M) if nd['parent'] in world else M
            o = bpy.data.objects.get('%s__%s' % (actor, nd['name']))
            if o: o.matrix_world = world[nd['name']]; o.hide_render = False; shown.append(o)
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in shown for c in o.bound_box]
        lo = Vector([min(q[k] for q in pts) for k in range(3)]); hi = Vector([max(q[k] for q in pts) for k in range(3)]); c = (lo + hi) / 2; dist = max(hi - lo) * 1.9 + .3
        for name, d in (('front', Vector((.25, -1, .12))), ('side', Vector((1, -.25, .1))), ('back', Vector((-.4, 1, .25))), ('face', None)):
            if d is None: t = Vector((c.x, lo.y, hi.z - (hi.z - lo.z) * .1)); cam.location = t + Vector((.12, -.75, .03)) * (1 if actor != 'mon' else 2)
            else: t = c; cam.location = c + d.normalized() * dist
            cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = os.path.join(folder, 'a_%s_%s.png' % (actor, name)); bpy.ops.render.render(write_still=True)
        for name, key, d in (('hand', 'Elbow_0', Vector((-.8, -1, .2))), ('feet', 'Knee_0', Vector((-.7, -1, .5))), ('monhand', 'Hd_0', Vector((.3, -1, .8)))):
            o = bpy.data.objects.get('%s__%s' % (actor, key))
            if not o: continue
            q = [o.matrix_world @ Vector(c) for c in o.bound_box]; t = Vector([min(v[k] for v in q) for k in range(3)]); t = Vector((sum(v.x for v in q) / 8, sum(v.y for v in q) / 8, t.z + .07))
            cam.location = t + d.normalized() * .55; cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = os.path.join(folder, 'a_%s_%s.png' % (actor, name)); bpy.ops.render.render(write_still=True)
        for name, key, d, far in (('monarm', 'J_0', Vector((.55, -1, .15)), 1.5), ('monleg', 'J_2', Vector((1, .45, .2)), 1.3), ('monelbow', 'J_0', Vector((1, .1, .1)), .7)):   # 괴물 팔·다리·팔꿈치
            o = bpy.data.objects.get('%s__%s' % (actor, key))
            if not o: continue
            t = o.matrix_world.translation - Vector((0, 0, .22 if far > 1 else 0))
            cam.location = t + d.normalized() * far; cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = os.path.join(folder, 'a_%s_%s.png' % (actor, name)); bpy.ops.render.render(write_still=True)
        for o in shown: o.hide_render = True

def mockup(path):
    """목업용: 다듬은 모양을 목업이 읽는 파일(models/sp_remake.js)로 뽑는다 — 목업은 물건·인물을 도형으로 만든 뒤 이 파일의 모양으로 갈아 끼운다.
    물건마다 src = 원래 조각들(꼭짓점 수·가운데 자리·재질 번호: 목업이 제 조각과 짝을 맞추는 데 씀), keep = 그대로 둘 조각, add = 새 조각 (세계 좌표; 인물은 마디 기준)"""
    import numpy as np
    b64 = lambda a: base64.b64encode(a.tobytes()).decode('ascii'); stat = {'tris': 0, 'objs': 0}; used = set()
    def enc(m):
        n = m['n']; P = np.array(f32(m['P']), dtype=np.float32).reshape(n, 3); N = np.array(f32(m['N']), dtype=np.float32).reshape(n, 3); U = np.array(f32(m['U']), dtype=np.float32).reshape(n, 2); I = np.array(u32(m['I']), dtype=np.uint32)
        key = np.hstack([np.round(P * 2e4), np.round(N * 60), np.round(U * 4e3)]); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.reshape(-1); I = inv[I].astype(np.uint32); P, N, U = P[first], N[first], U[first]; stat['tris'] += len(I) // 3; used.add(m['mat'])
        lo = P.min(axis=0); sz = np.maximum(P.max(axis=0) - lo, 1e-6)                       # 자리는 상자 안의 16비트 눈금으로 (파일을 줄임)
        return {'mat': m['mat'], 'n': len(P), 'b': [float(x) for x in lo], 's': [float(x) for x in sz], 'P': b64(np.round((P - lo) / sz * 65535).astype(np.uint16)), 'N': b64(np.clip(np.round(N * 127), -127, 127).astype(np.int8)), 'U': b64(U), 'I': b64(I.astype(np.uint16) if len(P) < 65536 else I), 'i32': len(P) >= 65536}
    def src(m):
        P = f32(m['P']); c = [(min(P[k::3]) + max(P[k::3])) / 2 for k in range(3)]; return [m['n'], round(c[0], 4), round(c[1], 4), round(c[2], 4), m['mat']]
    def part(ms, res):
        return {'src': [src(m) for m in ms], 'keep': [i for i, m in enumerate(ms) if any(m is r for r in res)], 'add': [enc(m) for m in res if m.get('_new')]}
    groups = {}
    for m in D['meshes']:
        if m['obj'] < 0 or D['objs'][m['obj']]['struct']: continue
        groups.setdefault((m['obj'], tuple(m['door']) if m['door'] else None), []).append(m)
    objs = {}
    for (i, door), ms in groups.items():
        res = sp_furniture.remake(D['objs'][i], ms)
        if not res or not any(m.get('_new') for m in res): continue
        p = part(ms, res); p['door'] = list(door) if door else None
        objs.setdefault(str(i), {'name': D['objs'][i]['name'], 'parts': []})['parts'].append(p); stat['objs'] += 1
    actors = {}
    for actor, r in list(D['rigs'].items()) + list(D.get('rigsExtra', {}).items()):       # rigsExtra = 목업에만 나오는 인물 (연구소의 엄마·아빠)
        nodes = {}
        for nd in r['nodes']:
            if not nd['meshes']: continue
            res = sp_actors.remake(actor, nd, nd['meshes'], D)
            nodes[nd['name']] = part(nd['meshes'], res if res and any(m.get('_new') for m in res) else nd['meshes'])   # 안 바꾼 마디도 넣는다 (재질 짝 맞추기용)
        actors[actor] = {'nodes': nodes, 'pose': {nd['name']: {k: nd[k] for k in ('pos', 'quat', 'scale')} for nd in r['nodes']}}
    if 'mon' in actors:
        t = next((D['mats'][m['mat']]['tex'] for n in D['rigs']['mon']['nodes'] if n['name'] == 'Body' for m in n['meshes']), -1)
        if t >= 0: actors['mon']['skin'] = D['texs'][t]['png']
    out = {'mats': {str(i): {k: D['mats'][i][k] for k in ('kind', 'color')} for i in sorted(used)}, 'n0': D['_n0'], 'objs': objs, 'actors': actors}
    with open(path, 'w', encoding='utf-8') as f:
        f.write('// 다듬은 가구·소품·문·인물 모양 (목업용). Tools/Blender/sp_house.py --mockup 으로 다시 뽑는다 — 손으로 고치지 말 것\nwindow.SP_REMAKE=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print('MOCKUP', path, os.path.getsize(path) // 1024, 'KB', stat, {a: len(v['nodes']) for a, v in actors.items()}, 'mats', len(out['mats']))

def preview(folder, look):
    """확인용 그림: 물건 번호(json의 objs 순서)마다 방 가운데 쪽에서 바라본 그림 한 장 (o<번호>.png)"""
    folder = os.path.abspath(folder); os.makedirs(folder, exist_ok=True); sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.show_backface_culling = True
    sc.render.resolution_x, sc.render.resolution_y = 900, 680; sc.render.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'Standard'
    paint()
    def bounds(obs):
        pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
        return Vector([min(p[k] for p in pts) for k in range(3)]), Vector([max(p[k] for p in pts) for k in range(3)])
    rooms = [bounds([o]) for o in bpy.data.objects if re.fullmatch(r'o\d+', o.name) and D['objs'][int(o.name[1:])]['struct']]
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 30; cam.data.clip_start = .05
    for i in look:
        obs = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name == 'o%d' % i or o.name.startswith('o%d_' % i))]
        if not obs: continue
        lo, hi = bounds(obs); c = (lo + hi) / 2; size = max(hi - lo)
        inside = [(l, h) for l, h in rooms if all(l[k] - .3 <= c[k] <= h[k] + .3 for k in range(3))]
        rc = min(((l + h) / 2 for l, h in inside), key=lambda p: (p - c).length, default=c)
        d = Vector((rc.x - c.x, rc.y - c.y, 0)); d = d.normalized() if d.length > .3 else Vector((0, -1, 0))
        d = Vector((d.x * .9 - d.y * .43, d.y * .9 + d.x * .43, 0)); dist = min(size * 1.05 + .7, 3.2)
        cam.location = c + d * dist + Vector((0, 0, dist * .42)); cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(folder, 'o%02d.png' % i); bpy.ops.render.render(write_still=True)
    for k, a in enumerate(ARGV):                                                 # --shot <카메라 x,y,z,보는 곳 x,y,z> (목업 좌표): 가까이서 한 장 더 (shot<번호>.png) — 음식처럼 작은 것 확인용
        if a != '--shot': continue
        v = [float(x) for x in ARGV[k + 1].split(',')]; cam.data.lens = 50; cam.location = B(*v[:3]); cam.rotation_euler = (B(*v[3:6]) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(folder, 'shot%d.png' % k); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)

D['_n0'] = len(D['mats'])                                                       # 목업에서 온 재질 수 (그 뒤 번호는 다듬으면서 새로 만든 재질)
sp_furniture.setup(D)
if 'mon' in D['rigs']: sp_actors.mon_pose(D['rigs']['mon']); sp_actors.mon_skin(D)     # 괴물: 마디의 자리·방향, 살갗 무늬
sp_bake.ONE_SIDED = {'h%d' % i for i, m in enumerate(D['mats']) if m['side'] != 'both'}
RES = int(ARGV[ARGV.index('--shade') + 1]) if '--shade' in ARGV else 4096     # 그늘 지도 크기 (0 = 굽지 않음: 모양만 빨리 확인할 때)
if '--mockup' in ARGV:                                                         # 목업용 파일만 (유니티 쪽 파일은 안 건드림)
    mockup(os.path.join(ROOT, 'Docs', 'SurplusPerson', 'models', 'sp_remake.js')); sys.exit(0)
if '--actors' in ARGV:                                                         # 인물만: 확인용 그림(--preview) 또는 SP_DemoActors.fbx만 다시 뽑기 (집은 안 건드림 — 그늘을 다시 굽지 않아도 됨)
    rigs = actors()
    if '--preview' in ARGV: preview_actors(ARGV[ARGV.index('--preview') + 1]); sys.exit(0)
    export(os.path.join(CHAR_DIR, 'SP_DemoActors.fbx'))
    for t in sorted({D['mats'][m]['tex'] for m in used_mats} - {-1}):                 # 인물이 쓰는 질감 (괴물 살갗은 sp_actors가 새로 그린다)
        p = os.path.join(TEX_DIR, 'T_%s_%d.png' % (NAME, t)); data = base64.b64decode(D['texs'][t]['png'].split(',', 1)[1])
        if not os.path.exists(p) or open(p, 'rb').read() != data: open(p, 'wb').write(data)
    jp = os.path.join(MESH_DIR, NAME + '.json'); out = json.load(open(jp, encoding='utf-8')); have = {m['id'] for m in out['mats']}
    out['mats'] += [dict(D['mats'][i], id=i, nearest=(D['texs'][D['mats'][i]['tex']]['nearest'] if D['mats'][i]['tex'] >= 0 else True)) for i in sorted(used_mats - have)]
    out['rigs'] = rigs
    with open(jp, 'w', encoding='utf-8') as f: json.dump(out, f, ensure_ascii=False, indent=1)
    print('FBX SP_DemoActors (인물만)', 'new mats', sorted(used_mats - have)); sys.exit(0)
if '--preview' in ARGV:                                                        # 모양만 확인: 그림만 뽑고 끝 (파일은 안 건드림)
    def export(path): pass
    house(D['meshes'], NAME, D['lights'], 0)
    preview(ARGV[ARGV.index('--preview') + 1], [int(x) for x in ARGV[ARGV.index('--look') + 1].split(',')] if '--look' in ARGV else [i for i, o in enumerate(D['objs']) if not o['struct']])
    sys.exit(0)
parts = house(D['meshes'], NAME, D['lights'], RES)
empty_parts = house(D['empty']['meshes'], NAME + 'Empty', D['empty']['lights'], RES // 2)
rigs = actors()
export(os.path.join(CHAR_DIR, 'SP_DemoActors.fbx'))
print('FBX SP_DemoActors', {k: len(v) for k, v in D['special'].items()}, {k: [(n['name'], len(n['meshes'])) for n in v['nodes']] for k, v in D['rigs'].items()})

# 질감: 쓰이는 것만 PNG로 (내용이 같으면 다시 쓰지 않음 — 유니티가 쓸데없이 다시 읽지 않게)
used_tex = sorted({D['mats'][m]['tex'] for m in used_mats} - {-1})
for t in used_tex:
    p = os.path.join(TEX_DIR, 'T_%s_%d.png' % (NAME, t)); data = base64.b64decode(D['texs'][t]['png'].split(',', 1)[1])
    if not os.path.exists(p) or open(p, 'rb').read() != data: open(p, 'wb').write(data)

out = {k: D[k] for k in ('start', 'background', 'fog', 'objs', 'lights', 'walks', 'solids', 'zones', 'doors', 'spots', 'mon', 'eyeScale', 'eyePos')}
out['mats'] = [dict(D['mats'][i], id=i, nearest=(D['texs'][D['mats'][i]['tex']]['nearest'] if D['mats'][i]['tex'] >= 0 else True)) for i in sorted(used_mats)]
out['parts'] = parts
out['rigs'] = rigs
out['empty'] = {'lights': D['empty']['lights'], 'lines': D['empty'].get('lines', []), 'solids': D['empty']['solids'], 'background': D['empty']['background'], 'parts': empty_parts}
with open(os.path.join(MESH_DIR, NAME + '.json'), 'w', encoding='utf-8') as f: json.dump(out, f, ensure_ascii=False, indent=1)
print('JSON mats', len(used_mats), 'tex', len(used_tex), 'empty lights', len(D['empty']['lights']), 'solids', len(D['solids']), '→', len(D['empty']['solids']), 'bg', D['background'], D['empty']['background'])
print('EMPTY non-struct parts:', [(p['key'], D['objs'][p['obj']]['name'] if p['obj'] >= 0 else '') for p in empty_parts if p['obj'] < 0 or not D['objs'][p['obj']]['struct']])
