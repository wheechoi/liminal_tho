# 「연구소」 — 데모의 마지막 장면. 소희가 인큐베이터에서 눈을 뜨는 곳.
#   16×16m·높이 7m의 철판 방. 가운데에 천장까지 닿는 거대한 컴퓨터 기둥, 둘레에 인큐베이터 8개(안에 누운 사람), 벽에 계기판,
#   위쪽에 철제 통로, 높은 곳에 희뿌연 초록빛 창, 바닥에 붉은 빛 선. 목업(SP_1-1_mockup.html)에서 코드로 만들었던 방을 옮긴 것.
#   인큐베이터 1번(문에서 가장 가까운 것)은 비어 있다 = 소희 자리. meta.wake = 그 안에 누워 올려다보는 시점.
#   밝기는 모델에 칠해 둔다 (가운데 위의 등에서 멀수록 어둡게, 기둥 밑동은 붉은 빛). 유리 뚜껑은 투명 재질 대신 둥근 살(테)만.
# 사용: <블렌더>\blender.exe -b --factory-startup --python Tools\Blender\sp_room_lab.py -- [--preview <폴더>]
#   → Docs/SurplusPerson/models/sp_room_lab.js (SP_MODELS.lab) + 유니티용 SP_Room_Lab.fbx
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sp_room_common import Room
import numpy as np
import math

W = D = 16.0; H = 7.0
X0, X1, Z0, Z1 = -W / 2, W / 2, -D, 0.0          # 들어온 쪽 벽 = z 0, 방은 -z 쪽
CX, CZ = 0.0, -D / 2                             # 기둥 자리 (방 가운데)

R = Room('lab', '연구소')
n = 32; rng = np.random.default_rng(81)
plate = np.full((n, n, 3), 1.0) * np.array([.72, .78, .75]); plate[0, :, :] *= .72; plate[:, 0, :] *= .72      # 리벳 박힌 철판
for (x, y) in ((3, 3), (28, 3), (3, 28), (28, 28)): plate[y, x, :] = (.95, 1.0, .97)
plate += (rng.random((n, n, 1)) - .5) * .06
floor = np.full((n, n, 3), 1.0) * np.array([.58, .60, .59]); floor[0, :, :] *= .62; floor[:, 0, :] *= .62
floor += (rng.random((n, n, 1)) - .5) * .08
R.texture('plate', plate); R.texture('floorplate', floor)
R.material('wall', 'plate', tile=2.0)
R.material('floor', 'floorplate', tile=1.5)
R.material('plain', None)                    # 기둥·통로·인큐베이터·계기판 (색만)
R.material('glow', None, kind='basic')       # 화면·불빛·창·붉은 선 (스스로 빛남)

# ---- 밝기를 모델에 굽기: 가운데 위 큰 등 + 구석 등 둘. 기둥 밑동 근처는 붉은 빛이 돈다 ----
LAMPS = [((CX, 6.0, CZ), 15.0, 1.0), ((X0 + 2, 4.0, Z0 + 2), 10.0, .55), ((X1 - 2, 4.0, Z1 - 2), 10.0, .55)]
_quad = R.quad
def lit_quad(mat, a, b, c, d, shade=1.0, col=(1, 1, 1)):
    if R.mats[mat]['kind'] == 'basic': return _quad(mat, a, b, c, d, shade=shade, col=col)
    p = [(a[i] + b[i] + c[i] + d[i]) / 4 for i in range(3)]
    k = .34
    for (lp, rng_, pw) in LAMPS: k += pw * .8 * max(0.0, 1 - math.dist(p, lp) / rng_) ** 1.3
    red = .22 * max(0.0, 1 - math.dist(p, (CX, .4, CZ)) / 6.5) ** 1.5
    col = (min(col[0] * min(k, 1.12) + red, 1.0), col[1] * min(k, 1.12), col[2] * min(k, 1.12))
    _quad(mat, a, b, c, d, shade=shade, col=col)
R.quad = lit_quad

