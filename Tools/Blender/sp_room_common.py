# 방 모듈 공통 도구 — "깨지고 오류 난 시뮬레이션 세상" 방들(sp_room_*.py)이 같이 쓴다.
#   Room: 네모 판(벽·바닥·천장)을 쌓고, 가구·소품은 다듬은 모양(shape: 모서리를 굴린 상자·물레 모양·대롱 — sp_furniture의 것)으로 놓아 방을 만들고 → models/<파일>.js 로 내보내고 → 미리보기 그림을 그린다.
#   방은 목업에 바로 붙이지 않고 모듈로 보관한다 (목록: Docs/SurplusPerson/ASSETS.md). 붙일 때 필요한 정보(크기·문·걷는 범위·안개)는 meta에 적어 둔다.
# 좌표: 목업(three.js) 기준 (y가 위). 들어오는 문 = (0, 0, 0), 방은 -z 쪽으로 뻗는다. 블렌더 안에서는 (x, -z, y).
import bpy, bmesh, math, os, sys, base64, json, struct
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sp_furniture as F

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
MODELS = os.path.join(ROOT, 'Docs', 'SurplusPerson', 'models')
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def opt(k): return ARGV[ARGV.index(k) + 1] if k in ARGV else None
PREVIEW = opt('--preview')
B = lambda x, y, z: Vector((x, -z, y))

