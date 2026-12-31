# 방 모듈 5 「벽돌 복도」 — 깨진 시뮬레이션 세상. 끝이 어둠에 묻혀 끝없어 보이는 벽돌 복도 (실제로는 60m, 끝에 출구 문).
#   흰 벽돌 벽·천장, 검정에 가까운 벽돌 바닥. 양옆 벽에는 똑같은 창 구멍이 위아래 두 줄로, 천장에는 네모 구멍이 반복된다.
#   창밖 (2026-12-31 사용자 요청): 검붉은 바깥. 거대한 촉수들이 벽과 천장을 감싸며 지나가고, 촉수 몇 군데에 붉은 눈이 박혀 창 안을 들여다본다.
#     outside   = 복도를 멀찍이 감싼 큰 껍질 (검붉은 그러데이션만 — 흐르는 구름은 목업 셰이더가 그린다)
#     tent_<n>  = 촉수 가닥 (조각마다 따로). uv: u = 가닥을 따라간 길이(m), v = 둘레 0~1 → 목업에서 길이 방향으로 흘러가는 부풂(꿈틀거림)을 줄 때 쓴다
#     eye_<n>   = 눈알 (기준점 = 눈알 중심, 눈동자 = +z → 목업에서 소희 쪽으로 돌림). 눈꺼풀 살은 촉수 조각에 붙어 있음
#   벽에 붙은 굵은 촉수는 창 구멍을 절반 넘게 가리지 않는다 (목업의 '창으로 들어와 내리치는 촉수'가 지나갈 틈). 창·천장 구멍 자리는 meta.windows·holes
# 사용: <블렌더>\blender.exe -b --factory-startup --python Tools\Blender\sp_room_brick_corridor.py -- [--preview <폴더>] [--nofbx]
#   → Docs/SurplusPerson/models/sp_room_brick_corridor.js (SP_MODELS.brickCorridor) + 유니티용 FBX. --nofbx: 모양을 다듬는 동안 FBX·그늘 굽기를 건너뜀
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sp_room_common import Room, brick_texture, ARGV
from mathutils import Vector, noise
import numpy as np

W, H, L = 4.0, 6.9, 60.0          # 폭, 높이, 길이 (2026-12-31 밤 사용자 요청: 39m → 1.5배. 창 간격 3m에 맞춰 60m — 창 20칸·천장 구멍 14칸. 검은 안개 때문에 출발점에서는 끝이 안 보임)
BAY = 3.0                         # 창 하나가 반복되는 간격
NB = round(L / BAY)
WIN_W = 1.5
WIN_ROWS = [(.6, 2.6), (3.35, 5.35)]     # 창 두 줄 (아래 줄, 위 줄)의 높이 범위
REVEAL = .225                     # 벽 두께 (창 구멍 안쪽 면)
NC = 14; CBAY, HOLE = L / NC, 2.2  # 천장 구멍 수·간격, 한 변
DOOR_W, DOOR_H = 1.1, 2.15

R = Room('brickCorridor', '벽돌 복도')
# 질감은 게임 목업처럼 작은 픽셀 그림 (32×32, 벽돌 2×8장 = 가로 0.5m × 세로 0.6m)
R.texture('brick_white', brick_texture(32, 2, 8, (.80, .78, .74), .05, (.71, .69, .65), seed=3))
R.texture('brick_dark', brick_texture(32, 2, 8, (.11, .10, .10), .18, (.06, .055, .055), seed=5))   # 검정에 가까운 바닥 벽돌
R.material('wall', 'brick_white', tile=.55)
R.material('floor', 'brick_dark', tile=.55)
R.material('wood', None)

hw = W / 2
R.flat_y('floor', 0, -hw, hw, -L, 0)
# 옆벽: 칸마다 창 구멍이 위아래 두 줄 (구멍 너머는 뚫려 있다 — 바깥의 촉수·검붉은 배경이 보임)
windows = []
for side in (-1, 1):
    x = side * hw; xo = side * (hw + REVEAL)
    ys = [0] + [v for r in WIN_ROWS for v in r] + [H]
    for i in range(0, len(ys), 2): R.wall_x('wall', x, -L, 0, ys[i], ys[i + 1], shade=.86)     # 창 줄 사이의 가로 띠 (맨 아래·가운데·맨 위)
    for k in range(NB):
        z = -k * BAY; a, b = z - (BAY - WIN_W) / 2, z - (BAY + WIN_W) / 2                     # 창 구멍의 z 범위
        for (y0, y1) in WIN_ROWS:
            R.wall_x('wall', x, z, a, y0, y1, shade=.86); R.wall_x('wall', x, b, z - BAY, y0, y1, shade=.86)   # 창 사이 기둥
            R.wall_z('wall', a, x, xo, y0, y1, shade=.6); R.wall_z('wall', b, x, xo, y0, y1, shade=.72)       # 구멍 안쪽 옆면
            R.flat_y('wall', y0, x, xo, b, a, shade=.9); R.flat_y('wall', y1, x, xo, b, a, shade=.5)          # 구멍 턱·윗면
            windows.append({'s': side, 'x': x, 'z': round((a + b) / 2, 3), 'y0': y0, 'y1': y1, 'w': WIN_W})