STEEL, DARK, PALE, WOOD = (.40, .44, .42), (.19, .21, .20), (.85, .87, .84), (.30, .19, .13)
SCREENS = [(.62, .91, .85), (.50, .82, 1.0), (.72, 1.0, .69), (1.0, .82, .50)]
RED, GREEN, WIN = (1.0, .23, .23), (.42, 1.0, .54), (.81, .91, .84)

def xf(T):                                   # 물건 자리 (px, pz, 돌린 각) → 물건 안 좌표를 방 좌표로
    px, pz, a = T; c, s = math.cos(a), math.sin(a)
    return lambda x, y, z: (px + x * c + z * s, y, pz - x * s + z * c)
def obox(mat, T, x0, y0, z0, x1, y1, z1, col, shade=1.0):
    """돌려 놓은 상자 (T = 자리와 각). 면마다 밝기를 달리 칠함"""
    f = xf(T) if T else (lambda x, y, z: (x, y, z)); q = lambda *p: R.quad(mat, *[f(*v) for v in p[:4]], shade=shade * p[4], col=col)
    q((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), .78); q((x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0), .78)
    q((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), .5); q((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1), 1.0)
    q((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), .64); q((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), .64)
def cyl(mat, cx, cz, y0, y1, r, col, seg=16, r1=None, cap=True):
    """세운 원통 (r1을 주면 위쪽 반지름 = 원뿔대). 옆면은 방향마다 밝기를 달리"""
    r1 = r if r1 is None else r1
    pt = lambda i, rr, y: (cx + math.sin(i * 2 * math.pi / seg) * rr, y, cz + math.cos(i * 2 * math.pi / seg) * rr)
    for i in range(seg):
        R.quad(mat, pt(i, r, y0), pt(i + 1, r, y0), pt(i + 1, r1, y1), pt(i, r1, y1), shade=.72 + .28 * math.cos(i * 2 * math.pi / seg + .8), col=col)
    if cap and r1 > .01:
        for i in range(0, seg, 2): R.quad(mat, (cx, y1, cz), pt(i, r1, y1), pt(i + 1, r1, y1), pt(i + 2, r1, y1), col=col)
def panel(T, x, y, z, w, h, col):            # 물건의 -z 면(앞면)에 붙는 화면
    f = xf(T); R.quad('glow', f(x - w / 2, y - h / 2, z), f(x + w / 2, y - h / 2, z), f(x + w / 2, y + h / 2, z), f(x - w / 2, y + h / 2, z), col=col)

# ---- 방: 바닥·천장·벽 (2m 판으로 나눠 밝기가 자연스럽게 변하게) ----
ST = 2.0
for i in range(int(W / ST)):
    for j in range(int(D / ST)):
        xa, za = X0 + i * ST, Z0 + j * ST
        R.flat_y('floor', 0, xa, xa + ST, za, za + ST); R.flat_y('plain', H, xa, xa + ST, za, za + ST, col=DARK)
WIN_Y0, WIN_Y1 = 4.7, 6.5                    # 높은 창 (북쪽·서쪽 벽)
for i in range(int(W / ST)):
    a = X0 + i * ST; b = Z0 + i * ST
    for (y0, y1) in ((0, 2.35), (2.35, WIN_Y0), (WIN_Y0, WIN_Y1), (WIN_Y1, H)):
        win = y0 == WIN_Y0
        R.wall_z('glow' if win else 'wall', Z0, a, a + ST, y0, y1, col=WIN if win else (1, 1, 1))     # 북 (창)
        R.wall_x('glow' if win else 'wall', X0, b, b + ST, y0, y1, col=WIN if win else (1, 1, 1))     # 서 (창)
        R.wall_z('wall', Z1, a, a + ST, y0, y1); R.wall_x('wall', X1, b, b + ST, y0, y1)
    for (zz, ax) in ((Z0 + .03, 'z'), (X0 + .03, 'x')):                                             # 창살
        if ax == 'z': R.box('plain', a - .04, WIN_Y0, zz - .02, a + .04, WIN_Y1, zz + .02, col=DARK)
        else: R.box('plain', zz - .02, WIN_Y0, b - .04, zz + .02, WIN_Y1, b + .04, col=DARK)
