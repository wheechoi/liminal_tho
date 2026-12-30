# 가구 다듬기 — 목업의 "도형을 이어 붙인" 가구·소품을 블렌더에서 더 그럴듯한 모양으로 다시 만든다 (sp_house.py가 부름).
#   자리·크기·색은 목업 그대로 (목업에서 옮기거나 색을 바꾸면 따라감). 모양만 바꾼다:
#     소파·안락의자: 둥근 팔걸이, 따로 놓인 방석·등받이 쿠션, 깎은 다리
#     침대: 폭신한 매트리스·베개·이불
#     화분: 테두리 있는 화분 + 잎 뭉치 여러 개
#     거실 탁자: 통나무 덩어리 대신 다리 네 개 + 아래 선반
#     그 밖의 가구·소품 전부: 식탁 의자, 식탁, 난간, 커튼, 벽난로, 샹들리에, 전등, 책장(책을 한 권씩), 책상·찬장·옷장(서랍·문짝),
#       수도꼭지, 주전자, 지구본, 와인 병, 액자, 꽃병 … (맨 아래 special()의 이름 규칙). 음식(진수성찬·과일 그릇)은 sp_food.py
#     이름 규칙에 안 걸리는 조각도 전부 손본다 (refine): 상자 → 모서리를 굴린 상자, 원통·공 → 더 매끈하게
#   좌표는 목업 기준 (y가 위).
import bmesh, math, struct, base64, random
from collections import Counter
from mathutils import Vector, noise

UP = Vector((0, 1, 0)); X = Vector((1, 0, 0)); Z = Vector((0, 0, 1))
MATS = []        # 목업의 재질 목록 (setup이 채움) — 새 색이 필요하면 mat()이 뒤에 덧붙인다
ROOMS = []       # 방마다 (최소 구석, 최대 구석)
NOLM = set()     # 그늘 지도에 넣지 않을 재질 (책처럼 자잘한 것 — 넣으면 그늘 지도가 잘게 쪼개진다)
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


class GBox:
    """목업의 상자 하나 (기울어진 것도): 가운데 c, 세 방향 ax, 반 크기 h. uv(): 원래 상자의 질감 좌표를 그대로 계산"""
    def __init__(self, m):
        P, N, U = _f32(m['P']), _f32(m['N']), _f32(m['U'])
        self.p = [Vector(P[i:i + 3]) for i in range(0, 72, 3)]; self.t = [Vector(U[i:i + 2]) for i in range(0, 48, 2)]
        self.fn = [Vector(N[i * 12:i * 12 + 3]).normalized() for i in range(6)]
        ax = [self.fn[0], self.fn[2], self.fn[4]]
        if ax[0].cross(ax[1]).dot(ax[2]) < 0: ax[2] = -ax[2]
        self.ok = all(abs(ax[i].dot(ax[(i + 1) % 3])) < .02 for i in range(3)) and all(abs(self.fn[i].dot(self.fn[i + 1]) + 1) < .02 for i in (0, 2, 4))
        self.ax = ax; self.c = sum(self.p, Vector()) / 24; self.mat = m['mat']
        self.h = [max(abs((p - self.c).dot(a)) for p in self.p) for a in ax]

    def uv(self, p, n):
        i = max(range(6), key=lambda k: self.fn[k].dot(n)); a = self.p[4 * i]; e1 = self.p[4 * i + 1] - a; e2 = self.p[4 * i + 2] - a
        s = (p - a).dot(e1) / max(e1.length_squared, 1e-9); t = (p - a).dot(e2) / max(e2.length_squared, 1e-9)
        return self.t[4 * i] + (self.t[4 * i + 1] - self.t[4 * i]) * s + (self.t[4 * i + 2] - self.t[4 * i]) * t


def gbox(m):
    if m['n'] != 24: return None
    b = GBox(m); return b if b.ok else None


class Frame:
    """돌아가지 않은 기준 자리 (화분처럼 둥근 것)"""
    def __init__(self, c): self.c = c; self.u = Vector((1, 0, 0)); self.w = self.u.cross(UP)


def bbox(m):
    P = _f32(m['P']); lo = Vector([min(P[i::3]) for i in range(3)]); hi = Vector([max(P[i::3]) for i in range(3)])
    return (lo + hi) / 2, (hi - lo) / 2


def setup(D):
    """sp_house가 맨 먼저 부른다: 재질 목록과 방 범위를 알려 준다"""
    global MATS
    MATS = D['mats']; ROOMS.clear(); NOLM.clear()
    for i, o in enumerate(D['objs']):
        if not o['struct']: continue
        bs = [bbox(m) for m in D['meshes'] if m['obj'] == i]
        if bs: ROOMS.append((Vector([min(c[k] - e[k] for c, e in bs) for k in range(3)]), Vector([max(c[k] + e[k] for c, e in bs) for k in range(3)])))


def room(c):
    """c가 들어 있는 방: (가운데, 천장 높이)"""
    best = None
    for lo, hi in ROOMS:
        if all(lo[i] - .3 <= c[i] <= hi[i] + .3 for i in range(3)):
            a = (hi.x - lo.x) * (hi.z - lo.z)
            if best is None or a < best[0]: best = (a, (lo + hi) / 2, hi.y)
    return (best[1], best[2]) if best else (c.copy(), c.y + 3)


def toward(c):
    """c에서 방 가운데 쪽 (가로 방향)"""
    d = room(c)[0] - c; d.y = 0
    return d


def mat(color, kind='lit', tag=None):
    """그 색의 재질 번호 (없으면 새로 만든다)"""
    for i, m in enumerate(MATS):
        if m['color'] == color and m['tex'] < 0 and m['kind'] == kind and m['opacity'] == 1 and m.get('tag') == tag: return i
    m = {'kind': kind, 'color': color, 'tex': -1, 'opacity': 1, 'alphaTest': 0, 'side': 'front', 'emissive': '#000000'}
    if tag: m['tag'] = tag
    MATS.append(m); return len(MATS) - 1