# 천장: 칸마다 네모 구멍
hh = HOLE / 2; holes = []
R.flat_y('wall', H, -hw, -hh, -L, 0, shade=.66); R.flat_y('wall', H, hh, hw, -L, 0, shade=.66)
for k in range(NC):
    z = -k * CBAY; a, b = z - (CBAY - HOLE) / 2, z - (CBAY + HOLE) / 2
    R.flat_y('wall', H, -hh, hh, a, z, shade=.66); R.flat_y('wall', H, -hh, hh, z - CBAY, b, shade=.66)
    for (x0, x1) in ((-hh, -hh), (hh, hh)): R.wall_x('wall', x0, b, a, H, H + .6, shade=.5)
    R.wall_z('wall', a, -hh, hh, H, H + .6, shade=.42); R.wall_z('wall', b, -hh, hh, H, H + .6, shade=.58)
    holes.append({'x0': -hh, 'x1': hh, 'z0': round(b, 3), 'z1': round(a, 3), 'y': H})
# 들어온 쪽 끝벽 + 문 (집 문 규격)
dw = DOOR_W / 2
wood, dark = (.42, .27, .19), (.26, .16, .12)
def end_door(z, d):
    """끝벽 + 문 (집 문 규격). d = 문이 방 안쪽으로 향하는 방향 (-1: 들어온 문, +1: 반대쪽 끝의 출구 문)"""
    R.wall_z('wall', z, -hw, -dw, 0, H, shade=.8); R.wall_z('wall', z, dw, hw, 0, H, shade=.8); R.wall_z('wall', z, -dw, dw, DOOR_H, H, shade=.8)
    zz = lambda a, b: (min(z + d * a, z + d * b), max(z + d * a, z + d * b))
    (a0, a1), (b0, b1), (c0, c1), (e0, e1) = zz(-.02, .08), zz(0, .04), zz(.04, .055), zz(.04, .1)
    R.box('wood', -dw - .1, 0, a0, -dw, DOOR_H + .1, a1, col=wood); R.box('wood', dw, 0, a0, dw + .1, DOOR_H + .1, a1, col=wood)   # 문틀
    R.box('wood', -dw - .1, DOOR_H, a0, dw + .1, DOOR_H + .1, a1, col=wood)
    R.box('wood', -dw, 0, b0, dw, DOOR_H, b1, col=wood, shade=.9)                                                                 # 문짝
    for (y0, y1) in ((.25, 1.0), (1.2, 1.95)): R.box('wood', -dw + .14, y0, c0, dw - .14, y1, c1, col=dark)                         # 판넬
    R.box('wood', dw - .2, 1.0, e0, dw - .12, 1.08, e1, col=(.7, .55, .28))                                                       # 손잡이
end_door(0, -1)       # 들어온 문
end_door(-L, 1)       # 출구 문 (복도 끝 — 출발점에서는 어둠에 묻혀 안 보이고, 걸어가면 나타남)


# ================= 창밖: 검붉은 바깥 · 촉수 · 붉은 눈 =================
random.seed(7)
mix = lambda a, b, t: tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
def sstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
nz = lambda x, y, z: noise.noise(Vector((x, y, z)))      # -1 ~ 1

XB, YT, YBOT = hw + REVEAL + .08, H + .6 + .08, -.5    # 복도 겉상자 (벽 바깥면·천장 구멍 위·바닥 밑)에서 살짝 띄운 면 — 촉수는 이 안으로 못 들어옴
def push_out(p):
    """복도 겉상자 안으로 들어온 점을 가장 가까운 겉면으로 밀어냄 → 벽·창에 '눌린' 살"""
    x, y, z = p
    if abs(x) >= XB or y >= YT or y <= YBOT or z > .3 or z < -L - .3: return p
    dx, dy, db = XB - abs(x), YT - y, y - YBOT; m = min(dx, dy, db)
    if m == dx: return (math.copysign(XB, x if x else 1), y, z)
    return (x, YT, z) if m == dy else (x, YBOT, z)

def spline(pts, n=20):
    """점들을 지나는 매끈한 곡선 (캣멀-롬)"""
    P = [Vector(p) for p in pts]; out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (3 * p1 - p0 - 3 * p2 + p3) * t3))
    out.append(P[-1]); return out
def resample(pts, ds):
    """곡선을 같은 간격 ds로 다시 나눔"""
    out = [pts[0].copy()]; acc = 0.0
    for a, b in zip(pts, pts[1:]):
        a = a.copy(); seg = (b - a).length
        while acc + seg >= ds and seg > 1e-9:
            a = a.lerp(b, (ds - acc) / seg); out.append(a.copy()); seg = (b - a).length; acc = 0.0
        acc += seg
    return out

SEGLEN = .8   # 촉수 마디 길이 (마디마다 얕은 주름)
def crease(u, seed): return (.5 + .5 * math.cos(math.tau * (u / SEGLEN + .3 * nz(u * .3, seed * 3.7, 0)))) ** 6