R.box('plain', X0, 5.56, Z0 + .01, X1, 5.64, Z0 + .05, col=DARK); R.box('plain', X0 + .01, 5.56, Z0, X0 + .05, 5.64, Z1, col=DARK)

# ---- 바닥의 붉은 빛 선: 기둥을 둘러싼 고리 둘 + 방사선 16개 ----
for r in (3.2, 6.3):
    for i in range(48):
        a0, a1 = i * math.pi / 24, (i + 1) * math.pi / 24
        p = lambda a, rr: (CX + math.sin(a) * rr, .012, CZ + math.cos(a) * rr)
        R.quad('glow', p(a0, r - .03), p(a1, r - .03), p(a1, r + .03), p(a0, r + .03), col=RED)
for i in range(16):
    a = i * math.pi / 8; s, c = math.sin(a), math.cos(a)
    p = lambda rr, o: (CX + s * rr + c * o, .013, CZ + c * rr - s * o)
    R.quad('glow', p(3.2, -.02), p(3.2, .02), p(6.3, .02), p(6.3, -.02), col=RED)

# ---- 위쪽 철제 통로 (벽을 따라 한 바퀴, 높이 3.6) + 난간 ----
CW, CY = 1.3, 3.6
for (a0, a1, b0, b1) in ((X0, X1, Z0, Z0 + CW), (X0, X1, Z1 - CW, Z1), (X0, X0 + CW, Z0 + CW, Z1 - CW), (X1 - CW, X1, Z0 + CW, Z1 - CW)):
    nx, nz = max(1, round((a1 - a0) / ST)), max(1, round((b1 - b0) / ST))
    for i in range(nx):
        for j in range(nz):
            R.box('plain', a0 + (a1 - a0) * i / nx, CY - .08, b0 + (b1 - b0) * j / nz, a0 + (a1 - a0) * (i + 1) / nx, CY, b0 + (b1 - b0) * (j + 1) / nz, col=DARK)
x = X0 + CW
while x <= X1 - CW + .01:
    for z in (Z0 + CW, Z1 - CW): R.box('plain', x - .02, CY, z - .02, x + .02, CY + 1, z + .02, col=STEEL)
    x += .6
z = Z0 + CW
while z <= Z1 - CW + .01:
    for x in (X0 + CW, X1 - CW): R.box('plain', x - .02, CY, z - .02, x + .02, CY + 1, z + .02, col=STEEL)
    z += .6
for z in (Z0 + CW, Z1 - CW): R.box('plain', X0 + CW, CY + 1, z - .03, X1 - CW, CY + 1.05, z + .03, col=STEEL)
for x in (X0 + CW, X1 - CW): R.box('plain', x - .03, CY + 1, Z0 + CW, x + .03, CY + 1.05, Z1 - CW, col=STEEL)

# ---- 매달린 갓등 4개 ----
for (px, pz) in ((CX - 4.5, CZ - 4.5), (CX + 4.5, CZ - 4.5), (CX - 4.5, CZ + 4.5), (CX + 4.5, CZ + 4.5)):
    R.box('plain', px - .01, H - 1.2, pz - .01, px + .01, H, pz + .01, col=DARK)
    cyl('plain', px, pz, H - 1.45, H - 1.15, .38, DARK, seg=10, r1=.08)
    cyl('glow', px, pz, H - 1.47, H - 1.44, .25, (.92, .97, .93), seg=10)

