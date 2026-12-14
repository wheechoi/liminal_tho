# 「집」 (2층 저택 + 현관 밖) — 목업(SP_1-1_mockup.html)이 코드로 만든 집을 그대로 유니티로 옮긴다.
#   모양을 새로 만드는 게 아니라, 목업에서 뽑아낸 파일(Tools/MockupExport/export_house.sh → house_dump.html)을 읽어 FBX로 바꾼다.
#   집 모양을 고치려면: 목업을 고친다 → export_house.sh로 다시 뽑는다 → 이 스크립트를 다시 돌린다.
# 사용: <블렌더>\blender.exe -b --factory-startup --python Tools\Blender\sp_house.py -- --dump <house_dump.html>
#   → Assets/_Project/Meshes/SP/Environment/SP_House.fbx       평소의 집
#   → Assets/_Project/Meshes/SP/Environment/SP_HouseEmpty.fbx  텅 빈 집 (누런 벽지, 가구 없음, 현관 밖은 선으로 그린 세계)
#   → Assets/_Project/Meshes/SP/Characters/SP_DemoActors.fbx   창밖의 눈(eye) + 관절별 조각: 괴물(mon__*)·엄마(mom__*)·미희(mihee__*) — 관절 자리는 json의 rigs
#   → SP_House.json (재질·조명·걷는 범위·카메라 구역·문·조사 자리 — 세 파일이 같이 씀), Assets/_Project/Textures/SP/House/T_SP_House_<번호>.png
#   조각 이름: o<물건 번호> (json의 objs 순서) / t<목업 최상위 번호> (물건 목록에 없는 것) + 문짝은 _d<문 번호>_<1|2> (원점 = 경첩)
#   좌표: 다른 방 모듈과 같다 — 유니티에서 목업의 (x, y, z)가 (x, y, -z)가 되도록 FBX를 Y축 180° 돌려 놓는다.
import bpy, sys, os, re, json, base64, html, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sp_bake, sp_furniture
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
    me.shade_smooth(); me.normals_split_custom_set_from_vertices(norms)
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
        if not door and ms[0]['obj'] >= 0: ms = sp_furniture.remake(D['objs'][ms[0]['obj']], ms, D['mats']) or ms   # 상자 모양 가구를 다듬은 모양으로
        ob = add(key, ms, pivot); parts.append({'key': key, 'obj': ms[0]['obj'], 'door': door})
        if door: doors.append(ob); continue                                # 문짝은 움직이니까 그늘을 굽지 않는다
        still.append(ob)
        if ms[0]['obj'] >= 0 and not D['objs'][ms[0]['obj']]['struct']:
            lo = [min(v.co[i] for v in ob.data.vertices) for i in range(3)]; hi = [max(v.co[i] for v in ob.data.vertices) for i in range(3)]
            if min(hi[i] - lo[i] for i in range(3)) < .05: flat.append(ob)   # 러그·그림처럼 납작한 것: 밑에 그늘을 만들지 않게
            if any(all(lo[i] - .15 <= p[i] <= hi[i] + .15 for i in range(3)) for p, _ in points): glow.append(ob)   # 전등 자신은 그림자를 드리우지 않게
    if res:
        bpy.context.view_layer.update()
        sp_bake.unwrap(still, margin=3.5 / res); sp_bake.blank_uv(doors)
        for o in doors: o.hide_render = True
        sp_bake.bake(still, os.path.join(TEX_DIR, 'T_%s_Shade.png' % name), res=res, flat=flat, lights=points, no_shadow=glow)
        for o in doors: o.hide_render = False
    export(os.path.join(MESH_DIR, name + '.fbx'))
    print('FBX', name, 'parts', len(parts), 'tris', sum(len(o.data.polygons) for o in bpy.data.objects))
    return parts

sp_bake.ONE_SIDED = {'h%d' % i for i, m in enumerate(D['mats']) if m['side'] != 'both'}
RES = int(ARGV[ARGV.index('--shade') + 1]) if '--shade' in ARGV else 4096     # 그늘 지도 크기 (0 = 굽지 않음: 모양만 빨리 확인할 때)
parts = house(D['meshes'], NAME, D['lights'], RES)
empty_parts = house(D['empty']['meshes'], NAME + 'Empty', D['empty']['lights'], RES // 2)
clear()
for k, ms in D['special'].items(): add(k, ms)
rigs = {}
for actor, r in D['rigs'].items():                       # 관절이 있는 것: 마디마다 조각 하나 (<이름>__<마디>, 그 마디 기준 좌표)
    for nd in r['nodes']:
        if nd['meshes']: add('%s__%s' % (actor, nd['name']), nd['meshes'])
    rigs[actor] = {'P': r.get('P'), 'nodes': [{k: nd[k] for k in ('name', 'parent', 'pos', 'quat', 'scale')} for nd in r['nodes']]}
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