def tube(path, R0, seg, seed, taper=3.0, wob=.1):
    """중심선을 따라가는 살 대롱. 굵기는 마디·혹으로 조금씩 변하고 양 끝은 가늘어짐. → 꼭짓점 배열, (길이 u, 둘레 v) 배열, 세모 목록, 고리마다의 길이"""
    n = len(path); s = [0.0]
    for i in range(1, n): s.append(s[-1] + (path[i] - path[i - 1]).length)
    S = s[-1]; T = [(path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized() for i in range(n)]
    N = T[0].orthogonal().normalized(); V = np.zeros((n * (seg + 1), 3)); UV = np.zeros((n * (seg + 1), 2))
    for i in range(n):
        N = N - T[i] * N.dot(T[i]); N.normalize(); Bn = T[i].cross(N)
        r = R0 * (sstep(0, taper, s[i]) * sstep(0, taper, S - s[i]) * .97 + .03) * (1 + wob * nz(s[i] * .23, seed * 5.1, 1.7)) * (1 - .07 * crease(s[i], seed))
        for j in range(seg + 1):
            a = math.tau * j / seg
            V[i * (seg + 1) + j] = path[i] + (N * math.cos(a) + Bn * math.sin(a)) * r; UV[i * (seg + 1) + j] = (s[i], j / seg)
    tris = []
    for i in range(n - 1):
        for j in range(seg):
            a = i * (seg + 1) + j; b = a + 1; c = a + seg + 1; d = c + 1
            tris += [(a, d, c), (a, b, d)]
    return V, UV, tris, s

def normals(V, tris):
    T = np.array(tris); fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, T[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)

def flesh(p, n, u, seed, kind, pit=0.0, v=0.0):
    """촉수 살갗 색 (꼭짓점마다 구움): 붉은 바깥을 등진 검붉은 살 + 마디 주름 + 결 + 핏줄 + 복도 쪽(창에서 보이는 쪽)에 번들거리는 붉은 빛. 창·벽에 눌린 면은 유리에 눌린 살처럼 밝고 얼룩덜룩하게"""
    if kind == 'far':                                                                   # 멀리 있는 것: 붉은 배경 앞의 검은 그림자 + 위쪽에 붉은 테
        m = .5 + .5 * nz(p[0] * .4 + seed, p[1] * .4, p[2] * .4)
        c = mix((.035, .003, .010), (.12, .011, .026), m); k = max(0.0, n[1]) ** 2 * .3
        return tuple(min(1, c[i] + (.40, .05, .05)[i] * k) for i in range(3))
    t = Vector((0, max(1.0, min(H - 1.0, p[1])), p[2])) - Vector(p); t.normalize(); f = max(0.0, t.dot(Vector(n)))
    m = .5 + .5 * nz(p[0] * .9 + seed * 3, p[1] * .9, p[2] * .9); m2 = .5 + .5 * nz(p[0] * 2.7, p[1] * 2.7 + seed, p[2] * 2.7)
    vein = sstep(.86, .97, 1 - abs(nz(p[0] * 2.1 + seed, p[1] * 2.1, p[2] * 2.1)))
    pressed = (abs(abs(p[0]) - XB) < 2e-3 or abs(p[1] - YT) < 2e-3) and -L - .3 < p[2] < .3 and not pit
    if pressed:                                                                         # 눌린 면: 핏기가 밀려난 옅은 살 + 검붉은 얼룩과 핏줄
        c = mix((.26, .022, .035), (.66, .15, .11), sstep(.25, .8, m2) * (.55 + .45 * m)); c = mix(c, (.10, .0, .03), vein * .9)
        return tuple(v_ * (1 - .45 * crease(u, seed)) for v_ in c)
    c = mix((.045, .004, .014), (.19, .017, .034), m) if kind != 'vine' else mix((.16, .012, .03), (.40, .05, .06), m)
    c = mix(c, (.03, .0, .02), vein * .8)
    k = (1 - .7 * crease(u, seed)) * (.86 + .14 * math.sin(v * math.tau * 9 + 3 * nz(u * .6, seed, 2.2)))   # 마디 주름 · 길이 방향의 결
    g = f ** 1.5 * (.5 + .5 * m2)
    c = tuple(c[i] * k + (.36, .045, .04)[i] * g * k + (.95, .38, .26)[i] * (f ** 12) * sstep(.45, .75, m2) * .55 for i in range(3))
    sh = (.8 + .2 * max(0.0, n[1])) * (1 - .85 * pit)                                 # 눈구멍 안쪽은 어둡게
    return tuple(max(0.0, min(1.0, v_ * sh)) for v_ in c)

def eyeball(er, seed):
    """눈알 (기준점 = 중심, 눈동자 = +z). 검은 눈동자 · 주황에서 붉게 번지는 홍채 · 검붉은 흰자위 → 꼭짓점, 법선, 세모, 색"""
    nla, nlo = 18, 24; V, C, T = [], [], []
    for i in range(nla + 1):
        a = math.pi * i / nla
        for j in range(nlo):
            b = math.tau * j / nlo; q = (math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)); V.append(q)
            st = nz(b * 2.2, seed * 9.1, a * .5)
            if a < .30: c = (.012, .004, .006)
            elif a < .66:
                t = (a - .30) / .36; c = mix((1.0, .62, .12), (.86, .07, .04), min(1, t * 1.15 + .18 * st))
                c = mix(c, (.35, .02, .02), .45 * sstep(.2, .8, abs(nz(b * 7, seed, 0))))                      # 홍채의 결
                if a < .34: c = mix((.012, .004, .006), c, (a - .30) / .04)
            elif a < .74: c = (.05, .0, .01)
            else:
                c = mix((.30, .025, .035), (.10, .008, .02), sstep(.74, 2.0, a))
                c = mix(c, (.75, .06, .05), sstep(.8, .95, 1 - abs(nz(q[0] * 3 + seed, q[1] * 3, q[2] * 3))) * .8)   # 핏발
            d = math.sqrt((q[0] + .16) ** 2 + (q[1] - .17) ** 2)                                               # 눈동자 옆의 빛 점 (젖은 눈)
            if q[2] > 0 and d < .065: c = mix(c, (1, .93, .85), 1 - d / .065)
            C.append(c)
    for i in range(nla):
        for j in range(nlo):
            a = i * nlo + j; b = i * nlo + (j + 1) % nlo; c = a + nlo; d = b + nlo
            T += [(a, c, d), (a, d, b)]
    return [tuple(k * er for k in q) for q in V], V, T, C