# ---- 가운데 거대한 컴퓨터 기둥: 받침 + 천장까지 닿는 원통 + 띠 + 둘레의 작은 화면·불빛 + 꼭대기에서 퍼지는 굵은 케이블 ----
cyl('plain', CX, CZ, 0, .5, 2.1, DARK, seg=24); cyl('plain', CX, CZ, .5, .7, 1.8, STEEL, seg=24)
for (y0, y1) in ((.7, 2.2), (2.2, 3.8), (3.8, 5.4), (5.4, H)): cyl('plain', CX, CZ, y0, y1, 1.45, (.24, .27, .26), seg=20, cap=False)
for y in (1.2, 2.9, 4.6, 6.2): cyl('plain', CX, CZ, y - .07, y + .07, 1.53, STEEL, seg=20)
for i in range(14):
    a = i * math.pi * 2 / 14
    for r in range(6):
        y = 1.45 + r * .75 + (i % 2) * .2
        if y > H - .6: continue
        T = (CX + math.sin(a) * 1.47, CZ + math.cos(a) * 1.47, a + math.pi)        # 화면이 바깥을 보게
        panel(T, 0, y, 0, .32, .22, SCREENS[(i + r) % 4])
        if (i + r) % 3 == 0: panel(T, -.2, y - .18, 0, .07, .07, RED if r % 2 else GREEN)
for i in range(10):
    a = i * math.pi / 5; s, c = math.sin(a), math.cos(a); e = 5 + i % 3
    p0, p1, p2 = (CX + s * 1.2, H - .3, CZ + c * 1.2), (CX + s * 3, H - 1.6 - (i % 3) * .4, CZ + c * 3), (CX + s * e, H, CZ + c * e)
    R.beam('plain', p0, p1, .13, .13, col=DARK); R.beam('plain', p1, p2, .13, .13, col=DARK)

# ---- 인큐베이터 8개: 기둥을 둘러 방사형 (머리 = 기둥 쪽). 받침 + 욕조 + 둥근 뚜껑 살 + 누운 사람 + 머리맡 계기 + 기둥으로 가는 케이블 ----
PODS = []
for i in range(8):
    a = i * math.pi / 4 + math.pi / 8; px, pz = CX + math.sin(a) * 4.7, CZ + math.cos(a) * 4.7
    T = (px, pz, a); f = xf(T); PODS.append((px, pz, a))
    obox('plain', T, -.45, 0, -1.1, .45, .45, 1.1, DARK)
    for (x0, x1, z0, z1) in ((-.48, -.40, -1.15, 1.15), (.40, .48, -1.15, 1.15), (-.40, .40, -1.15, -1.05), (-.40, .40, 1.05, 1.15)):   # 욕조 벽 (안이 비어 보이게 네 면 따로)
        obox('plain', T, x0, .45, z0, x1, .85, z1, PALE)
    obox('plain', T, -.40, .45, -1.05, .40, .55, 1.05, (.93, .95, .93))                                                               # 안쪽 바닥
    if i != 0:                                                                                                                         # 누운 사람 (1번은 비어 있음 = 소희 자리)
        obox('plain', T, -.11, .56, -.88, .11, .78, -.64, (.79, .72, .66)); obox('plain', T, -.2, .55, -.6, .2, .72, .5, (.18, .23, .29))
        obox('plain', T, -.16, .55, .5, .16, .68, .95, (.18, .23, .29))
    for zz in (-1.0, -.5, 0, .5, 1.0):                                                                                                 # 뚜껑: 반원 살 5개 + 위 등뼈
        for k in range(6):
            t0, t1 = k * math.pi / 6, (k + 1) * math.pi / 6
            R.beam('plain', f(math.cos(t0) * .48, .85 + math.sin(t0) * .48, zz), f(math.cos(t1) * .48, .85 + math.sin(t1) * .48, zz), .04, .03, col=STEEL)
    R.beam('plain', f(0, 1.33, -1.0), f(0, 1.33, 1.0), .04, .03, col=STEEL)
    obox('plain', T, -.5, .85, -1.2, .5, 1.0, -1.12, STEEL); obox('plain', T, -.5, .85, 1.12, .5, 1.0, 1.2, STEEL)
    obox('plain', T, -.3, .45, -1.45, .3, 1.35, -1.2, DARK); panel(T, 0, 1.1, -1.455, .42, .3, SCREENS[2 if i % 2 else 0])                # 머리맡 계기 + 화면
    R.beam('plain', f(0, .3, -1.45), f(.2, .06, -2.0), .1, .1, col=DARK); R.beam('plain', f(.2, .06, -2.0), f(0, .06, -2.6), .1, .1, col=DARK)

