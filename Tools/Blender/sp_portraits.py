# 대사 초상화 — 대화할 때 대사창 위에 뜨는 인물 그림 (2026-12-31 사용자 요청: 흑백 잉크·디더링 느낌의 반신 초상).
#   게임 속 인형 같은 모델과 따로, 초상화 전용으로 얼굴을 빚는다: 살덩이(메타볼)를 붙이고 파내어 머리·목을 만들고,
#   머리카락·옷·눈·입술은 따로 얹는다 → 한쪽에서 센 빛을 비춰 렌더 → 작게 줄여 네 가지 색으로 디더링 (목업 화면과 같은 색).
#   실행: blender -b --factory-startup --python Tools/Blender/sp_portraits.py -- [--who mom] [--out <폴더>] [--preview <폴더>] [--scale 4]
#     --out: 결과 png (기본 Docs/SurplusPerson/portraits), --preview: 디더링 전 렌더와 크게 키운 확인용 그림
#   좌표는 블렌더 그대로 (z가 위, 얼굴은 -y 쪽), 단위는 대략 10cm (머리 높이 2.3쯤).
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Euler, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W, H = 240, 300                       # 초상화 크기 (게임 화면 480×360 기준의 픽셀)
PAL = [(0x1a, 0x13, 0x13), (0x5b, 0x40, 0x40), (0xb9, 0x8f, 0x8a), (0xef, 0xe3, 0xcf)]   # 어두운 순서 — 대사창의 먹색·장미색·크림색
TH = .6


def K(s): return math.sqrt(1 - (TH / s) ** (1 / 3))      # 메타볼 하나만 있을 때: 겉면 = 반지름 × K


class Blob:
    """살덩이: 타원 공들을 부드럽게 이어 붙이고(neg=파내기) 메쉬로 바꾼다"""
    def __init__(self, name, res=.035):
        self.mb = bpy.data.metaballs.new(name); self.mb.resolution = res; self.mb.render_resolution = res; self.mb.threshold = TH
        self.ob = bpy.data.objects.new(name, self.mb); bpy.context.scene.collection.objects.link(self.ob)

    def e(self, c, h, rot=(0, 0, 0), s=2.0, neg=False):
        el = self.mb.elements.new(type='ELLIPSOID'); el.co = c; el.stiffness = s; el.radius = 1 / K(max(s, 1.2))
        el.size_x, el.size_y, el.size_z = h; el.rotation = Euler(rot).to_quaternion(); el.use_negative = neg

    def sym(self, c, h, rot=(0, 0, 0), **kw):
        self.e(c, h, rot, **kw); self.e((-c[0], c[1], c[2]), h, (rot[0], -rot[1], -rot[2]), **kw)

    def mesh(self, tone, smooth=2):
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(self.ob.evaluated_get(dg))
        name = self.ob.name; bpy.data.objects.remove(self.ob, do_unlink=True); bpy.data.metaballs.remove(self.mb)
        bm = bmesh.new(); bm.from_mesh(me)
        for _ in range(smooth): bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        ob = bpy.data.objects.new(name + '_m', me); bpy.context.scene.collection.objects.link(ob); me.materials.append(mat(tone)); return ob


MATS = {}


def mat(tone, rough=.85):
    k = (round(tone, 3), rough)
    if k not in MATS:
        m = bpy.data.materials.new('t%.3f' % tone); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (tone, tone, tone, 1); b.inputs['Roughness'].default_value = rough
        for n in ('Specular IOR Level', 'Specular'):
            if n in b.inputs: b.inputs[n].default_value = .15 if rough > .5 else .6
        MATS[k] = m
    return MATS[k]


