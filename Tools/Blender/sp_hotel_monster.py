# 흑백 호텔의 괴물 「연구원」 — 문에 겨우 들어갈 만큼 키가 크고(약 2.05m), 뼈만 남은 몸의 팔다리·허리·목이 비틀리고 엉뚱한 데서 꺾인 사람.
#   흰 가운·셔츠·넥타이·목걸이 명찰·갈색 바지·구두를 입었는데, 옷이 몸보다 짧고(소매·바짓단 밖으로 마른 팔목·발목이 나옴)
#   옷 주름이 빨래를 짜듯 나선으로 감겨 있어서, 옷을 입은 채로도 속의 몸이 비틀리고 꺾였다는 것이 보인다 (2026-12-31 사용자 요청 + 참고 그림 2장).
#   · 허리: 가슴은 앞을 보는데 골반은 뒤로 돌아가 있다 (가운 앞섶 사이로 쥐어짠 셔츠 허리와 바지 엉덩이가 보임) → 다리가 뒤로 걷는다
#   · 팔: 팔꿈치 아래에 마디가 하나 더 있다 (아래팔이 두 번 꺾임). 손은 크고 손가락이 길다
#   · 다리: 정강이가 한 번 더 꺾여 있다. 목: 길고, 비틀린 채 머리가 기울어 있다
#   · 얼굴 (2026-12-31 사용자 요청: 동그라미를 붙여 놓은 느낌 → 다시 빚음): 한 덩어리를 깎아 눈구멍·눈썹뼈·광대·꺼진 볼·벌어진 입을 내고, 눈알은 눈구멍 속에, 아래턱은 따로 움직이는 조각(jaw)
#   · 길게 빼는 목 (같은 날): 목 마디 조각 neckS0~7 (목업 전용). 평소에는 숨기고, 객실 안으로 얼굴을 들이밀 때 목업이 마디를 줄줄이 이어 늘인다 (meta.rope)
# 만드는 법: 마디(관절로 나눈 조각)마다 '휘는 대롱'을 쌓는다 — 대롱 겉에 나선 주름·꺾인 자리의 접힌 주름을 넣고, 주름 골은 어둡게 칠한다.
#   조각은 관절 자리(pivot)를 기준점으로 따로 내보내고, 목업·유니티가 관절을 돌려 걷게 한다 (meta.parts = 뼈대, meta.base = 기본 자세).
# 좌표: 목업 기준 (y가 위, 앞 = +z). 바닥 가운데 = (0,0,0).
# 사용: <블렌더>\blender.exe -b --factory-startup --python Tools\Blender\sp_hotel_monster.py -- [--preview <폴더>] [--fbx]
#   → Docs/SurplusPerson/models/sp_hotel_monster.js (SP_MODELS.hotelMonster)   --fbx: 유니티용 Assets/_Project/Meshes/SP/Characters/SP_HotelMonster.fbx
import bpy, bmesh, math, os, sys, base64, json, struct
from mathutils import Vector, Matrix, noise

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
MODELS = os.path.join(ROOT, 'Docs', 'SurplusPerson', 'models')
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def opt(k): return ARGV[ARGV.index(k) + 1] if k in ARGV else None
PREVIEW = opt('--preview')
V = Vector; TAU = math.tau

# 색 (흑백 방이라 채도는 낮게 — 진한 색은 장기만)
COAT, SHIRT, TIE, PANTS, BELT, SHOE = (.92, .92, .90), (.80, .80, .78), (.17, .14, .13), (.42, .37, .33), (.11, .10, .10), (.12, .11, .10)
SKIN, HAIR, WHITE, DARK, TEETH, CARD, CORD = (.68, .57, .51), (.06, .05, .05), (.96, .96, .93), (.10, .03, .03), (.86, .80, .62), (.95, .95, .92), (.20, .24, .36)