# ---- 벽 쪽 계기판 4개 (화면·눈금판·작은 불빛) + 의자 3개 ----
for (x, z, ry) in ((X0 + .45, CZ - 3, math.pi / 2), (X0 + .45, CZ + 3, math.pi / 2), (X1 - .45, CZ - 3, -math.pi / 2), (CX - 3.5, Z0 + .45, 0)):
    T = (x, z, ry + math.pi)                                                              # 앞면(-z)이 방 안쪽을 보게
    obox('plain', T, -1.2, 0, -.35, 1.2, 1.0, .35, STEEL); obox('plain', T, -1.2, 1.0, .15, 1.2, 2.2, .35, STEEL)
    for i in range(4):
        panel(T, -.85 + i * .57, 1.65, .14, .42, .3, SCREENS[i % 3]); panel(T, -.85 + i * .57, 1.2, .14, .16, .16, (.91, .89, .85))
    for i in range(10): obox('glow', T, -1.02 + i * .22, 1.0, -.24, -.98 + i * .22, 1.04, -.2, GREEN if i % 3 else RED)
for (k, x, z) in ((1, X0 + 1.6, CZ - 2.6), (2, X0 + 1.7, CZ + 3.4), (3, X1 - 1.5, CZ - 2.2)):
    T = (x, z, k * 1.3)
    obox('plain', T, -.25, .45, -.25, .25, .52, .25, WOOD); obox('plain', T, -.25, .52, .18, .25, 1.05, .25, WOOD)
    obox('plain', T, -.03, 0, -.03, .03, .45, .03, DARK); cyl('plain', x, z, 0, .04, .28, DARK, seg=10)

# 소희 자리(인큐베이터 1번)에 누워 올려다보는 시점: 머리 자리에서 기둥 꼭대기 쪽으로
px, pz, a = PODS[0]; f = xf(PODS[0]); eye = f(0, .95, -.45); look = (CX + .3, 6.2, CZ + .6)
R.meta = {'size': [W, H, D], 'walk': [X0 + .6, Z0 + .6, X1 - .6, Z1 - .6],
          'solids': [[CX - 2.1, CZ - 2.1, CX + 2.1, CZ + 2.1]] + [[p[0] - 1.1, p[1] - 1.1, p[0] + 1.1, p[1] + 1.1] for p in PODS],
          'wake': {'p': [round(v, 3) for v in eye], 't': list(look), 'fov': 72},
          'fog': {'color': '#000000', 'near': 60, 'far': 120}, 'background': '#000000',
          'cams': [{'p': [X1 - 2.1, 5.6, Z1 - 2.1], 't': [CX - 1.5, .4, CZ - 1.5], 'fov': 66}],          # 철제 통로 안쪽 위에서 내려다봄
          'tone': {'sat': .6}}
R.export('sp_room_lab.js', '연구소: 16×16m·높이 7m. 들어온 쪽 벽 = z 0, 방은 -z 쪽, 기둥 = (0, -8). meta.wake = 빈 인큐베이터에 누워 올려다보는 시점 (데모의 끝)')
R.export_fbx('SP_Room_Lab', floor=.5)   # 유니티용 (Assets/_Project/Meshes/SP/Environment)
R.preview({'1_top': ((X1 - 2.1, 5.6, Z1 - 2.1), (CX - 1.5, .4, CZ - 1.5), 66), '2_wake': (eye, look, 72), '3_floor': ((5.5, 1.6, -1.5), (CX, 1.6, CZ), 70), '4_pod': ((px + 1.6, 1.9, pz + 1.8), (px, .7, pz), 55)},
          fog=(60, 120))