def ell(c, h, tone, rot=(0, 0, 0), seg=20, rough=.85):
    """타원 공 메쉬 하나 (눈알·입술·단추처럼 따로 얹는 것)"""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1)
    me = bpy.data.meshes.new('e'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new('e', me); bpy.context.scene.collection.objects.link(ob); me.materials.append(mat(tone, rough))
    ob.matrix_world = Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((h[0], h[1], h[2], 1)); return ob


def esym(c, h, tone, rot=(0, 0, 0), **kw):
    ell(c, h, tone, rot, **kw); ell((-c[0], c[1], c[2]), h, tone, (rot[0], -rot[1], -rot[2]), **kw)


# ---------------- 얼굴 ----------------

def head(p):
    """머리·목 (살색 한 덩어리). p: 인물마다 다른 값"""
    jw, ch, age = p.get('jaw', 1), p.get('chin', 1), p.get('age', 0)
    b = Blob('sp_head', res=.03)
    b.e((0, .18, .28), (.78, .95, .88))                                  # 머리통
    b.e((0, -.20, -.38), (.62, .62, .84))                                # 얼굴
    b.sym((.30 * jw, -.10, -.70), (.26, .40, .26), s=1.4)                # 턱뼈
    b.e((0, -.58, -1.07), (.20 * ch, .20, .15))                          # 턱 끝
    b.sym((.44, -.50, -.26), (.18, .18, .14), s=1.4)                     # 광대
    b.sym((.30, -.79, .14), (.28, .10, .08), (0, .10, 0), s=1.4)         # 눈썹뼈
    b.e((0, -.86, -.02), (.085, .11, .25))                               # 콧대
    b.e((0, -.99, -.36), (.105, .13, .10))                               # 코끝
    b.sym((.115, -.87, -.42), (.07, .085, .055), s=1.6)                  # 콧방울
    b.e((0, -.72, -.75), (.22, .14, .15), s=1.4)                         # 입 둘레
    b.sym((.31, -.95, -.01), (.20, .15, .10), s=1.3, neg=True)           # 눈구멍
    b.sym((.15, -1.0, -.52), (.055, .08, .045), s=1.2, neg=True)         # 콧방울 아래 그늘
    if age:                                                              # 나이: 팔자 주름, 눈 밑
        b.sym((.255, -.97, -.60), (.028, .07, .15), (0, -.42, 0), s=.8 * age, neg=True)
        b.sym((.33, -.92, -.17), (.14, .06, .035), (0, .12, 0), s=.6 * age, neg=True)
    b.sym((.80, .12, -.12), (.07, .15, .24), (0, .15, 0))                # 귀
    b.e((0, .20, -1.42), (.40, .44, .62))                                # 목
    b.e((0, .25, -2.05), (.62, .46, .26), s=1.4)                         # 목 아래 (옷 속으로)
    return b.mesh(p.get('skin', .80))


def face(p):
    """눈·눈썹·입술: 작게 줄였을 때 또렷이 보이게 따로 얹는다"""
    ez, sk = -.01, p.get('skin', .8)
    esym((.31, -.66, ez), (.13, .13, .13), .90, rough=.3)                                  # 눈알
    esym((.305, -.765, ez), (.068, .04, .068), .02, rough=.2)                              # 눈동자
    esym((.31, -.70, ez + .105), (.175, .105, .075), sk, (0, -.06, 0))                      # 윗눈꺼풀
    esym((.31, -.69, ez - .12), (.165, .095, .07), sk, (0, .05, 0))                         # 아랫눈꺼풀
    esym((.315, -.79, ez + .052), (.17, .035, .02), .03, (0, -.09, 0))                      # 속눈썹 선
    bt = p.get('brow', .10)
    esym((.31, -.905, .215), (.19, .045, .03 * p.get('browW', 1)), bt, (0, p.get('browTilt', -.10), .12))   # 눈썹
    lt = p.get('lip', .42)
    ell((0, -.895, -.715), (.185, .07, .04), lt); ell((0, -.885, -.80), (.15, .075, .05), lt * 1.12)        # 윗입술·아랫입술
    ell((0, -.925, -.757), (.20, .05, .011), .06)                                                             # 입술 사이
    esym((.21, -.90, -.757 + p.get('mouthTilt', 0)), (.03, .03, .014), .06)                                   # 입꼬리


# ---------------- 인물 ----------------

def mom():
    """엄마: 올림머리, 어깨가 부푼 재킷, 흰 레이스 목 장식, 진주 목걸이 (게임 속 차림 그대로)"""
    p = dict(jaw=.96, chin=.95, age=1, skin=.80, lip=.36, brow=.07, browTilt=-.04, browW=.8)
    head(p); face(p)
    h = Blob('sp_hair')
    h.sym((.34, .14, .46), (.53, 1.0, .78))                               # 머리통을 덮는 두 덩이 (가운데 가르마)
    h.sym((.80, .20, -.30), (.20, .55, .62), (0, .08, 0))                  # 옆머리 (귀를 덮음)
    h.e((0, .80, -.10), (.74, .42, .80))                                   # 뒷머리
    h.e((0, .30, 1.40), (.44, .46, .34))                                   # 올린 머리 뭉치
    h.e((0, -1.20, -.42), (.60, .78, 1.02), s=1.6, neg=True)               # 얼굴 앞은 비움 (이마 선)
    h.e((0, -.95, .58), (.07, .5, .5), s=1.0, neg=True)                    # 가르마
    h.mesh(.028)
    b = Blob('sp_body', res=.05)
    b.e((0, .25, -3.35), (1.30, .78, 1.25))                                # 가슴
    b.e((0, .25, -5.0), (1.0, .66, 1.3))                                   # 허리
    b.sym((1.36, .25, -2.62), (.66, .60, .60))                             # 부푼 어깨
    b.sym((1.66, .22, -4.1), (.40, .44, 1.35), (0, -.06, 0))               # 팔
    b.e((0, .22, -2.02), (.62, .54, .26), s=1.5)                           # 깃
    b.mesh(.055)
    esym((.50, -.42, -2.95), (.13, .10, .82), .10, (.10, .42, 0))          # 재킷 깃 (가슴으로 내려오는 V)
    for i, (z, w) in enumerate(((-2.30, .40), (-2.52, .52), (-2.76, .58), (-3.02, .56), (-3.28, .48), (-3.52, .36))):   # 흰 레이스: 얇은 주름이 기왓장처럼 겹침
        ell((0, -.54 - i * .03, z), (w, .09, .19), .93 if i % 2 else .86, (.55, 0, 0))
        for k in range(5): ell(((k - 2) * w * .42, -.60 - i * .03, z - .15), (w * .24, .06, .07), .95, (.5, 0, 0))     # 주름 끝의 물결
    ell((0, -.68, -2.20), (.10, .06, .12), .30, rough=.2)                  # 브로치
    for i in range(15):                                                    # 진주 목걸이 (깃 위)
        a = (i - 7) / 7 * 1.45; ell((math.sin(a) * .46, .20 - math.cos(a) * .50, -1.80 - math.cos(a) * .12), (.055, .055, .055), .97, rough=.15)
    for z in (-3.8, -4.3): ell((0, -.56, z), (.075, .05, .075), .72, rough=.2)              # 단추
    return dict(yaw=-.30, pitch=.04, z=-1.2, span=5.8)


WHO = {'mom': mom}


# ---------------- 렌더 → 디더링 ----------------

def render(cfg, path, scale):
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = cfg.get('span', 7.5); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    tgt = Vector((0, 0, cfg['z'])); d = Vector((math.sin(cfg['yaw']), -math.cos(cfg['yaw']), math.sin(cfg['pitch'])))
    co.location = tgt + d * 40; co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
    for name, rot, power, ang in (('key', (math.radians(52), 0, math.radians(-58)), 3.4, 6), ('rim', (math.radians(70), 0, math.radians(150)), 1.1, 20)):
        l = bpy.data.lights.new(name, 'SUN'); l.energy = power; l.angle = math.radians(ang); o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.rotation_euler = rot
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .5, .5, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .22; sc.world = w
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = False
    sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x, sc.render.resolution_y = W * scale, H * scale; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float32) / 16 + 1 / 32