PARTS = {}; ORDER = []
class Part:
    def __init__(self, name, parent, pivot):
        self.n, self.parent, self.pivot = name, parent, V(pivot); self.v, self.c, self.t = [], [], []; PARTS[name] = self; ORDER.append(name)
    def add(self, verts, cols, tris, out=None):
        """모양 하나를 보탠다. out = 바깥을 가리키는 기준점(모양의 가운데) — 면이 안쪽을 보면 뒤집는다"""
        o = len(self.v)
        if out is not None and tris:
            s = 0.0
            for a, b, c in tris[:: max(1, len(tris) // 40)]:
                n = (verts[b] - verts[a]).cross(verts[c] - verts[a]); s += n.dot((verts[a] + verts[b] + verts[c]) / 3 - out)
            if s < 0: tris = [(a, c, b) for a, b, c in tris]
        self.v += verts; self.c += cols; self.t += [(a + o, b + o, c + o) for a, b, c in tris]

def smooth_path(pts, rad, it=2):
    """꺾인 선을 조금만 둥글린다 (꺾임은 남기고 모서리만). 굵기도 같이"""
    P = [V(p) for p in pts]; Rr = list(rad)
    for _ in range(it):
        nP, nR = [P[0]], [Rr[0]]
        for a, b, ra, rb in zip(P, P[1:], Rr, Rr[1:]):
            nP += [a * .75 + b * .25, a * .25 + b * .75]; nR += [ra * .75 + rb * .25, ra * .25 + rb * .75]
        nP.append(P[-1]); nR.append(Rr[-1]); P, Rr = nP, nR
    return P, Rr

def tube(part, pts, rad, col, seg=16, lobes=4, twist=1.0, amp=.2, kinks=(), kamp=.16, ell=1.0, th=(0.0, 360.0), cap=(True, True), valley=.42, seed=1.0, side=(1, 0, 0), dense=.022, col2=None, flare=None):
    """휘는 대롱 = 옷 한 마디·팔다리 한 마디.
    lobes·twist·amp: 빨래를 짜듯 감긴 나선 주름 (둘레에 lobes개, 마디를 따라 twist바퀴, 깊이 = 굵기의 amp배)
    kinks: 꺾이는 자리(0~1) — 그 둘레에 가로로 접힌 주름이 몰린다 (kamp)   ell: 단면의 앞뒤 납작함   th: 둘레의 일부만 (가운 자락처럼 열린 천)
    col2: 끝으로 갈수록 이 색으로   flare: (자리 0~1, 배율) 그 자리에서 굵기를 부풀림 (소매 끝·바짓단)"""
    P, Rr = smooth_path(pts, rad); L = [0.0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + (b - a).length)
    tot = L[-1]; n = max(6, int(tot / dense)); rows = []; cols = []; openq = th[1] - th[0] < 359.9; ns = seg + (1 if openq else 0)
    n0 = None; o = V((seed * 3.7, seed * 1.9, seed * 5.3)); cen = V()
    for i in range(n + 1):
        t = i / n; d = t * tot; k = max(j for j in range(len(L)) if L[j] <= d + 1e-9); k = min(k, len(P) - 2); u = (d - L[k]) / max(L[k + 1] - L[k], 1e-9)
        p = P[k].lerp(P[k + 1], u); r = Rr[k] + (Rr[k + 1] - Rr[k]) * u
        tg = (P[min(k + 2, len(P) - 1)] - P[max(k - 1, 0)]).normalized() if 0 < k < len(P) - 2 else (P[k + 1] - P[k]).normalized()
        if n0 is None: n0 = V(side); n0 = (n0 - tg * n0.dot(tg)).normalized()
        else: n0 = (n0 - tg * n0.dot(tg)).normalized()
        b = n0.cross(tg)
        if flare: r *= 1 + (flare[1] - 1) * math.exp(-((t - flare[0]) / .06) ** 2)
        kf = sum(math.exp(-((t - kt) * tot / .07) ** 2) for kt in kinks); row = []; cen += p
        for j in range(ns):
            a = math.radians(th[0] + (th[1] - th[0]) * j / seg)
            q = p + (n0 * math.cos(a) + b * math.sin(a) * ell) * r
            w = noise.noise(q * 9 + o) * 1.4
            s1 = 1 - abs(math.sin((lobes * a + twist * TAU * t + w) / 2)); s1 = s1 ** 1.6                      # 나선 주름: 날카로운 골 + 둥근 마루
            s2 = (.5 + .5 * math.cos(t * tot / .028 * TAU / 2 + 2 * math.sin(a * 2 + seed))) * kf              # 꺾인 자리의 가로 주름
            h = amp * (s1 - .45) + kamp * (s2 - .3) * min(kf, 1.0) + .05 * noise.noise(q * 24 + o)
            q = p + (n0 * math.cos(a) + b * math.sin(a) * ell) * r * (1 + h)
            dk = max(0.0, min(1.0, (.45 - s1) / .45 * (amp / .2) + (.3 - s2) * min(kf, 1.0) * 1.2))
            cc = col if col2 is None else tuple(col[m] + (col2[m] - col[m]) * t for m in range(3))
            row.append(q); cols.append(tuple(c * (1 - valley * dk) for c in cc))
        rows.append(row)
    verts = [q for row in rows for q in row]; tris = []
    for i in range(n):
        for j in range(ns - 1 if openq else seg):
            a, b2 = i * ns + j, i * ns + (j + 1) % ns; c, d2 = a + ns, b2 + ns; tris += [(a, b2, d2), (a, d2, c)]
    if not openq:
        for e, on in ((0, cap[0]), (n, cap[1])):
            if not on: continue
            ci = len(verts); verts.append(sum(rows[e], V()) / ns); cols.append(tuple(sum(cols[e * ns + j][m] for j in range(ns)) / ns * .8 for m in range(3)))
            tris += [(e * ns + j, e * ns + (j + 1) % ns, ci) for j in range(ns)]
    part.add(verts, cols, tris, None if openq else cen / (n + 1))
    return P

def ell(part, c, r, col, rot=None, n=8, seg=12, rough=0.0, seed=1.0, shade=None):
    """타원체 (rot = 돌리는 행렬). shade(p 단위구 좌표) → 밝기 배율"""
    c = V(c); verts, cols, tris = [], [], []
    for i in range(n + 1):
        ph = math.pi * i / n
        for j in range(seg):
            a = TAU * j / seg; u = V((math.sin(ph) * math.cos(a), -math.cos(ph), math.sin(ph) * math.sin(a)))
            k = 1 + rough * noise.noise(u * 2.3 + V((seed, seed * 2, seed * 3)))
            q = V((u.x * r[0] * k, u.y * r[1] * k, u.z * r[2] * k)); q = rot @ q if rot else q
            verts.append(c + q); s = shade(u) if shade else 1.0; cols.append(tuple(x * s for x in col))
    for i in range(n):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg; tris += [(a, b, b + seg), (a, b + seg, a + seg)]
    part.add(verts, cols, tris, c)

def sculpt(part, c, r, col, feats=(), n=24, seg=36, rough=0.0, seed=1.0, rot=None, colf=None, keep=None, tint=(.30, .19, .18)):
    """깎은 덩어리 (얼굴·턱·머리카락): 타원체에서 시작해 feats = (방향, 넓이(라디안), 깊이(반지름 배율), 어둡기)마다 볼록·오목을 준다.
    colf(u) → 밝기 배율. keep(u) → 거짓인 꼭짓점이 낀 면은 뺀다 (들쭉날쭉한 가장자리). 오목한 데는 tint 색으로 물들고 어두워진다"""
    c = V(c); Fs = [(V(d).normalized(), w, h, dk) for d, w, h, dk in feats]; verts, cols, ok = [], [], []
    for i in range(n + 1):
        ph = math.pi * i / n
        for j in range(seg):
            a = TAU * j / seg; u = V((math.sin(ph) * math.cos(a), -math.cos(ph), math.sin(ph) * math.sin(a)))
            k = 1 + rough * noise.noise(u * 2.3 + V((seed, seed * 2, seed * 3))); dk = 0.0
            for d, w, h, dd in Fs:
                g = math.exp(-(math.acos(max(-1.0, min(1.0, u.dot(d)))) / w) ** 2); k += h * g; dk += dd * g
            q = V((u.x * r[0] * k, u.y * r[1] * k, u.z * r[2] * k)); q = rot @ q if rot else q
            dk = max(0.0, min(1.0, dk)); sh = colf(u) if colf else 1.0
            verts.append(c + q); cols.append(tuple((col[m] + (tint[m] - col[m]) * dk) * sh * (1 - .5 * dk) for m in range(3))); ok.append(keep(u) if keep else True)
    tris = []
    for i in range(n):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            for t in ((a, b, b + seg), (a, b + seg, a + seg)):
                if all(ok[x] for x in t): tris.append(t)
    part.add(verts, cols, tris, c)

def box(part, c, h, col, rot=None):
    c = V(c); verts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                q = V((sx * h[0], sy * h[1], sz * h[2])); verts.append(c + (rot @ q if rot else q))
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    part.add(verts, [col] * 8, [t for a, b, c2, d in quads for t in ((a, b, c2), (a, c2, d))], c)

RX = lambda a: Matrix.Rotation(a, 3, 'X'); RY = lambda a: Matrix.Rotation(a, 3, 'Y'); RZ = lambda a: Matrix.Rotation(a, 3, 'Z')

# ================= 뼈대 =================
body = Part('body', None, (0, 1.14, 0))                 # 몸 전체 (흔들림·주저앉음)
hips = Part('hips', 'body', (0, 1.12, 0))               # 골반: 가슴과 반대로 돌아가 있다 (기본 자세에서 150°)
chest = Part('chest', 'body', (0, 1.20, 0))
neck = Part('neck', 'chest', (0, 1.75, -.02)); head = Part('head', 'neck', (-.005, 1.935, .05)); jaw = Part('jaw', 'head', (-.005, 1.992, .068))   # 턱: 귀밑을 축으로 벌어짐
tailB = Part('tailB', 'chest', (0, 1.36, -.1)); tailL = Part('tailL', 'chest', (.13, 1.36, .05)); tailR = Part('tailR', 'chest', (-.13, 1.36, .05))

# ---- 골반: 바지 엉덩이 + 허리띠 + 쥐어짠 셔츠 허리 (아래 반) ----
ell(hips, (0, 1.05, -.012), (.142, .105, .108), PANTS, rough=.1, seed=2, shade=lambda u: .8 + .2 * u.y)
for sx in (-1, 1): ell(hips, (sx * .062, 1.02, -.075), (.07, .08, .055), PANTS, seed=3 + sx, shade=lambda u: .86 + .14 * u.y)   # 엉덩이 두 쪽 (뒤)
tube(hips, [(0, 1.125, 0), (0, 1.17, 0)], [.128, .124], BELT, lobes=0, amp=0, ell=.8, seed=4, valley=0)
box(hips, (0, 1.148, .104), (.026, .02, .006), (.62, .6, .55))                                                         # 버클 (골반의 앞 = 화면에서는 뒤쪽)
for a in (-.9, -.35, .35, .9): box(hips, (.125 * math.sin(a), 1.148, -.1 * math.cos(a)), (.008, .026, .004), PANTS, RY(-a))   # 허리띠 고리 (뒤)
tube(hips, [(0, 1.16, 0), (0, 1.215, .004), (0, 1.275, .008)], [.118, .09, .062], SHIRT, lobes=6, twist=.85, amp=.3, seed=5, cap=(False, False))

# ---- 다리: 허벅지(바지) → 정강이(바지 + 한 번 더 꺾임 + 짧은 바짓단 밑으로 마른 발목) → 구두 ----
for sx, nm in ((1, 'L'), (-1, 'R')):
    hp = V((sx * .078, 1.06, 0)); kn = V((sx * .092, .585, .012)); an = V((sx * .085, .095, 0))
    th = Part('thigh' + nm, 'hips', hp); sh = Part('shin' + nm, 'thigh' + nm, kn); ft = Part('foot' + nm, 'shin' + nm, an)
    tube(th, [hp + V((0, .03, 0)), V((sx * .105, .84, .03)), kn + V((0, -.05, 0))], [.086, .07, .06], PANTS, lobes=4, twist=1.25 * sx, amp=.34, kinks=(.52,), valley=.55, seed=6 + sx)
    ell(th, kn + V((0, .0, .014)), (.058, .058, .058), PANTS, seed=8 + sx, shade=lambda u: 1.12 - .12 * abs(u.y))            # 무릎뼈가 천을 밀어 올림 (팽팽해서 밝다)
    mid = V((sx * .15, .40, -.035))                                                                                         # 정강이 가운데의 꺾임 (바깥·뒤로)
    tube(sh, [kn + V((0, .05, 0)), mid, V((sx * .078, .27, .02))], [.058, .05, .046], PANTS, lobes=4, twist=-1.1 * sx, amp=.34, kinks=(.5,), kamp=.32, valley=.55, seed=10 + sx, flare=(.97, 1.18))
    ell(sh, mid + V((sx * .008, 0, -.006)), (.046, .046, .046), PANTS, seed=12 + sx, shade=lambda u: 1.12 - .1 * abs(u.y))    # 부러진 자리가 불거짐
    tube(sh, [V((sx * .078, .29, .02)), V((sx * .07, .19, .01)), an + V((0, .0, 0))], [.027, .02, .024], SKIN, seg=10, lobes=3, twist=1.3 * sx, amp=.3, seed=14 + sx)
    ell(sh, an + V((sx * .012, .012, 0)), (.03, .03, .03), SKIN, seed=16 + sx)                                              # 복사뼈
    ell(ft, an + V((0, -.047, .07)), (.047, .04, .145), SHOE, seed=18 + sx, shade=lambda u: .75 + .5 * max(0, u.y))       # 구두
    ell(ft, an + V((0, -.035, -.04)), (.043, .045, .055), SHOE, seed=19 + sx, shade=lambda u: .75 + .4 * max(0, u.y))
    box(ft, an + V((0, -.084, .062)), (.04, .006, .135), (.07, .06, .06))                                                    # 밑창
    ell(ft, an + V((0, -.012, .1)), (.04, .02, .06), (.2, .18, .17), seed=20)                                               # 발등 덮개 (구두 혀)

# ---- 가슴: 쥐어짠 허리(위 반) + 셔츠 몸통 + 넥타이 + 명찰 + 가운 윗몸 ----
SPINE = [(0, 1.40, .02), (0, 1.54, .005), (0, 1.68, -.03), (0, 1.755, -.02)]; SR = [.132, .168, .165, .105]
tube(chest, [(0, 1.27, .008), (0, 1.335, .014), (0, 1.41, .02)], [.062, .088, .134], SHIRT, lobes=6, twist=.9, amp=.3, seed=21, cap=(False, False))
tube(chest, SPINE, SR, SHIRT, seg=20, lobes=7, twist=.5, amp=.1, ell=.7, seed=22, kinks=(.15,), kamp=.1)
tube(chest, [(0, 1.395, -.0), (0, 1.54, -.008), (0, 1.68, -.04), (0, 1.75, -.03)], [.15, .19, .188, .125], COAT, seg=26, lobes=5, twist=.35, amp=.13, ell=.72, th=(128, 412), seed=23, valley=.36)   # 가운 윗몸 (앞섶이 벌어짐)
for sx in (-1, 1):
    tube(chest, [(sx * .07, 1.74, .085), (sx * .115, 1.6, .135), (sx * .1, 1.44, .135), (sx * .085, 1.385, .12)], [.024, .036, .03, .02], COAT, seg=8, lobes=0, amp=0, ell=.16, seed=24 + sx, valley=0, side=(1, 0, 0))   # 옷깃 (접힌 깃)
    ell(chest, (sx * .2, 1.7, -.03), (.082, .05, .075), COAT, seed=26 + sx, shade=lambda u: .9 + .14 * u.y)             # 어깨
    ell(chest, (sx * .25, 1.715, -.035), (.03, .028, .034), COAT, seed=28 + sx)                                             # 어깨뼈 끝이 천을 뚫을 듯 솟음
for i in range(7): ell(chest, (0, 1.43 + i * .048, -.128 - .014 * math.sin(i * .6 + .2)), (.014, .018, .018), COAT, seed=40 + i, shade=lambda u: .98)   # 등뼈 마디가 가운 위로 불거짐
tube(chest, [(0, 1.735, -.02), (0, 1.775, -.015)], [.07, .062], SHIRT, seg=12, lobes=0, amp=0, ell=.85, seed=42, valley=0)   # 셔츠 깃
tube(chest, [(0, 1.74, -.03), (0, 1.79, -.03)], [.1, .092], COAT, seg=14, lobes=0, amp=0, ell=.8, th=(140, 400), seed=43, valley=0)   # 가운 깃
ell(chest, (0, 1.728, .078), (.024, .022, .016), TIE)                                                                      # 넥타이 매듭
tube(chest, [(0, 1.72, .088), (.012, 1.6, .128), (.006, 1.46, .13), (-.022, 1.36, .1), (-.03, 1.3, .078)], [.02, .03, .034, .03, .012], TIE, seg=8, lobes=0, amp=0, ell=.22, seed=44, valley=0, side=(1, 0, 0))   # 넥타이 (허리 비틀림을 따라 끝이 돌아감)
for sx in (-1, 1): tube(chest, [(sx * .062, 1.765, .02), (sx * .05, 1.62, .13), (.045, 1.50, .148)], [.006, .006, .006], CORD, seg=5, lobes=0, amp=0, seed=45, valley=0, dense=.04)   # 목걸이 줄
box(chest, (.045, 1.452, .15), (.034, .046, .004), CARD, RZ(.12)); box(chest, (.045, 1.462, .1545), (.018, .02, .002), (.3, .3, .3), RZ(.12)); box(chest, (.045, 1.426, .1545), (.022, .004, .002), (.4, .4, .4), RZ(.12))   # 명찰: 사진·글줄

# ---- 가운 자락: 등판 + 앞자락 둘 (허리에서 늘어져 다리를 따라 흔들림). 옷이 짧아 허벅지 위쪽까지만 ----
tube(tailB, [(0, .63, -.03), (0, 1.0, -.012), (0, 1.40, -.0)], [.29, .235, .158], COAT, seg=22, lobes=9, twist=.12, amp=.13, ell=.86, th=(196, 344), seed=50, valley=.4)
tube(tailL, [(0, .65, -.02), (0, 1.0, -.01), (0, 1.40, 0)], [.275, .228, .158], COAT, seg=14, lobes=9, twist=-.18, amp=.14, ell=.8, th=(118, 200), seed=51, valley=.4)
tube(tailR, [(0, .61, -.02), (0, 1.0, -.01), (0, 1.40, 0)], [.275, .228, .158], COAT, seg=14, lobes=9, twist=.18, amp=.14, ell=.8, th=(340, 422), seed=52, valley=.4)
box(tailL, (.2, 1.0, .09), (.006, .07, .05), (.84, .84, .82), RY(-.6)); box(tailR, (-.2, 1.0, .09), (.006, .07, .05), (.84, .84, .82), RY(.6))   # 주머니

# ---- 목: 길고 가늘고, 비틀려 있다 ----
tube(neck, [(0, 1.74, -.02), (.018, 1.83, .012), (-.005, 1.935, .05)], [.04, .031, .034], SKIN, seg=12, lobes=4, twist=1.7, amp=.34, kinks=(.5,), kamp=.2, seed=60)
ell(neck, (.0, 1.845, .048), (.014, .02, .014), SKIN, seed=61)                                                               # 목젖

# ---- 머리 (2026-12-31 다시 빚음): 살이 빠져 뼈가 드러난 길쭉한 얼굴 — 깊은 눈구멍 속의 퀭한 눈, 솟은 눈썹뼈·광대, 꺼진 볼, 벌어져 처진 턱과 이빨 ----
C = V((-.005, 2.035, .075)); EYE_RIM, IRIS, GUM = (.44, .31, .29), (.46, .48, .47), (.27, .16, .15)
FACE = [((0, -.66, .75), .25, -.42, 1.0),                 # 벌어진 입 속
        ((0, .34, .94), .12, .04, 0), ((0, .72, .68), .5, .035, 0),   # 미간 · 튀어나온 이마
        ((0, -.38, .93), .16, .05, 0),                    # 인중·윗입술 둔덕 (윗니가 박힌 자리)
        ((0, -1, .1), .5, -.22, .35)]                     # 머리 밑 (턱이 따로 달림)
for sx in (-1, 1):
    FACE += [((sx * .40, .10, .9), .22, -.34, .9),        # 눈구멍 (깊게)
             ((sx * .40, -.12, .9), .1, -.03, .4),        # 눈 밑 그늘
             ((sx * .36, .37, .86), .16, .12, 0),         # 눈썹뼈
             ((sx * .95, .15, .3), .32, -.09, .12),       # 관자놀이
             ((sx * .68, -.12, .72), .18, .11, 0),        # 광대
             ((sx * .58, -.48, .66), .27, -.17, .38),     # 꺼진 볼
             ((sx * .24, -.36, .9), .08, -.03, .3)]       # 팔자 주름
def face_shade(u):
    s = (.86 + .14 * u.y) * (1 + .1 * noise.noise(u * 5.3 + V((3, 7, 1)))) * (1 + .05 * noise.noise(u * 17 + V((9, 2, 4))))   # 얼룩덜룩한 살빛
    if u.z > .5 and .36 < u.y < .78: s *= 1 - .16 * max(0.0, math.sin(u.y * 62)) ** 6 * min(1.0, (u.z - .5) * 5)   # 이마의 가로 주름
    return s
sculpt(head, C, (.076, .118, .094), SKIN, FACE, n=60, seg=88, rough=.03, seed=62, colf=face_shade)
for sx, (gx, gy) in ((-1, (.45, .3)), (1, (.25, -.35))):                                                                    # 두 눈이 서로 다른 데를 본다
    ec = C + V((sx * .031, .012, .0545)); gd = V((gx, gy, 1)).normalized(); er = .0185
    ell(head, ec, (er, er, er), WHITE, n=10, seg=16, shade=lambda u: .62 + .38 * max(0.0, u.z))                                 # 눈알 (눈구멍 속에 들어앉음)
    ell(head, ec + gd * (er - .0012), (.0056, .0056, .0022), IRIS, seg=10, rot=RY(math.atan2(gd.x, gd.z)))                      # 흐린 홍채
    ell(head, ec + gd * (er + .0004), (.0021, .0021, .0012), (.02, .02, .02), seg=8, rot=RY(math.atan2(gd.x, gd.z)))            # 바늘구멍 같은 눈동자
    ring = [ec + V((.0196 * math.cos(TAU * k / 12), .017 * math.sin(TAU * k / 12) + .0005, .0105 - .0035 * abs(math.cos(TAU * k / 12)))) for k in range(13)]
    tube(head, ring, [.0028] * 13, EYE_RIM, seg=6, lobes=0, amp=0, valley=0, cap=(False, False), seed=66 + sx, dense=.004)   # 눈꺼풀 테 (뒤집힌 듯 부음)
    ell(head, C + V((sx * .0795, -.004, -.006)), (.008, .031, .019), SKIN, rot=RY(sx * .35), seg=10)                        # 귀
    ell(head, C + V((sx * .0845, -.006, -.003)), (.004, .017, .009), (.26, .18, .17), rot=RY(sx * .35), seg=8)              # 귓구멍
    ell(head, C + V((sx * .0082, -.031, .0975)), (.0052, .006, .0066), SKIN, seg=10)                                        # 콧방울
    ell(head, C + V((sx * .0052, -.0365, .0995)), (.0032, .0024, .0038), (.09, .05, .05), seg=8)                            # 콧구멍
ell(head, C + V((0, .0, .0925)), (.0082, .037, .0115), SKIN, rot=RX(-.3), n=10, seg=12, shade=lambda u: .92 + .12 * u.z)     # 콧대 (가늘게 솟음, 아래로 갈수록 나옴)
ell(head, C + V((0, -.029, .1035)), (.0082, .0078, .0092), SKIN, n=8, seg=12)                                               # 코끝
for i in range(9):                                                                                                          # 윗니: 가늘고 들쭉날쭉, 군데군데 빠짐
    if i in (2, 6): continue
    a = (i - 4) * .25; tx, tz = .0235 * math.sin(a), .053 + .027 * math.cos(a); ln = .006 + .0035 * ((i * 7) % 3) / 2
    box(head, C + V((tx, -.049, tz)), (.0042, .0035, .004), GUM, RY(a)); box(head, C + V((tx, -.0525 - ln, tz + .0005)), (.0028 - .0005 * (i % 2), ln, .0026), tuple(c * (.8 + .1 * (i % 3)) for c in TEETH), RY(a) @ RZ(.12 * math.sin(i * 2.1)))
sculpt(head, C + V((0, .028, -.013)), (.0835, .099, .1005), (.085, .075, .07), n=18, seg=44, rough=.04, seed=64,              # 머리카락: 기름져 달라붙은 바가지 머리, 가장자리가 들쭉날쭉
       colf=lambda u: .55 + .9 * (.5 + .5 * math.sin(math.atan2(u.x, u.z) * 46 + u.y * 5)) ** 2,
       keep=lambda u: u.y > ((.36 * max(0.0, math.cos(math.atan2(u.x, u.z))) ** 1.5 - .1) if u.z > 0 else (-.1 + .28 * math.cos(math.atan2(u.x, u.z)))) + .07 * math.sin(math.atan2(u.x, u.z) * 9 + 1) + .04 * math.sin(math.atan2(u.x, u.z) * 23))
for i, (hx, ln) in enumerate(((-.04, .034), (-.012, .05), (.026, .042))):                                                   # 이마에 붙은 가는 머리카락 가닥
    tube(head, [C + V((hx, .09, .064)), C + V((hx + .004, .09 - ln * .5, .0915)), C + V((hx + .002, .09 - ln, .096 - ln * .04))], [.0022, .0016, .0008], (.08, .07, .07), seg=5, lobes=0, amp=0, valley=0, seed=68 + i, dense=.006)
# ---- 턱 (따로 움직임): 벌어져 한쪽으로 처져 있다. 속은 어둡고, 아랫니가 호를 따라 남아 있다 ----
CJ = C + V((0, -.099, .026))
sculpt(jaw, CJ, (.054, .04, .063), SKIN, [((0, 1, .3), .8, -.5, .95), ((0, -.4, .92), .3, .16, 0), ((0, -.9, -.4), .5, -.15, .2)], n=22, seg=36, rough=.04, seed=63,
       colf=lambda u: (.78 + .1 * u.z) * (1 + .1 * noise.noise(u * 5.3 + V((5, 1, 8)))))
ell(jaw, CJ + V((0, .004, .012)), (.02, .009, .028), (.27, .15, .14), seg=10)                                               # 혀
for i in range(8):
    if i == 5: continue
    a = (i - 3.5) * .27; tx, tz = .0235 * math.sin(a), .02 + .0265 * math.cos(a); ln = .005 + .003 * ((i * 5) % 3) / 2
    box(jaw, CJ + V((tx, .021, tz)), (.004, .0035, .004), GUM, RY(a)); box(jaw, CJ + V((tx, .0245 + ln, tz)), (.0027, ln, .0025), tuple(c * (.78 + .1 * (i % 3)) for c in TEETH), RY(a) @ RZ(.14 * math.sin(i * 1.7)))


# ---- 길게 빼는 목 마디 (목업 전용): 기준점에서 +y로 SEG_L만큼 뻗는 대롱. 마디마다 비틀린 주름 + 양 끝에 불거진 목뼈 ----
SEG_N, SEG_L = 8, .41; HP = V((-.005, 1.935, .05))
for i in range(SEG_N):
    sg = Part('neckS%d' % i, 'neck', HP)
    tube(sg, [HP, HP + V((.012 * (-1) ** i, SEG_L * .5, .01)), HP + V((0, SEG_L, 0))], [.035, .029, .035], SKIN, seg=12, lobes=4, twist=1.5 * (-1) ** i, amp=.32, kinks=(.5,), kamp=.22, seed=100 + i * 3)
    for y in (0, SEG_L): ell(sg, HP + V((0, y, -.012)), (.037, .03, .034), SKIN, seed=101 + i, shade=lambda u: .95)

# ---- 팔: 위팔(가운 소매) → 아래팔 1(소매, 가운데서 꺾임) → 아래팔 2(소매 밖의 마른 팔: 마디가 하나 더) → 큰 손 ----
for sx, nm in ((1, 'L'), (-1, 'R')):
    S = V((sx * .255, 1.705, -.03)); E = S + V((sx * .02, -.43, .0)); W1 = E + V((sx * .05, -.37, .0)); W2 = W1 + V((0, -.35, 0))
    ua = Part('upperArm' + nm, 'chest', S); f1 = Part('fore1' + nm, 'upperArm' + nm, E); f2 = Part('fore2' + nm, 'fore1' + nm, W1); hd = Part('hand' + nm, 'fore2' + nm, W2)
    tube(ua, [S + V((-sx * .04, .02, 0)), S + V((sx * .035, -.21, -.02)), E + V((0, -.03, 0))], [.072, .058, .05], COAT, lobes=4, twist=1.5 * sx, amp=.28, kinks=(.5,), seed=70 + sx)
    ell(ua, E + V((0, 0, -.01)), (.05, .05, .052), COAT, seed=72 + sx, shade=lambda u: .96)                 # 팔꿈치 뼈
    k1 = E + V((-sx * .03, -.2, .035))                                                                                       # 아래팔 가운데의 꺾임
    tube(f1, [E + V((0, .035, 0)), k1, W1 + V((0, .045, 0))], [.05, .045, .042], COAT, lobes=4, twist=-1.6 * sx, amp=.3, kinks=(.5,), kamp=.32, seed=74 + sx, flare=(.98, 1.2))
    ell(f1, k1 + V((-sx * .006, 0, .006)), (.04, .04, .04), COAT, seed=76 + sx, shade=lambda u: .96)
    tube(f1, [W1 + V((0, .07, 0)), W1 + V((0, .02, 0))], [.034, .032], SHIRT, seg=10, lobes=5, twist=.3, amp=.15, seed=78 + sx)   # 셔츠 소매 끝
    k2 = W1 + V((sx * .035, -.17, -.03))
    tube(f2, [W1 + V((0, .03, 0)), k2, W2 + V((0, .01, 0))], [.026, .019, .024], SKIN, seg=10, lobes=3, twist=2.0 * sx, amp=.36, kinks=(.5,), kamp=.25, seed=80 + sx)
    ell(f2, k2, (.027, .03, .027), SKIN, seed=82 + sx); ell(f2, W1, (.028, .028, .028), SKIN, seed=83 + sx)
    ell(hd, W2 + V((0, -.065, 0)), (.047, .075, .02), SKIN, rough=.12, seed=84 + sx)                                         # 손바닥
    ell(hd, W2 + V((0, -.005, 0)), (.027, .027, .025), SKIN, seed=85 + sx)                                                   # 손목뼈
    for i, (fx, ln, cz) in enumerate(((-.036, .15, .5), (-.013, .185, -.35), (.011, .195, .25), (.034, .165, -.6))):         # 손가락 넷: 길고, 제멋대로 꺾임
        b = W2 + V((sx * fx, -.125, 0)); d = V((sx * fx * .9, -1, 0)).normalized(); z1 = cz * .04; z2 = -cz * .05
        tube(hd, [b + V((0, .02, 0)), b + d * ln * .36 + V((0, 0, z1)), b + d * ln * .68 + V((sx * fx * .3, 0, z2 * .4)), b + d * ln + V((sx * fx * .6, .01, z2 + cz * .05))], [.0125, .011, .0095, .006], SKIN, seg=6, lobes=0, amp=0, kinks=(.36, .68), kamp=.3, seed=86 + i, dense=.012)
    tb = W2 + V((-sx * .04, -.04, .008))                                                                                     # 엄지
    tube(hd, [tb, tb + V((-sx * .045, -.04, .02)), tb + V((-sx * .06, -.1, .03))], [.014, .012, .007], SKIN, seg=6, lobes=0, amp=0, kinks=(.5,), kamp=.3, seed=90 + sx, dense=.012)

# ================= 기본 자세 (라디안, three.js 회전 순서 XYZ). 걷는 움직임은 이 자세에 보탠다 =================
BASE = {'body': [0, 0, 0], 'chest': [.36, .08, .05], 'hips': [-.06, 2.62, .04], 'neck': [.2, .22, -.14], 'head': [-.42, .28, .42], 'jaw': [.27, .05, .09],
        'tailB': [-.34, 0, 0], 'tailL': [-.36, 0, 0], 'tailR': [-.36, 0, 0],
        'upperArmL': [.3, 0, .3], 'fore1L': [-.95, 0, -.28], 'fore2L': [.75, .3, .42], 'handL': [-.5, 0, .3],
        'upperArmR': [-.22, 0, -.26], 'fore1R': [.62, 0, .16], 'fore2R': [-1.05, -.3, -.3], 'handR': [.45, 0, -.42],
        'thighL': [-.3, .12, .1], 'shinL': [.62, 0, 0], 'footL': [-.3, 0, 0], 'thighR': [.16, -.1, -.1], 'shinR': [.2, 0, .08], 'footR': [-.34, .18, 0]}

def world_mats(pose):
    """자세(조각 → [rx, ry, rz]) → 조각마다 (회전, 기준점의 세계 자리)"""
    out = {}
    for nm in ORDER:
        p = PARTS[nm]; r = pose.get(nm, [0, 0, 0]); Rl = RX(r[0]) @ RY(r[1]) @ RZ(r[2])
        if p.parent is None: out[nm] = (Rl, p.pivot.copy())
        else:
            Rp, tp = out[p.parent]; out[nm] = (Rp @ Rl, tp + Rp @ (p.pivot - PARTS[p.parent].pivot))
    return out

def normals(p):
    N = [V() for _ in p.v]
    for a, b, c in p.t:
        n = (p.v[b] - p.v[a]).cross(p.v[c] - p.v[a]); N[a] += n; N[b] += n; N[c] += n
    return [n.normalized() if n.length > 1e-12 else V((0, 1, 0)) for n in N]

# 키 확인 (기본 자세로 섰을 때)
ROPE = [n for n in ORDER if n.startswith('neckS')]; SOLID = [n for n in ORDER if n not in ROPE]            # ROPE = 길게 빼는 목 마디 (평소에는 안 보임)
def rope_mats(WMx, bends, look):
    """긴 목 자세: 목 끝에서부터 마디를 줄줄이 잇고(bends = 마디마다 [rx, rz]로 꺾음) 그 끝에 머리·턱을 붙인다"""
    Rc, pc = WMx['neck'][0], WMx['head'][1].copy()
    for nm, (bx_, bz_) in zip(ROPE, bends):
        Rc = Rc @ RX(bx_) @ RZ(bz_); WMx[nm] = (Rc, pc.copy()); pc = pc + Rc @ V((0, SEG_L, 0))
    Rh = Rc @ RX(look[0]) @ RY(look[1]) @ RZ(look[2]); WMx['head'] = (Rh, pc); jb = BASE['jaw']
    WMx['jaw'] = (Rh @ RX(jb[0]) @ RY(jb[1]) @ RZ(jb[2]), pc + Rh @ (PARTS['jaw'].pivot - PARTS['head'].pivot))
WM = world_mats(BASE); top = max((WM[n][0] @ (q - PARTS[n].pivot) + WM[n][1]).y for n in SOLID for q in PARTS[n].v); low = min((WM[n][0] @ (q - PARTS[n].pivot) + WM[n][1]).y for n in SOLID for q in PARTS[n].v)
print('HEIGHT top %.3f low %.3f verts %d tris %d' % (top, low, sum(len(PARTS[n].v) for n in ORDER), sum(len(PARTS[n].t) for n in ORDER)))

# ================= 내보내기 (목업) =================
e = lambda b: base64.b64encode(b).decode('ascii'); objs = []
for nm in ORDER:
    p = PARTS[nm]
    if not p.v: continue
    N = normals(p); rel = [q - p.pivot for q in p.v]; big = len(rel) > 65535
    objs.append({'n': nm, 'm': 'body', 'p': [0, 0, 0], 'i32': 1 if big else 0,
                 'v': e(struct.pack('<%df' % (len(rel) * 3), *[round(c, 4) for q in rel for c in q])),
                 'nr': e(struct.pack('<%db' % (len(N) * 3), *[max(-127, min(127, round(c * 127))) for q in N for c in q])),
                 'c': e(bytes([max(0, min(255, round(c * 255))) for q in p.c for c in q])),
                 'i': e(struct.pack('<%d%s' % (len(p.t) * 3, 'I' if big else 'H'), *[i for t in p.t for i in t]))})
meta = {'height': round(top - low, 3), 'drop': round(-low, 3),                       # drop: 기본 자세에서 발바닥이 바닥에 닿게 몸을 내릴 높이(음수면 올림)
        'parts': [{'n': n, 'parent': PARTS[n].parent, 'pivot': [round(c, 4) for c in PARTS[n].pivot]} for n in ORDER], 'base': BASE,
        'rope': {'segs': ROPE, 'len': SEG_L}}                                    # 길게 빼는 목: 마디 조각 이름(기준점에서 +y로 len만큼 뻗음). 평소에는 숨기고, 늘일 때 세계 좌표에 줄줄이 놓는다
os.makedirs(MODELS, exist_ok=True); out = os.path.join(MODELS, 'sp_hotel_monster.js')
with open(out, 'w', encoding='utf-8') as f:
    f.write('// 자동 생성 파일 — 손으로 고치지 말 것. 만든 곳: Tools/Blender/sp_hotel_monster.py (블렌더)\n')
    f.write('// 흑백 호텔의 괴물 「연구원」: 관절로 나눈 조각 %d개 (meta.parts = 뼈대, meta.base = 기본 자세). 키 약 %.2fm\n' % (len(objs), top - low))
    f.write('window.SP_MODELS=window.SP_MODELS||{};SP_MODELS.hotelMonster=%s;\n' % json.dumps({'title': '호텔 괴물 (연구원)', 'objs': objs, 'meta': meta}, separators=(',', ':'), ensure_ascii=False))
print('EXPORT', out, os.path.getsize(out))

# ================= 블렌더 물체 (미리보기·FBX) =================
B = lambda q: V((q.x, -q.z, q.y))
def build_objects(pose, posed=True, rope=None):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    mat = bpy.data.materials.new('SP_HotelMonster'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes.get('Principled BSDF')
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'; nt.links.new(vc.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .9
    WMx = world_mats(pose); obs = {}
    if rope: rope_mats(WMx, *rope)
    for nm in (ORDER if rope else SOLID):
        p = PARTS[nm]; Rw, tw = WMx[nm]; me = bpy.data.meshes.new(nm)
        vs = [B(Rw @ (q - p.pivot) + tw) for q in p.v] if posed else [B(q - p.pivot) for q in p.v]
        me.from_pydata(vs, [], p.t)
        if p.v:
            ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', [c for q in p.c for c in (q[0] ** 2.2, q[1] ** 2.2, q[2] ** 2.2, 1.0)])
            for poly in me.polygons: poly.use_smooth = True
            me.materials.append(mat)
        ob = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(ob); obs[nm] = ob
    return obs

if PREVIEW:
    sc = bpy.context.scene
    def shot(name, pose, cams, rope=None):
        build_objects(pose, rope=rope)
        # 문틀(객실 문 0.92 × 2.08)과 소희 키(1.45m) 막대 — 크기 비교용
        for (x0, x1, y0, y1, z) in ((-.5, -.46, 0, 2.12, -.5), (.46, .5, 0, 2.12, -.5), (-.5, .5, 2.08, 2.12, -.5), (.95, 1.0, 0, 1.45, 0)):
            bpy.ops.mesh.primitive_cube_add(size=1, location=B(V(((x0 + x1) / 2, (y0 + y1) / 2, z)))); bpy.context.object.scale = (x1 - x0, .04, y1 - y0)
        bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
        w = sc.world or bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .5, .5, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .5
        sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3; sun.rotation_euler = (math.radians(50), 0, math.radians(30)); sc.collection.objects.link(sun)
        for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
            try: sc.render.engine = eng; break
            except Exception: pass
        sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x, sc.render.resolution_y = 720, 960
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_fit = 'VERTICAL'
        for cn, (p, t, fov) in cams.items():
            cam.location = B(V(p)); cam.rotation_euler = (B(V(t)) - B(V(p))).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(fov)
            sc.render.filepath = os.path.join(PREVIEW, 'monster_%s_%s.png' % (name, cn)); bpy.ops.render.render(write_still=True)
    os.makedirs(PREVIEW, exist_ok=True)
    hw_ = WM['head']; hc = hw_[0] @ (C - PARTS['head'].pivot) + hw_[1]; fz = hw_[0] @ V((0, 0, 1)); fx = hw_[0] @ V((1, 0, 0))   # 기본 자세의 머리 가운데·앞·옆
    shot('base', BASE, {'front': ((1.2, 1.3, 3.4), (0, 1.05, 0), 36), 'back': ((-1.4, 1.4, -3.3), (0, 1.05, 0), 36), 'side': ((3.5, 1.2, .3), (0, 1.05, 0), 36),
                        'face': (tuple(hc + fz * .62), tuple(hc), 32), 'face34': (tuple(hc + fz * .5 + fx * .36), tuple(hc), 32), 'faceside': (tuple(hc + fx * .62 + fz * .08), tuple(hc), 32)})
    lean = dict(BASE); lean['chest'] = [1.05, 0, 0]; lean['neck'] = [.45, 0, 0]
    shot('longneck', lean, {'side': ((7.5, 1.6, 2.2), (0, 1.3, 2.2), 44), 'front': ((1.3, 1.5, 6.2), (0, 1.25, 3.2), 30)},
         rope=([[.12, .05], [.1, -.12], [.05, -.14], [-.08, .1], [-.12, .16], [-.05, .12], [.1, -.1], [.14, -.14]], [-1.35, .25, .1]))
    shot('neutral', {}, {'front': ((.6, 1.2, 3.6), (0, 1.05, 0), 36)})
    print('PREVIEW', PREVIEW)

if '--fbx' in ARGV:
    # 유니티용: 다른 인물(SP_DemoActors)과 같은 방식 — 조각마다 따로, 꼭짓점은 서 있는 자리 그대로(관절 기준 아님). 관절 자리·부모·기본 자세는 json으로 넘기고 유니티 빌더가 마디를 만든다.
    #   유니티 재질은 조명 없는 꼭짓점 색(Liminal/RoomUnlit)이라, 위·앞에서 비추는 빛의 밝기를 색에 미리 칠해 둔다. 색 값은 화면에 보일 값 그대로.
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    Lg = V((.28, .8, .53)).normalized(); mat = bpy.data.materials.new('monster')
    for nm in SOLID:                                                             # 긴 목 마디는 유니티에 아직 안 넣음 (목업 전용)
        q = PARTS[nm]
        if not q.v: continue
        N = normals(q); me = bpy.data.meshes.new(nm); me.from_pydata([B(x) for x in q.v], [], q.t)
        cols = [tuple(c * (.56 + .44 * max(0.0, n.dot(Lg))) for c in col) for col, n in zip(q.c, N)]
        me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', [c for k in cols for c in (*k, 1.0)])
        me.shade_smooth(); me.materials.append(mat); bpy.context.scene.collection.objects.link(bpy.data.objects.new(nm, me))
    dst = os.path.join(ROOT, 'Assets', '_Project', 'Meshes', 'SP', 'Characters'); os.makedirs(dst, exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(dst, 'SP_HotelMonster.fbx'), object_types={'MESH'}, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True,
                             colors_type='LINEAR', mesh_smooth_type='OFF', bake_anim=False, path_mode='STRIP')
    with open(os.path.join(dst, 'SP_HotelMonster.json'), 'w', encoding='utf-8') as f:
        json.dump({'height': meta['height'], 'drop': meta['drop'], 'parts': [q for q in meta['parts'] if q['n'] in SOLID], 'base': [{'n': k, 'r': v} for k, v in BASE.items()]}, f, ensure_ascii=False, indent=1)
    print('FBX', os.path.join(dst, 'SP_HotelMonster.fbx'))
