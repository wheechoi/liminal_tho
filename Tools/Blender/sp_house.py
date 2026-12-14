# 「집」 (2층 저택 + 현관 밖) — 목업(SP_1-1_mockup.html)이 코드로 만든 집을 그대로 유니티로 옮긴다.
#   모양을 새로 만드는 게 아니라, 목업에서 뽑아낸 파일(Tools/MockupExport/export_house.sh → house_dump.html)을 읽어 FBX로 바꾼다.
#   집 모양을 고치려면: 목업을 고친다 → export_house.sh로 다시 뽑는다 → 이 스크립트를 다시 돌린다.
# 사용: <블렌더>\blender.exe -b --factory-startup --python Tools\Blender\sp_house.py -- --dump <house_dump.html>
#   → Assets/_Project/Meshes/SP/Environment/SP_House.fbx + SP_House.json (재질·조명·걷는 범위·카메라 구역·문·조사 자리)
#   → Assets/_Project/Textures/SP/House/T_SP_House_<번호>.png
#   조각 이름: o<물건 번호> (json의 objs 순서) / t<목업 최상위 번호> (물건 목록에 없는 것) + 문짝은 _d<문 번호>_<1|2> (원점 = 경첩)
#   좌표: 다른 방 모듈과 같다 — 유니티에서 목업의 (x, y, z)가 (x, y, -z)가 되도록 FBX를 Y축 180° 돌려 놓는다.
import bpy, sys, os, re, json, base64, html, struct
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
DUMP = ARGV[ARGV.index('--dump') + 1]
NAME = 'SP_House'
MESH_DIR = os.path.join(ROOT, 'Assets', '_Project', 'Meshes', 'SP', 'Environment'); TEX_DIR = os.path.join(ROOT, 'Assets', '_Project', 'Textures', 'SP', 'House')
os.makedirs(MESH_DIR, exist_ok=True); os.makedirs(TEX_DIR, exist_ok=True)
B = lambda x, y, z: Vector((x, -z, y))

raw = open(DUMP, encoding='utf-8', errors='ignore').read()
D = json.loads(base64.b64decode(html.unescape(re.search(r'<pre id="spdump">([^<]+)</pre>', raw).group(1))).decode('utf-8'))
print('DUMP meshes', len(D['meshes']), 'mats', len(D['mats']), 'texs', len(D['texs']), 'skipped', D['skipped'])

for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
f32 = lambda s: struct.unpack('<%df' % (len(base64.b64decode(s)) // 4), base64.b64decode(s))
u32 = lambda s: struct.unpack('<%dI' % (len(base64.b64decode(s)) // 4), base64.b64decode(s))

# 질감: 쓰이는 것만 PNG로
used_tex = sorted({D['mats'][m['mat']]['tex'] for m in D['meshes']} - {-1})
for t in used_tex:
    open(os.path.join(TEX_DIR, 'T_%s_%d.png' % (NAME, t)), 'wb').write(base64.b64decode(D['texs'][t]['png'].split(',', 1)[1]))

# 조각 묶기: (물건, 문짝) 마다 하나, 그 안에서 재질별 칸
groups = {}
for m in D['meshes']:
    key = ('o%d' % m['obj'] if m['obj'] >= 0 else 't%d' % m['top']) + ('_d%d_%d' % tuple(m['door']) if m['door'] else '')
    groups.setdefault(key, []).append(m)
parts = []
for key, ms in groups.items():
    door = ms[0]['door']; pivot = Vector((0, 0, 0))
    if door: d = D['doors'][door[0]]; pivot = B(*(d['pivot'] if door[1] == 1 else d['pivot2']))
    verts, norms, uvs, faces, fmat, slots = [], [], [], [], [], []
    for m in ms:
        P, N, U, I = f32(m['P']), f32(m['N']), f32(m['U']), u32(m['I']); o = len(verts)
        if m['mat'] not in slots: slots.append(m['mat'])
        for i in range(m['n']):
            verts.append(B(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]) - pivot); norms.append(B(N[i * 3], N[i * 3 + 1], N[i * 3 + 2])); uvs.append((U[i * 2], U[i * 2 + 1]))
        for i in range(0, len(I) - 2, 3):
            a, b, c = I[i] + o, I[i + 1] + o, I[i + 2] + o
            if a != b and b != c and a != c: faces.append((a, b, c)); fmat.append(slots.index(m['mat']))
    me = bpy.data.meshes.new(key); me.from_pydata(verts, [], faces)
    me.polygons.foreach_set('material_index', fmat)
    ul = me.uv_layers.new(name='UV'); ul.data.foreach_set('uv', [c for l in me.loops for c in uvs[l.vertex_index]])
    me.shade_smooth(); me.normals_split_custom_set_from_vertices(norms)          # 목업의 법선 그대로 (상자는 각지게, 공·원통은 둥글게)
    for s in slots: me.materials.append(bpy.data.materials.get('h%d' % s) or bpy.data.materials.new('h%d' % s))
    ob = bpy.data.objects.new(key, me); ob.location = pivot; bpy.context.scene.collection.objects.link(ob)
    parts.append({'key': key, 'obj': ms[0]['obj'], 'door': door})

bpy.ops.export_scene.fbx(filepath=os.path.join(MESH_DIR, NAME + '.fbx'), object_types={'MESH'}, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True,
                         mesh_smooth_type='OFF', bake_anim=False, path_mode='STRIP')

used_mats = sorted({m['mat'] for m in D['meshes']})
out = {k: D[k] for k in ('stage', 'start', 'background', 'fog', 'objs', 'lights', 'walks', 'solids', 'zones', 'doors', 'spots')}
out['mats'] = [dict(D['mats'][i], id=i, nearest=(D['texs'][D['mats'][i]['tex']]['nearest'] if D['mats'][i]['tex'] >= 0 else True)) for i in used_mats]
out['parts'] = parts
with open(os.path.join(MESH_DIR, NAME + '.json'), 'w', encoding='utf-8') as f: json.dump(out, f, ensure_ascii=False, indent=1)
print('FBX', NAME, 'parts', len(parts), 'mats', len(used_mats), 'tex', len(used_tex), 'tris', sum(len(o.data.polygons) for o in bpy.data.objects))
print('OBJS without mesh:', [o['name'] for i, o in enumerate(D['objs']) if not any(p['obj'] == i for p in parts) ][:40])
print('NON-OBJ parts:', [p['key'] for p in parts if p['obj'] < 0])
print('zones', len(D['zones']), 'walks', len(D['walks']), 'solids', len(D['solids']), 'doors', [d['name'] for d in D['doors']], 'spots', [(s['id'], s['kind']) for s in D['spots']])
