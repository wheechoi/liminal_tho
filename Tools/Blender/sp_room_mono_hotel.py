# 방 모듈 1 「흑백 호텔 복도」 — 깨진 시뮬레이션 세상. 색이 빠진 호텔 복도에서 떼인 장기(심장·눈·간)를 되찾아 나간다.
#   양옆으로 똑같은 객실 문이 늘어서 있고, 천장 등 아래만 밝고 그 사이는 어둡다. 무늬 카펫, 벽의 액자.
#   문 10쌍 중 3개만 열려 있고, 그 객실마다 색이 남은 장기가 하나씩 있다. 괴물을 피해 숨는 곳 = 캐비닛·옷장 (복도 2개, 객실마다 1개).
#   나가는 문 옆 탁자에 흰 접시 셋 — 장기는 한 번에 하나만 들 수 있고, 접시에 올려놓아야 다음 것을 주울 수 있다 (셋을 다 올리면 문이 열림. 2026-12-31 사용자 요청)
#   흑백은 모델이 아니라 화면 톤(meta.tone: 채도 0, 회색 4단계, 약한 점묘·입자)으로 낸다. keep = 1이면 아주 진한 색(장기)만 색이 남는다.
# 사용: <블렌더>\blender.exe -b --factory-startup --python Tools\Blender\sp_room_mono_hotel.py -- [--preview <폴더>]
#   → Docs/SurplusPerson/models/sp_room_mono_hotel.js (SP_MODELS.monoHotel). 아직 목업에는 안 붙임 (모듈 보관)
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sp_room_common import Room
import sp_furniture as F
import numpy as np
import math, random, sp_organs
from mathutils import Vector

W, H = 4.5, 2.7                   # 2026-12-31 사용자 요청: 복도 폭 3.2 → 4.5 (1.4배), 객실 깊이 4.2 → 5.5 (1.3배). 괴물이 다니고 그 옆으로 비켜 갈 자리
BAY, NB = 5.0, 8                  # 객실 한 칸 길이, 칸 수 (2026-12-31 사용자 요청: 10칸 50m → 5칸 25m → 다시 1.5배 남짓 = 8칸 40m)
L = BAY * NB                      # 40m
ALC_W, ALC_D, ALC_H = 1.5, .35, 2.3   # 객실 문이 들어앉은 벽감 (폭·깊이·높이)
hw = W / 2
RM_D, RM_W, RM_H, WT = 5.5, 4.6, 2.5, .12       # 객실: 깊이(x)·폭(z)·높이, 벽 두께
DOOR_HW = .69                     # 열린 객실 문구멍의 반 폭 (2026-12-31 사용자 요청: 0.46 → 1.5배. 닫힌 객실은 0.46 그대로)
# 들어갈 수 있는 객실 (칸 번호, 어느 쪽 벽) → 그 방의 장기 ('' = 장기 없는 빈 객실). 2026-12-31 사용자 요청: 셋 → 일곱. 나머지 셋은 잠긴 문
OPEN = {(0, 1): '', (1, -1): 'heart', (2, 1): '', (3, -1): '', (4, 1): 'eye', (5, -1): '', (7, -1): 'liver', (5, 1): 'key'}
# 열쇠 두 단계 (2026-12-31 사용자 요청): 열려 있는 객실의 서랍에서 '객실 열쇠'를 찾고 → 그 열쇠로 잠겨 있던 객실 하나('key' = 8호실)를 열어 → 그 방 서랍에서 '복도 문 열쇠'를 찾는다.
#   자리 (레벨 디자인 — 두 방이 붙어 있으면 어색하다는 사용자 지적): 열쇠 찾기는 출구(복도 끝)에서 시작하므로
#   · 객실 열쇠 = 1호실(입구 바로 옆, 출구에서 가장 먼 방) → 서랍을 뒤지며 복도 전체를 거슬러 올라가게 됨
#   · 8호실 = 6번째 칸 오른쪽(복도 구역 3, 눈이 있던 5호실의 옆방) → 1호실에서 구역 둘(25m)을 다시 내려와야 하고, 복도 문 열쇠를 얻은 뒤에도 출구까지 구역 하나(12m)가 남는다
ROOM_NO = {(0, 1): 1, (1, -1): 2, (2, 1): 3, (3, -1): 4, (4, 1): 5, (5, -1): 6, (7, -1): 7, (5, 1): 8}   # 방 번호 (구역 이름 '객실 N'). 8 = 나중에 열리는 방
KEY_IN = {1: 'room', 8: 'exit'}   # 서랍에 든 열쇠: 방 번호 → 'room' 객실 열쇠 / 'exit' 복도 문 열쇠 (나머지 서랍은 비어 있음)
ROOM_KO = {'heart': '심장 방', 'eye': '눈 방', 'liver': '간 방'}
# 카메라 (2026-12-31 사용자가 목업에서 잡은 구도를 확정. 방 모듈 좌표 = 목업 좌표에서 x-120, z+1)
#   객실: 방 번호 순서. 방 안쪽 구석 높은 데서 문 쪽을 돌아본다 (2번 방만 반대쪽 구석)
ROOM_CAMS = [{'p': [8.06, 2.13, -4.51], 't': [5.47, -.97, -1.58], 'fov': 76}, {'p': [-7.99, 2.13, -5.37], 't': [-5.45, -1.05, -8.27], 'fov': 76},
             {'p': [7.89, 2.39, -14.54], 't': [5.65, -1.05, -11.7], 'fov': 76}, {'p': [-8.05, 2.3, -19.54], 't': [-4.87, -.98, -17.51], 'fov': 76},
             {'p': [7.81, 2.05, -24.68], 't': [5.58, -.96, -21.37], 'fov': 76}, {'p': [-8.01, 2.01, -29.53], 't': [-5.02, -1.1, -27.0], 'fov': 76},
             {'p': [-7.87, 2.3, -39.74], 't': [-5.08, -.96, -37.18], 'fov': 76}]
