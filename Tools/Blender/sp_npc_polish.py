# NPC 다듬기 — 작업실에서 뽑은 인물 모델(.dae: 소희·미희·엄마·아빠 × 차림)의 팔다리·손·신발을 다듬은 모양으로 바꿔 끼운다.
#   작업실(SP_NPC_workshop.html)은 공·원통을 이어 인물을 만든다 → Tools/NpcExport/export_npc_models.ps1로 .dae를 뽑은 뒤 이 스크립트를 돌린다.
#   바꾸는 것: 팔·다리(더 매끈하게, 끝을 둥글게), 손(손바닥 + 손가락 넷 + 엄지), 신발(밑창·낮은 코). 모양 규칙은 sp_actors.py (데모의 엄마·미희와 같음)
#   안 바꾸는 것: 얼굴·머리카락·옷·색·관절 자리·이름 (작업실에서 정한 그대로)
#   이미 다듬은 파일은 건너뛴다 (마디 안에 *_polished 조각이 있으면). 다시 하려면 .dae를 새로 뽑을 것.
# 사용: <블렌더>\blender.exe -b --factory-startup --python Tools\Blender\sp_npc_polish.py -- [파일.dae …] [--preview <폴더>]
#   파일을 안 주면 Assets/_Project/Meshes/SP/Characters/*.dae 전부. --preview: 파일은 안 건드리고 확인용 그림만 (앞·손·발)
import bpy, sys, os, glob, copy, math
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sp_furniture as F, sp_actors
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
PREVIEW = os.path.abspath(ARGV[ARGV.index('--preview') + 1]) if '--preview' in ARGV else None
FILES = [a for i, a in enumerate(ARGV) if a.lower().endswith('.dae')] or sorted(glob.glob(os.path.join(ROOT, 'Assets', '_Project', 'Meshes', 'SP', 'Characters', '*.dae')))
NS = 'http://www.collada.org/2005/11/COLLADASchema'; ET.register_namespace('', NS); Q = lambda t: '{%s}%s' % (NS, t)
LIMBS = ('Hip', 'Knee', 'Shoulder', 'Elbow')


def node_matrix(nd):
    m = nd.find(Q('matrix'))
    if m is None: return Matrix.Identity(4)
    v = [float(x) for x in m.text.split()]; return Matrix([v[0:4], v[4:8], v[8:12], v[12:16]])


def read_geo(root):
    """geometry id → (꼭짓점, 법선, 세모 번호)"""
    out = {}
    for g in root.iter(Q('geometry')):
        src = {s.get('id'): [float(x) for x in s.find(Q('float_array')).text.split()] for s in g.iter(Q('source'))}
        pos = g.find('.//' + Q('vertices')).find(Q('input')).get('source')[1:]; tri = g.find('.//' + Q('triangles'))
        if tri is None: continue
        ins = {i.get('semantic'): (i.get('source')[1:], int(i.get('offset'))) for i in tri.findall(Q('input'))}; step = max(o for _, o in ins.values()) + 1
        p = [int(x) for x in tri.find(Q('p')).text.split()]
        out[g.get('id')] = (src[pos], src.get(ins['NORMAL'][0]) if 'NORMAL' in ins else None, p[ins['VERTEX'][1]::step])
    return out


def to_mesh(geo, M, mat):
    """조각 하나를 마디 기준 좌표의 조각 묶음 꼴(sp_actors가 쓰는 꼴)로"""
    P, N, I = geo; R = M.to_3x3(); Rn = R.inverted_safe().transposed(); n = len(P) // 3; p2, n2 = [], []
    for i in range(n):
        p2 += list(M @ Vector(P[i * 3:i * 3 + 3])); v = (Rn @ Vector(N[i * 3:i * 3 + 3])) if N else Vector((0, 1, 0)); v.normalize(); n2 += list(v)
    return {'mat': mat, 'n': n, 'P': F._b64('f', p2), 'N': F._b64('f', n2), 'U': F._b64('f', [0.0] * (n * 2)), 'I': F._b64('I', I), 'door': None}


