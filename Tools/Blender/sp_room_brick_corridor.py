# 방 모듈 5 「벽돌 복도」 — 깨진 시뮬레이션 세상. 끝이 어둠에 묻혀 끝없어 보이는 벽돌 복도 (실제로는 63m, 끝에 출구 문).
#   흰 벽돌 벽·천장, 검정에 가까운 벽돌 바닥. 양옆 벽에는 똑같은 창 구멍이 위아래 두 줄로, 천장에는 네모 구멍이 끝없이 반복되고 그 너머는 전부 새까맣다.
# 사용: <블렌더>\blender.exe -b --factory-startup --python Tools\Blender\sp_room_brick_corridor.py -- [--preview <폴더>]
#   → Docs/SurplusPerson/models/sp_room_brick_corridor.js (SP_MODELS.brickCorridor). 아직 목업에는 안 붙임 (모듈 보관)
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sp_room_common import Room, brick_texture

W, H, L = 4.0, 6.9, 63.0          # 폭, 높이, 길이 (창 21칸·천장 구멍 14칸. 검은 안개 때문에 출발점에서는 끝이 안 보임)
BAY = 3.0                         # 창 하나가 반복되는 간격
WIN_W = 1.5
WIN_ROWS = [(.6, 2.6), (3.35, 5.35)]     # 창 두 줄 (아래 줄, 위 줄)의 높이 범위
REVEAL = .225                     # 벽 두께 (창 구멍 안쪽 면)
CBAY, HOLE = 4.5, 2.2             # 천장 구멍 간격, 한 변
DOOR_W, DOOR_H = 1.1, 2.15

R = Room('brickCorridor', '벽돌 복도')
# 질감은 게임 목업처럼 작은 픽셀 그림 (32×32, 벽돌 2×8장 = 가로 0.5m × 세로 0.6m)
R.texture('brick_white', brick_texture(32, 2, 8, (.80, .78, .74), .05, (.71, .69, .65), seed=3))
R.texture('brick_dark', brick_texture(32, 2, 8, (.11, .10, .10), .18, (.06, .055, .055), seed=5))   # 검정에 가까운 바닥 벽돌
R.material('wall', 'brick_white', tile=.55)
R.material('floor', 'brick_dark', tile=.55)
R.material('black', None, kind='basic')          # 구멍 너머 어둠
R.material('wood', None)

hw = W / 2
R.flat_y('floor', 0, -hw, hw, -L, 0)
# 옆벽: 칸마다 창 구멍이 위아래 두 줄
for side in (-1, 1):
    x = side * hw; xo = side * (hw + REVEAL)
    ys = [0] + [v for r in WIN_ROWS for v in r] + [H]
    for i in range(0, len(ys), 2): R.wall_x('wall', x, -L, 0, ys[i], ys[i + 1], shade=.86)     # 창 줄 사이의 가로 띠 (맨 아래·가운데·맨 위)
    z = 0.0
    while z > -L:
        a, b = z - (BAY - WIN_W) / 2, z - (BAY + WIN_W) / 2                                   # 창 구멍의 z 범위
        for (y0, y1) in WIN_ROWS:
            R.wall_x('wall', x, z, a, y0, y1, shade=.86); R.wall_x('wall', x, b, z - BAY, y0, y1, shade=.86)   # 창 사이 기둥
            R.wall_z('wall', a, x, xo, y0, y1, shade=.6); R.wall_z('wall', b, x, xo, y0, y1, shade=.72)       # 구멍 안쪽 옆면
            R.flat_y('wall', y0, x, xo, b, a, shade=.9); R.flat_y('wall', y1, x, xo, b, a, shade=.5)          # 구멍 턱·윗면
            R.wall_x('black', xo, b, a, y0, y1, col=(0, 0, 0))
        z -= BAY
# 천장: 칸마다 네모 구멍
hh = HOLE / 2
R.flat_y('wall', H, -hw, -hh, -L, 0, shade=.66); R.flat_y('wall', H, hh, hw, -L, 0, shade=.66)
z = 0.0
while z > -L:
    a, b = z - (CBAY - HOLE) / 2, z - (CBAY + HOLE) / 2
    R.flat_y('wall', H, -hh, hh, a, z, shade=.66); R.flat_y('wall', H, -hh, hh, z - CBAY, b, shade=.66)
    for (x0, x1) in ((-hh, -hh), (hh, hh)): R.wall_x('wall', x0, b, a, H, H + .6, shade=.5)
    R.wall_z('wall', a, -hh, hh, H, H + .6, shade=.42); R.wall_z('wall', b, -hh, hh, H, H + .6, shade=.58)
    R.flat_y('black', H + .6, -hh, hh, b, a, col=(0, 0, 0))
    z -= CBAY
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

R.meta = {'size': [W, H, L], 'door': {'x': 0, 'z': 0, 'w': DOOR_W, 'h': DOOR_H, 'faces': '-z'},
          'exit': {'x': 0, 'z': -L, 'w': DOOR_W, 'h': DOOR_H, 'faces': '+z'},
          'walk': [-hw + .25, -L + .4, hw - .25, -.4],                   # 걸을 수 있는 범위 (x0, z0, x1, z1) — 끝의 출구 문 앞까지
          'fog': {'color': '#000000', 'near': 6, 'far': 44}, 'background': '#000000',
          'cams': [{'p': [0, 1.7, -1.2], 't': [0, 1.6, -40], 'fov': 62}],  # 1점 투시 (참고 이미지 구도)
          'tone': {'sat': .85, 'vig': .5}}
R.export('sp_room_brick_corridor.js', '벽돌 복도: 폭 4m·높이 6.9m·길이 63m. 들어온 문 = (0,0,0), 복도는 -z 쪽, 출구 문 = (0,0,-63). 안개(6~44m, 검정)를 걸어야 끝없어 보임')
R.export_fbx('SP_Room_BrickCorridor')   # 유니티용 (Assets/_Project/Meshes/SP/Environment)
R.preview({'1_front': ((0, 1.7, -1.2), (0, 1.75, -40), 78), '2_game': ((1.5, 3.4, -5.5), (-.6, 1.6, -14), 70), '3_door': ((-.8, 1.9, -7), (0, 1.3, 0), 60), '4_exit': ((.9, 1.9, -53), (0, 1.3, -63), 60)},
          fog=(6, 44))