def dither(src, scale):
    img = bpy.data.images.load(src); px = np.array(img.pixels[:], dtype=np.float32).reshape(H * scale, W * scale, 4)[::-1]; bpy.data.images.remove(img)
    px = px.reshape(H, scale, W, scale, 4).mean(axis=(1, 3))                      # 작게 줄임
    a = px[..., 3]; v = px[..., :3].mean(axis=2) / np.maximum(a, 1e-4)
    v = np.clip((v - .015) / .86, 0, 1) ** .78                                     # 밝기 곡선: 그늘은 깊게, 살은 밝게
    n = len(PAL) - 1; th = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
    idx = np.clip(np.floor(v * n + th), 0, n).astype(int)
    solid = a > .5
    edge = np.zeros_like(solid)                                                    # 바깥 윤곽선 한 줄 (어두운 색)
    pad = np.pad(solid, 1)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): edge |= pad[1 + dy:1 + dy + H, 1 + dx:1 + dx + W]
    edge &= ~solid
    out = np.zeros((H, W, 4), dtype=np.uint8); pal = np.array(PAL, dtype=np.uint8)
    out[solid, :3] = pal[idx[solid]]; out[solid, 3] = 255; out[edge, :3] = pal[0]; out[edge, 3] = 255
    return out


def save(arr, path):
    h, w = arr.shape[:2]; img = bpy.data.images.new('o', w, h, alpha=True); img.alpha_mode = 'STRAIGHT'
    img.pixels.foreach_set((arr[::-1].astype(np.float32) / 255).ravel()); img.filepath_raw = path; img.file_format = 'PNG'; img.save(); bpy.data.images.remove(img)


def main():
    av = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opt = lambda k, d: av[av.index(k) + 1] if k in av else d
    who = opt('--who', 'all'); out = opt('--out', os.path.join(ROOT, 'Docs', 'SurplusPerson', 'portraits')); prev = opt('--preview', ''); scale = int(opt('--scale', '4'))
    os.makedirs(out, exist_ok=True)
    for name in (WHO if who == 'all' else [who]):
        bpy.ops.wm.read_factory_settings(use_empty=True); MATS.clear()
        cfg = WHO[name]()
        raw = os.path.join(prev or bpy.app.tempdir, name + '_raw.png'); render(cfg, raw, scale)
        arr = dither(raw, scale); save(arr, os.path.join(out, name + '.png'))
        if prev:                                                                   # 확인용: 세 배로 키워 회색 바탕에
            big = np.repeat(np.repeat(arr, 3, axis=0), 3, axis=1).astype(np.float32); bg = np.array([112, 100, 96], dtype=np.float32)
            al = big[..., 3:4] / 255; big[..., :3] = big[..., :3] * al + bg * (1 - al); big[..., 3] = 255
            save(big.astype(np.uint8), os.path.join(prev, name + '_big.png'))
        print('portrait', name, 'ok')


main()