def polish(path):
    tree = ET.parse(path); root = tree.getroot(); geos = read_geo(root); lib = root.find(Q('library_geometries')); made = 0; shown = []
    for limb in root.iter(Q('node')):
        name = limb.get('name') or ''
        if name.split('_')[0] not in LIMBS: continue
        parts = [c for c in limb.findall(Q('node')) if c.find(Q('instance_geometry')) is not None]
        if not parts or any('_polished' in (c.get('name') or '') for c in parts): continue
        ms = []
        for c in parts:
            ig = c.find(Q('instance_geometry')); gid = ig.get('url')[1:]
            if gid not in geos: continue
            m = to_mesh(geos[gid], node_matrix(c), ig.find('.//' + Q('instance_material')).get('target')); m['_src'] = c; ms.append(m)
        res = sp_actors.person(name.split('_')[0], ms)
        if not res: continue
        kept = {id(m['_src']) for m in res if '_src' in m and not m.get('_new')}
        binds = {m['mat']: m['_src'].find(Q('instance_geometry')).find(Q('bind_material')) for m in ms}
        for c in parts:
            if id(c) not in kept: limb.remove(c)
        for k, m in enumerate(x for x in res if x.get('_new')):
            made += 1; gid = 'Polished_%s_%d' % (name, k); P = F._f32(m['P']); N = F._f32(m['N']); n = m['n']
            g = ET.SubElement(lib, Q('geometry'), id=gid); me = ET.SubElement(g, Q('mesh'))
            for key, arr in (('position', P), ('normal', N)):
                s = ET.SubElement(me, Q('source'), id='%s-%s' % (gid, key)); fa = ET.SubElement(s, Q('float_array'), id='%s-%s-array' % (gid, key), count=str(len(arr)))
                fa.text = ' '.join('%.5g' % v for v in arr)
                ac = ET.SubElement(ET.SubElement(s, Q('technique_common')), Q('accessor'), source='#%s-%s-array' % (gid, key), count=str(n), stride='3')
                for ax in 'XYZ': ET.SubElement(ac, Q('param'), name=ax, type='float')
            ET.SubElement(ET.SubElement(me, Q('vertices'), id=gid + '-vertices'), Q('input'), semantic='POSITION', source='#%s-position' % gid)
            tr = ET.SubElement(me, Q('triangles'), material='MESH_MATERIAL_0', count=str(n // 3))
            ET.SubElement(tr, Q('input'), semantic='VERTEX', source='#%s-vertices' % gid, offset='0'); ET.SubElement(tr, Q('input'), semantic='NORMAL', source='#%s-normal' % gid, offset='0')
            ET.SubElement(tr, Q('p')).text = ' '.join(str(i) for i in range(n))
            nd = ET.SubElement(limb, Q('node'), name='%s_polished_%d' % (name, k)); ET.SubElement(nd, Q('matrix')).text = '1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1'
            ig = ET.SubElement(nd, Q('instance_geometry'), url='#' + gid); ig.append(copy.deepcopy(binds[m['mat']]))
    if PREVIEW: draw(root, os.path.splitext(os.path.basename(path))[0])
    elif made:
        ET.indent(tree, '  '); tree.write(path, encoding='utf-8', xml_declaration=True)
    print('POLISH', os.path.basename(path), '새 조각', made, '(이미 다듬었거나 바꿀 것 없음)' if not made else '')


def draw(root, name):
    """확인용 그림: 다듬은 결과를 조립해 앞·손·발에서 본 그림"""
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    geos = read_geo(root); sc = bpy.context.scene; B = lambda v: Vector((v[0], -v[2], v[1])); cols = {}
    for mt in root.iter(Q('material')):
        ef = root.find(".//%s[@id='%s']" % (Q('effect'), mt.find(Q('instance_effect')).get('url')[1:])); c = ef.find('.//' + Q('diffuse')).find(Q('color'))
        cols['#' + mt.get('id')] = [float(x) for x in c.text.split()] if c is not None else [.8, .8, .8, 1]
    marks = {}
    def walk(nd, M):
        M = M @ node_matrix(nd); ig = nd.find(Q('instance_geometry'))
        if ig is not None and ig.get('url')[1:] in geos:
            P, N, I = geos[ig.get('url')[1:]]; me = bpy.data.meshes.new('m'); me.from_pydata([B(M @ Vector(P[i:i + 3])) for i in range(0, len(P), 3)], [], [tuple(I[i:i + 3]) for i in range(0, len(I), 3)])
            me.shade_smooth(); tg = ig.find('.//' + Q('instance_material')).get('target'); bm = bpy.data.materials.get(tg) or bpy.data.materials.new(tg); c = cols.get(tg, [.8, .8, .8, 1]); bm.diffuse_color = (c[0] ** 2.2, c[1] ** 2.2, c[2] ** 2.2, 1)
            me.materials.append(bm); sc.collection.objects.link(bpy.data.objects.new('m', me))
        if (nd.get('name') or '').startswith(('Elbow_R', 'Knee_R')): marks[nd.get('name')[:4]] = B(M @ Vector((0, -.35, 0)))
        for c in nd.findall(Q('node')): walk(c, M)
    for vs in root.iter(Q('visual_scene')):
        for nd in vs.findall(Q('node')): walk(nd, Matrix.Identity(4))
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y = 700, 900; sc.render.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'Standard'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70; cam.data.clip_start = .05
    os.makedirs(PREVIEW, exist_ok=True)
    for tag, t, d in (('front', Vector((0, 0, .9)), Vector((.25, -1, .1)) * 4.2), ('hand', marks.get('Elbo', Vector((0, 0, .8))), Vector((-.8, -1, .2)) * .45), ('feet', marks.get('Knee', Vector((0, 0, .1))), Vector((-.7, -1, .5)) * .5)):
        cam.location = t + d; cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(PREVIEW, '%s_%s.png' % (name, tag)); bpy.ops.render.render(write_still=True)


for f in FILES: polish(f)