def lids(c, er, nrm, roll, u):
    """눈을 둘러싼 눈꺼풀 살 (아몬드 꼴 고리) — 촉수 조각에 붙임. nrm = 눈이 내다보는 쪽(복도 쪽)"""
    nrm = Vector(nrm); e1 = nrm.orthogonal().normalized(); e2 = nrm.cross(e1)
    e1, e2 = e1 * math.cos(roll) + e2 * math.sin(roll), e2 * math.cos(roll) - e1 * math.sin(roll)
    cl = Vector(c) + nrm * er * .5; A, Bm, rm = er * 1.03, er * .8, er * .17; nu, nv = 30, 10; V, UV, T = [], [], []
    for i in range(nu):
        a = math.tau * i / nu; q = e1 * math.cos(a) * A + e2 * math.sin(a) * Bm; rd = q.normalized()
        for j in range(nv):
            b = math.tau * j / nv; V.append(tuple(cl + q + (rd * math.cos(b) + nrm * math.sin(b)) * rm * (1 + .25 * nz(a * 2, b, roll)))); UV.append((u, j / nv))
    for i in range(nu):
        for j in range(nv):
            a = i * nv + j; b = i * nv + (j + 1) % nv; c2 = ((i + 1) % nu) * nv + j; d = ((i + 1) % nu) * nv + (j + 1) % nv
            T += [(a, c2, d), (a, d, b)]
    return np.array(V), np.array(UV), T

TENT, EYES = [], []      # meta용
def strand(name, parts, speed, amp, wave, kind='near', eyes=()):
    """촉수 조각 하나 = 가닥 여러 개(parts: (중심선, 굵기, 둘레 칸 수)). eyes: 이 조각에 박힌 눈 [(중심, 반지름, 내다보는 쪽)]"""
    Vs, Us, Ts, pit, seam, sd = [], [], [], [], [], []; off = 0
    for k, (path, R0, seg) in enumerate(parts):
        seed = len(TENT) * 3.1 + k
        V, UV, T, s = tube(path, R0, seg, seed, taper=min(3.0, 8 * R0))
        for i in range(len(V)): V[i] = push_out(tuple(V[i]))
        pk = np.zeros(len(V))
        for (c, er, nrm) in eyes:                                                     # 눈구멍: 눈 앞을 가린 살을 눈알 뒤로 밀어 넣어 오목한 자리를 만든다
            c = Vector(c); nrm = Vector(nrm)
            for i in range(len(V)):
                w = Vector(V[i]) - c; t = w.dot(nrm); rho = (w - nrm * t).length
                if rho < er * 1.08:
                    ts = -math.sqrt(max(0.0, (er * 1.1) ** 2 - rho * rho))
                    if t > ts: V[i] = tuple(c + (w - nrm * t) + nrm * ts); pk[i] = 1.0
        seam.append((off, len(path), seg))
        Vs.append(V); Us.append(UV); Ts += [tuple(i + off for i in t) for t in T]; pit.append(pk); sd += [seed] * len(V); off += len(V)
    for (c, er, nrm) in eyes:
        path = parts[0][0]; i0 = min(range(len(path)), key=lambda i: (path[i] - Vector(c)).length)
        V, UV, T = lids(c, er, nrm, random.uniform(0, math.pi), i0 * DS)
        Vs.append(V); Us.append(UV); Ts += [tuple(i + off for i in t) for t in T]; pit.append(np.zeros(len(V))); sd += [sd[0]] * len(V); off += len(V)
    V = np.vstack(Vs); UV = np.vstack(Us); pit = np.concatenate(pit); N = normals(V, Ts)
    for (o, n, seg) in seam:                                                          # 대롱의 이음매(둘레 0 = 1)는 법선을 합쳐 줄이 안 보이게
        Nr = N[o:o + n * (seg + 1)].reshape(n, seg + 1, 3); a = Nr[:, 0] + Nr[:, seg]; a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9); Nr[:, 0] = a; Nr[:, seg] = a
    assert len(V) < 65000, (name, len(V))
    cols = [flesh(tuple(V[i]), tuple(N[i]), UV[i][0], sd[i], kind, pit[i], UV[i][1]) for i in range(len(V))]
    R.material(name, None, kind='basic')
    R.mesh(name, [tuple(p) for p in V], [tuple(p) for p in N], Ts, cols, uv=[tuple(p) for p in UV])
    TENT.append({'n': name, 'speed': speed, 'amp': amp, 'wave': wave})

