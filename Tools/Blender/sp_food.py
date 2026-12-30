# 음식 다듬기 — 목업의 "공·원통으로 흉내 낸" 음식을 블렌더에서 진짜 음식처럼 다시 만든다 (sp_furniture.special이 부름. 2026-12-31 사용자 요청)
#   진수성찬(식탁 위): 테두리 있는 접시 + 구운 자국 난 스테이크·버터·소스·아스파라거스·알감자·방울토마토 + 포도주 잔 + 포크·나이프·냅킨,
#     통구이(닭: 몸통·다리·뼈 끝·날개 + 은쟁반·상추·레몬), 빵 바구니(엮은 바구니·천·바게트·둥근 빵·크루아상), 수프 그릇(손잡이·뚜껑), 포도주 병(라벨), 촛대
#   과일 그릇: 오렌지·사과·배 + 포도송이
#   자리·크기는 목업의 도형을 따른다 (도형의 색·꼭짓점 수로 무엇인지 알아본다 — 목업의 '다이닝룸/진수성찬', 보관함 fruitBowl 코드와 짝). 좌표는 목업 기준 (y가 위).
import bmesh, math
from mathutils import Vector, noise
import sp_furniture as F

UP = Vector((0, 1, 0))
col = lambda m: F.MATS[m['mat']]['color']
V = lambda x, y, z: Vector((x, y, z))


def yrot(t):
    """y축 둘레로 t만큼 돌린 세 방향 (Out.add의 rot)"""
    return (V(math.cos(t), 0, math.sin(t)), UP, V(-math.sin(t), 0, math.cos(t)))