class Out:
    """새로 만든 모양을 모아 목업에서 뽑은 것과 같은 꼴(재질마다 한 덩어리)로 돌려준다"""
    def __init__(self, frame):
        self.o, self.u, self.w = frame.c.copy(), frame.u, frame.w; self.parts = {}

    def add(self, mat, bm, at=(0, 0, 0), sharp=50, uv=None, rot=None, box=None, face=None, planar=None, tri=None):
        """bm: 이 가구 기준 좌표의 모양. at: 놓을 자리. sharp: 이 각도보다 꺾인 모서리는 각지게. rot: 모양을 돌릴 세 방향.
        질감 좌표: uv = 상자 반 크기로 계산 / box = 원래 상자(GBox)의 것을 그대로 (face = 어느 면 것을 쓸지 고정) / planar = 위에서 본 원(반지름)"""
        bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.normal_update()
        P, N, U = self.parts.setdefault(mat, ([], [], []))
        R = rot or (X, UP, Z); L = lambda v: R[0] * v.x + R[1] * v.y + R[2] * v.z
        W = lambda v: self.u * v.x + UP * v.y + self.w * v.z
        cs = math.cos(math.radians(sharp)); at = Vector(at); area = {f: f.calc_area() for f in bm.faces}; uvl = bm.loops.layers.uv.active
        for f in bm.faces:
            if area[f] < 1e-10: continue
            fw = W(L(f.normal))
            for l in f.loops:
                v = l.vert; n = Vector()
                for g in v.link_faces:                      # 비슷한 방향의 이웃 면끼리만 둥글게 이어 보이게
                    if g.normal.dot(f.normal) >= cs: n += g.normal * area[g]
                n = n.normalized() if n.length > 1e-12 else f.normal
                p = self.o + W(L(v.co) + at); P.extend(p); N.extend(W(L(n)))
                if uvl: U.extend(l[uvl].uv)                                   # 모양이 스스로 정한 질감 좌표 (천처럼 휘는 것)
                elif tri: a = max(range(3), key=lambda i: abs(fw[i])); U.extend(((p.z, p.y) if a == 0 else (p.x, p.z) if a == 1 else (p.x, p.y))[k] * tri for k in (0, 1))
                elif box: U.extend(box.uv(p, face or fw))
                elif planar: U.extend(((v.co.x / planar + 1) / 2, (v.co.z / planar + 1) / 2))
                elif uv:
                    q = [(v.co[i] / max(uv[i], 1e-4) + 1) / 2 for i in range(3)]; a = max(range(3), key=lambda i: abs(f.normal[i]))
                    U.extend((q[2], q[1]) if a == 0 else (q[0], q[2]) if a == 1 else (q[0], q[1]))
                else: U.extend((0, 0))
        bm.free()

    def meshes(self, like):
        return [dict(like, mat=mat, n=len(P) // 3, P=_b64('f', P), N=_b64('f', N), U=_b64('f', U), I=_b64('I', list(range(len(P) // 3))), _new=True) for mat, (P, N, U) in self.parts.items() if P]


def world(): return Out(Frame(Vector()))


def done(ms, used, out):
    """안 건드린 조각 + 새로 만든 조각"""
    return [m for m in ms if all(m is not u for u in used)] + out.meshes(ms[0])


# ---------------- 모양 ----------------

def rbox(hx, hy, hz, r=0.0, seg=3):
    """모서리를 둥글린 상자 (r = 둥글기). 쿠션처럼 폭신하게 보이는 건 r을 크게"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2)
    for v in bm.verts: v.co = Vector((v.co.x * hx, v.co.y * hy, v.co.z * hz))
    r = min(r, min(hx, hy, hz) * .92)
    if r > .004: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    return bm


def lathe(profile, seg=10, closed=False):
    """물레 모양: (반지름, 높이) 점들을 y축 둘레로 돌린다. 위아래는 막음 (반지름 0이면 뾰족하게). closed: 끝을 처음과 이어 속이 빈 껍데기로"""
    bm = bmesh.new(); rings = []
    for r, y in profile:
        rings.append([bm.verts.new((0, y, 0))] if r < 1e-4 else [bm.verts.new((math.cos(i / seg * math.tau) * r, y, math.sin(i / seg * math.tau) * r)) for i in range(seg)])
    for a, b in list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else []):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1 and len(b) == 1: break
            f = (a[0], b[j], b[i]) if len(a) == 1 else (a[i], a[j], b[0]) if len(b) == 1 else (a[i], a[j], b[j], b[i])
            try: bm.faces.new(f)
            except ValueError: pass
    if not closed:
        for r in (rings[0], rings[-1]):
            if len(r) > 1: bm.faces.new(r)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def ball(rx, ry, n=8, seg=14):
    return lathe([(rx * math.sin(math.pi * i / n), -ry * math.cos(math.pi * i / n)) for i in range(n + 1)], seg)


def torus(R, t, seg=24, ts=6):
    return lathe([(R + t * math.cos(i / ts * math.tau), t * math.sin(i / ts * math.tau)) for i in range(ts)], seg, closed=True)


def tube(pts, r, seg=8):
    """점들을 따라가는 대롱 (r: 굵기, 점마다 다르게 줄 수도 있음)"""
    bm = bmesh.new(); pts = [Vector(p) for p in pts]; rings = []; n0 = None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        n0 = t.orthogonal().normalized() if n0 is None else (n0 - t * n0.dot(t)).normalized()
        b = t.cross(n0); rr = r[i] if isinstance(r, (list, tuple)) else r
        rings.append([bm.verts.new(p + (n0 * math.cos(k / seg * math.tau) + b * math.sin(k / seg * math.tau)) * rr) for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def curve(p0, p1, p2, n=8):
    """p0에서 p2까지 p1 쪽으로 휘는 곡선의 점들"""
    p0, p1, p2 = Vector(p0), Vector(p1), Vector(p2)
    return [p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t * t for t in (i / n for i in range(n + 1))]


def basis(a):
    """a를 '위'로 삼는 세 방향 (물레 모양을 눕히거나 기울일 때)"""
    e = a.orthogonal().normalized(); return (e, a, e.cross(a))


def blob(sx, sy, sz, seed, rough=.28):
    """울퉁불퉁한 덩어리 (잎 뭉치, 불꽃)"""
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


def side_of(S, c):
    """S 기준 좌표 c가 S의 어느 쪽에 붙어 있나: (축 0|2, 방향 ±1, 나머지 축)"""
    a = 0 if abs(c.x) / S.h[0] > abs(c.z) / S.h[2] else 2
    return a, (1 if c[a] > 0 else -1), 2 - a


def putter(out, a, o):
    """상자를 (앞뒤 a축, 위, 좌우 o축) 순서의 반 크기·자리로 놓는 함수"""
    def put(mat, half, pos, r=.012, **kw):
        h = [0, 0, 0]; p = [0, 0, 0]; h[a], h[1], h[o] = half; p[a], p[1], p[o] = pos
        out.add(mat, rbox(h[0], h[1], h[2], r, 2), p, **kw)
    return put


def round_info(m):
    """둥근 조각(원통·공·고리)인지 알아낸다 → ('lathe', 축, 가운데, [(높이, 반지름)…]) / ('torus', 축, 가운데, 큰 반지름, 굵기) / None"""
    if m['n'] < 40: return None
    P, N = _f32(m['P']), _f32(m['N']); pts = [Vector(P[i:i + 3]) for i in range(0, len(P), 3)]; c0, e0 = bbox(m)
    k, c = Counter((round(N[i], 2), round(N[i + 1], 2), round(N[i + 2], 2)) for i in range(0, len(N), 3)).most_common(1)[0]
    for a in ([Vector(k).normalized()] if c >= 8 else []) + [UP, X, Z]:
        lev = {}
        for p in pts:
            d = p - c0; h = d.dot(a); lev.setdefault(round(h, 3), []).append((d - a * h).length)
        if len(lev) >= 2 and all(all(r < 2e-3 or r > max(rs) * .97 for r in rs) for rs in lev.values()):
            return ('lathe', a, c0, sorted((h, max(rs)) for h, rs in lev.items()))
    rs = [Vector((p.x - c0.x, 0, p.z - c0.z)).length for p in pts]
    if min(rs) > max(rs) * .25 and e0.y < max(rs) * .3: return ('torus', UP, c0, (max(rs) + min(rs)) / 2, (max(rs) - min(rs)) / 2)
    return None


def refine(m, out, r=None):
    """조각 하나를 손봐서 out에 넣는다: 상자 → 모서리를 굴린 상자, 둥근 것 → 더 매끈하게. 못 하면 False (원래 것 유지)"""
    tex = MATS[m['mat']]['tex'] >= 0
    if m['n'] == 24:
        b = gbox(m)
        if not b or min(b.h) < .006: return False
        out.add(b.mat, rbox(b.h[0], b.h[1], b.h[2], min(.012, min(b.h) * .35) if r is None else r, 2), b.c, rot=b.ax, box=b if tex else None)
        return True
    ri = round_info(m)
    if not ri: return False
    if ri[0] == 'torus': out.add(m['mat'], torus(ri[3], max(ri[4], .004)), ri[2]); return True
    _, a, c0, prof = ri; R = max(r for h, r in prof); pr = [(r, h) for h, r in prof]
    if tex and len(pr) != 2: return False                           # 무늬가 감긴 공·병은 그대로 (무늬가 틀어지지 않게)
    if len(pr) == 2 and abs(pr[0][0] - pr[1][0]) < 1e-3:            # 원통: 위아래 모서리를 살짝 굴린다
        (r0, h0), (r1, h1) = pr; b = min(.012, (h1 - h0) * .2, r0 * .3)
        pr = [(r0 - b, h0), (r0, h0 + b), (r0, h1 - b), (r0 - b, h1)]
    out.add(m['mat'], lathe(pr, 20 if R > .3 else 16 if R > .03 else 10), c0, rot=basis(a), planar=R if tex else None)
    return True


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


def _sm(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def _up(bm, face):
    """face가 위를 보도록 (아니면 전부 뒤집는다)"""
    bm.normal_update()
    if face.normal.y < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])


def _rim(bm, th):
    """열린 천의 가장자리를 두께만큼 안으로 접어 넣는다 (종이처럼 얇아 보이지 않게)"""
    bm.normal_update(); uvl = bm.loops.layers.uv.active; new = {}
    edges = [e for e in bm.edges if len(e.link_faces) == 1]
    for e in edges:
        for v in e.verts:
            if v not in new: new[v] = bm.verts.new(v.co - v.normal * th)
    for e in edges:
        l = e.link_loops[0]; v1, v2 = l.vert, l.link_loop_next.vert; uv = {v1: l[uvl].uv.copy(), v2: l.link_loop_next[uvl].uv.copy()} if uvl else None
        f = bm.faces.new((v2, v1, new[v1], new[v2]))
        if uvl:
            for fl in f.loops: fl[uvl].uv = uv[v1] if fl.vert in (v1, new[v1]) else uv[v2]


def pillow(ex, T, ez, seed=0.0):
    """베개: 가운데가 통통하고 가장자리는 솔기로 납작하게 모이는 모양 (네 귀는 살짝 뾰족, 가운데는 머리 자국). 바닥이 y=0"""
    bm = bmesh.new(); n = 22; m = 16; seam = T * .36; top = {}; bot = {}
    for i in range(n + 1):
        for j in range(m + 1):
            u = i / n * 2 - 1; v = j / m * 2 - 1; r = (abs(u) ** 8 + abs(v) ** 8) ** .125; k = max(abs(u), abs(v)) / r if r > 1e-6 else 1
            u2, v2 = u * k, v * k; prof = max(0.0, (1 - u * u) * (1 - v * v)) ** .4
            x = ex * u2 * (1 - .07 * abs(u2) ** 3 * (1 - v2 * v2)); z = ez * v2 * (1 - .09 * abs(v2) ** 3 * (1 - u2 * u2))   # 옆선은 안으로 살짝 휘고 귀는 나온다
            w = noise.noise(Vector((u * 2.3 + seed * 5.1, v * 3.1, seed * 2.7)))
            crease = (1 - prof) * prof * 4 * .012 * math.sin((math.atan2(v * ez, u * ex) * 9) + w * 3 + seed)                        # 귀에서 가운데로 가는 잔주름
            y = seam + (T - seam) * prof - T * .15 * math.exp(-((u / .5) ** 2 + (v / .6) ** 2)) * prof + w * .006 * prof + crease
            edge = i in (0, n) or j in (0, m)
            top[i, j] = bm.verts.new((x, seam if edge else y, z))
            bot[i, j] = top[i, j] if edge else bm.verts.new((x, seam - seam * min(1.0, prof ** .35 * 1.15), z))
    f0 = None
    for i in range(n):
        for j in range(m):
            f = bm.faces.new((top[i, j], top[i, j + 1], top[i + 1, j + 1], top[i + 1, j]))
            if i == n // 2 and j == m // 2: f0 = f
            bm.faces.new((bot[i, j], bot[i + 1, j], bot[i + 1, j + 1], bot[i, j + 1]))
    _up(bm, f0)
    return bm


def duvet(a, s, y0, head, foot, wm, sides, footp, seed=0.0):
    """이불: 매트리스 위에 펴서 덮고, 옆과 발치로 흘러내려 주름지며 늘어진 천. 머리 쪽은 한 번 접어 넘긴 단.
    a = 침대의 긴 축(0|2), s = 발치 방향(±1), y0 = 매트리스 윗면, head·foot = 머리 쪽 끝·매트리스 발치 끝 (긴 축 좌표 × s),
    wm = 매트리스 반 폭, sides = {+1|-1: (옆으로 비켜 갈 거리, 늘어지는 길이)}, footp = 발치의 것. 늘어지는 길이가 0이면 그쪽은 모서리만 감싸고 끝난다"""
    o = 2 - a; rr = .05; th = .034; th2 = .042; band = .27; cell = .038; ay = .065; tile = .73
    l0 = foot - rr - head; w0 = wm - rr
    arc = lambda ax: math.pi / 2 * math.sqrt((ax * ax + ay * ay) / 2)
    par = {k: (rr + r, h, arc(rr + r) + max(h - ay, 0) if h > 0 else arc(rr) * .75) for k, (r, h) in list(sides.items()) + [(0, footp)]}   # (비켜 갈 거리, 늘어짐, 천 길이)
    q0 = -(w0 + par[-1][2]); q1 = w0 + par[1][2]; p1 = l0 + par[0][2]
    nq = max(8, round((q1 - q0) / cell)); np_ = max(8, round(p1 / cell)); bm = bmesh.new(); uvl = bm.loops.layers.uv.new('uv'); V = {}; UV = {}
    for i in range(np_ + 1):
        for j in range(nq + 1):
            P = p1 * i / np_; Q = q0 + (q1 - q0) * j / nq; sg = 1 if Q >= 0 else -1; S = par[sg]; F = par[0]
            ex = max(abs(Q) - w0, 0.0); ez = max(P - l0, 0.0); nx = ex / S[2]; nz = ez / F[2]; d = (nx ** 3 + nz ** 3) ** (1 / 3)
            if d > 1:                                                                         # 귀퉁이는 둥글게: 넘치는 격자는 단 끝선으로 모은다
                ex /= d; ez /= d; nx /= d; nz /= d; P = min(P, l0) + ez; Q = sg * (min(abs(Q), w0) + ex); d = 1.0
            wx = nx * nx / (nx * nx + nz * nz) if d > 1e-9 else 1.0; mix = lambda k: S[k] * wx + F[k] * (1 - wx)
            ax, hang, H = mix(0), mix(1), mix(2); sa = d * H; Lq = arc(ax)
            if sa < Lq: t = sa / Lq * math.pi / 2; lat = ax * math.sin(t); drop = ay * (1 - math.cos(t))
            else: lat = ax; drop = ay + (sa - Lq)
            g = _sm(.04, .26, drop) if hang > 0 else 0.0                                     # 늘어진 만큼 주름이 커진다
            tp = min(P, l0) + math.atan2(nz, nx) * .3 + (w0 - min(abs(Q), w0)) * (1 if ez > 0 else 0)      # 가장자리를 따라 도는 길이 (주름이 귀퉁이에서 끊기지 않게)
            nn = noise.noise(Vector((P * 1.7 + seed, Q * 1.7, drop * 2.0 + seed * 3)))
            wave = math.sin(tp * math.tau / .47 + nn * 2.6); lat += g * (.026 * wave * (.75 + .5 * nn) + .016 * nn + .012); drop -= g * .018 * math.cos(tp * math.tau / .47 + nn * 2.6 + 1.1)
            fade = 1 - _sm(0, .1, drop)                                                       # 위에 놓인 부분에만 누빔·잔주름
            puff = .011 * (abs(math.sin(math.pi * P / .34)) * abs(math.sin(math.pi * (Q + .17) / .34))) ** .45
            big = .012 * noise.noise(Vector((P * 2.1 + seed * 2, Q * 2.6, seed))) + .006 * noise.noise(Vector((P * 6.3, Q * 5.1 + seed, 1.7)))
            td = th2 * (1 - _sm(band - .035, band, P + .02 * math.sin(Q * 3.1 + seed)))                                         # 접어 넘긴 단 (머리 쪽이 한 겹 더 두껍다)
            y = y0 + th * (.3 + .7 * math.sqrt(min(P / .04, 1.0))) + (puff + big + td) * fade - drop
            lat += td * (1 - fade); m = math.hypot(ex, ez); dx, dz = (ex / m * sg, ez / m) if m > 1e-9 else (0.0, 0.0)
            p = [0.0, y, 0.0]; p[a] = s * (head + min(P, l0) + dz * lat); p[o] = max(-w0, min(w0, Q)) + dx * lat
            V[i, j] = bm.verts.new(p); UV[V[i, j]] = (Q / tile, P / tile)
    f0 = None
    for i in range(np_):
        for j in range(nq):
            f = bm.faces.new((V[i, j], V[i, j + 1], V[i + 1, j + 1], V[i + 1, j]))
            if i == np_ // 3 and j == nq // 2: f0 = f                                         # 위에 평평하게 놓인 면
            for l in f.loops: l[uvl].uv = UV[l.vert]
    _up(bm, f0); _rim(bm, th * .85)
    return bm


def bed(ms):
    """침대: 매트리스는 폭신한 상자, 베개는 솔기 있는 통통한 베개, 이불은 펴서 덮고 옆으로 늘어진 천 (2026-12-27 사용자 요청 — 상자를 이어 붙인 티가 나지 않게).
    틀은 그대로 (나중에 refine이 모서리를 굴림)"""
    boxes = [(m, Box(m)) for m in ms if m['n'] == 24]
    mat_ = [b for m, b in boxes if MATS[b.mat]['color'] == '#f2eee6' and b.ok]
    if not mat_: return None
    M = max(mat_, key=lambda b: b.vol); out = Out(M)
    Me = local(M, M)[1]; a = 0 if Me.x >= Me.z else 2; o = 2 - a                 # 침대의 긴 쪽, 폭 쪽
    ontop = lambda b: b.ok and b is not M and b.bottom >= M.top - .02
    top = [(b, local(M, b)) for m, b in boxes if ontop(b)]; frame = [local(M, b) for m, b in boxes if b.ok and b is not M and not ontop(b)]
    pil = [(b, c, e) for b, (c, e) in top if MATS[b.mat]['tex'] < 0]; duv = [(b, c, e) for b, (c, e) in top if MATS[b.mat]['tex'] >= 0]
    keep = [m for m in ms if not any(mm is m and (b is M or ontop(b)) for mm, b in boxes)]
    out.add(M.mat, rbox(Me.x, Me.y, Me.z, .05), (0, 0, 0))
    s = (-1 if sum(c[a] for b, c, e in pil) > 0 else 1) if pil else (1 if (duv and duv[0][1][a] >= 0) else -1)       # 발치 방향 = 베개 반대쪽
    for k, (b, c, e) in enumerate(pil):
        bm = pillow(e.x * 1.04, e.y * 2 * 1.45, e.z * 1.04, k * 1.7 + M.c.x); ang = math.radians((3.5, -2.5)[k % 2]); cs, sn = math.cos(ang), math.sin(ang)
        for v in bm.verts: v.co = Vector((v.co.x * cs - v.co.z * sn, v.co.y, v.co.x * sn + v.co.z * cs))
        out.add(b.mat, bm, (c.x, c.y - e.y - .008, c.z), sharp=70)
    for mm, bb in boxes:                                                                # 머리판 (잿빛 천 '#4a5560'의 높은 판): 세로로 누빈 도톰한 판으로
        if bb.ok and bb is not M and not ontop(bb) and MATS[bb.mat]['color'] == '#4a5560' and bb.h[1] > .4:
            c, e = local(M, bb); n = max(3, round((e[o] * 2 + .2) / .27)); w = (e[o] * 2 + .2) / n; put = putter(out, a, o)
            put(mat('#333c46'), (e[a] * .55, e.y, e[o] + .1), (c[a] - s * e[a] * .45, c.y, c[o]), .02)                           # 뒤판 (침대보다 양옆으로 조금 넓게. 누빈 골이 보이게 조금 어둡게)
            for i in range(n): put(bb.mat, (e[a] * .8, e.y - .035, w / 2 - .011), (c[a] + s * e[a] * .4, c.y + .012, c[o] - e[o] - .1 + w * (i + .5)), .045)
            keep = [m for m in keep if m is not mm]
    main = max(duv, key=lambda q: q[2][a], default=None); sides = None                   # 가장 긴 천 = 이불, 나머지 = 그 위 발치에 걸친 담요
    for b, c, e in sorted(duv, key=lambda q: -q[2][a]):
        if sides and b is not main[0]:                                                  # 담요: 이불 위에 한 겹 더, 옆·발치로 이불보다 조금 덜 늘어진다
            sd = {k: (r + .05, max(h - .09, .06) if h > 0 else 0) for k, (r, h) in sides.items()}
            out.add(b.mat, duvet(a, s, Me.y + .045, s * c[a] - e[a], Me[a], Me[o], {1: sd[1], -1: sd[-1]}, sd[0], M.c.x + M.c.z + 5), (0, 0, 0), sharp=80)
            continue
        head = max((s * c2[a] + e2[a] for b2, c2, e2 in pil), default=s * c[a] - e[a] - .1) + .1; y0 = Me.y; floor = min(bb.bottom for mm, bb in boxes) - M.c.y
        lo, hi = min(((l, h) for l, h in ROOMS if all(l[i] - .3 <= M.c[i] <= h[i] + .3 for i in range(3))), key=lambda r: (r[1].x - r[0].x) * (r[1].z - r[0].z), default=(M.c - Vector((99, 99, 99)), M.c + Vector((99, 99, 99))))
        def side(ax_, d, edge):
            """그쪽으로 천이 늘어질 수 있나: (틀을 비켜 갈 거리, 늘어지는 길이). 높은 틀(발판)이나 벽이 막으면 (0, 0)"""
            hang = min(.27, y0 - floor - .12); reach = 0.0
            for c2, e2 in frame:
                if d * c2[ax_] + e2[ax_] <= edge - .01: continue
                if d * c2[ax_] - e2[ax_] >= edge - .06 and c2.y + e2.y > y0 + .03 and e2[2 - ax_] > Me[2 - ax_] * .5: return (0.0, 0.0)   # 발판·옆판이 막음
                if c2.y + e2.y > y0 - hang and d * c2[ax_] - e2[ax_] < edge + .2: reach = max(reach, d * c2[ax_] + e2[ax_] - edge)
            p = [0.0, 0.0, 0.0]; p[ax_] = d * (edge + reach + .12); w = M.c + M.u * p[0] + M.w * p[2]
            if not (lo.x + .15 <= w.x <= hi.x - .15 and lo.z + .15 <= w.z <= hi.z - .15): return (0.0, 0.0)                                    # 벽에 붙은 쪽
            return (reach + .02, hang)
        sides = {1: side(o, 1, Me[o]), -1: side(o, -1, Me[o]), 0: side(a, s, Me[a])}
        bm = duvet(a, s, y0, head, Me[a], Me[o], {1: sides[1], -1: sides[-1]}, sides[0], M.c.x + M.c.z)
        out.add(b.mat, bm, (0, 0, 0), sharp=80)
    return keep + out.meshes(ms[0])


def plant(ms):
    """화분: 원통 → 테두리 있는 화분, 공 → 잎 뭉치 여러 개"""
    pots = [m for m in ms if m['n'] == 64]; balls = [m for m in ms if m['n'] != 64]
    if len(pots) != 1 or not balls: return None
    pc, pe = bbox(pots[0]); R = max(pe.x, pe.z)

    out = Out(Frame(pc))
    out.add(pots[0]['mat'], lathe([(R * .62, -pe.y), (R * .95, pe.y * .72), (R * 1.08, pe.y * .74), (R * 1.08, pe.y), (R * .86, pe.y), (R * .86, pe.y * .8)], 12), sharp=40)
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


def chairs(ms):
    """식탁 의자 (상자 6개씩: 앉는 판·등판·다리 넷) → 방석, 깎은 다리, 등받이 기둥·가로대·등 쿠션"""
    if len(ms) % 6 or any(m['n'] != 24 for m in ms): return None
    res = []
    for k in range(0, len(ms), 6):
        S, back = Box(ms[k]), Box(ms[k + 1]); legs = [Box(m) for m in ms[k + 2:k + 6]]
        if not S.ok: return None
        out = Out(S); bc, be = local(S, back); a, d, o = side_of(S, bc); wood = back.mat; put = putter(out, a, o)
        out.add(S.mat, rbox(S.h[0] - .006, S.h[1] + .014, S.h[2] - .006, .03), (0, .016, 0))          # 방석
        out.add(wood, rbox(S.h[0], .03, S.h[2], .006, 2), (0, -S.h[1] - .02, 0))                       # 앉는 판 틀
        top = bc.y + be.y; posts = []
        for b in legs:
            c, e = local(S, b); out.add(wood, lathe([(.014, -e.y), (.022, e.y * .5), (.025, e.y)], 8), c)
            if c[a] * d > 0: posts.append(c)
        for c in posts:                                                                               # 뒷다리가 위로 이어진 기둥
            put(wood, (.019, (top - S.h[1]) / 2, .019), (c[a], (top + S.h[1]) / 2, c[o]), .007)
        if len(posts) == 2:
            w = abs(posts[0][o] - posts[1][o]) / 2; pa = posts[0][a]
            put(wood, (.016, .04, w + .03), (pa, top - .03, 0), .012)                                 # 위 가로대
            put(wood, (.012, .02, w), (pa, S.h[1] + .11, 0), .006)                                    # 아래 가로대
            y0, y1 = S.h[1] + .15, top - .09
            put(S.mat, (.022, (y1 - y0) / 2, w - .035), (pa - d * .004, (y0 + y1) / 2, 0), .02)       # 등 쿠션
        res += out.meshes(ms[k])
    return res


BALUSTER = [(1, -1), (1, -.88), (.62, -.85), (.8, -.6), (.98, -.4), (.62, -.12), (.5, .3), (.62, .62), (.92, .7), (.6, .76), (1, .82), (1, 1)]


def turn_legs(ms, candles=False):
    """가늘고 긴 상자(난간 살, 식탁·화장대 다리) → 물레로 깎은 기둥. candles: 원통 → 촛대"""
    out = world(); used = []
    for m in ms:
        if m['n'] == 24 and MATS[m['mat']]['tex'] < 0:
            b = Box(m)
            if b.ok and max(b.h[0], b.h[2]) <= .045 and b.h[1] >= .3:
                R = max(b.h[0], b.h[2]) * 1.3
                out.add(b.mat, lathe([(R * f, b.h[1] * y) for f, y in BALUSTER], 10), b.c, sharp=35); used.append(m)
        elif candles and m['n'] == 64:
            c, e = bbox(m); h = e.y
            out.add(m['mat'], lathe([(.05, -h), (.05, -h + .01), (.014, -h + .03), (.02, -h * .35), (.011, -h * .1), (.03, h * .12), (.032, h * .2), (.013, h * .2), (.013, h)], 10), c, sharp=35)
            used.append(m)
    return done(ms, used, out) if used else None


def taper_legs(ms):
    """가늘고 긴 상자(다리) → 아래로 갈수록 가는 다리 (깎은 기둥 대신 — 어른스러운 가구)"""
    out = world(); used = []
    for m in ms:
        if m['n'] != 24: continue
        b = Box(m)
        if b.ok and max(b.h[0], b.h[2]) <= .04 and b.h[1] >= .1:
            R = max(b.h[0], b.h[2]) * 1.25
            out.add(b.mat, lathe([(R * .5, -b.h[1]), (R * .6, -b.h[1] + .015), (R, b.h[1] * .7), (R, b.h[1])], 8), b.c, sharp=40); used.append(m)
    return done(ms, used, out) if used else None


def curtains(ms, shift=0.0):
    """커튼 (무늬 있는 얇은 상자) → 주름 잡힌 천. shift: 전체를 방 쪽으로 이만큼 당긴다 (창턱이 천을 뚫고 나오지 않게)"""
    out = world(); used = []; sv = Vector()
    for m in ms:
        b = gbox(m)
        if not b or MATS[m['mat']]['tex'] < 0: continue
        t = min(range(3), key=lambda i: b.h[i]); v = max(range(3), key=lambda i: abs(b.ax[i].y))
        if t == v or b.h[t] > .06: continue
        aw = b.ax[3 - t - v]; av = b.ax[v] * (1 if b.ax[v].y > 0 else -1); at = aw.cross(av)
        Wd, H, T = b.h[3 - t - v], b.h[v], min(max(b.h[t], .012), .04 if not shift else .014); nx = max(8, int(Wd * 2 / .022)); ny = 6; ph = b.c.x * 3 + b.c.z * 3
        if shift: sv = at * (shift if at.dot(toward(b.c)) > 0 else -shift)
        for side in (1, -1):
            bm = bmesh.new(); g = []
            for j in range(ny + 1):
                A = .012 + .024 * (1 - j / ny); row = []
                for i in range(nx + 1):
                    x = -Wd + 2 * Wd * i / nx
                    row.append(bm.verts.new((x, -H + 2 * H * j / ny, A * math.sin(x / .17 * math.tau + ph) + .4 * A * math.sin(x / .063 * math.tau + 1.3) + side * T)))
                g.append(row)
            for j in range(ny):
                for i in range(nx):
                    q = (g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]); bm.faces.new(q if side > 0 else q[::-1])
            out.add(b.mat, bm, b.c + sv, sharp=179, rot=(aw, av, at), box=b, face=at * side)
        used.append(m)
    if used and shift:                                           # 커튼 봉·덮개도 같이 당긴다
        for m in ms:
            g = gbox(m)
            if g and all(m is not u for u in used): out.add(g.mat, rbox(g.h[0], g.h[1], g.h[2], min(.012, min(g.h) * .35), 2), g.c + sv, rot=g.ax); used.append(m)
    return done(ms, used, out) if used else None


def fireplace(ms):
    """벽난로: 통짜 덩어리 → 양쪽 기둥 + 윗돌 + 진짜로 파인 아궁이 + 장작과 불꽃 + 두 단 선반"""
    bx = [Box(m) for m in ms if m['n'] == 24]
    if len(bx) != 4 or len(ms) != 4 or not all(b.ok for b in bx): return None
    glow = next((b for b in bx if MATS[b.mat]['kind'] == 'basic'), None)
    if not glow: return None
    rest = [b for b in bx if b is not glow]; body = max(rest, key=lambda b: b.vol); rest.remove(body)
    mantel = max(rest, key=lambda b: b.top); fire = [b for b in rest if b is not mantel][0]
    out = Out(body); fc, fe = local(body, fire); a, d, o = side_of(body, fc); put = putter(out, a, o)
    E = body.h; ea, ey, eo = E[a], E[1], E[o]; ow = fe[o]; oh = fc.y + fe.y + ey; stone = body.mat; dark = fire.mat
    pw = (eo - ow) / 2
    for s in (-1, 1):
        put(stone, (ea, ey, pw), (0, 0, s * (ow + pw)))                                   # 양쪽 기둥
        put(stone, (.03, ey - .1, pw * .62), (d * ea, -.02, s * (ow + pw)), .012)         # 기둥 앞 장식 띠
        put(stone, (.045, .06, pw * .8), (d * ea, ey - .1, s * (ow + pw)), .012)          # 기둥 머리
    put(stone, (ea, (2 * ey - oh) / 2, ow + .01), (0, ey - (2 * ey - oh) / 2, 0), 0)      # 아궁이 위 돌
    put(dark, (.02, oh / 2, ow + .01), (-d * ea * .55, -ey + oh / 2, 0), 0)               # 아궁이 안쪽 벽 (그을음)
    put(dark, (ea * .775, .012, ow + .01), (d * ea * .225, -ey + .012, 0), 0)             # 아궁이 바닥
    put(mantel.mat, (.2, .025, eo + .08), (d * (ea + .1), -ey + .025, 0), .012)           # 앞에 깔린 돌
    mc, me = local(body, mantel)
    put(mantel.mat, (me[a], me.y, me[o]), (mc[a], mc.y, mc[o]), .018)
    put(mantel.mat, (me[a] - .05, .035, me[o] - .07), (mc[a], mc.y - me.y - .035, mc[o]), .014)
    wood = mat('#3e2820'); ax = Vector((0, 0, 1)) if o == 2 else Vector((1, 0, 0)); L = ow * .62
    for pa, py in ((-.06, .05), (.07, .05), (0, .125)):
        p = [0, 0, 0]; p[a] = d * (ea * .2 + pa); p[1] = -ey + .024 + py; out.add(wood, lathe([(.04, -L), (.045, -L + .02), (.045, L - .02), (.04, L)], 8), p, rot=basis(ax))
    for i, po in enumerate((-.14, .02, .16)):
        p = [0, 0, 0]; p[a] = d * ea * .2; p[1] = -ey + .3 + .04 * (i % 2); p[o] = po
        out.add(glow.mat, blob(.07, .17 + .03 * (i % 2), .07, i * 3.3 + 1, .4), p, sharp=30)
    return out.meshes(ms[0])


HUB = [(0, -.25), (.03, -.18), (.012, -.08), (.055, .1), (.04, .3), (.018, .45), (.03, .7), (.045, .85), (.012, 1.0)]


def chandelier(ms):
    """샹들리에: 가운데 기둥 + 고리 + 휘어진 팔 + 촛대 받침 + 초 + 불꽃 모양 전구"""
    out = world(); chain, rings, candles, bulbs = [], [], [], []
    for m in ms:
        c, e = bbox(m)
        (chain if m['n'] == 24 else bulbs if MATS[m['mat']]['kind'] == 'basic' else rings if e.x > .15 else candles).append((m, c, e))
    if not rings or not bulbs: return None
    metal = rings[0][0]['mat']; cx, cz = rings[0][1].x, rings[0][1].z
    ylo = min(c.y for m, c, e in rings); yhi = max(c.y for m, c, e in rings)
    top = max(c.y + e.y for m, c, e in chain) if chain else room(rings[0][1])[1]
    h0, h1 = ylo - .1, yhi + .16
    out.add(metal, lathe([(r, h0 + t * (h1 - h0)) for r, t in HUB], 12), (cx, 0, cz), sharp=35)
    out.add(chain[0][0]['mat'] if chain else metal, tube([(cx, h1 - .01, cz), (cx, top, cz)], .009, 6))
    out.add(metal, lathe([(0, -.05), (.03, -.045), (.075, -.012), (.075, 0)], 12), (cx, top, cz), sharp=35)       # 천장 받침
    for m, c, e in rings:
        R = e.x - .012; out.add(metal, torus(R, .014), (cx, c.y, cz))
        for i in range(6 if R > .5 else 4):
            an = i / (6 if R > .5 else 4) * math.tau + .4
            out.add(metal, tube([(cx, c.y + .03, cz), (cx + math.cos(an) * R, c.y, cz + math.sin(an) * R)], .006, 6))
    for m, c, e in bulbs:
        cd = min(candles, key=lambda q: (q[1].x - c.x) ** 2 + (q[1].z - c.z) ** 2) if candles else None
        base = cd[1].y - cd[2].y if cd else c.y - e.y
        out.add(metal, tube(curve((cx, ylo + .02, cz), (cx + (c.x - cx) * .55, base - .17, cz + (c.z - cz) * .55), (c.x, base - .012, c.z)), .008, 6))
        out.add(metal, lathe([(0, -.014), (.02, -.01), (.034, .004), (.036, .012), (.026, .012)], 10), (c.x, base, c.z), sharp=35)
        if cd: out.add(cd[0]['mat'], lathe([(.012, 0), (.012, c.y - e.y - base + .01)], 8), (c.x, base + .01, c.z))
        rx, ry = e.x * .78, e.y * 1.3
        out.add(m['mat'], lathe([(0, -ry), (rx * .8, -ry * .5), (rx, -ry * .1), (rx * .7, ry * .4), (rx * .28, ry * .8), (0, ry * 1.15)], 10), c + Vector((0, e.y * .25, 0)), sharp=60)
    return out.meshes(ms[0])


def lamp(ms):
    """전등 (기둥 원통 + 빛나는 갓 원통) → 받침·기둥 + 속이 빈 갓"""
    shades = [m for m in ms if m['n'] == 64 and MATS[m['mat']]['kind'] == 'basic']
    if not shades: return None
    out = world(); used = []
    for s in shades:
        sc, se = bbox(s); ri = round_info(s); prof = ri[3] if ri and ri[0] == 'lathe' else None
        rb = prof[0][1] if prof else se.x; rt = prof[-1][1] if prof else se.x * .6
        out.add(s['mat'], lathe([(rb, -se.y), (rt, se.y), (rt - .006, se.y), (rb - .006, -se.y)], 16, closed=True), sc, sharp=40); used.append(s)
        poles = [m for m in ms if m['n'] == 64 and m is not s and MATS[m['mat']]['kind'] != 'basic']
        if not poles: continue
        pole = min(poles, key=lambda m: (bbox(m)[0] - sc).length); pc, pe = bbox(pole); h = pe.y
        if h > .5: pr = [(.13, -h), (.13, -h + .015), (.03, -h + .04), (.014, -h + .09), (.014, h * .5), (.024, h * .52), (.014, h * .54), (.014, h)]      # 키 큰 스탠드
        else: R = max(pe.x * 1.7, .05); pr = [(R * .8, -h), (R * .85, -h + .012), (R * .5, -h + .03), (R, -h * .3), (R * .8, h * .2), (R * .3, h * .55), (R * .25, h)]
        out.add(pole['mat'], lathe(pr, 12), pc, sharp=40); used.append(pole)
    return done(ms, used, out)


def sconce(ms):
    """벽등 (상자 + 공) → 벽 받침 + 휜 팔 + 받침 접시 + 불꽃 모양 전구"""
    bx = [m for m in ms if m['n'] == 24]; bl = [m for m in ms if m['n'] == 99]
    if len(bx) != 1 or len(bl) != 1: return None
    c, e = bbox(bx[0]); bc, be = bbox(bl[0]); n = toward(c); metal = bx[0]['mat']; out = world()
    n = Vector((1 if n.x > 0 else -1, 0, 0)) if abs(n.x) > abs(n.z) else Vector((0, 0, 1 if n.z > 0 else -1))
    back = c - n * abs(e.dot(n)); cup = Vector((c.x, c.y + e.y - .02, c.z)) + n * .03
    out.add(metal, rbox(.012, .1, .045, .01, 2), back + n * .012 + Vector((0, .01, 0)), rot=(n, UP, n.cross(UP)))
    out.add(metal, tube(curve(back + n * .02 - Vector((0, .04, 0)), back + n * .12 - Vector((0, .1, 0)), cup - Vector((0, .012, 0))), .008, 6))
    out.add(metal, lathe([(0, -.014), (.02, -.01), (.036, .004), (.038, .012), (.026, .012)], 10), cup, sharp=35)
    rx, ry = be.x * .7, be.y * 1.1
    out.add(bl[0]['mat'], lathe([(0, -ry), (rx * .8, -ry * .5), (rx, -ry * .1), (rx * .7, ry * .4), (rx * .28, ry * .8), (0, ry * 1.15)], 10), cup + Vector((0, ry + .012, 0)), sharp=60)
    return out.meshes(ms[0])


def pendant(ms):
    """펜던트 조명의 갓 → 속이 빈 종 모양"""
    out = world(); used = []
    for m in ms:
        ri = round_info(m)
        if m['n'] != 88 or not ri or ri[0] != 'lathe': continue
        c, e = bbox(m); h = e.y; rb = ri[3][0][1]; rt = max(ri[3][-1][1], .03); o = [(rb, -h), (rb * .93, -h * .3), (rt * 1.25, h * .55), (rt, h)]
        out.add(m['mat'], lathe(o + [(r - .007, y) for r, y in o[::-1]], 16, closed=True), c, sharp=40); used.append(m)
    return done(ms, used, out) if used else None


BOOKS = ('#7a2f2f', '#2f4a3a', '#2c3a5a', '#8a6a3a', '#5a3a2a', '#b8a98a', '#5a2f4a', '#3a3a3a')


def bookcase(ms):
    """책장 (상자 + 책 그림 한 장) → 옆판·선반·뒤판이 있는 진짜 책장 + 한 권씩 꽂힌 책"""
    boxes = [m for m in ms if m['n'] == 24]; planes = [m for m in ms if m['n'] == 4]
    if not boxes or len(boxes) != len(planes): return None
    rnd = random.Random(7); cols = [mat(c, tag='book') for c in BOOKS]; NOLM.update(cols); res = []
    for m in boxes:
        b = Box(m)
        if not b.ok: return None
        pc = bbox(min(planes, key=lambda p: (bbox(p)[0] - b.c).length))[0] - b.c
        a, d, o = side_of(b, Vector((pc.dot(b.u), pc.y, pc.dot(b.w)))); out = Out(b); put = putter(out, a, o)
        ea, ey, eo = b.h[a], b.h[1], b.h[o]; t = .035; wood = b.mat
        put(wood, (.012, ey, eo), (-d * (ea - .012), 0, 0), 0)                               # 뒤판
        for s in (-1, 1): put(wood, (ea, ey, t / 2), (0, 0, s * (eo - t / 2)), .008)          # 옆판
        put(wood, (ea + .02, .035, eo + .02), (d * .01, ey - .035, 0), .012)                 # 윗머리
        put(wood, (ea, .05, eo), (0, -ey + .05, 0), .006)                                    # 밑단
        y0 = -ey + .1; n = 6; H = (ey - .07 - y0) / n; wi = eo - t
        for k in range(n):
            ys = y0 + k * H
            if k: put(wood, (ea - .02, .012, wi), (-d * .01, ys - .012, 0), 0)               # 선반
            x = -wi + .01
            while x < wi - .06:
                if rnd.random() < .07: x += rnd.uniform(.05, .12); continue                  # 빈 자리
                w = rnd.uniform(.024, .055); h = min(H - .05, rnd.uniform(.2, .31)); dp = rnd.uniform(.14, .2)
                put(rnd.choice(cols), (dp / 2, h / 2, w / 2 - .0015), (d * (ea - .035 - dp / 2), ys + h / 2, x + w / 2), 0)
                x += w
        res += out.meshes(m)
    return res


CABINETS = {'책상': (1, 3, False), '로비/콘솔': (3, 1, False), '식당/찬장': (4, 2, True), '손님방/옷장': (3, 1, True), '손님방/협탁': (1, 2, False),
            '미희방/협탁': (1, 2, False), '미희방/옷장': (3, 1, True), '미희방/서랍장': (2, 3, False)}   # (세로 칸, 가로 칸, 윗머리·밑단)


def cabinet(name, ms):
    """민짜 상자 가구 → 서랍·문짝 판과 손잡이를 붙이고 (찬장·옷장은) 윗머리와 들어간 밑단"""
    cols, rows, crown = next(v for k, v in CABINETS.items() if k in name)
    bx = [(m, Box(m)) for m in ms if m['n'] == 24]
    if not bx or not all(b.ok for m, b in bx): return None
    bodies = [(m, b) for m, b in bx if b.h[1] > .2]; tops = [b for m, b in bx if b.h[1] <= .2]
    if not bodies: return None
    ref = tops[0] if tops else bodies[0][1]; tw = toward(ref.c)
    f = (ref.w if ref.h[0] > ref.h[2] * 1.15 else ref.u if ref.h[2] > ref.h[0] * 1.15 else (ref.u if abs(tw.dot(ref.u)) > abs(tw.dot(ref.w)) else ref.w)).copy()
    if f.dot(tw) < 0: f = -f
    gold = mat('#c9a24a'); darkw = mat('#3e2820'); used = []; res = []
    for m, b in bodies:
        G = gbox(m); tex = G if MATS[b.mat]['tex'] >= 0 else None
        a = 0 if abs(f.dot(b.u)) > .7 else 2; d = 1 if f.dot(b.u if a == 0 else b.w) > 0 else -1; o = 2 - a
        if min(b.h[a], b.h[o]) < .1: continue                                           # 옆판·다리·문에 붙인 거울처럼 좁거나 얇은 것은 서랍을 달지 않는다
        out = Out(b); put = putter(out, a, o); ea, ey, eo = b.h[a], b.h[1], b.h[o]; y0, y1 = -ey, ey
        if crown:
            put(darkw, (ea - .03, .04, eo - .03), (0, -ey + .04, 0), 0); y0 += .08
            put(darkw, (ea + .02, .025, eo + .02), (d * .005, ey - .025, 0), .01); y1 -= .05
        put(b.mat, (ea, (y1 - y0) / 2, eo), (0, (y0 + y1) / 2, 0), .012, box=tex)
        cw = (2 * eo - .06) / cols; hs = [(y1 - y0 - .06) * q for q in ((.27, .73) if (rows == 2 and crown) else [1 / rows] * rows)]; y = y1 - .03
        for r, hh in enumerate(hs):
            for c in range(cols):
                oc = -eo + .03 + cw * (c + .5); yc = y - hh / 2
                put(b.mat, (.009, hh / 2 - .012, cw / 2 - .012), (d * (ea + .004), yc, oc), .006, box=tex, face=f if tex else None)
                door = hh > .5
                ko = oc + (cw / 2 - .06) * (1 if c % 2 == 0 else -1) if door and cols > 1 else oc
                p = [0, 0, 0]; p[a] = d * (ea + .024); p[1] = yc; p[o] = ko; out.add(gold, ball(.016, .016, 6, 10), p, sharp=80)
            y -= hh
        used.append(m); res += out.meshes(m)
    return [x for x in ms if all(x is not u for u in used)] + res


def faucet(ms):
    """수도꼭지 (원통 + 상자) → 거위 목처럼 휜 대롱"""
    cyl = [m for m in ms if m['n'] == 64]
    if len(cyl) != 1: return None
    c, e = bbox(cyl[0]); top = c + Vector((0, e.y, 0)); base = c - Vector((0, e.y, 0))
    sp = [m for m in ms if m['n'] == 24 and m['mat'] == cyl[0]['mat'] and bbox(m)[0].y > top.y - .06 and (bbox(m)[0] - top).length < .3]
    if not sp: return None
    dv = bbox(sp[0])[0] - c; dv.y = 0; L = dv.length * 2; dn = dv.normalized(); out = world(); k = Vector((0, .05, 0))
    tip = top + dn * L - Vector((0, .03, 0))
    out.add(cyl[0]['mat'], tube([base, top - k] + curve(top - k, top + k * 1.4 + dn * L * .5, tip, 7)[1:] + [tip - Vector((0, .035, 0))], .013, 8))
    out.add(cyl[0]['mat'], lathe([(.032, 0), (.032, .012), (.016, .025)], 10), base, sharp=40)
    return done(ms, [cyl[0], sp[0]], out)


def kettle(ms):
    """주전자: 몸통(물레 모양) + 휜 손잡이 + 주둥이"""
    body = [m for m in ms if m['n'] == 88]; bx = [m for m in ms if m['n'] == 24]
    if len(body) != 1 or len(bx) != 2: return None
    c, e = bbox(body[0]); R, h = max(e.x, e.z), e.y; out = world()
    out.add(body[0]['mat'], lathe([(R * .8, -h), (R, -h * .75), (R * .98, -h * .1), (R * .7, h * .55), (R * .45, h * .7), (R * .45, h * .76), (R * .1, h * .82), (R * .14, h * 1.02), (0, h * 1.05)], 14), c, sharp=40)
    for m in bx:
        bc, be = bbox(m); dv = bc - c
        if dv.y > h * .6:                                                                  # 손잡이: 위로 휜 대롱
            ax = X if be.x > be.z else Z; L = max(be.x, be.z) + .02
            out.add(m['mat'], tube(curve(c + Vector((0, h * .6, 0)) - ax * L, c + Vector((0, h * 2.1, 0)), c + Vector((0, h * .6, 0)) + ax * L, 8), .009, 6))
        else:                                                                              # 주둥이
            dv.y = 0; dn = dv.normalized()
            out.add(m['mat'], tube([c + dn * R * .7 - Vector((0, h * .3, 0)), c + dn * (R + .04) + Vector((0, h * .2, 0)), c + dn * (R + .075) + Vector((0, h * .6, 0))], [.024, .017, .012], 8))
    return done(ms, body + bx, out)


def bowl(ms):
    """과일 그릇 → 속이 파인 그릇"""
    b = [m for m in ms if m['n'] == 88]
    if len(b) != 1: return None
    c, e = bbox(b[0]); R, h = max(e.x, e.z), e.y; out = world()
    out.add(b[0]['mat'], lathe([(0, -h), (R * .38, -h), (R * .8, -h * .2), (R, h), (R - .01, h), (R * .78, -h * .05), (R * .32, -h + .016), (0, -h + .016)], 16), c, sharp=40)
    return done(ms, b, out)


def globe(ms):
    """지구본: 받침 + 기둥 + 지구를 감싼 반고리"""
    st = [m for m in ms if m['n'] == 64]; sp = [m for m in ms if m['n'] == 99]
    if len(st) != 1 or len(sp) != 1: return None
    c, e = bbox(st[0]); h = e.y; gc, ge = bbox(sp[0]); R = ge.y * 1.08; out = world(); metal = st[0]['mat']
    out.add(metal, lathe([(.14, -h), (.14, -h + .02), (.035, -h + .05), (.018, -h * .5), (.032, -h * .45), (.018, -h * .4), (.018, h)], 12), c, sharp=40)
    out.add(metal, tube([gc + Vector((math.sin(t) * R, -math.cos(t) * R, 0)) for t in (.4 + i / 12 * math.pi for i in range(13))], .009, 6))
    out.add(sp[0]['mat'], ball(ge.x, ge.y, 12, 20), gc, sharp=80)
    return done(ms, st + sp, out)


def bottles(ms):
    """와인 병 (누운 원통) → 목이 가는 병. 목은 장 앞쪽으로"""
    out = world(); used = []; rack = [bbox(m)[0] for m in ms if m['n'] == 24]
    rc = sum(rack, Vector()) / max(len(rack), 1)
    for m in ms:
        ri = round_info(m)
        if m['n'] != 52 or not ri or ri[0] != 'lathe': continue
        _, a, c0, prof = ri; L = prof[-1][0]; r = max(q for h, q in prof); f = toward(rc)
        if a.dot(f) < 0: a = -a
        out.add(m['mat'], lathe([(r * .9, -L), (r, -L + .012), (r, L * .15), (r * .38, L * .45), (r * .38, L * .88), (r * .46, L * .9), (r * .46, L)], 10), c0, rot=basis(a), sharp=40)
        used.append(m)
    return done(ms, used, out) if used else None


def painting(ms):
    """액자 (상자 + 그림 한 장) → 그림 둘레로 도드라진 테두리"""
    fr = [m for m in ms if m['n'] == 24]; pl = [m for m in ms if m['n'] == 4]
    if len(fr) != 1 or len(pl) != 1: return None
    b = gbox(fr[0])
    if not b: return None
    pc = bbox(pl[0])[0]; P = _f32(pl[0]['P']); pts = [Vector(P[i:i + 3]) for i in range(0, 12, 3)]
    t = min(range(3), key=lambda i: b.h[i]); i, j = [k for k in range(3) if k != t]
    dep = (pc - b.c).dot(b.ax[t]); f = 1 if dep > 0 else -1; dep = abs(dep)
    pi = max(abs((p - pc).dot(b.ax[i])) for p in pts); pj = max(abs((p - pc).dot(b.ax[j])) for p in pts); bi, bj = b.h[i] - pi, b.h[j] - pj
    if bi < .01 or bj < .01: return None
    out = world(); dt = (dep + .016 + b.h[t]) / 2; ct = f * (dep + .016 - dt)
    for s in (-1, 1):
        for u in (i, j):
            h = [0, 0, 0]; p = [0, 0, 0]; h[t] = dt; p[t] = ct
            if u == i: h[i] = b.h[i]; h[j] = bj / 2; p[j] = s * (b.h[j] - bj / 2); bw = bj
            else: h[j] = pj; h[i] = bi / 2; p[i] = s * (b.h[i] - bi / 2); bw = bi
            out.add(b.mat, rbox(h[0], h[1], h[2], min(.014, bw * .3), 2), b.c + b.ax[0] * p[0] + b.ax[1] * p[1] + b.ax[2] * p[2], rot=b.ax)
    return done(ms, fr, out)


def vase(ms):
    """꽃병 (원통) → 배가 부른 병"""
    out = world(); used = []
    for m in ms:
        if m['n'] != 64 or MATS[m['mat']]['color'] != '#e9e3d8': continue
        c, e = bbox(m); R, h = max(e.x, e.z), e.y
        out.add(m['mat'], lathe([(R * .6, -h), (R * 1.0, -h * .55), (R * 1.08, -h * .15), (R * .55, h * .55), (R * .48, h * .8), (R * .7, h)], 12), c, sharp=50); used.append(m)
    return done(ms, used, out) if used else None


def pouf(ms):
    """화장대 의자 (원통) → 둥근 방석 의자"""
    if len(ms) != 1 or ms[0]['n'] != 64: return None
    c, e = bbox(ms[0]); R, h = max(e.x, e.z), e.y; out = world(); wood = mat('#3e2820')
    out.add(ms[0]['mat'], lathe([(R * .86, -h * .55), (R, -h * .3), (R, h * .45), (R * .93, h * .8), (R * .7, h * .97), (0, h)], 16), c, sharp=50)
    out.add(ms[0]['mat'], torus(R * .97, .012, 16), c + Vector((0, h * .45, 0)))
    for i in range(4):
        an = i * math.tau / 4 + .785
        out.add(wood, lathe([(.016, -h), (.026, -h * .5)], 8), c + Vector((math.cos(an) * R * .62, 0, math.sin(an) * R * .62)))
    return out.meshes(ms[0])


def pedestal(ms):
    """둥근 탁자의 기둥 (원통) → 깎은 기둥 + 넓은 발"""
    out = world(); used = []
    for m in ms:
        c, e = bbox(m)
        if m['n'] != 64 or e.y < .2: continue
        h = e.y
        out.add(m['mat'], lathe([(.2, -h), (.2, -h + .018), (.06, -h + .05), (.035, -h * .55), (.06, -h * .2), (.034, h * .3), (.03, h * .8), (.1, h)], 14), c, sharp=40); used.append(m)
    return done(ms, used, out) if used else None


RADIUS = {'난간': .02, '냉장고': .03, '식탁': .02, '전자레인지': .015, '벤치': .05}    # 이름에 이 말이 든 물건의 상자는 모서리를 이만큼 굴린다


def special(name, ms):
    """이름 규칙: 어떤 물건을 어떤 모양으로 다시 만들지"""
    if name.startswith('미희방/'):                                   # 언니 방 (어른스러운 가구): 깎은 기둥 대신 곧게 가늘어지는 다리, 서랍 달린 협탁·책상에 스탠드
        if '협탁' in name or name == '미희방/책상': return cabinet(name, lamp(ms) or ms)
        if name in ('미희방/화장대', '미희방/침대 벤치'): return taper_legs(ms)
        if name == '미희방/화장대 의자': return pouf(ms)
        if name == '미희방/의자': return chairs(ms)
    if '소파' in name or '안락의자' in name or name == '서재/의자': return seat(ms)
    if '침대' in name: return bed(ms)
    if '화분' in name: return plant(ms)
    if name == '거실/탁자': return table(ms)
    if '의자 6개' in name: return chairs(ms)
    if name == '식당/식탁': return turn_legs(ms, candles=True)
    if '난간' in name or '화장대' in name: return turn_legs(ms)
    if '캐노피' in name: return curtains(ms)
    if '커튼' in name: return curtains(ms, .12)
    if '큰 창' in name: return curtains(ms)
    if '벽등' in name: return sconce(ms)
    if '벽난로' in name: return fireplace(ms)
    if '샹들리에' in name: return chandelier(ms)
    if '스탠드' in name or name == '소희방/협탁': return lamp(ms)
    if name == '손님방/협탁': return cabinet(name, lamp(ms) or ms)
    if '펜던트' in name: return pendant(ms)
    if '책장' in name: return bookcase(ms)
    if any(k in name for k in CABINETS): return cabinet(name, ms)
    if '싱크대' in name: return faucet(ms)
    if '주전자' in name: return kettle(ms)
    if '진수성찬' in name or '과일' in name:                        # 음식 (sp_food.py)
        import sp_food
        return sp_food.feast(ms) if '진수성찬' in name else sp_food.fruitbowl(ms)
    if '지구본' in name: return globe(ms)
    if '와인' in name: return bottles(ms)
    if any(k in name for k in ('풍경화', '초상화', '그림')): return painting(ms)
    if name in ('소희방/서랍장', '복도/콘솔'): return vase(ms)
    if name == '소희방/의자': return pouf(ms)
    if '둥근 탁자' in name: return pedestal(ms)
    return None


def remake(obj, ms):
    """물건 하나(또는 문짝 하나)의 조각들(ms)을 받아 다듬은 조각들을 돌려준다. 벽·바닥 같은 구조물은 None (그대로)"""
    if obj['struct']: return None
    name = obj['name']; res = None
    if not ms[0]['door']:
        try: res = special(name, ms)
        except Exception as e: print('FURNITURE 실패 (원래 모양 유지):', name, repr(e))
    out = world(); keep = []; r = next((v for k, v in RADIUS.items() if k in name), None)
    for m in (res if res is not None else ms):
        ok = False
        if not m.get('_new'):
            try: ok = refine(m, out, r)
            except Exception as e: print('FURNITURE 조각 실패:', name, m['n'], repr(e))
        if not ok: keep.append(m)
    return keep + out.meshes(ms[0])