#   복도: 10m 구역마다 (목업·유니티가 meta.corCams[i]를 씀. 없는 구역은 전처럼 계산)
COR_CAMS = [{'p': [.17, 2.3, -.29], 't': [.05, .29, -4.86], 'fov': 92}, {'p': [.08, 2.3, -9.58], 't': [.02, .95, -14.4], 'fov': 77},
            {'p': [-.01, 2.47, -19.01], 't': [.02, .61, -23.66], 'fov': 68}, {'p': [-.01, 2.3, -27.52], 't': [-.18, 1.48, -32.45], 'fov': 68}]
DOORS = []                        # 객실 문 전부 (목업·유니티에서 [E] 문 열기): kind = 'heart'|'eye'|'liver'|'' (들어갈 수 있음) / 'key' (객실 열쇠가 있어야 열림) / None (잠김)
def box_arrays(boxes):
    """각진 상자들 [(x0,y0,z0,x1,y1,z1,색)] → 꼭짓점·법선·세모·색"""
    V, N, T, C = [], [], [], []
    for (x0, y0, z0, x1, y1, z1, col) in boxes:
        x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
        for n, q in (((1, 0, 0), [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]), ((-1, 0, 0), [(x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (x0, y0, z0)]),
                     ((0, 1, 0), [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)]), ((0, -1, 0), [(x0, y0, z1), (x0, y0, z0), (x1, y0, z0), (x1, y0, z1)]),
                     ((0, 0, 1), [(x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (x0, y0, z1)]), ((0, 0, -1), [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)])):
            b = len(V); V += q; N += [n] * 4; C += [col] * 4; T += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    return V, N, T, C
def door_leaves(i, s, xo, zc, dh, g):
    """들어갈 수 있는 객실의 문 한 짝 (2026-12-31 사용자 요청: 양문 → 한 짝. 문구멍 폭 그대로 넓은 문) — 닫힌 채로 만든다 (기준점 = 경첩, 문구멍의 -z 쪽). 목업·유니티가 경첩을 축으로 방 안쪽으로 90° 돌려 연다 (rot = 돌릴 각도, 라디안)"""
    names, rots = [], []
    for k in (-1,):
        hz = zc + k * dh; dw = dh * 2; w = (.86 * g, .85 * g, .82 * g); pn = (.72 * g, .71 * g, .68 * g); gr = (.40 * g, .39 * g, .38 * g); dk = (.2 * g, .2 * g, .2 * g)
        boxes = [(-s * .05, 0, 0, 0, 2.06, -k * (dw - .004), w)]                                             # 문짝은 방 쪽 벽면(xo = 경첩)에 붙어 닫힘 → 180° 돌면 방 안쪽 벽에 납작하게 붙는다
        # 2026-12-31 사용자 지적: 문이 무늬 없는 흰 판으로 보였다 — 이 문짝은 스스로 빛나는 재질(돌려 열어도 밝기가 안 변하게)이라 그늘이 안 지는데, 문짝·판 색이 둘 다 흰색으로 넘쳐 구별이 안 됐다.
        #   → 밝기를 낮추고, 판 둘레에 어두운 홈을 두르고, 판은 한 단계 어둡게. 열면 안쪽 면이 보이므로 앞뒤 양쪽에 다 넣는다
        for (xf, d) in ((-s * .05, -s), (0, s)):
            for (y0, y1) in ((.2, .95), (1.1, 1.88)):
                boxes += [(xf, y0 - .035, -k * .085, xf + d * .005, y1 + .035, -k * (dw - .085), gr), (xf, y0, -k * .12, xf + d * .012, y1, -k * (dw - .12), pn)]
        boxes += [(-s * .1, .97, -k * (dw - .14), s * .05, 1.03, -k * (dw - .08), dk)]                           # 손잡이 (앞뒤로 튀어나옴)
        V, N, T, C = box_arrays(boxes); name = 'hdoor_%d%s%s' % (i, 'L' if s < 0 else 'R', 'a' if k < 0 else 'b')
        R.material(name, None, kind='basic'); R.mesh(name, [(x + xo, y, z + hz) for (x, y, z) in V], N, T, C, pivot=(xo, 0, hz)); names.append(name); rots.append(round(-s * k * math.pi, 4))   # 180°: 활짝 열려 방 안쪽 벽에 붙음 (90°만 열면 방 카메라 앞을 가림)
    return names, rots
HALL_CABS = [(7, -1, 1.1)]                           # 복도 캐비닛 (칸 번호, 어느 쪽 벽, 칸 경계에서 입구 쪽으로 비킨 거리) — 칸 사이 벽에 붙음.
#   2026-12-31 사용자 요청: 오른쪽 벽 → 왼쪽 벽. 복도 카메라가 오른쪽 벽 가까이(x = 1.35)에 있어, 오른쪽 벽에 두면 튀어나온 캐비닛이 그 뒤의 객실 문을 가렸다.
#   왼쪽 벽에서도 앞 객실 문 바로 다음(다음 문에서 가장 먼 자리)에 두고, 그 칸의 액자는 맞은편 벽으로 보낸다 (캐비닛에 가리므로)

