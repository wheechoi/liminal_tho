# 가구 다듬기 — 목업의 상자 모양 가구를 블렌더에서 더 그럴듯한 모양으로 다시 만든다 (sp_house.py가 부름).
#   자리·크기·색은 목업 그대로 (목업에서 옮기거나 색을 바꾸면 따라감). 모양만 바꾼다:
#     소파·안락의자: 둥근 팔걸이, 따로 놓인 방석·등받이 쿠션, 깎은 다리
#     침대: 폭신한 매트리스·베개·이불
#     화분: 테두리 있는 화분 + 잎 뭉치 여러 개
#     거실 탁자: 통나무 덩어리 대신 다리 네 개 + 아래 선반
#   어떤 가구를 바꿀지는 맨 아래 remake()의 이름 규칙. 좌표는 목업 기준 (y가 위).
import bmesh, math, struct, base64
from mathutils import Vector, noise

UP = Vector((0, 1, 0))
_f32 = lambda s: struct.unpack('<%df' % (len(base64.b64decode(s)) // 4), base64.b64decode(s))
_b64 = lambda fmt, a: base64.b64encode(struct.pack('<%d%s' % (len(a), fmt), *a)).decode('ascii')


class Box:
    """목업의 상자 하나 (똑바로 선 것): 가운데 c, 가로 방향 u·w, 반 크기 h = (u쪽, 위쪽, w쪽)"""
    def __init__(self, m):
        P, N = _f32(m['P']), _f32(m['N'])
        pts = [Vector(P[i:i + 3]) for i in range(0, 72, 3)]
        axes = [Vector(N[i * 3:i * 3 + 3]).normalized() for i in (0, 8, 16)]
        k = max(range(3), key=lambda i: abs(axes[i].y))
        self.ok = abs(axes[k].y) > .98
        u = [axes[i] for i in range(3) if i != k][0].copy(); u.y = 0; u.normalize()
        self.c = sum(pts, Vector()) / 24; self.u = u; self.w = u.cross(UP); self.mat = m['mat']
        ext = lambda a: max(abs((p - self.c).dot(a)) for p in pts)
        self.h = (ext(self.u), ext(UP), ext(self.w))
    top = property(lambda s: s.c.y + s.h[1]); bottom = property(lambda s: s.c.y - s.h[1])
    vol = property(lambda s: s.h[0] * s.h[1] * s.h[2])


class Frame:
    """돌아가지 않은 기준 자리 (화분처럼 둥근 것)"""
    def __init__(self, c): self.c = c; self.u = Vector((1, 0, 0)); self.w = self.u.cross(UP)


def bbox(m):
    P = _f32(m['P']); lo = Vector([min(P[i::3]) for i in range(3)]); hi = Vector([max(P[i::3]) for i in range(3)])
    return (lo + hi) / 2, (hi - lo) / 2


class Out:
    """새로 만든 모양을 모아 목업에서 뽑은 것과 같은 꼴(재질마다 한 덩어리)로 돌려준다"""
    def __init__(self, frame):
        self.o, self.u, self.w = frame.c.copy(), frame.u, frame.w; self.parts = {}

    def add(self, mat, bm, at=(0, 0, 0), sharp=50, uv=None):
        """bm: 이 가구 기준 좌표의 모양. at: 놓을 자리. sharp: 이 각도보다 꺾인 모서리는 각지게. uv: 질감 좌표를 계산할 상자 반 크기"""
        bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.normal_update()
        P, N, U = self.parts.setdefault(mat, ([], [], []))
        W = lambda v: self.u * v.x + UP * v.y + self.w * v.z
        lim = math.radians(sharp)
        for f in bm.faces:
            for l in f.loops:
                v = l.vert; n = v.normal if v.normal.length > .5 and v.normal.angle(f.normal, 9) < lim else f.normal
                p = self.o + W(v.co + Vector(at)); P.extend(p); N.extend(W(n))
                if uv:
                    q = [(v.co[i] / max(uv[i], 1e-4) + 1) / 2 for i in range(3)]; a = max(range(3), key=lambda i: abs(f.normal[i]))
                    U.extend((q[2], q[1]) if a == 0 else (q[0], q[2]) if a == 1 else (q[0], q[1]))
                else: U.extend((0, 0))
        bm.free()

    def meshes(self, like):
        return [dict(like, mat=mat, n=len(P) // 3, P=_b64('f', P), N=_b64('f', N), U=_b64('f', U), I=_b64('I', list(range(len(P) // 3)))) for mat, (P, N, U) in self.parts.items()]


# ---------------- 모양 ----------------

def rbox(hx, hy, hz, r=0.0, seg=3):
    """모서리를 둥글린 상자 (r = 둥글기). 쿠션처럼 폭신하게 보이는 건 r을 크게"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2)
    for v in bm.verts: v.co = Vector((v.co.x * hx, v.co.y * hy, v.co.z * hz))
    r = min(r, min(hx, hy, hz) * .92)
    if r > .004: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    return bm


def lathe(profile, seg=10):
    """물레 모양: (반지름, 높이) 점들을 y축 둘레로 돌린다. 위아래는 막음"""
    bm = bmesh.new(); rings = []
    for r, y in profile:
        rings.append([bm.verts.new((math.cos(i / seg * math.tau) * r, y, math.sin(i / seg * math.tau) * r)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def blob(sx, sy, sz, seed, rough=.28):
    """울퉁불퉁한 덩어리 (잎 뭉치)"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    for v in bm.verts:
        k = 1 + rough * noise.noise(v.co * 1.9 + Vector((seed * 7.1, seed * 3.3, seed * 5.7)))
        v.co = Vector((v.co.x * sx * k, v.co.y * sy * k, v.co.z * sz * k))
    return bm


def local(S, B):
    """상자 B를 상자 S 기준 좌표로: (가운데, 반 크기)"""
    d = B.c - S.c; c = Vector((d.dot(S.u), d.y, d.dot(S.w)))
    e = Vector((abs(B.u.dot(S.u)) * B.h[0] + abs(B.w.dot(S.u)) * B.h[2], B.h[1], abs(B.u.dot(S.w)) * B.h[0] + abs(B.w.dot(S.w)) * B.h[2]))
    return c, e


# ---------------- 가구별 ----------------

def seat(ms):
    """소파·안락의자: 앉는 판 + 등받이 + 팔걸이 둘 + 다리"""
    boxes = [Box(m) for m in ms if m['n'] == 24]
    if len(boxes) != len(ms) or not all(b.ok for b in boxes): return None
    vol = {}
    for b in boxes: vol[b.mat] = vol.get(b.mat, 0) + b.vol
    fabric = max(vol, key=vol.get)
    soft = [b for b in boxes if b.mat == fabric]; legs = [b for b in boxes if b.mat != fabric]
    S = max(soft, key=lambda b: b.h[0] * b.h[2]); rest = [b for b in soft if b is not S]
    if not rest: return None
    back = max(rest, key=lambda b: b.top); arms = [b for b in rest if b is not back]
    out = Out(S); span = [[-S.h[0], S.h[0]], [-S.h[2], S.h[2]]]     # 방석이 놓일 자리 (팔걸이·등받이 안쪽)
    bc, be = local(S, back); ba = 0 if abs(bc.x) / S.h[0] > abs(bc.z) / S.h[2] else 2; bd = 1 if bc[ba] < 0 else -1   # 등받이가 있는 쪽 축, 앞쪽 방향
    for b in arms + [back]:
        c, e = local(S, b); a = 0 if abs(c.x) / S.h[0] > abs(c.z) / S.h[2] else 2; i = 0 if a == 0 else 1
        if c[a] > 0: span[i][1] = min(span[i][1], c[a] - e[a])
        else: span[i][0] = max(span[i][0], c[a] + e[a])
        r = min(.07, min(e.x, e.z) * .9) if b is not back else .05
        out.add(fabric, rbox(e.x, e.y, e.z, r), c)
    H = S.h[1] * 2; base_h = H * .5
    out.add(fabric, rbox(S.h[0], base_h / 2, S.h[2], .03), (0, -S.h[1] + base_h / 2, 0))
    la = 2 - ba; li = 0 if la == 0 else 1; di = 0 if ba == 0 else 1          # 긴 쪽(쿠션을 나누는 쪽) = 등받이와 나란한 축
    L0, L1 = span[li]; n = max(1, round((L1 - L0) / .85)); step = (L1 - L0) / n
    D0, D1 = span[di]; thick = .15; gap = .012
    if bd > 0: D0 += thick * .75
    else: D1 -= thick * .75
    cy = S.h[1] - (H - base_h) / 2 + .025; ch = (H - base_h) / 2 + .025
    for i in range(n):
        lc = L0 + step * (i + .5); p = [0, cy, 0]; h = [0, ch, 0]
        p[la] = lc; h[la] = step / 2 - gap; p[ba] = (D0 + D1) / 2; h[ba] = (D1 - D0) / 2 - gap
        out.add(fabric, rbox(h[0], h[1], h[2], .06), p)                                           # 방석
        y0, y1 = S.top + .04, back.top - .03
        if y1 - y0 > .25:
            p = [0, (y0 + y1) / 2 - S.c.y, 0]; h = [0, (y1 - y0) / 2, 0]
            p[la] = lc; h[la] = step / 2 - gap; p[ba] = bc[ba] + bd * (be[ba] + thick / 2 - .03); h[ba] = thick / 2
            out.add(fabric, rbox(h[0], h[1], h[2], .065), p)                                      # 등받이 쿠션
    for b in legs:
        c, e = local(S, b)
        if max(e.x, e.z) < .08: r = max(e.x, e.z) * 1.15; out.add(b.mat, lathe([(r * .55, -e.y), (r, e.y)], 8), c)   # 아래로 갈수록 가는 다리
        else: out.add(b.mat, rbox(e.x, e.y, e.z, .012), c)
    return out.meshes(ms[0])


def bed(ms, mats):
    """침대: 매트리스와 그 위의 것(베개·이불)을 폭신하게. 틀은 그대로"""
    boxes = [(m, Box(m)) for m in ms if m['n'] == 24]
    mat = [b for m, b in boxes if mats[b.mat]['color'] == '#f2eee6' and b.ok]
    if not mat: return None
    M = max(mat, key=lambda b: b.vol); out = Out(M); keep = []
    for m in ms:
        b = next((b for mm, b in boxes if mm is m), None)
        if b is None or not b.ok or not (b is M or b.bottom >= M.top - .02): keep.append(m); continue
        c, e = local(M, b); tex = mats[b.mat]['tex'] >= 0
        if b is M: out.add(b.mat, rbox(e.x, e.y, e.z, .05), c)
        else: out.add(b.mat, rbox(e.x, e.y + .012, e.z, min(.055, e.y * .9), 4), c + Vector((0, .012, 0)), uv=tuple(e) if tex else None)
    return keep + out.meshes(ms[0])


def plant(ms):
    """화분: 원통 → 테두리 있는 화분, 공 → 잎 뭉치 여러 개"""
    pots = [m for m in ms if m['n'] == 64]; balls = [m for m in ms if m['n'] != 64]
    if len(pots) != 1 or not balls: return None
    pc, pe = bbox(pots[0]); R = max(pe.x, pe.z)

    out = Out(Frame(pc))
    out.add(pots[0]['mat'], lathe([(R * .62, -pe.y), (R * .95, pe.y * .72), (R * 1.08, pe.y * .74), (R * 1.08, pe.y), (R * .86, pe.y), (R * .86, pe.y * .8)], 10), sharp=40)
    seed = pc.x * 3.1 + pc.z * 1.7
    for bi, m in enumerate(balls):
        c, e = bbox(m); c = c - pc; n = 5 if bi == 0 else 3
        for i in range(n):
            a = seed + bi * 2.1 + i * math.tau / n; k = .55 if i else 0
            p = c + Vector((math.cos(a) * e.x * k, (.25 if i == 0 else -.2 + .25 * (i % 3)) * e.y, math.sin(a) * e.z * k))
            s = .62 if i else .7
            out.add(m['mat'], blob(e.x * s, e.y * s * .95, e.z * s, seed + bi * 10 + i), p, sharp=25)
    return out.meshes(ms[0])


def table(ms):
    """거실 탁자: 윗판은 그대로, 밑의 통짜 덩어리 → 다리 네 개 + 테두리 + 아래 선반"""
    boxes = [(m, Box(m)) for m in ms if m['n'] == 24]
    if len(boxes) < 2: return None
    m0, base = min(boxes, key=lambda mb: mb[1].bottom)
    if not base.ok: return None
    out = Out(base); hx, hy, hz = base.h; t = .045
    for sx in (-1, 1):
        for sz in (-1, 1): out.add(base.mat, rbox(t, hy, t, .01), (sx * (hx - t), 0, sz * (hz - t)))
        out.add(base.mat, rbox(.018, .05, hz - t * 2, 0), (sx * (hx - t), hy - .05, 0))
    for sz in (-1, 1): out.add(base.mat, rbox(hx - t * 2, .05, .018, 0), (0, hy - .05, sz * (hz - t)))
    out.add(base.mat, rbox(hx - t, .014, hz - t, 0), (0, -hy * .45, 0))
    return [m for m in ms if m is not m0] + out.meshes(ms[0])


def remake(obj, ms, mats):
    """물건 하나의 조각들(ms)을 받아 다듬은 조각들을 돌려준다. 안 바꾸는 물건은 None"""
    name = obj['name']
    try:
        if '소파' in name or '안락의자' in name or name == '서재/의자': return seat(ms)
        if '침대' in name: return bed(ms, mats)
        if '화분' in name: return plant(ms)
        if name == '거실/탁자': return table(ms)
    except Exception as e:
        print('FURNITURE 실패 (원래 모양 유지):', name, repr(e))
    return None
