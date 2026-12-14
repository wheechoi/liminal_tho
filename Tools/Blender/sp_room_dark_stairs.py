# 방 모듈 2 「어둠 속 계단」 — 깨진 시뮬레이션 세상. 새까만 허공에 녹슨 철계단만 덩그러니 떠 있다.
#   아래로는 어둠 속까지 이어져 끝없어 보인다. 문은 없다 — 맨 아래 층계참에 나타나서 8층을 오르면,
#   계단이 허공에서 뚝 끊겨 있다. 끊긴 끝을 넘어가면 아래로 떨어진다 (→ 떨어지며 다음 방으로).
# 사용: <블렌더>\blender.exe -b --factory-startup --python Tools\Blender\sp_room_dark_stairs.py -- [--preview <폴더>]
#   → Docs/SurplusPerson/models/sp_room_dark_stairs.js (SP_MODELS.darkStairs). 아직 목업에는 안 붙임 (모듈 보관)
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sp_room_common import Room
import numpy as np

HW = .8                                   # 계단 폭의 절반
STEPS, RISE, RUN = 16, .18, .28            # 한 층: 16단
FR, FZ = STEPS * RISE, STEPS * RUN         # 한 층의 높이 2.88m, 길이 4.48m
LAND0, LAND = 3.0, 1.5                     # 첫 층계참(문 앞) 길이, 층 사이 층계참 길이
N, EXTRA = 8, 4                            # 오를 수 있는 층 수, 위·아래로 더 이어지는 장식 층 수
RAIL = 1.0                                 # 난간 높이

R = Room('darkStairs', '어둠 속 계단')
rng = np.random.default_rng(7)
def metal(base, rust, rate):               # 녹슨 철판 (32×32 픽셀 그림): 푸르스름한 쇠에 녹 얼룩
    n = 32; blot = rng.random((8, 8)).repeat(4, 0).repeat(4, 1); fine = rng.random((n, n))
    rgb = np.array(base)[None, None, :] * (.86 + .28 * fine)[..., None]
    return np.where(((blot + fine * .5) > (1.5 - rate * 1.5))[..., None], np.array(rust)[None, None, :] * (.8 + .4 * fine)[..., None], rgb)
grate = metal((.36, .48, .70), (.34, .22, .16), .14)
grate[::4, :, :] *= 1.35; grate[:, ::8, :] *= 1.25                              # 발판의 격자 줄
R.texture('metal', metal((.78, .88, 1.0), (.52, .34, .24), .16))
R.texture('grate', grate)
R.material('rail', 'metal', tile=.5)       # 난간·옆판
R.material('tread', 'grate', tile=.5)      # 발판·층계참
R.material('wood', None)

def rail_run(p0, p1, posts):
    """난간 한 구간 (양쪽): 손잡이 + 가운데 가로대 + 기둥 posts개"""
    for sx in (-1, 1):
        a = (sx * (HW + .02), p0[1], p0[2]); b = (sx * (HW + .02), p1[1], p1[2])
        up = lambda q, h: (q[0], q[1] + h, q[2])
        R.beam('rail', up(a, RAIL), up(b, RAIL), .05, .05); R.beam('rail', up(a, RAIL * .52), up(b, RAIL * .52), .035, .035, shade=.85)
        for i in range(posts):
            t = i / max(1, posts - 1); q = tuple(a[j] + (b[j] - a[j]) * t for j in range(3))
            R.box('rail', q[0] - .022, q[1], q[2] - .022, q[0] + .022, q[1] + RAIL, q[2] + .022, shade=.9)

def landing(z0, z1, y):                    # 층계참: z0(가까운 쪽) → z1(먼 쪽, 더 작은 z)
    R.box('tread', -HW, y - .05, z1, HW, y, z0)
    for sx in (-1, 1): R.box('rail', sx * HW - .03, y - .2, z1, sx * HW + .03, y, z0, shade=.8)
    rail_run((0, y, z0), (0, y, z1), 2 if z0 - z1 < 2 else 3)

def flight(z0, y0):                        # 한 층: (z0, y0)에서 -z 쪽으로 올라감
    for i in range(STEPS):
        R.box('tread', -HW, y0 + (i + 1) * RISE - .035, z0 - (i + 1) * RUN, HW, y0 + (i + 1) * RISE, z0 - i * RUN + .02)
    for sx in (-1, 1): R.beam('rail', (sx * (HW + .02), y0 - .06, z0), (sx * (HW + .02), y0 + FR - .06, z0 - FZ), .05, .26, shade=.85)   # 옆판
    rail_run((0, y0, z0), (0, y0 + FR, z0 - FZ), 5)

# 걸을 수 있는 부분: 첫 층계참 → 8층
height = [[0, 0], [-LAND0, 0]]
landing(0, -LAND0, 0)
z, y = -LAND0, 0.0
for k in range(N):                         # N층 위에서 계단이 뚝 끊김 (그 위로는 아무것도 없음)
    flight(z, y); z -= FZ; y += FR; landing(z, z - LAND, y)
    height += [[round(z, 3), round(y, 3)], [round(z - LAND, 3), round(y, 3)]]
    if k == N - 1: exit_z, exit_y = z - LAND, y
    z -= LAND
# 아래로 이어지는 장식 (들어온 문 뒤, +z 쪽으로 내려감)
z, y = 0.0, 0.0
for k in range(EXTRA):
    flight(z + FZ, y - FR); z += FZ; y -= FR; landing(z + LAND, z, y); z += LAND


R.meta = {'size': [HW * 2, 3.0, -exit_z], 'spawn': [0, 0, -1.5],            # 문 없음: 맨 아래 층계참에 나타남
          'fall': {'z': exit_z, 'y': exit_y},                               # 끊긴 끝: 이 z를 넘어가면 아래로 떨어짐 (→ 다음 방으로 넘기는 지점)
          'walk': [-HW + .22, exit_z - 1.0, HW - .22, -.3], 'height': height, 'slope': FR / (FZ + LAND),
          'fog': {'color': '#000000', 'near': 4, 'far': 24}, 'background': '#000000',
          'follow': {'p': [3.4, 2.0, 4.6], 't': [0, 1.5, -2.2], 'fov': 58},      # 계단 밖 허공에서 소희를 따라가는 구도
          'cams': [{'p': [2.9, 1.3, 1.6], 't': [-.3, 4.2, -9], 'fov': 62}],        # 층계참에서 올려다본 구도 (참고 이미지)
          'tone': {'sat': 1.0, 'vig': .6, 'ink': .3}}   # 가는 난간이 잉크선에 묻히지 않게 잉크를 약하게
R.export('sp_room_dark_stairs.js', '어둠 속 계단: 폭 1.6m 철계단, 8층(높이 23m·길이 48m)을 오름. 문 없음: (0,0,-1.5)에 나타나고, 계단은 -z 쪽으로 올라가다 뚝 끊김 → 끝을 넘으면 떨어짐(meta.fall). 검은 안개(4~24m)')
R.export_fbx('SP_Room_DarkStairs', floor=.62)   # 유니티용 (Assets/_Project/Meshes/SP/Environment)
R.preview({'1_up': ((2.9, 1.3, 1.6), (-.3, 4.2, -9), 62), '2_follow': ((3.4, 8.0, -12), (0, 7.3, -18.8), 58), '3_exit': ((2.2, exit_y + 1.6, exit_z + 5), (0, exit_y + 1.2, exit_z), 60)},
          fog=(4, 24), res=(960, 720))