def add_eye(c, er, nrm):
    k = len(EYES); name = 'eye_%d' % k; lv, ln, T, C = eyeball(er, k + 1)
    d = (Vector((0, 1.3, c[2] + 1.5)) - Vector(c)).normalized(); xa = Vector((0, 1, 0)).cross(d).normalized(); ya = d.cross(xa)   # FBX·미리보기에서는 복도 안을 보는 방향으로 놓아 둠
    rot = lambda q: tuple(xa * q[0] + ya * q[1] + d * q[2])
    R.material(name, None, kind='basic')
    R.mesh(name, [tuple(Vector(rot(q)) + Vector(c)) for q in lv], [rot(q) for q in ln], T, C, pivot=tuple(c), local=(lv, ln))
    EYES.append({'n': name, 'x': round(c[0], 3), 'y': round(c[1], 3), 'z': round(c[2], 3), 'r': er})

# ---- 굵은 촉수: 양쪽 벽을 따라 (창 줄 사이의 띠를 타고 가다가 눈이 박힌 창에서만 창 쪽으로 내려오거나 올라감 — 창의 절반 이하만 가림) ----
ER = .4; DS = .18; MID = (WIN_ROWS[0][1] + WIN_ROWS[1][0]) / 2
wz = lambda b: -(b * BAY + BAY / 2)                           # b번째 칸의 창 가운데 z
def wall_run(side, anchors, R0, seed):
    """anchors: [(칸 번호, 'lo'|'hi')] — 그 칸의 아래 줄 창 윗부분 / 위 줄 창 아랫부분에 눈을 박는다"""
    A = sorted((wz(b), (WIN_ROWS[0][1] - .2) if r == 'lo' else (WIN_ROWS[1][0] + .2), (WIN_ROWS[0][1] - .44) if r == 'lo' else (WIN_ROWS[1][0] + .44)) for b, r in anchors)
    pts = [(15.0, MID + 1.5), (6.0, MID - .5)]; zs = sorted([a[0] for a in A], reverse=True)
    for i, z in enumerate(zs):
        yc = [a[1] for a in A if a[0] == z][0]; pts.append((z + .9, yc)); pts.append((z - .9, yc))                  # 눈 자리에서는 잠깐 수평으로
        nxt = zs[i + 1] if i + 1 < len(zs) else -L - 6
        if z - nxt > 5: pts.append(((z + nxt) / 2, MID + .25 * math.sin(i * 2.1 + seed)))                           # 그 사이는 띠 한가운데
    pts += [(-L - 6.0, MID + .6), (-L - 15.0, MID - 1.2)]
    def xo(z):                                                                                                        # 눈 자리에서는 벽에 눌리고, 그 사이에서는 벽에서 조금 뜸
        d = min(abs(z - a[0]) for a in A); return XB + R0 * .72 + .45 * sstep(1.4, 4.0, d) * (.6 + .4 * math.sin(z * .7 + seed))
    path = resample([Vector((side * xo(p.x), p.y, p.x)) for p in spline([(z, y, 0) for z, y in pts], 24)], DS)
    eyes = [((side * (XB + ER + .03), a[2], a[0]), ER, (-side, 0, 0)) for a in A]
    return path, eyes
for k, (side, anchors) in enumerate(((-1, [(1, 'lo'), (4, 'hi'), (7, 'lo'), (10, 'hi')]), (1, [(2, 'hi'), (5, 'lo'), (8, 'hi'), (11, 'lo')]))):
    path, eyes = wall_run(side, anchors, .7, k * 2.3)
    strand('tent_%d' % len(TENT), [(path, .7, 24)], (.34, -.27)[k], .06, 3.2, eyes=eyes)
    for e in eyes: add_eye(*e)

# ---- 천장 위의 굵은 촉수: 천장 구멍의 가장자리를 타고 가다가 한 구멍에서 눈을 내려다보게 ----
zc = -(4 + .5) * CBAY; pts = [(1.6, YT + 2.5, 15), (1.45, YT + .5, 6)]
for k in range(NC):                                            # 구멍의 동쪽 가장자리를 타다가 (4번째 구멍에서만 안쪽으로 들어와 눈을 내려다보임) 7번째부터는 서쪽 가장자리로 넘어감
    pts.append((.78 if k == 4 else (1.45 + .12 * math.sin(k * 1.9)) * (1 if k < 7 else -1), YT + .7 * .72, -(k + .5) * CBAY))