R = Room('monoHotel', '흑백 호텔 복도')
n = 32; Y, X = np.mgrid[0:n, 0:n]; rng = np.random.default_rng(4)
wall = np.full((n, n, 3), .80); wall[:, ::8, :] = .72; wall += (rng.random((n, n, 1)) - .5) * .05              # 옅은 세로 줄무늬 벽지
d = np.abs((X % 16) - 8) + np.abs((Y % 16) - 8)                                                              # 카펫: 어두운 바탕에 마름모 무늬
carpet = np.where((d == 5) | (d < 2), .62, np.where(((X + Y) % 8 == 0), .30, .17))[..., None].repeat(3, 2) + (rng.random((n, n, 1)) - .5) * .06
R.texture('wallpaper', wall); R.texture('carpet', carpet)
R.material('wall', 'wallpaper', tile=1.0)
R.material('floor', 'carpet', tile=1.0)
R.material('plain', None)                    # 천장·몰딩·문·액자·가구 (색만)
R.material('light', None, kind='basic')      # 천장 등 (스스로 빛남)
R.material('wood', None)
for k in ('heart', 'eye', 'liver'): R.material('item_' + k, None, kind='basic')   # 장기: 하나씩 따로 (주우면 숨길 수 있게), 색이 남는 유일한 것