class Room:
    def __init__(self, key, title):
        """key: SP_MODELS 안의 이름 (예: brickCorridor), title: 한글 이름"""
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
        self.key, self.title = key, title
        self.mats = {}     # 재질 이름 → {'tex': 질감 이름 또는 None, 'kind': 'lambert'|'basic', 'tile': 질감 한 장이 덮는 크기(m)}
        self.tex = {}      # 질감 이름 → (블렌더 이미지, data URL)
        self.quads = {}    # 재질 이름 → [(네 꼭짓점, 네 uv, 색)]
        self.shapes = {}   # 재질 이름 → (꼭짓점, 법선, 색, uv) — 다듬은 모양들 (세모 단위)
        self.tint = lambda mat, p, col: col   # 자리마다 밝기를 다르게 칠하고 싶을 때 바꿔 끼움 (연구소의 등불)
        self.meshes = []   # 블렌더로 만든 덩어리 모델 (장기 등): (이름, 꼭짓점, 법선, 삼각형, 꼭짓점 색)
        self.mesh_extra = {}   # 덩어리 모델에 딸린 것 (이름 → {'uv', 'pivot', 'local', 'nofog'}) — mesh()의 선택 인자
        self.meta = {}

    # ---- 질감·재질 ----
    def texture(self, name, rgb):
        """rgb: numpy (n, n, 3) 0~1. 이어 붙여도 티 안 나게 만들 것"""
        import numpy as np
        n = rgb.shape[0]
        rgba = np.concatenate([np.clip(rgb, 0, 1), np.ones((n, n, 1))], -1).astype(np.float32)
        img = bpy.data.images.new(name, n, n); img.pixels.foreach_set(rgba.ravel())
        tmp = os.path.join(PREVIEW or bpy.app.tempdir, 'tex_%s_%s.png' % (self.key, name))
        os.makedirs(os.path.dirname(tmp), exist_ok=True)
        img.filepath_raw = tmp; img.file_format = 'PNG'; img.save()          # 작은 픽셀 그림이라 PNG (목업에서는 NearestFilter로 거칠게 보여 줌)
        self.tex[name] = (img, 'data:image/png;base64,' + base64.b64encode(open(tmp, 'rb').read()).decode('ascii'))

    def material(self, name, tex=None, kind='lambert', tile=1.0):
        self.mats[name] = {'tex': tex, 'kind': kind, 'tile': tile}; self.quads[name] = []

    # ---- 판 쌓기 ----
    def quad(self, mat, a, b, c, d, shade=1.0, col=(1, 1, 1)):
        """네모 판 하나. 질감 좌표는 판이 향한 방향에 맞춰 자동 (벽: 가로=z·세로=y, 바닥·천장: x·z, 끝벽: x·y)"""
        n = (Vector(b) - Vector(a)).cross(Vector(d) - Vector(a)); t = self.mats[mat]['tile']
        ax = max(range(3), key=lambda i: abs(n[i]))
        uv = lambda p: ((p[2], p[1]) if ax == 0 else (p[0], p[2]) if ax == 1 else (p[0], p[1]))
        self.quads[mat].append(((a, b, c, d), [(uv(p)[0] / t, uv(p)[1] / t) for p in (a, b, c, d)], tuple(k * shade for k in col)))
    def wall_x(self, mat, x, z0, z1, y0, y1, **k): self.quad(mat, (x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0), **k)       # x가 일정한 벽 (복도 옆벽)
    def flat_y(self, mat, y, x0, x1, z0, z1, **k): self.quad(mat, (x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), **k)       # 바닥·천장
    def wall_z(self, mat, z, x0, x1, y0, y1, **k): self.quad(mat, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), **k)       # z가 일정한 벽 (끝벽)
    def box(self, mat, x0, y0, z0, x1, y1, z1, shade=1.0, **k):
        """상자. 면마다 밝기를 달리 칠한다 (윗면 밝게, 아랫면 어둡게) — 조명 없이도 입체로 보이게"""
        s = shade
        self.wall_x(mat, x0, z0, z1, y0, y1, shade=s * .78, **k); self.wall_x(mat, x1, z0, z1, y0, y1, shade=s * .78, **k)
        self.flat_y(mat, y0, x0, x1, z0, z1, shade=s * .5, **k); self.flat_y(mat, y1, x0, x1, z0, z1, shade=s, **k)
        self.wall_z(mat, z0, x0, x1, y0, y1, shade=s * .64, **k); self.wall_z(mat, z1, x0, x1, y0, y1, shade=s * .64, **k)
    def beam(self, mat, p0, p1, w, h, shade=1.0, **k):
        """비스듬한 부재 (계단 옆판·난간): p0→p1을 잇는 네모 막대. w = 옆 두께, h = 위아래 두께"""
        a, b = Vector(p0), Vector(p1); d = (b - a).normalized()
        side = d.cross(Vector((0, 1, 0))); side = Vector((1, 0, 0)) if side.length < 1e-6 else side.normalized()
        up = side.cross(d).normalized(); sx, uy = side * (w / 2), up * (h / 2)
        c = lambda q, i, j: tuple(q + sx * i + uy * j)
        s = shade
        self.quad(mat, c(a, -1, 1), c(a, 1, 1), c(b, 1, 1), c(b, -1, 1), shade=s, **k)           # 윗면
        self.quad(mat, c(a, -1, -1), c(a, 1, -1), c(b, 1, -1), c(b, -1, -1), shade=s * .5, **k)   # 아랫면
        self.quad(mat, c(a, -1, -1), c(a, -1, 1), c(b, -1, 1), c(b, -1, -1), shade=s * .78, **k)  # 옆면
        self.quad(mat, c(a, 1, -1), c(a, 1, 1), c(b, 1, 1), c(b, 1, -1), shade=s * .78, **k)
    def shape(self, mat, bm, at=(0, 0, 0), rot=None, col=(1, 1, 1), shade=1.0, sharp=50):
        """다듬은 모양 하나 (sp_furniture의 rbox·lathe·tube·ball … 로 만든 것)를 at에 놓는다. rot = 모양을 돌릴 세 방향.
        면이 향한 쪽에 따라 밝기를 칠한다 (상자와 같은 규칙: 윗면 밝게, 아랫면 어둡게). 꺾인 각이 sharp보다 크면 각진 모서리"""
        bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.normal_update()
        R3 = rot or (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))); L = lambda v: R3[0] * v.x + R3[1] * v.y + R3[2] * v.z
        cs = math.cos(math.radians(sharp)); at = Vector(at); t = self.mats[mat]['tile']; S = self.shapes.setdefault(mat, ([], [], [], []))
        area = {f: f.calc_area() for f in bm.faces}
        for f in bm.faces:
            if area[f] < 1e-10: continue
            fn = L(f.normal); ax = max(range(3), key=lambda i: abs(fn[i]))
            for l in f.loops:
                v = l.vert; n = Vector()
                for g in v.link_faces:
                    if g.normal.dot(f.normal) >= cs: n += g.normal * area[g]
                n = L(n.normalized() if n.length > 1e-12 else f.normal); p = L(v.co) + at
                k = shade * ((1.0 if n.y > 0 else .5) * n.y * n.y + .78 * n.x * n.x + .64 * n.z * n.z)
                uv = (p[2], p[1]) if ax == 0 else (p[0], p[2]) if ax == 1 else (p[0], p[1])
                S[0].append(tuple(p)); S[1].append(tuple(n)); S[2].append(tuple(self.tint(mat, p, tuple(c * k for c in col)))); S[3].append((uv[0] / t, uv[1] / t))
        bm.free()
    def rb(self, mat, x0, y0, z0, x1, y1, z1, r=.012, seg=2, **k):
        """모서리를 굴린 상자 (두 구석으로). r = 둥글기"""
        self.shape(mat, F.rbox(abs(x1 - x0) / 2, abs(y1 - y0) / 2, abs(z1 - z0) / 2, r, seg), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), **k)
    def door(self, z, d, y=0.0, x=0.0, w=1.1, h=2.15, mat='wood'):
        """문틀 + 닫힌 문짝 (집 문 규격). d = 문 앞면이 향하는 방향 (-1: -z 쪽, +1: +z 쪽). 벽은 따로 세울 것 (벽 없이 홀로 세워도 됨)"""
        wood, dark = (.42, .27, .19), (.26, .16, .12); dw = w / 2
        zz = lambda a, b: (min(z + d * a, z + d * b), max(z + d * a, z + d * b))
        (a0, a1), (b0, b1), (c0, c1), (e0, e1) = zz(-.06, .08), zz(0, .04), zz(.04, .055), zz(.04, .1)
        self.rb(mat, x - dw - .1, y, a0, x - dw, y + h + .1, a1, .015, col=wood); self.rb(mat, x + dw, y, a0, x + dw + .1, y + h + .1, a1, .015, col=wood)
        self.rb(mat, x - dw - .13, y + h, a0 - .01, x + dw + .13, y + h + .12, a1 + .01, .018, col=wood)
        self.box(mat, x - dw, y, b0, x + dw, y + h, b1, col=wood, shade=1.15)
        for (y0, y1) in ((.25, 1.0), (1.2, 1.95)):
            self.rb(mat, x - dw + .14, y + y0, c0, x + dw - .14, y + y1, c1 + d * .004, .012, col=dark)
            self.rb(mat, x - dw + .2, y + y0 + .06, c0, x + dw - .2, y + y1 - .06, c1 + d * .012, .01, col=wood, shade=.9)
        kx = x + dw - .16; gold = (.7, .55, .28); zf = z + d * .04
        self.shape(mat, F.lathe([(.034, 0), (.034, .008), (.014, .016), (.012, .05)], 10), (kx, y + 1.04, zf), rot=(Vector((1, 0, 0)), Vector((0, 0, d)), Vector((0, -d, 0))), col=gold)
        self.shape(mat, F.ball(.03, .03, 6, 10), (kx, y + 1.04, zf + d * .065), col=gold, sharp=80)

    def mesh(self, name, verts, norms, tris, cols, uv=None, pivot=None, local=None, nofog=False):
        """덩어리 모델 하나 (name = 재질 이름이자 조각 이름). 좌표는 이미 방 안의 자리로 옮겨진 것
        uv: 꼭짓점마다 (u, v) — 목업·유니티에서 셰이더로 움직일 때 쓴다. pivot: 조각의 기준점 — 목업으로 내보낼 때 꼭짓점을 이 점 기준으로 적고 obj의 'p'에 넣는다 (눈알처럼 돌릴 것)
        local: 목업으로 내보낼 (꼭짓점, 법선) — 기준점 기준·기본 방향 (없으면 verts − pivot 그대로). nofog: 미리보기에서 안개를 먹이지 않음 (창밖 배경)"""
        self.meshes.append((name, verts, norms, tris, cols))
        if uv or pivot or local or nofog: self.mesh_extra[name] = {'uv': uv, 'pivot': pivot, 'local': local, 'nofog': nofog}

    # ---- 내보내기 ----
    def export(self, filename, note):
        objs, tris = [], 0
        for mat, qs in self.quads.items():
            sh = self.shapes.get(mat)
            if not qs and not sh: continue
            V, N, C, U = [], [], [], []
            for (p, uv, col) in qs:
                n = (Vector(p[1]) - Vector(p[0])).cross(Vector(p[3]) - Vector(p[0])); n.normalize()
                for i in (0, 1, 2, 0, 2, 3):
                    V += p[i]; N += [max(-127, min(127, round(c * 127))) for c in n]; C += [max(0, min(255, round(c * 255))) for c in col]; U += uv[i]
                tris += 2
            if sh:
                for p, n, col, uv in zip(*sh):
                    V += p; N += [max(-127, min(127, round(c * 127))) for c in n]; C += [max(0, min(255, round(c * 255))) for c in col]; U += uv
                tris += len(sh[0]) // 3
            objs.append({'n': mat, 'm': mat, 'p': [0, 0, 0],
                         'v': base64.b64encode(struct.pack('<%df' % len(V), *[round(c, 4) for c in V])).decode('ascii'),
                         'nr': base64.b64encode(struct.pack('<%db' % len(N), *N)).decode('ascii'),
                         'c': base64.b64encode(bytes(C)).decode('ascii'),
                         'uv': base64.b64encode(struct.pack('<%df' % len(U), *[round(c, 4) for c in U])).decode('ascii')})
        for (name, verts, norms, tr, cols) in self.meshes:
            tris += len(tr); e = lambda b: base64.b64encode(b).decode('ascii')
            ex = self.mesh_extra.get(name, {}); pv = ex.get('pivot') or (0, 0, 0)
            if ex.get('local'): verts, norms = ex['local']
            elif ex.get('pivot'): verts = [tuple(c - o for c, o in zip(p, pv)) for p in verts]
            objs.append({'n': name, 'm': name, 'p': [round(c, 4) for c in pv], 'i32': 0,
                         'v': e(struct.pack('<%df' % (len(verts) * 3), *[round(c, 4) for p in verts for c in p])),
                         'nr': e(struct.pack('<%db' % (len(norms) * 3), *[max(-127, min(127, round(c * 127))) for p in norms for c in p])),
                         'c': e(bytes([max(0, min(255, round(c * 255))) for p in cols for c in p])),
                         'i': e(struct.pack('<%dH' % (len(tr) * 3), *[i for t in tr for i in t]))})
            if ex.get('uv'): objs[-1]['uv'] = e(struct.pack('<%df' % (len(ex['uv']) * 2), *[round(c, 4) for p in ex['uv'] for c in p]))
        os.makedirs(MODELS, exist_ok=True)
        out = os.path.join(MODELS, filename)
        data = {'title': self.title, 'objs': objs, 'mats': self.mats, 'tex': {k: v[1] for k, v in self.tex.items()}, 'meta': self.meta}
        with open(out, 'w', encoding='utf-8') as f:
            f.write('// 자동 생성 파일 — 손으로 고치지 말 것. 만든 곳: Tools/Blender/%s (블렌더)\n' % os.path.basename(sys.argv[sys.argv.index('--python') + 1]))
            f.write('// %s\n' % note)
            f.write('window.SP_MODELS=window.SP_MODELS||{};SP_MODELS.%s=%s;\n' % (self.key, json.dumps(data, separators=(',', ':'), ensure_ascii=False)))
        print('EXPORT', out, 'tris', tris, 'bytes', os.path.getsize(out))


    # ---- 유니티용 내보내기: FBX(모델) + PNG(질감) + JSON(재질·안개·meta) ----
    def export_fbx(self, name, shade=2048, **shade_opts):
        """Assets/_Project/Meshes/SP/Environment/<name>.fbx (+ .json), 질감은 Assets/_Project/Textures/SP/Rooms/T_<name>_<질감>.png
        조각 이름 = 재질 이름 (유니티 쪽 SPDemoRoomsBuilder가 이 이름으로 재질을 붙임). 꼭짓점 색은 화면에 보일 값 그대로 (유니티 셰이더가 sRGB로 다룸).
        좌표: 유니티에서는 목업의 (x, y, z)가 (x, y, -z)가 되도록 놓는다 (FBX를 Y축 180° 돌려서).
        shade: 구석 그늘 지도(T_<name>_Shade.png)의 크기 — sp_bake로 굽는다 (0 = 안 구움). 주울 수 있는 것(item_*)과 스스로 빛나는 것은 굽지 않음."""
        mesh_dir = os.path.join(ROOT, 'Assets', '_Project', 'Meshes', 'SP', 'Environment'); tex_dir = os.path.join(ROOT, 'Assets', '_Project', 'Textures', 'SP', 'Rooms')
        os.makedirs(mesh_dir, exist_ok=True); os.makedirs(tex_dir, exist_ok=True)
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
        sc = bpy.context.scene
        def add(mat, verts, faces, cols, uvs, smooth):
            me = bpy.data.meshes.new(mat); me.from_pydata([B(*q) for q in verts], [], faces)
            at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', [c for k in cols for c in (*k, 1.0)])
            if uvs: ul = me.uv_layers.new(name='UV'); ul.data.foreach_set('uv', [c for l in me.loops for c in uvs[l.vertex_index]])
            if smooth: me.shade_smooth()
            me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
            sc.collection.objects.link(bpy.data.objects.new(mat, me))
        for mat, qs in self.quads.items():
            if not qs: continue
            verts, faces, cols, uvs = [], [], [], []
            for (p, uv, col) in qs:
                o = len(verts); verts += list(p); faces.append((o, o + 1, o + 2, o + 3)); cols += [col] * 4; uvs += uv
            add(mat, verts, faces, cols, uvs, False)
        for (mname, verts, norms, tris, cols) in self.meshes: add(mname, verts, tris, cols, self.mesh_extra.get(mname, {}).get('uv'), True)
        for mat, (V, N, C, U) in self.shapes.items():                    # 다듬은 모양: 같은 자리 꼭짓점을 합치고(그늘 지도가 잘게 쪼개지지 않게) 법선·색은 모서리마다 따로
            me = bpy.data.meshes.new(mat + '_s'); me.from_pydata([B(*q) for q in V], [], [(i, i + 1, i + 2) for i in range(0, len(V), 3)])
            me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', [c for k in C for c in (*k, 1.0)])
            me.uv_layers.new(name='UV').data.foreach_set('uv', [c for k in U for c in k])
            me.attributes.new('sp_n', 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', [c for k in N for c in B(*k)])
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bm.to_mesh(me); bm.free()
            ln = [0.0] * (len(me.loops) * 3); me.attributes['sp_n'].data.foreach_get('vector', ln); me.attributes.remove(me.attributes['sp_n'])
            me.shade_smooth(); me.normals_split_custom_set([ln[i:i + 3] for i in range(0, len(ln), 3)])
            me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
            sc.collection.objects.link(bpy.data.objects.new(mat + '_s', me))
        if shade:
            import sp_bake
            objs = [o for o in sc.collection.objects if o.type == 'MESH']
            skip = [o for o in objs if o.name.startswith('item_') or self.mats.get(o.data.materials[0].name, {}).get('kind') == 'basic']
            still = [o for o in objs if o not in skip]
            bpy.context.view_layer.update()
            sp_bake.unwrap(still, margin=3.5 / shade); sp_bake.blank_uv(skip)
            for o in skip: o.hide_render = True                      # 바닥의 빛나는 선·화면이 밑에 그늘을 만들지 않게
            sp_bake.bake(still, os.path.join(tex_dir, 'T_%s_Shade.png' % name), res=shade, **shade_opts)
            for o in skip: o.hide_render = False
        bpy.ops.export_scene.fbx(filepath=os.path.join(mesh_dir, name + '.fbx'), object_types={'MESH'}, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True,
                                 colors_type='LINEAR', mesh_smooth_type='OFF', bake_anim=False, path_mode='STRIP')
        for k, (img, _) in self.tex.items():
            img.filepath_raw = os.path.join(tex_dir, 'T_%s_%s.png' % (name, k)); img.file_format = 'PNG'; img.save()
        fog = self.meta.get('fog', {})
        mats = [{'name': k, 'tex': v['tex'] or '', 'kind': v['kind']} for k, v in self.mats.items()] + [{'name': m[0], 'tex': '', 'kind': 'basic'} for m in self.meshes if m[0] not in self.mats]
        with open(os.path.join(mesh_dir, name + '.json'), 'w', encoding='utf-8') as f:   # JsonUtility가 읽기 쉬운 모양 (목록·단순 값) + meta 원문
            json.dump({'key': self.key, 'title': self.title, 'mats': mats, 'fogNear': fog.get('near', 38), 'fogFar': fog.get('far', 65), 'fogColor': fog.get('color', '#1a1414'),
                       'metaJson': json.dumps(self.meta, ensure_ascii=False)}, f, ensure_ascii=False, indent=1)
        print('FBX', name)

    # ---- 미리보기 그림 (목업처럼: 빛 없이 색 그대로 + 멀수록 어둠에 묻힘) ----
    def preview(self, shots, fog=(38, 65), fog_col=(0, 0, 0), res=(720, 960)):
        """shots: {이름: (카메라 위치, 보는 곳, 화각°)}  fog: 이 거리부터 어두워져 이 거리에서 완전히 묻힘"""
        if not PREVIEW: return
        sc = bpy.context.scene; fogged = []   # (메시, 꼭짓점 위치, 원래 색) — 안개는 구도마다 꼭짓점 색에 직접 섞는다 (판을 2m 이하로 잘게 나눠서)
        lerp3 = lambda p, q, t: tuple(p[i] + (q[i] - p[i]) * t for i in range(len(p)))
        for mat, qs in self.quads.items():
            sh = self.shapes.get(mat)
            if not qs and not sh: continue
            me = bpy.data.meshes.new(mat); verts, faces, cols, uvs = [], [], [], []
            if sh:
                verts += sh[0]; cols += sh[2]; uvs += sh[3]; faces += [(i, i + 1, i + 2) for i in range(0, len(sh[0]), 3)]
            for (p, uv, col) in qs:
                nu = max(1, math.ceil((Vector(p[1]) - Vector(p[0])).length / 2)); nv = max(1, math.ceil((Vector(p[3]) - Vector(p[0])).length / 2))
                bil = lambda c, s, t: lerp3(lerp3(c[0], c[1], s), lerp3(c[3], c[2], s), t)
                for i in range(nu):
                    for j in range(nv):
                        o = len(verts)
                        for (s_, t_) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                            verts.append(bil(p, s_ / nu, t_ / nv)); uvs.append(bil(uv, s_ / nu, t_ / nv)); cols.append(col)
                        faces.append((o, o + 1, o + 2, o + 3))
            me.from_pydata([B(*q) for q in verts], [], faces)
            me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); fogged.append((me, verts, cols))
            ul = me.uv_layers.new(name='UV'); ul.data.foreach_set('uv', [c for l in me.loops for c in uvs[l.vertex_index]])
            m = bpy.data.materials.new(mat); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
            try: m.use_backface_culling = False
            except Exception: pass
            N = nt.nodes.new; L = nt.links.new
            out = N('ShaderNodeOutputMaterial'); em = N('ShaderNodeEmission'); L(em.outputs[0], out.inputs[0])
            vc = N('ShaderNodeVertexColor'); vc.layer_name = 'Col'; cur = vc.outputs['Color']
            if self.mats[mat]['tex']:
                tx = N('ShaderNodeTexImage'); tx.image = self.tex[self.mats[mat]['tex']][0]; tx.image.colorspace_settings.name = 'Non-Color'; tx.interpolation = 'Closest'
                mul = N('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1
                L(cur, mul.inputs[1]); L(tx.outputs['Color'], mul.inputs[2]); cur = mul.outputs[0]
            L(cur, em.inputs[0])
            me.materials.append(m)
            ob = bpy.data.objects.new(mat, me); sc.collection.objects.link(ob)
        for (mname, verts, norms, tris, cols) in self.meshes:            # 덩어리 모델 (장기·촉수·눈알·창밖 배경): 꼭짓점 색 그대로
            me = bpy.data.meshes.new(mname); me.from_pydata([B(*q) for q in verts], [], [tuple(t) for t in tris])
            at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
            if self.mesh_extra.get(mname, {}).get('nofog'): at.data.foreach_set('color', [c for k in cols for c in (*k, 1.0)])
            else: fogged.append((me, verts, cols))
            m = bpy.data.materials.new(mname + '_pv'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
            try: m.use_backface_culling = False
            except Exception: pass
            out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
            nt.links.new(vc.outputs['Color'], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
            me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new(mname + '_pv', me))
        for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
            try: sc.render.engine = eng; break
            except Exception: pass
        sc.view_settings.view_transform = 'Raw'      # 색 값을 그대로 (목업 three.js와 같게 — 감마 보정 없음)
        w = sc.world or bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
        w.node_tree.nodes['Background'].inputs[0].default_value = (*fog_col, 1)
        sc.render.resolution_x, sc.render.resolution_y = res
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
        cam.data.clip_start, cam.data.clip_end = .05, 400
        os.makedirs(PREVIEW, exist_ok=True)
        for name, (p, t, fov) in shots.items():
            for me, verts, cols in fogged:
                flat = []
                for q, c in zip(verts, cols):
                    f = max(0.0, min(1.0, ((Vector(q) - Vector(p)).length - fog[0]) / (fog[1] - fog[0])))
                    flat += [c[0] * (1 - f) + fog_col[0] * f, c[1] * (1 - f) + fog_col[1] * f, c[2] * (1 - f) + fog_col[2] * f, 1.0]
                me.color_attributes['Col'].data.foreach_set('color', flat); me.update()
            cam.location = B(*p); cam.rotation_euler = (B(*t) - B(*p)).to_track_quat('-Z', 'Y').to_euler()
            cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = math.radians(fov)
            sc.render.filepath = os.path.join(PREVIEW, '%s_%s.png' % (self.key, name)); bpy.ops.render.render(write_still=True)
        print('PREVIEW', PREVIEW)

# ---- 질감 만들기 도우미 ----
def brick_texture(n, cols, rows, base, spread, mortar, odd=None, odd_rate=0.0, seed=1):
    """게임 목업식 픽셀 벽돌 무늬 (엇갈려 쌓기, 줄눈 1픽셀). n: 그림 한 변 픽셀(작게: 32), cols×rows 장이 한 장에 들어감 (rows는 짝수, n을 나눠떨어지게)
    base: 벽돌 색, spread: 장마다 밝기 차이, mortar: 줄눈 색, odd: 가끔 섞이는 다른 색"""
    import numpy as np
    rng = np.random.default_rng(seed)
    bw, bh = n // cols, n // rows
    Y, X = np.mgrid[0:n, 0:n]
    row = Y // bh; xs = (X + (row % 2) * (bw // 2)) % n; col = xs // bw
    tint = rng.random((rows, cols))[row, col]; pick = rng.random((rows, cols))[row, col] < odd_rate
    rgb = np.array(base)[None, None, :] * (1 - spread + 2 * spread * tint)[..., None]
    if odd is not None: rgb = np.where(pick[..., None], np.array(odd)[None, None, :] * (.85 + .3 * tint)[..., None], rgb)
    grime = (rng.random((n, n)) - .5) * .09
    rgb = rgb + grime[..., None]
    joint = (xs % bw == 0) | (Y % bh == 0)
    return np.where(joint[..., None], np.array(mortar)[None, None, :] + grime[..., None] * .5, rgb)