pts += [(-1.5, YT + .6, -L - 6), (-1.2, YT + 2.6, -L - 15)]
path = resample(spline(pts, 24), DS); ceil_eye = ((.55, YT + ER + .03, zc), ER, (0, -1, 0))
strand('tent_%d' % len(TENT), [(path, .7, 24)], .22, .06, 3.6, eyes=[ceil_eye]); add_eye(*ceil_eye)

# ---- 감아 도는 촉수: 창 사이 기둥을 타고 올라 천장을 넘어 반대쪽 기둥으로 내려감 (창은 가장자리만 스침) ----
def hoop(z0, pitch, turns, r, lift=0.0, ds=.16):
    a, top, bot = XB + r * .72 + lift, YT + r * .72 + lift, YBOT - r * 1.3; cy, b = (top + bot) / 2, (top - bot) / 2; n = int(360 * turns); out = []
    for i in range(n + 1):
        ph = -math.pi / 2 + math.tau * turns * i / n; c, s = math.cos(ph), math.sin(ph)
        out.append(Vector((a * math.copysign(abs(c) ** .5, c), cy + b * math.copysign(abs(s) ** .5, s), z0 + pitch * turns * i / n)))
    return resample(out, ds)
# 왼쪽 벽 한가운데 높이를 지날 때 z = 기둥 자리(-3k)가 되게: 바닥 밑에서 출발해 반 바퀴의 절반(1/4바퀴)쯤에서 벽을 지남
for k, (pz, pitch, turns, r) in enumerate(((-6, -6, 2, .5), (-15, 6, 1, .42), (-21, -6, 2, .55), (-33, 6, 2, .45))):
    strand('tent_%d' % len(TENT), [(hoop(pz - pitch * .25, pitch, turns, r), r, 16)], (.3, -.36, .26, -.3)[k], .04, 2.4)

# ---- 가는 덩굴: 벽·창·천장을 비스듬히 기어감 (조각 둘에 나눠 담음) ----
for g in range(2):
    parts = []
    for k in range(4):
        r = random.uniform(.07, .14); parts.append((hoop(random.uniform(-L + 2, -2), random.choice((-1, 1)) * random.uniform(3.5, 8), random.choice((1, 1, 2)), r, lift=random.uniform(0, .25), ds=.22), r, 7))
    strand('tent_%d' % len(TENT), parts, (.55, -.7)[g], .018, 1.1, kind='vine')