def slab(sx, sy, sz, seed, rough=.16, bump=.05, sub=3):
    """납작하고 울퉁불퉁한 덩어리 (스테이크·소스·빵): 반 크기 (sx, sz), 두께 sy, 바닥이 y=0"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    for v in bm.verts:
        p = v.co.copy(); a = math.atan2(p.z, p.x)
        k = 1 + rough * noise.noise(V(math.cos(a) * 1.3 + seed * 3.1, math.sin(a) * 1.3, seed * .7))
        yy = math.copysign(abs(p.y) ** .45, p.y) * .5 + .5
        b = bump * noise.noise(V(p.x * 3 + seed, p.z * 3, 1.3 + seed)) * max(p.y, 0)
        v.co = V(p.x * sx * k, (yy + b) * sy, p.z * sz * k)
    return bm


def squash(bm, sx=1, sy=1, sz=1):
    for v in bm.verts: v.co = V(v.co.x * sx, v.co.y * sy, v.co.z * sz)
    return bm


def flame(out, m, c, e):
    rx, ry = e.x * .8, e.y * 1.2
    out.add(m['mat'], F.lathe([(0, -ry), (rx * .8, -ry * .5), (rx, -ry * .1), (rx * .7, ry * .4), (rx * .28, ry * .8), (0, ry * 1.15)], 10), c, sharp=60)


# ---------------- 진수성찬 ----------------

def setting(out, m, c, e, tc, k):
    """한 사람 몫: 접시 + (그 위 음식은 따로) + 포크·나이프·냅킨. tc = 식탁 가운데 쪽 방향(±x)"""
    R = max(e.x, e.z); y0 = c.y - e.y; gold = F.mat('#c9a24a'); silver = F.mat('#c9ccd2'); nap = F.mat('#6c2e35')
    out.add(m['mat'], F.lathe([(0, 0), (R * .52, 0), (R * .58, .006), (R * .97, .021), (R, .025), (R * .97, .028), (R * .62, .0125), (R * .55, .009), (0, .009)], 22), (c.x, y0, c.z), sharp=35)
    out.add(gold, F.torus(R * .985, .0022, 22, 5), (c.x, y0 + .0262, c.z))                           # 금테
    for side, kind in ((1, 'knife'), (-1, 'fork')):                                                   # 앉은 사람 기준 오른쪽에 나이프, 왼쪽에 포크 (냅킨 위)
        z = c.z + side * tc * (R + .05); x = c.x
        if kind == 'fork':
            out.add(nap, F.rbox(.075, .004, .034, .003, 2), (x, y0 + .004, z))
            out.add(silver, F.rbox(.045, .002, .0045, .002, 2), (x - tc * .03, y0 + .01, z))
            for dz in (-.006, 0, .006): out.add(silver, F.rbox(.02, .0015, .0015, 0, 1), (x + tc * .035, y0 + .01, z + dz))
            out.add(silver, F.rbox(.006, .0018, .0085, .0015, 2), (x + tc * .013, y0 + .01, z))
        else:
            out.add(silver, F.rbox(.04, .003, .005, .002, 2), (x - tc * .04, y0 + .003, z))
            out.add(silver, F.rbox(.05, .0012, .0075, .001, 2), (x + tc * .05, y0 + .002, z))
    return y0 + .009                                                                                 # 음식이 놓이는 높이


def steak(out, c, e, y, k):
    brown = F.mat('#6b3a24'); char = F.mat('#2e1a12'); fat = F.mat('#d9b98a'); butter = F.mat('#f4e08a')
    sx, sz, th = e.x * .98, e.z * 1.05, .024; t = .5 + .35 * k
    out.add(brown, slab(sx, th, sz, k * 1.7 + .3), (c.x, y, c.z), sharp=60, rot=yrot(t * .3))
    R = yrot(t * .3 + .65)
    for i in (-1, 0, 1):                                                                              # 석쇠 자국
        p = V(c.x, y + th * .985, c.z) + R[0] * (i * sx * .42)
        out.add(char, F.rbox(.0045, .0025, sz * (.62 - .12 * abs(i)), .002, 1), p, rot=R)
    Rf = yrot(t * .3)
    out.add(fat, F.tube([V(c.x, y + th * .55, c.z) + Rf[0] * (math.cos(a) * sx * .97) + Rf[2] * (math.sin(a) * sz * .97) for a in (2.2 + i * .22 for i in range(8))], [.003, .006, .007, .007, .007, .007, .006, .003], 6))   # 한쪽 가장자리의 비계
    out.add(butter, F.rbox(.013, .006, .011, .004, 2), (c.x + .012, y + th * 1.02 + .004, c.z - .008), rot=yrot(.5))


def sides(out, by, c0, y, k):
    """곁들임: 소스 웅덩이, 아스파라거스, 알감자·방울토마토"""
    sauce = F.mat('#4a2416'); green = F.mat('#6f9356'); tip = F.mat('#4c7040'); gold = F.mat('#d9a64a'); red = F.mat('#c23b2e'); herb = F.mat('#3f6a3a')
    for name, (c, e) in by.items():
        if name == 'sauce': out.add(sauce, slab(e.x * 1.25, .004, e.z * 1.6, k + 4, .3, 0, 2), (c.x + .02, y, c.z + .035), sharp=40)
        elif name == 'green':
            for i in range(4):
                a = .5 + .16 * (i - 1.5) + k; d = V(math.cos(a), 0, math.sin(a)); p0 = V(c.x, y + .006 + .004 * (i % 2), c.z) - d * .05 + V(0, 0, .009 * (i - 1.5))
                out.add(green, F.tube([p0, p0 + d * .04, p0 + d * .075 + V(0, .002, 0)], [.0048, .0045, .004], 6))
                out.add(tip, F.ball(.0055, .012, 5, 6), p0 + d * .083 + V(0, .002, 0), rot=F.basis(d))
        elif name == 'yellow':
            for i, (dx, dz, s) in enumerate(((0, 0, 1), (.03, .018, .85), (-.006, .034, .9))):
                out.add(gold, F.blob(.019 * s, .015 * s, .017 * s, k * 3 + i, .12), (c.x + dx - .012, y + .013 * s, c.z + dz - .016), sharp=40)
            for dx, dz in ((.034, -.02), (.012, -.036)): out.add(red, F.ball(.011, .0105, 6, 10), (c.x + dx, y + .0105, c.z + dz), sharp=80)
            out.add(herb, F.blob(.012, .004, .009, k + 9, .4), (c.x + .004, y + .029, c.z + .004), sharp=30)


def wineglass(out, m, c, e):
    y0 = c.y - e.y; wine = F.mat('#6a1a2a')
    out.add(m['mat'], F.lathe([(0, 0), (.03, 0), (.03, .003), (.006, .008), (.0035, .02), (.0035, .05), (.012, .058), (.029, .075), (.033, .095), (.029, .118),
                               (.0272, .118), (.031, .095), (.027, .077), (.011, .0615), (0, .059)], 14), (c.x, y0, c.z), sharp=40)
    out.add(wine, F.lathe([(0, .094), (.0305, .094), (.0305, .092)], 14), (c.x, y0, c.z))


def roast(out, plat, body, legs):
    """통구이: 은쟁반 위의 구운 닭 (가슴이 위, 다리 둘이 위로 솟고 뼈 끝이 하얗다) + 둘레에 상추·레몬·방울토마토"""
    (pm, pc, pe), (bm_, bc, be) = plat, body; y0 = pc.y - pe.y; R = max(pe.x, pe.z)
    skin = F.mat('#a8622c'); bone = F.mat('#efe6d6'); green = F.mat('#6f9a4a'); lemon = F.mat('#f0d95a'); pith = F.mat('#f7efb5'); red = F.mat('#c23b2e'); twine = F.mat('#e6dcc6')
    pl = F.lathe([(0, 0), (R * .55, 0), (R * .62, .008), (R * .98, .022), (R, .027), (R * .97, .03), (R * .64, .015), (R * .56, .011), (0, .011)], 26)
    out.add(pm['mat'], squash(pl, 1.12, 1, .92), (pc.x, y0, pc.z), sharp=35)
    y = y0 + .012; bx, by_, bz = be.x * .92, be.y * 1.05, be.z * .9
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=3, radius=1)
    for v in b.verts:                                                                                 # 몸통: 앞(-x, 목 쪽)은 통통한 가슴, 뒤(+x)는 좁아지고, 바닥은 납작
        p = v.co.copy(); w = 1 - .22 * max(p.x, 0) ** 1.5 + .06 * max(-p.x, 0); h = (1 + .12 * max(-p.x, 0)) * (1 - .25 * max(p.x, 0))
        ridge = .07 * math.exp(-(p.z / .22) ** 2) * max(p.y, 0)                                       # 가슴뼈 선을 따라 살짝 솟음
        yy = p.y * h + ridge if p.y > 0 else p.y * .45
        n = .025 * noise.noise(p * 2.6 + V(3, 1, 7))
        v.co = V(p.x * bx * (1 + n), (yy + .45) / 1.55 * by_ * 1.9, p.z * bz * w * (1 + n))
    out.add(skin, b, (bc.x - .01, y, bc.z), sharp=70)
    for s in (-1, 1):
        root = V(bc.x + bx * .5, y + by_ * .8, bc.z + s * bz * .62); ax = V(.72, .55, s * .32).normalized()
        out.add(skin, F.lathe([(0, -.01), (.03, .0), (.04, .03), (.036, .06), (.02, .092), (.011, .112), (.009, .12)], 10), root, rot=F.basis(ax), sharp=60)      # 다리
        out.add(bone, F.lathe([(.007, .118), (.007, .14), (.012, .146), (.012, .156), (0, .16)], 8), root, rot=F.basis(ax), sharp=50)                     # 뼈 끝
        out.add(skin, F.blob(.05, .028, .026, 5 + s, .12), (bc.x - bx * .25, y + by_ * .8, bc.z + s * bz * .95), sharp=50, rot=yrot(s * .35))             # 날개
    out.add(twine, F.tube([V(bc.x + bx * .5, y + by_ * .8, bc.z - bz * .62) + V(.075, .057, -.033), V(bc.x + bx * .5 + .078, y + by_ * .8 + .05, bc.z), V(bc.x + bx * .5, y + by_ * .8, bc.z + bz * .62) + V(.075, .057, .033)], .003, 5))   # 다리를 묶은 끈
    for i in range(12):                                                                               # 둘레 장식
        a = i / 12 * math.tau + .2; p = V(pc.x + math.cos(a) * R * .93, y + .004, pc.z + math.sin(a) * R * .76)
        if i % 3 == 0:
            out.add(lemon, F.lathe([(0, 0), (.024, 0), (.024, .005), (0, .005)], 12), p + V(0, .006, 0), rot=F.basis(V(math.cos(a) * .3, 1, math.sin(a) * .3).normalized()), sharp=50)
            out.add(pith, F.lathe([(0, .0052), (.018, .0052), (.018, .005)], 12), p + V(0, .006, 0), rot=F.basis(V(math.cos(a) * .3, 1, math.sin(a) * .3).normalized()))
        elif i % 3 == 1: out.add(green, F.blob(.036, .014, .028, i * 1.3, .45), p + V(0, .008, 0), sharp=30, rot=yrot(-a))
        else:
            out.add(green, F.blob(.03, .012, .024, i * 1.7, .45), p + V(0, .006, 0), sharp=30, rot=yrot(-a))
            out.add(red, F.ball(.012, .0115, 6, 10), p + V(0, .02, 0), sharp=80)


def breads(out, bask, balls):
    (m, c, e) = bask; R = max(e.x, e.z); h = e.y * 2; y0 = c.y - e.y
    wick = F.mat('#b0803e'); rim = F.mat('#8f6530'); cloth = F.mat('#f2ece0'); crust = F.mat('#c98f4a'); score = F.mat('#ecd3a0'); cro = F.mat('#d39a4e')
    pr = [(0, 0), (R * .74, 0)] + [(R * (.76 + .24 * (k / 7) ** .8) + (.005 if k % 2 else 0), .004 + k * (h - .004) / 7) for k in range(8)]
    out.add(wick, F.lathe(pr + [(R * .95, h), (R * .72, .014), (0, .014)], 20), (c.x, y0, c.z), sharp=28)                    # 엮은 바구니 (가로 결)
    out.add(rim, F.torus(R * 1.01, .009, 20, 6), (c.x, y0 + h, c.z))
    cl = F.lathe([(.02, .032), (R * .58, .034), (R * .8, h - .012), (R * .92, h + .016), (R * 1.02, h + .02),
                  (R * 1.02, h + .014), (R * .92, h + .01), (R * .78, h - .018), (R * .56, .028), (.02, .026)], 36, closed=True)        # 바구니 안에 깐 천 (바구니 벽에서 조금 떨어져, 가장자리만 테두리 위로 살짝 올라와 물결진다)
    out.add(cloth, F.lathe([(0, .0325), (.03, .0325), (.03, .028)], 12), (c.x, y0, c.z))
    for v in cl.verts:
        r = math.hypot(v.co.x, v.co.z); a = math.atan2(v.co.z, v.co.x); t = max(0.0, (r - R * .86) / (R * .16))
        v.co.y += t * .007 * math.sin(a * 6 + 1); k = 1 + t * .035 * math.sin(a * 6 + 2.3); v.co.x *= k; v.co.z *= k
    out.add(cloth, cl, (c.x, y0, c.z), sharp=60)
    top = y0 + h * .85
    for i, (bm_, bc, be) in enumerate(balls[:3]):
        if i == 0:                                                                                    # 바게트 (비스듬히 걸쳐 있음)
            d = V(.55, .62, .42).normalized(); p0 = V(bc.x - .03, top - .03, bc.z - .02) - d * .03
            out.add(crust, F.tube([p0 + d * t for t in (0, .012, .04, .1, .16, .19, .2)], [.006, .02, .03, .032, .03, .02, .006], 10))
            s2 = d.cross(UP).normalized(); up2 = s2.cross(d)
            for t in (.05, .1, .15): out.add(score, F.rbox(.004, .003, .024, .002, 1), p0 + d * t + up2 * .03, rot=((d + s2 * .9).normalized(), up2, (s2 - d * .9).normalized()))
        elif i == 1:                                                                                  # 둥근 빵 (십자 칼집)
            p = V(bc.x, top + .012, bc.z); out.add(crust, squash(F.ball(.05, .036, 8, 14), 1, 1, .95), p + V(0, .03, 0), sharp=80)
            for t in (.4, .4 + math.pi / 2): out.add(score, F.rbox(.03, .003, .0035, .002, 1), p + V(0, .064, 0), rot=yrot(t))
        else:                                                                                         # 크루아상
            p = V(bc.x, top + .028, bc.z); pts = [p + V(math.cos(a) * .042, .01 * math.sin((a - .2) * .9), math.sin(a) * .042) for a in (.2 + j * .4 for j in range(9))]
            out.add(cro, F.tube(pts, [.006, .014, .02, .024, .026, .024, .02, .014, .006], 10))
            for j in (3, 4, 5):
                t = (pts[j + 1] - pts[j - 1]).normalized(); out.add(crust, F.torus((.024, .026, .024)[j - 3] * .96, .0045, 12, 5), pts[j] + t * .012, rot=F.basis(t))


def tureen(out, bowl_, lid, knob):
    (m, c, e) = bowl_; y0 = c.y - e.y; R = max(e.x, e.z); gold = knob[0]['mat'] if knob else F.mat('#c9a24a'); wh = m['mat']
    out.add(wh, F.lathe([(0, 0), (R * .5, 0), (R * .52, .012), (R * .36, .02), (R * .7, .04), (R * 1.0, .075), (R * 1.04, .1), (R * 1.08, .104), (R * 1.08, .11), (R * .96, .11), (R * .92, .08), (0, .05)], 20), (c.x, y0, c.z), sharp=40)
    out.add(gold, F.torus(R * 1.08, .003, 20, 5), (c.x, y0 + .107, c.z)); out.add(gold, F.torus(R * .52, .003, 16, 5), (c.x, y0 + .012, c.z))
    for s in (-1, 1):                                                                                 # 양쪽 손잡이
        p = V(c.x, y0 + .085, c.z + s * R * 1.0); out.add(wh, F.tube(F.curve(p, p + V(0, .02, s * .05), p + V(0, -.035, s * .012), 7), .0065, 6))
    out.add(wh, F.lathe([(R * 1.02, .108), (R * 1.0, .118), (R * .8, .14), (R * .45, .158), (R * .16, .164), (0, .165)], 20), (c.x, y0, c.z), sharp=40)   # 뚜껑
    out.add(gold, F.lathe([(.01, .163), (.007, .172), (.016, .182), (.014, .192), (0, .197)], 10), (c.x, y0, c.z), sharp=50)
    lad = F.mat('#c9ccd2'); p = V(c.x - R * .7, y0 + .115, c.z + R * .5)
    out.add(lad, F.tube([p, p + V(-.05, .05, .035), p + V(-.085, .1, .06)], [.004, .0035, .005], 6))                                  # 국자 손잡이 (뚜껑 틈으로)


def bottle(out, cyls):
    (m, c, e) = max(cyls, key=lambda q: q[2].x); y0 = c.y - e.y; x, z = c.x, c.z; label = F.mat('#efe6d0'); foil = F.mat('#6c2e35'); ink = F.mat('#3a2620')
    out.add(m['mat'], F.lathe([(0, 0), (.032, 0), (.036, .006), (.036, .165), (.031, .195), (.016, .228), (.0135, .25), (.0135, .31), (.016, .313), (.016, .324), (0, .324)], 16), (x, y0, z), sharp=40)
    out.add(label, F.lathe([(.0367, .055), (.0367, .135)], 16), (x, y0, z)); out.add(ink, F.lathe([(.0372, .085), (.0372, .1)], 16), (x, y0, z))
    out.add(foil, F.lathe([(.0143, .272), (.0143, .326), (0, .328)], 12), (x, y0, z), sharp=50)


def candle(out, base, stick, wax, fl):
    (m, c, e) = base; y0 = c.y - e.y; top = stick[1].y + stick[2].y - y0 if stick else .12
    out.add(m['mat'], F.lathe([(0, 0), (.045, 0), (.048, .006), (.03, .014), (.012, .03), (.016, top * .5), (.009, top * .7), (.02, top * .9), (.024, top * .98), (.014, top), (0, top)], 14), (c.x, y0, c.z), sharp=35)
    if wax:
        wm, wc, we = wax; h = we.y * 2
        out.add(wm['mat'], F.lathe([(.011, 0), (.012, .008), (.0115, h - .01), (.009, h - .002), (.003, h), (0, h)], 10), (wc.x, wc.y - we.y, wc.z), sharp=50)
        out.add(F.mat('#2b2f35'), F.tube([V(wc.x, wc.y + we.y, wc.z), V(wc.x + .001, wc.y + we.y + .012, wc.z)], .0012, 4))
    if fl: flame(out, *fl)


def feast(ms):
    """'다이닝룸/진수성찬' 한 덩어리를 통째로 다시 만든다. 못 알아본 조각은 그대로 둔다 (나중에 모서리만 굴림)"""
    out = F.world(); used = []; it = [(m, *F.bbox(m)) for m in ms]
    def take(pred):
        r = [q for q in it if all(q[0] is not u for u in used) and pred(q)]; used.extend(q[0] for q in r); return r
    near = lambda qs, c, d=.2: [q for q in qs if math.hypot(q[1].x - c.x, q[1].z - c.z) < d]
    plates = take(lambda q: q[0]['n'] == 88 and col(q[0]) == '#f4efe6')
    if not plates: return None
    tc = sum((q[1] for q in plates), Vector()) / len(plates)                                         # 식탁 가운데
    food = take(lambda q: q[0]['n'] == 99 and col(q[0]) in ('#6b3a24', '#8a4a2e', '#6f9356', '#e0b04a'))
    glasses = take(lambda q: q[0]['n'] == 64 and col(q[0]) == '#cfe0e0')
    for k, (m, c, e) in enumerate(plates):
        d = 1 if tc.x > c.x else -1; y = setting(out, m, c, e, d, k); mine = near(food, c)
        st = next((q for q in mine if col(q[0]) == '#6b3a24'), None)
        if st: steak(out, st[1], st[2], y, k)
        names = {'#8a4a2e': 'sauce', '#6f9356': 'green', '#e0b04a': 'yellow'}
        sides(out, {names[col(q[0])]: (q[1], q[2]) for q in mine if col(q[0]) in names}, c, y, k)
    for m, c, e in glasses: wineglass(out, m, c, e)
    plat = take(lambda q: col(q[0]) == '#b8bcc2'); body = take(lambda q: col(q[0]) == '#8a4f2a'); legs = take(lambda q: col(q[0]) == '#a86a3a')
    if plat and body: roast(out, plat[0], body[0], legs)
    bask = take(lambda q: col(q[0]) == '#b8964f'); rolls = take(lambda q: col(q[0]) == '#d9a860')
    if bask: breads(out, bask[0], rolls)
    bowl_ = take(lambda q: q[0]['n'] == 76 and col(q[0]) == '#f4efe6')
    if bowl_:
        lid = take(lambda q: q[0]['n'] == 99 and col(q[0]) == '#f4efe6'); knob = take(lambda q: q[0]['n'] == 99 and col(q[0]) == '#c9a24a')
        tureen(out, bowl_[0], lid, knob[0] if knob else None)
    wine = take(lambda q: col(q[0]) == '#2f4a3a')
    if wine: bottle(out, wine)
    gold = take(lambda q: q[0]['n'] == 64 and col(q[0]) == '#c9a24a'); wax = take(lambda q: q[0]['n'] == 64 and col(q[0]) == '#f6efe4'); fl = take(lambda q: F.MATS[q[0]['mat']]['kind'] == 'basic')
    for b in [q for q in gold if q[2].x > .03]:
        g = near(gold, b[1], .05); stick = next((q for q in g if q is not b), None); w = near(wax, b[1], .05); f = near(fl, b[1], .05)
        candle(out, b, stick, w[0] if w else None, f[0] if f else None)
    return F.done(ms, used, out)


# ---------------- 과일 그릇 ----------------

def fruit(out, m, c, e, k):
    r = max(e.x, e.z); cl = col(m); stem = F.mat('#4a3320'); leaf = F.mat('#5f8a4a')
    if cl == '#b53a35':                                                                               # 사과
        out.add(m['mat'], F.lathe([(0, -.7 * r), (.32 * r, -.86 * r), (.74 * r, -.72 * r), (.98 * r, -.22 * r), (r, .2 * r), (.86 * r, .62 * r), (.52 * r, .86 * r), (.2 * r, .8 * r), (0, .64 * r)], 16), c, sharp=80, rot=F.basis(V(.12, 1, .08).normalized()))
        out.add(stem, F.tube([c + V(.004, .62 * r, .003), c + V(.01, .95 * r, .006), c + V(.02, 1.15 * r, .01)], .0022, 5))
        out.add(leaf, F.blob(.018, .003, .009, k, .2), c + V(.03, 1.02 * r, .014), sharp=40, rot=yrot(.5))
    elif cl == '#e0c35a':                                                                             # 배 (비스듬히 누움)
        ax = V(.55, .7, -.35 + .2 * k).normalized()
        out.add(m['mat'], F.lathe([(0, -r), (.5 * r, -.96 * r), (.88 * r, -.62 * r), (.94 * r, -.22 * r), (.72 * r, .2 * r), (.46 * r, .6 * r), (.36 * r, .92 * r), (.2 * r, 1.12 * r), (0, 1.16 * r)], 16), c, sharp=80, rot=F.basis(ax))
        out.add(stem, F.tube([c + ax * (1.12 * r), c + ax * (1.4 * r) + V(.004, .004, 0)], .002, 5))
    else:                                                                                             # 오렌지
        out.add(m['mat'], F.ball(r, r * .93, 10, 18), c, sharp=80)
        out.add(F.mat('#3f6a3a'), F.lathe([(0, 0), (.006, 0), (.004, .004), (0, .005)], 6), c + V(.006, r * .9, .004), sharp=40)


def fruitbowl(ms):
    """보관함 '과일 그릇': 속이 파인 그릇 + 오렌지·사과·배 + 가장자리로 늘어진 포도송이"""
    b = [m for m in ms if m['n'] == 88]; fr = [m for m in ms if m['n'] == 99]
    if len(b) != 1: return None
    c, e = F.bbox(b[0]); R, h = max(e.x, e.z), e.y; out = F.world()
    out.add(b[0]['mat'], F.lathe([(0, -h), (R * .38, -h), (R * .42, -h + .008), (R * .8, -h * .2), (R, h), (R - .01, h), (R * .78, -h * .05), (R * .32, -h + .016), (0, -h + .016)], 18), c, sharp=40)
    for k, m in enumerate(fr): fruit(out, m, *F.bbox(m), k)
    grape = F.mat('#5b2a52'); g2 = F.mat('#74406a'); vine = F.mat('#4a3320'); base = c + V(R * .55, h + .03, -R * .55); d = V(.6, 0, -.6).normalized(); n = 0
    out.add(vine, F.tube([base + V(-.02, .03, .02), base, base + d * .05 + V(0, -.02, 0)], .0025, 5))
    for row in range(5):                                                                              # 포도송이: 그릇 가장자리를 넘어 아래로 갈수록 좁아진다
        cnt = (3, 4, 3, 2, 1)[row]
        for i in range(cnt):
            a = (i - (cnt - 1) / 2) * .028; p = base + d * (row * .022) + d.cross(UP) * a + V(0, -.012 * row * row * .35 + .008 * ((i + row) % 2), 0)
            out.add(g2 if (i + row) % 3 == 0 else grape, F.ball(.014, .014, 6, 8), p, sharp=80); n += 1
    return F.done(ms, b + fr, out)