def glow(z):                                  # 천장 등(칸 가운데)에서 멀수록 어둡게 — 밝기를 모델에 구움
    zc = -(int(-z // BAY) * BAY + BAY / 2)
    return .30 + .70 * max(0.0, 1 - abs(z - zc) / 2.6) ** 1.3
def segs(z0, z1, step=.5):                    # z0 → z1 (작아지는 쪽)을 step 길이로 나눔
    out = []; z = z0
    while z - 1e-6 > z1: out.append((z, max(z - step, z1))); z -= step
    return out
def bx(mat, xa, y0, z0, xb, y1, z1, **k): R.box(mat, min(xa, xb), y0, min(z0, z1), max(xa, xb), y1, max(z0, z1), **k)   # 좌표 순서 신경 안 쓰는 상자

def cabinet(x, z, s, along='z', shade=1.0):
    """숨을 수 있는 캐비닛 (폭 1.0·깊이 .55·높이 1.95). (x, z) = 벽에 붙는 뒷면 가운데, s = 방 안쪽을 향하는 방향(±1), along = 폭이 놓이는 축"""
    body, line, knob = (.50, .49, .47), (.24, .23, .22), (.86, .85, .8)
    if along == 'z':
        R.rb('plain', x, 0, z - .5, x + s * .55, 1.95, z + .5, .025, col=body, shade=shade)
        bx('plain', x + s * .55, .08, z - .012, x + s * .562, 1.9, z + .012, col=line, shade=shade)                    # 두 문짝 사이 틈
        for dz in (-.09, .09): R.rb('plain', x + s * .55, .9, z + dz - .014, x + s * .585, 1.08, z + dz + .014, .012, col=knob, shade=shade)
        for yy in (1.55, 1.63, 1.71): bx('plain', x + s * .55, yy, z - .4, x + s * .558, yy + .03, z + .4, col=line, shade=shade)   # 통풍구 (숨어서 내다보는 틈)
    else:
        R.rb('plain', x - .5, 0, z, x + .5, 1.95, z + s * .55, .025, col=body, shade=shade)
        bx('plain', x - .012, .08, z + s * .55, x + .012, 1.9, z + s * .562, col=line, shade=shade)
        for dx in (-.09, .09): R.rb('plain', x + dx - .014, .9, z + s * .55, x + dx + .014, 1.08, z + s * .585, .012, col=knob, shade=shade)
        for yy in (1.55, 1.63, 1.71): bx('plain', x - .4, yy, z + s * .55, x + .4, yy + .03, z + s * .558, col=line, shade=shade)

def drawer(n, x, z, s, shade):
    """문 근처 서랍장 (폭 .9·깊이 .45·높이 .8). (x, z) = 벽에 붙는 뒷면 가운데, s = 방 안쪽을 향하는 방향(z, ±1).
    맨 위 서랍은 따로 떼어 낸 조각 hdraw_<n> (기준점 = 앞판 가운데 밑) — 목업·유니티가 [E] 서랍 열기에서 앞으로 미끄러뜨린다. → 조각 이름"""
    body, top, front, knob = (.36, .35, .34), (.29, .28, .27), (.47, .46, .44), (.82, .81, .76)
    R.rb('plain', x - .45, 0, z, x + .45, .8, z + s * .45, .02, col=body, shade=shade)
    R.rb('plain', x - .47, .8, z, x + .47, .83, z + s * .47, .008, col=top, shade=shade)                                  # 상판
    for (y0, y1) in ((.06, .28), (.3, .52)):                                                                             # 아래 서랍 둘 (붙박이)
        bx('plain', x - .41, y0, z + s * .45, x + .41, y1, z + s * .462, col=front, shade=shade)
        R.rb('plain', x - .08, (y0 + y1) / 2 - .012, z + s * .462, x + .08, (y0 + y1) / 2 + .012, z + s * .485, .008, col=knob, shade=shade)
    g = shade; c = lambda k, m=1.0: tuple(v * g * m for v in k); zf = z + s * .45; name = 'hdraw_%d' % n
    boxes = [(-.41, .54, 0, .41, .76, s * .014, c(front)), (-.08, .638, s * .014, .08, .662, s * .04, c(knob)),            # 앞판 + 손잡이
             (-.39, .56, -s * .36, .39, .74, 0, c(body, .8)), (-.37, .7405, -s * .34, .37, .7415, -s * .02, c((.07, .07, .07), 1 / max(g, .01)))]   # 서랍 통 + 어두운 속 (빈 서랍)
    V, N, T, C = box_arrays(boxes); R.material(name, None, kind='basic')
    R.mesh(name, [(vx + x, vy, vz + zf) for (vx, vy, vz) in V], N, T, C, pivot=(x, 0, zf))
    return name

def door_leaf(xa, xb, z0, z1, h, sx, g):
    """객실 문짝 (x가 일정한 판): 굴린 문짝 + 도드라진 판 둘 + 둥근 손잡이. xa = 손잡이·판이 붙는 면, xb = 반대 면, sx = xa 면이 향하는 방향"""
    white = (.95, .94, .90)
    R.rb('plain', xa, 0, z0, xb, h, z1, .01, col=white, shade=g)
    for (y0, y1) in ((.2, .95), (1.1, h - .18)): R.rb('plain', xa - sx * .004, y0, z0 + .12, xa + sx * .012, y1, z1 - .12, .012, col=white, shade=g * .93)
    kz = z0 + .1
    R.shape('plain', F.ball(.03, .03, 6, 10), (xa + sx * .05, 1.0, kz), col=(.2, .2, .2), shade=g, sharp=80)
    R.rb('plain', xa, .985, kz - .012, xa + sx * .04, 1.015, kz + .012, .01, col=(.2, .2, .2), shade=g)

def organ(kind, x, y, z, yaw):
    """색이 남은 장기 (블렌더로 만든 덩어리 모델, sp_organs.py). (x, y, z) = 놓인 자리의 바닥 가운데, yaw = 앞면이 향하는 방향"""
    v, n, t, c = sp_organs.BUILD[kind](); cs, sn = math.cos(yaw), math.sin(yaw)
    rot = lambda p: (p[0] * cs + p[2] * sn, p[1], -p[0] * sn + p[2] * cs)
    R.mesh('item_' + kind, [tuple(q + o for q, o in zip(rot(p), (x, y, z))) for p in v], [rot(p) for p in n], t, c)

for (a, b) in segs(0, -L):                    # 바닥·천장
    g = glow((a + b) / 2)
    R.flat_y('floor', 0, -hw, hw, b, a, shade=g); R.flat_y('plain', H, -hw, hw, b, a, shade=g * .8, col=(.74, .73, .70))
walks, zones, items, hides, solids, drawers = [[-hw + .25, -L + .4, hw - .25, -.4]], [], [], [], [], []
for i in range(NB):
    z0 = -i * BAY; zc = z0 - BAY / 2; a, b = zc + ALC_W / 2, zc - ALC_W / 2
    R.rb('plain', -.3, H - .06, zc - .3, .3, H, zc + .3, .02, col=(.5, .5, .48))                           # 천장 등 틀
    R.flat_y('light', H - .06, -.24, .24, zc - .24, zc + .24, col=(1, 1, .96))
    for s in (-1, 1):
        x = s * hw; xo = s * (hw + ALC_D)
        for (p, q) in segs(z0, a) + segs(b, z0 - BAY):                                                   # 벽감 사이의 벽 + 걸레받이·천장 몰딩
            g = glow((p + q) / 2)
            R.wall_x('wall', x, q, p, 0, H, shade=g * .9)
            bx('plain', x, 0, q, x - s * .03, .12, p, col=(.42, .40, .38), shade=g)
            bx('plain', x, H - .08, q, x - s * .04, H, p, col=(.66, .65, .62), shade=g)
        g = glow(zc)
        R.wall_x('wall', x, b, a, ALC_H, H, shade=g * .9)                                                # 벽감 위 벽
        R.wall_z('wall', a, min(x, xo), max(x, xo), 0, ALC_H, shade=g * .62); R.wall_z('wall', b, min(x, xo), max(x, xo), 0, ALC_H, shade=g * .74)
        R.flat_y('plain', ALC_H, min(x, xo), max(x, xo), b, a, shade=g * .5, col=(.7, .7, .68))
        kind = OPEN.get((i, s)); dh, fw = (DOOR_HW, .06) if kind is not None else (.46, .08)   # 문구멍 반 폭·문틀 두께 (열린 객실은 넓힘)
        for (zz0, zz1) in ((zc - dh - fw, zc - dh), (zc + dh, zc + dh + fw)):                                   # 문틀
            bx('plain', xo - s * .07, 0, zz0, xo, 2.16, zz1, col=(.36, .34, .33), shade=g)
        bx('plain', xo - s * .07, 2.08, zc - dh - fw, xo, 2.16, zc + dh + fw, col=(.36, .34, .33), shade=g)
        bx('plain', x - s * .015, 1.45, a + .16, x, 1.62, a + .4, col=(.94, .93, .88), shade=g)          # 객실 번호판
        if kind is None:                                                                                # 잠긴 객실: 벽감 안쪽 벽 + 흰 문 + 손잡이
            DOORS.append({'x': round(s * (hw - .35), 2), 'z': round(zc, 2), 'kind': None})
            R.wall_x('wall', xo, b, a, 0, ALC_H, shade=g * .8)
            door_leaf(xo - s * .05, xo, zc - .46, zc + .46, 2.08, -s, g * 1.2)
            continue
        # ---- 열린 객실: 문구멍 + 안으로 열린 문 + 방 (침대·협탁·옷장) + 장기 ----
        xi, xf = xo + s * WT, xo + s * (WT + RM_D); za, zb = zc + RM_W / 2, zc - RM_W / 2; lo, hi = min(xi, xf), max(xi, xf)
        R.wall_x('wall', xo, b, zc - dh, 0, ALC_H, shade=g * .8); R.wall_x('wall', xo, zc + dh, a, 0, ALC_H, shade=g * .8); R.wall_x('wall', xo, zc - dh, zc + dh, 2.08, ALC_H, shade=g * .8)
        for zz in (zc - dh, zc + dh): R.wall_z('plain', zz, min(xo, xi), max(xo, xi), 0, 2.08, shade=.5, col=(.6, .6, .58))   # 문구멍 옆면
        R.flat_y('plain', 2.08, min(xo, xi), max(xo, xi), zc - dh, zc + dh, shade=.4, col=(.6, .6, .58))
        R.flat_y('floor', .001, min(xo, xi), max(xo, xi), zc - dh, zc + dh, shade=.6)
        rs = .62                                                                                        # 방 안은 복도보다 어둑함
        R.flat_y('floor', 0, lo, hi, zb, za, shade=rs); R.flat_y('plain', RM_H, lo, hi, zb, za, shade=rs * .7, col=(.74, .73, .70))
        R.wall_x('wall', xi, zb, zc - dh, 0, RM_H, shade=rs * .8); R.wall_x('wall', xi, zc + dh, za, 0, RM_H, shade=rs * .8); R.wall_x('wall', xi, zc - dh, zc + dh, 2.08, RM_H, shade=rs * .8)
        R.wall_x('wall', xf, zb, za, 0, RM_H, shade=rs * .95); R.wall_z('wall', za, lo, hi, 0, RM_H, shade=rs * .7); R.wall_z('wall', zb, lo, hi, 0, RM_H, shade=rs * .85)
        ln, lr = door_leaves(i, s, xi, zc, dh, g)                                                 # 문 한 짝 (닫힌 채. [E]로 열면 방 안쪽으로 접힘)
        DOORS.append({'x': round(s * (hw - .35), 2), 'z': round(zc, 2), 'kind': kind, 'room': ROOM_NO[(i, s)], 'leaves': ln, 'rot': lr, 'block': [round(min(xo - s * .3, xi + s * .5), 2), round(zc - dh, 2), round(max(xo - s * .3, xi + s * .5), 2), round(zc + dh, 2)]})
        R.rb('plain', xf, 0, zc - .75, xf - s * 2.0, .32, zc + .75, .02, col=(.34, .33, .32), shade=rs)   # 침대: 틀
        R.rb('plain', xf - s * .05, .30, zc - .72, xf - s * 1.98, .52, zc + .72, .06, 3, col=(.9, .9, .87), shade=rs)   # 매트리스
        R.rb('plain', xf - s * .75, .44, zc - .745, xf - s * 2.0, .575, zc + .745, .045, 3, col=(.55, .55, .54), shade=rs)  # 이불 (매트리스를 덮어 옆으로 살짝 내려옴)
        for pz in (-.27, .27): R.rb('plain', xf - s * .12, .5, zc + pz - .24, xf - s * .6, .65, zc + pz + .24, .06, 3, col=(.96, .96, .93), shade=rs)      # 베개 둘
        R.rb('plain', xf, 0, zc - .8, xf - s * .07, 1.15, zc + .8, .03, col=(.28, .27, .26), shade=rs)    # 머리판
        R.rb('plain', xf - s * .06, .62, zc - .68, xf - s * .1, 1.05, zc + .68, .03, col=(.4, .39, .38), shade=rs)   # 머리판 쿠션
        tx, tz = xf - s * .3, zc - 1.25                                                                  # 협탁 (장기가 놓인 자리) + 그 위의 등
        R.rb('plain', tx - .25, 0, tz - .25, tx + .25, .55, tz + .25, .018, col=(.38, .37, .36), shade=rs)
        R.rb('plain', tx - s * .24, .12, tz - .2, tx - s * .262, .46, tz + .2, .012, col=(.33, .32, .31), shade=rs)   # 서랍 앞판
        R.shape('plain', F.lathe([(.22, 0), (.26, .012), (.27, .03), (.25, .03), (.24, .018), (0, .018)], 16), (tx, .55, tz), col=(.95, .95, .92), sharp=40)    # 장기 밑의 흰 쟁반 (밝게)
        if kind in ROOM_KO: organ(kind, tx, .58, tz, math.atan2(-s * 3.5, -.75)); items.append({'id': kind, 'obj': 'item_' + kind, 'x': round(tx, 2), 'y': .58, 'z': round(tz, 2), 'r': 1.3})
        # 캐비닛(숨는 곳) + 문 근처 서랍장 (2026-12-31 사용자 요청: 열쇠 찾기 — 방마다 서랍 하나. 괴물이 팔·목을 방 안으로 넣으므로 캐비닛도 다시 둠).
        #   둘 다 '카메라가 선 구석의 맞은편 옆벽'에 붙여 정면이 카메라를 향한다. 서랍장은 문 벽 가까이, 캐비닛은 2.5m 더 안쪽 (조사 범위가 안 겹치게)
        nr = ROOM_NO[(i, s)] - 1; cam = ROOM_CAMS[nr] if nr < len(ROOM_CAMS) else {'p': [round(xf - s * .2, 2), 2.2, round(zc - 2.0, 2)], 't': [round(xi + s * 2.6, 2), -1.0, round(zc + .9, 2)], 'fov': 76}
        cw = 1 if cam['p'][2] < zc else -1; wz = zc + cw * (RM_W / 2 - .02)                                  # cw: 가구를 붙일 옆벽 (+1 = +z 쪽)
        d0 = .3 if cw > 0 else .8                                                                          # 문짝이 -z 쪽으로 젖혀지므로, 그쪽 벽에 둘 때는 문짝이 도는 자리를 비움
        dcx = xi + s * (d0 + .45); cabx = xi + s * (d0 + 2.5)
        dn = drawer(nr + 1, dcx, wz, -cw, rs)
        drawers.append({'x': round(dcx, 2), 'z': round(wz - cw * .85, 2), 'r': .9, 'obj': dn, 'slide': [0, 0, round(-cw * .26, 2)], 'room': nr + 1, 'has': KEY_IN.get(nr + 1)})
        cabinet(cabx, wz, -cw, along='x', shade=rs); hides.append({'x': round(cabx, 2), 'z': round(wz - cw * .9, 2), 'r': 1.0, 'ix': round(cabx, 2), 'iz': round(wz - cw * .3, 2)})
        walks += [[min(s * (hw - .4), xi + s * .4), zc - (dh - .1), max(s * (hw - .4), xi + s * .4), zc + (dh - .1)], [lo + .25, zb + .25, hi - .25, za - .25]]
        zones.append({'name': '객실 %d' % (nr + 1), 'rect': [lo, zb, hi, za], 'cam': cam, 'door': [round(xi, 2), round(zc, 2), s]})   # door = 문구멍 (방 쪽 벽면 x, 가운데 z, 방이 있는 쪽) — 괴물이 팔·목을 넣는 자리
        r4 = lambda x0, z0, x1, z1: [round(min(x0, x1), 2), round(min(z0, z1), 2), round(max(x0, x1), 2), round(max(z0, z1), 2)]
        solids += [r4(xf, zc - .9, xf - s * 2.15, zc + .9), r4(tx - .4, tz - .4, tx + .4, tz + .4), r4(cabx - .62, wz, cabx + .62, wz - cw * .68), r4(dcx - .55, wz, dcx + .55, wz - cw * .56)]   # 침대·협탁·캐비닛·서랍장은 못 지나감
    s = -1 if i % 2 else 1                                                                               # 칸 사이 벽의 액자 (좌우 번갈아. 그 벽에 복도 캐비닛이 있으면 맞은편으로)
    if any(ci == i and cs == s for (ci, cs, _) in HALL_CABS): s = -s
    zp = z0 - .55; x = s * hw; g = glow(zp) * 1.3
    R.rb('plain', x - s * .05, 1.15, zp - .32, x, 2.0, zp + .32, .018, col=(.22, .21, .2), shade=g)
    R.wall_x('plain', x - s * .052, zp - .26, zp + .26, 1.21, 1.94, col=(.86, .85, .8), shade=g)
    R.wall_x('plain', x - s * .054, zp - .14, zp + .1, 1.4, 1.75, col=(.4, .4, .38), shade=g)
for (i, s, dz) in HALL_CABS:                                                                              # 복도 캐비닛 (숨는 곳): 칸 사이 벽, 액자 맞은편
    z = -i * BAY + dz
    solids.append([round(min(s * hw, s * (hw - .7)), 2), round(z - .65, 2), round(max(s * hw, s * (hw - .7)), 2), round(z + .65, 2)])
    cabinet(s * hw, z, -s, along='z', shade=glow(z)); hides.append({'x': round(s * (hw - .95), 2), 'z': round(z, 2), 'r': 1.1, 'ix': round(s * (hw - .3), 2), 'iz': round(z, 2)})

for (z, d) in ((0, -1), (-L, 1)):             # 양 끝벽 + 들어온 문 / 나가는 문
    R.wall_z('wall', z, -hw, -.55, 0, H, shade=.6); R.wall_z('wall', z, .55, hw, 0, H, shade=.6); R.wall_z('wall', z, -.55, .55, 2.15, H, shade=.6)
    R.door(z, d)

# ---- 나가는 문을 덮은 살 조직 (2026-12-31 사용자 요청): 혈관·근육 같은 것이 문을 막고 있다. 색이 남는 것은 장기와 이것뿐 ----
#   접시 셋이 다 차면 스르륵 오그라들어 사라지고 문이 드러난다. 조각 'tissue' 하나:
#   법선 = 대롱의 중심선에서 바깥쪽, uv.y = 그 자리의 굵기 → (자리 - 법선×굵기) = 중심선. uv.x = 사라지는 때 (0~1, 작을수록 먼저)
#   → 목업·유니티 셰이더가 진행도 K로 굵기를 0까지 줄인다 (끝부터 뿌리 쪽으로, 근육 띠는 가운데가 먼저 끊어져 양 끝으로)
TIS = {'v': [], 'n': [], 't': [], 'c': [], 'uv': []}
def tis_spline(pts, n=8):
    P = [Vector(q) for q in pts]; P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        for k in range(n):
            t = k / n; out.append(.5 * ((2 * P[i]) + (P[i + 1] - P[i - 1]) * t + (2 * P[i - 1] - 5 * P[i] + 4 * P[i + 1] - P[i + 2]) * t * t + (3 * P[i] - P[i - 1] - 3 * P[i + 1] + P[i + 2]) * t ** 3))
    return out + [P[-2]]
def tis_tube(pts, r0, r1, col, col2, k0, k1, seed, seg=7, mid=False):
    """살 대롱. 굵기 r0(뿌리) → r1(끝), 색 col·줄무늬 col2. k0·k1 = 뿌리·끝이 사라지는 때. mid: 근육 띠 (가운데가 굵고, 가운데가 k1·양 끝이 k0)"""
    path = tis_spline(pts); n = len(path); o = len(TIS['v']); Nn = None
    for i, q in enumerate(path):
        t = i / (n - 1); T = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        Nn = T.orthogonal().normalized() if Nn is None else (Nn - T * Nn.dot(T)).normalized(); B = T.cross(Nn)
        if mid: r = r0 * (.5 + .5 * math.sin(math.pi * t)) * (1 + .14 * math.sin(t * 23 + seed)); kk = k0 + (k1 - k0) * (1 - abs(2 * t - 1))
        else: r = (r0 + (r1 - r0) * t) * (1 + .22 * math.sin(t * 19 + seed) + .12 * math.sin(t * 43 + seed * 2.3)); kk = k0 + (k1 - k0) * t
        for j in range(seg):
            a = math.tau * j / seg; d = Nn * math.cos(a) + B * math.sin(a); st = .5 + .5 * math.sin(a * 3 + t * 9 + seed); sh = .6 + .4 * max(0.0, d.z)   # 복도 쪽(+z)을 보는 면이 밝다
            TIS['v'].append(tuple(q + d * r)); TIS['n'].append(tuple(d)); TIS['c'].append(tuple((col[m] + (col2[m] - col[m]) * st) * sh for m in range(3))); TIS['uv'].append((kk, r))
    for i in range(n - 1):
        for j in range(seg):
            a = o + i * seg + j; b = o + i * seg + (j + 1) % seg; TIS['t'] += [(a, b, b + seg), (a, b + seg, a + seg)]
def tis_blob(c, r, col, k, seed, n=6, seg=9):
    o = len(TIS['v']); c = Vector(c)
    for i in range(n + 1):
        ph = math.pi * i / n
        for j in range(seg):
            a = math.tau * j / seg; u = Vector((math.sin(ph) * math.cos(a), -math.cos(ph), math.sin(ph) * math.sin(a))); rr = r * (1 + .18 * math.sin(a * 3 + ph * 4 + seed))
            TIS['v'].append(tuple(c + u * rr)); TIS['n'].append(tuple(u)); TIS['c'].append(tuple(x * (.62 + .38 * max(0.0, u.z)) for x in col)); TIS['uv'].append((k, rr))
    for i in range(n):
        for j in range(seg):
            a = o + i * seg + j; b = o + i * seg + (j + 1) % seg; TIS['t'] += [(a, b, b + seg), (a, b + seg, a + seg)]
TW_ = lambda x, y, d: (max(-hw + .06, min(hw - .06, x)), max(.03, min(H - .06, y)), -L + d)          # 끝벽 위의 자리 (d = 벽에서 튀어나온 거리)
MUS, MUS2, VRED, VRED2, VBLU, VBLU2, LUMP = (.60, .06, .08), (.88, .20, .15), (.78, .06, .09), (.96, .2, .15), (.13, .24, .82), (.2, .42, 1.0), (.78, .16, .18)
rnd = random.Random(31)
for i in range(12):                                                                                  # 문을 가로지르는 근육 띠 (비스듬히 엇갈림, 문이 거의 안 보일 만큼 촘촘히)
    yl = .12 + i * .19 + rnd.uniform(-.06, .06); yr = yl + rnd.uniform(-.5, .5); xl = -(.66 + rnd.uniform(0, .4)); xr = .66 + rnd.uniform(0, .4); dm = rnd.uniform(.11, .2)
    tis_tube([TW_(xl, yl, .02), TW_(xl * .45, yl + (yr - yl) * .3, dm), TW_(xr * .45, yl + (yr - yl) * .7, dm), TW_(xr, yr, .02)], rnd.uniform(.085, .12), 0, MUS, MUS2, rnd.uniform(.9, 1.0), rnd.uniform(.45, .7), 3 + i * 1.7, seg=8, mid=True)
for i, x0 in enumerate((-.5, -.25, .02, .28, .52)):                                                            # 위에서 바닥까지 늘어진 띠
    tis_tube([TW_(x0 + rnd.uniform(-.1, .1), 2.4, .02), TW_(x0 + rnd.uniform(-.15, .15), 1.6, .2), TW_(x0 + rnd.uniform(-.15, .15), .7, .22), TW_(x0 + rnd.uniform(-.2, .2), .03, .05)], rnd.uniform(.075, .1), 0, MUS, MUS2, rnd.uniform(.92, 1.0), rnd.uniform(.5, .65), 40 + i * 3.1, seg=8, mid=True)
for i in range(18):                                                                                  # 벽으로 뻗어 나간 혈관 (붉은 것·푸른 것)
    x = rnd.uniform(-.6, .6); y = rnd.uniform(.25, 2.2); a = rnd.uniform(0, math.tau); ln = rnd.uniform(1.0, 1.7); pts = [TW_(x, y, .12)]
    if abs(math.cos(a)) < .35: a += .6
    for k in range(1, 5):
        a += rnd.uniform(-.7, .7); x += math.cos(a) * ln / 4; y += math.sin(a) * ln / 4 * .8; pts.append(TW_(x, y, max(.025, .1 - k * .025)))
    blue = i % 3 == 0
    tis_tube(pts, rnd.uniform(.022, .036), .007, VBLU if blue else VRED, VBLU2 if blue else VRED2, rnd.uniform(.55, .75), rnd.uniform(.05, .25), 70 + i * 2.3, seg=6)
for i in range(11): tis_blob(TW_(rnd.uniform(-.55, .55), rnd.uniform(.25, 2.15), rnd.uniform(.12, .2)), rnd.uniform(.08, .14), LUMP, rnd.uniform(.5, .8), i * 1.3)   # 띠가 엇갈리는 자리의 혹
R.material('tissue', None, kind='basic'); R.mesh('tissue', TIS['v'], TIS['n'], TIS['t'], TIS['c'], uv=TIS['uv'])

# ---- 나가는 문 옆(끝벽 왼쪽) 탁자 + 접시 셋: 되찾은 장기를 하나씩 올려놓는 곳 ----
PX0, PX1, PZ, PTOP = -hw + .13, -.8, -L + .03, .8; plates = []
R.rb('plain', PX0, PTOP - .05, PZ, PX1, PTOP, PZ + .46, .012, col=(.30, .29, .28), shade=.85)                    # 상판
bx('plain', PX0 + .05, PTOP - .16, PZ + .03, PX1 - .05, PTOP - .05, PZ + .42, col=(.24, .23, .22), shade=.8)       # 상판 밑 띠
for lx in (PX0 + .06, PX1 - .06):
    for lz in (PZ + .05, PZ + .41): R.rb('plain', lx - .03, 0, lz - .03, lx + .03, PTOP - .05, lz + .03, .008, col=(.26, .25, .24), shade=.8)
for k in range(3):
    px = PX0 + .23 + k * (PX1 - PX0 - .46) / 2; pz = PZ + .23
    R.shape('plain', F.lathe([(.17, 0), (.2, .01), (.21, .026), (.195, .026), (.185, .015), (0, .015)], 18), (px, PTOP, pz), col=(.97, .97, .94), sharp=40)   # 흰 접시 (밝게 — 어두운 끝벽에서 눈에 띄게)
    plates.append({'x': round(px, 2), 'y': round(PTOP + .03, 2), 'z': round(pz, 2)})
solids.append([round(PX0, 2), round(PZ, 2), round(PX1, 2), round(PZ + .5, 2)])

R.meta = {'size': [W, H, L], 'door': {'x': 0, 'z': 0, 'w': 1.1, 'h': 2.15, 'faces': '-z'}, 'exit': {'x': 0, 'z': -L, 'w': 1.1, 'h': 2.15, 'faces': '+z'},
          'walk': walks[0], 'walks': walks,                                   # walks: 걸을 수 있는 네모들 (복도 + 열린 객실 3개와 문구멍)
          'solids': solids,                                                   # 못 지나가는 가구 자리 (x0, z0, x1, z1)
          'doors': DOORS,                                                     # 객실 문 (처음엔 다 닫혀 있음): x·z = 문 앞에 서는 자리, kind = None이면 잠긴 문, leaves·rot = 문짝 조각과 여는 각도, block = 열기 전에 막는 네모
          'zones': zones,                                                     # 객실 안에서는 고정 카메라
          'items': items,                                                     # 장기 3개 (심장·눈·간): 가까이서 조사하면 줍는다. obj = 숨길 모델 조각 이름
          'plates': plates, 'tray': {'x': round((PX0 + PX1) / 2, 2), 'z': round(PZ + .95, 2), 'r': 1.3},   # 접시 셋 (장기를 올려놓을 자리) · 탁자 앞에 서는 자리 (조사 범위)
          'hides': hides,                                                     # 숨는 곳 (객실 캐비닛 7 + 복도 캐비닛 1): (x, z) 근처에서 조사하면 (ix, iz) 안으로 들어가 숨는다
          'drawers': drawers,                                                 # 객실 서랍장 (열쇠 찾기): (x, z) = 서는 자리, obj = 맨 위 서랍 조각, slide = 열 때 미끄러지는 거리, has = 든 열쇠 ('room'|'exit'|없음)
          'corCams': COR_CAMS,                                                # 복도 구역(10m씩)의 카메라 — 사용자가 잡은 구도
          'tissue': {'obj': 'tissue', 'fade': 3.0},                           # 나가는 문을 덮은 살 조직: 접시 셋이 차면 fade초에 걸쳐 사라짐
          'fog': {'color': '#000000', 'near': 5, 'far': 34}, 'background': '#000000',
          'follow': {'p': [.9, 2.25, 4.2], 't': [-.2, 1.2, -4], 'fov': 66},
          'cams': [{'p': [0, 1.5, -.8], 't': [0, 1.4, -30], 'fov': 66}],
          'tone': {'sat': 0, 'keep': 1, 'levels': 4, 'dither': .5, 'grain': .035, 'ink': .5, 'vig': .5}}   # 흑백 4단계 + 약한 점묘·입자. keep = 1: 아주 진한 색(장기)만 색이 남음
R.export('sp_room_mono_hotel.js', '흑백 호텔 복도: 폭 4.5m·높이 2.7m·길이 40m, 문 16개 중 들어갈 수 있는 객실 7개(셋에 심장·눈·간, 방마다 캐비닛·서랍장) + 객실 열쇠로 여는 8호실, 복도 캐비닛 1, 나가는 문을 덮은 살 조직과 그 옆 접시 셋. 들어온 문 = (0,0,0), 나가는 문 = (0,0,-40). 화면 톤(meta.tone)으로 흑백, 장기만 색')
R.export_fbx('SP_Room_MonoHotel', floor=.72)   # 유니티용 (Assets/_Project/Meshes/SP/Environment)
cv = lambda c: (tuple(c['p']), tuple(c['t']), c['fov'])
R.preview({'1_cor1': cv(COR_CAMS[0]), '2_cor4': cv(COR_CAMS[3]), '3_room1': cv(ROOM_CAMS[0]), '4_room2': cv(ROOM_CAMS[1]), '5_room7': cv(ROOM_CAMS[6]), '7_room8': cv([z for z in zones if z['name'] == '객실 8'][0]['cam']), '6_exit': ((.3, 1.7, -L + 4.2), (0, 1.15, -L), 60)}, fog=(5, 34), res=(960, 720))