# ---- 안쪽 벽을 타는 덩굴 촉수 (2026-12-31 사용자 요청: 벽을 타고 꿈틀꿈틀 기어다니는 것이 복도 안에서 보이게, 덩굴처럼) ----
#   창 구멍으로 기어 들어와 안쪽 벽면을 덩굴처럼 타고 뻗는다. 줄기 하나 + 곁가지 여럿(끝이 돌돌 말림). 조각 이름 vine_<n>, 목록은 meta.vines.
#   uv: u = 뿌리(창 밖)에서부터의 길이 (곁가지는 갈라진 자리의 u에서 이어짐), v = 그 자리의 굵기(반지름).
#   → 목업·유니티 셰이더가 u로 '끝이 뻗었다 움츠렸다'(벽을 타고 기어감)를, v로 굵기를 0까지 줄였다 키운다. 법선 = 대롱의 바깥쪽이라 (자리 - 법선×v) = 중심선.
VINES = []
XI = hw - .015                                                      # 안쪽 벽면
def wall_pt(side, z, y, r): return Vector((side * (XI - r * .5), y, z))
def vine(side, bay, row, seed):
    rnd = random.Random(seed); r0 = rnd.uniform(.06, .1); z0 = wz(bay); y0, y1 = WIN_ROWS[row]
    ye = (y1 - .1) if rnd.random() < .5 else (y0 + .1); edge = z0 + rnd.choice((-1, 1)) * (WIN_W / 2 - .1)       # 창 구멍의 모서리로 넘어옴
    d = rnd.choice((-1, 1)); z, y = edge, ye; band = rnd.choice((MID, H - .75, .3, MID)); pts = []
    for i in range(rnd.randint(6, 10)):                                                                            # 창 줄 사이의 띠·창 위·창 아래를 물결치며 가로로 뻗다가 가끔 다른 띠로 옮겨 감
        z = max(-L + .5, min(-.5, z + d * rnd.uniform(1.0, 1.6))); y += (band + .26 * math.sin(i * 1.7 + seed) - y) * .6 + rnd.uniform(-.1, .1); pts.append((z, y))
        if rnd.random() < .25: band = rnd.choice((MID, H - .75, .3, MID))
    flat = spline([(edge, ye, 0)] + [(z, y, 0) for z, y in pts], 12)
    stem = resample([Vector((side * (XB + .45), ye + rnd.uniform(-.3, .3), edge + rnd.uniform(-.5, .5))), Vector((side * (hw + REVEAL * .5), ye, edge))] + [wall_pt(side, p.x, p.y, r0) for p in flat], .1)
    s = [0.0]
    for i in range(1, len(stem)): s.append(s[-1] + (stem[i] - stem[i - 1]).length)
    parts = [(stem, r0, 9, 0.0, 1.0)]; u = 1.6 + rnd.uniform(0, .8)
    while u < s[-1] - .6:                                                                                           # 곁가지: 위나 아래로 뻗다가 끝이 소용돌이로 말림
        i = min(range(len(s)), key=lambda k: abs(s[k] - u)); p = stem[i]; up = rnd.choice((-1, 1)); fz = rnd.choice((-1, 1)); ln = rnd.uniform(.35, .9); rb = r0 * rnd.uniform(.38, .55); br = []
        for k in range(9): t = k / 8; br.append(wall_pt(side, p.z + fz * .25 * ln * t * t, p.y + up * ln * t, rb))
        rad = rnd.uniform(.1, .17); c = br[-1]
        for k in range(1, 19): a = k / 18 * math.tau * 1.4; rr = rad * (1 - .75 * k / 18); br.append(wall_pt(side, c.z + fz * rr * math.sin(a), c.y + up * (rad - rr * math.cos(a)) - up * 0, rb))
        parts.append((resample(br, .05), rb, 6, u, .3)); u += rnd.uniform(1.0, 1.9)
    Vs, Us, Ts, sd, seam = [], [], [], [], []; off = 0
    for k, (path, R0, seg, u0, tp) in enumerate(parts):
        V, UV, T, _ = tube(path, R0, seg, seed * 1.7 + k, taper=tp, wob=.14)
        for i in range(len(path)): rr = float(np.linalg.norm(V[i * (seg + 1)] - np.array(path[i]))); UV[i * (seg + 1):(i + 1) * (seg + 1), 1] = rr
        UV[:, 0] += u0; seam.append((off, len(path), seg)); Vs.append(V); Us.append(UV); Ts += [tuple(i + off for i in t) for t in T]; sd += [seed + k] * len(V); off += len(V)
    V = np.vstack(Vs); UV = np.vstack(Us); N = normals(V, Ts)
    for (o, n, seg) in seam:
        Nr = N[o:o + n * (seg + 1)].reshape(n, seg + 1, 3); a = Nr[:, 0] + Nr[:, seg]; a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9); Nr[:, 0] = a; Nr[:, seg] = a
    name = 'vine_%d' % len(VINES)
    cols = [flesh(tuple(V[i]), tuple(N[i]), UV[i][0], sd[i], 'vine', 0.0, 0.0) for i in range(len(V))]
    R.material(name, None, kind='basic'); R.mesh(name, [tuple(p) for p in V], [tuple(p) for p in N], Ts, cols, uv=[tuple(p) for p in UV])
    VINES.append({'n': name, 'len': round(s[-1], 2), 'period': round(rnd.uniform(9, 16), 1), 'phase': round(rnd.random(), 3), 'min': round(rnd.uniform(.12, .3), 2),      # 뻗었다 움츠리는 주기(초)·어긋남·가장 움츠렸을 때의 길이 비율
                  'speed': round(rnd.choice((-1, 1)) * rnd.uniform(.35, .6), 2), 'amp': .28, 'wave': round(rnd.uniform(.7, 1.1), 2)})                                 # 부풂이 흘러가는 속도·세기·간격
for k, (side, bay, row) in enumerate(((-1, 0, 0), (1, 1, 1), (-1, 2, 1), (1, 3, 0), (-1, 4, 0), (1, 5, 1), (-1, 6, 1), (1, 7, 0), (-1, 8, 0), (1, 9, 1), (-1, 10, 1), (1, 11, 0), (-1, 12, 0), (1, 12, 1))):
    vine(side, bay, row, 40 + k * 7)

# ---- 멀리 있는 거대한 촉수: 복도와 바깥 껍질 사이의 허공을 가로지름 (붉은 구름 앞의 검은 그림자. 양 끝은 껍질 밖) ----
OUT_R = (26.0, 22.0); OUT_C = (0.0, 3.4, -L / 2); OUT_HZ = L / 2 + 22       # 바깥 껍질: 누운 타원 대롱 (반지름 x·y, 반 길이 z)
parts = []
for k in range(8):
    side = (-1, 1)[k % 2]; z0 = -L * (k + .3) / 8 + random.uniform(-2, 2); dz = random.uniform(-14, 14); top = k in (2, 5); r = random.uniform(1.3, 2.2); pts = []
    for i in range(9):
        t = i / 8; d = 31 - 25 * math.sin(math.pi * t) ** .7 + random.uniform(-.8, .8)                  # 껍질 밖(31m)에서 들어와 벽에서 6m쯤까지 다가왔다가 다시 나감
        if top: pts.append((side * (-9 + 18 * t) + 2 * math.sin(t * 5 + k), YT + d - 1, z0 + dz * t))
        else: pts.append((side * (XB + d), 3 + (10 * t - 5) * (1 if k % 4 < 2 else -1) + 3.5 * math.sin(t * 6 + k), z0 + dz * t))
    parts.append((resample(spline(pts, 16), .6), r, 12))
strand('tent_%d' % len(TENT), parts, .14, .16, 7.0, kind='far')

# ---- 바깥 껍질: 안쪽을 보는 큰 대롱. 꼭짓점 색은 검붉은 그러데이션만 (위쪽이 조금 더 붉음) — 흐르는 구름은 목업 셰이더가 덧그린다 ----
def shell():
    nr, nzs = 48, 24; V, N, C, U, T = [], [], [], [], []
    def ring(z, k):
        for j in range(nr + 1):
            a = math.tau * j / nr; x, y = OUT_R[0] * math.cos(a) * k, OUT_R[1] * math.sin(a) * k
            V.append((OUT_C[0] + x, OUT_C[1] + y, z)); N.append((-math.cos(a), -math.sin(a), 0)); U.append((z, j / nr))
            up = .5 + .5 * math.sin(a); C.append(mix((.10, .008, .018), (.50, .045, .045), up ** 1.3) if k > .5 else (.14, .012, .02))
    zs = [OUT_C[2] + OUT_HZ - 2 * OUT_HZ * i / nzs for i in range(nzs + 1)]
    ring(zs[0], .02)
    for z in zs: ring(z, 1)
    ring(zs[-1], .02)
    for i in range(nzs + 2):
        for j in range(nr):
            a = i * (nr + 1) + j; b = a + 1; c = a + nr + 1; d = c + 1
            T += [(a, d, c), (a, b, d)]
    R.material('outside', None, kind='basic'); R.mesh('outside', V, N, T, C, uv=U, nofog=True)
shell()

R.meta = {'size': [W, H, L], 'door': {'x': 0, 'z': 0, 'w': DOOR_W, 'h': DOOR_H, 'faces': '-z'},
          'exit': {'x': 0, 'z': -L, 'w': DOOR_W, 'h': DOOR_H, 'faces': '+z'},
          'walk': [-hw + .25, -L + .4, hw - .25, -.4],                   # 걸을 수 있는 범위 (x0, z0, x1, z1) — 끝의 출구 문 앞까지
          'fog': {'color': '#000000', 'near': 6, 'far': 40}, 'background': '#000000',
          'cams': [{'p': [0, 1.7, -1.2], 't': [0, 1.6, -L], 'fov': 62}],  # 1점 투시 (참고 이미지 구도)
          'windows': windows,                                            # 창 구멍 (s = 어느 쪽 벽, x = 벽 안쪽 면, z = 창 가운데, y0~y1 = 높이, w = 폭) — 목업의 '창으로 들어오는 촉수'가 고름
          'holes': holes,                                                # 천장 구멍 (x0~x1, z0~z1, y = 천장 높이)
          'vines': VINES,                                                # 안쪽 벽을 타는 덩굴 촉수: len = 줄기 길이, period·phase·min = 뻗었다 움츠리는 주기·어긋남·최소 길이 비율, speed·amp·wave = 부풂
          'tentacles': TENT,                                             # 촉수 조각: speed = 부풂이 길이 방향으로 흘러가는 속도(m/s, 부호 = 방향), amp = 부푸는 크기(m), wave = 파장(m)
          'eyes': EYES,                                                  # 눈알 조각 (중심 자리·반지름) — 소희 쪽으로 돌린다
          'outside': {'n': 'outside', 'c': list(OUT_C), 'h': [OUT_R[0], OUT_R[1], OUT_HZ], 'shape': 'tube'},   # 바깥 껍질: 중심, 반 크기 (타원 대롱의 반지름 x·y, 반 길이 z). 안개 없이 그릴 것
          'tone': {'sat': 1.05, 'vig': .5}}
R.export('sp_room_brick_corridor.js', '벽돌 복도: 폭 4m·높이 6.9m·길이 60m. 들어온 문 = (0,0,0), 복도는 -z 쪽, 출구 문 = (0,0,-60). 안개(6~40m, 검정)를 걸어야 끝없어 보임. 창밖 = 검붉은 바깥(outside, 안개 없이) + 촉수(tent_*) + 붉은 눈(eye_*)')
R.preview({'1_front': ((0, 1.7, -1.2), (0, 1.75, -L), 78), '2_game': ((1.2, 3.2, -6.8), (-.3, 1.2, -15), 66), '3_eye': ((1.2, 1.6, wz(1) + 1.7), (-2.3, 2.1, wz(1)), 66),
           '4_up': ((.9, 1.0, zc + 2.6), (.3, 7.6, zc), 66), '5_wall': ((1.6, 2.6, -17), (-2.3, 3.0, -21.5), 74), '6_exit': ((.9, 1.9, -L + 10), (0, 1.3, -L), 60),
           '7_outside': ((-13, 9, -6), (0, 3.5, -22), 70)}, fog=(6, 40), res=(960, 720))
if '--nofbx' not in ARGV: R.export_fbx('SP_Room_BrickCorridor')   # 유니티용 (Assets/_Project/Meshes/SP/Environment). 미리보기 뒤에 — 그늘 굽기가 장면을 비우므로
