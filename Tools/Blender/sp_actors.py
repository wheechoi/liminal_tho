# 인물 다듬기 — 목업·작업실이 공·원통을 이어 만든 인물을 블렌더에서 손본다.
#   사람(엄마·미희·아빠·소희): 팔다리를 더 매끈하게(끝을 둥글게 막음), 손(손바닥 + 손가락 넷 + 엄지), 신발(밑창·코·굽)
#     얼굴·머리카락·옷은 작업실에서 정한 그대로 둔다 (작업실에서 색·차림을 바꾸면 따라감)
#   괴물: 몸통(덩어리들을 하나로 녹여 붙이고 등뼈·갈비뼈가 드러나게), 머리(눈두덩·눈구멍·턱), 목(목뼈 마디),
#     팔다리(근육·힘줄·골이 있는 살 — 뿌리는 굵고 끝은 가죽만, 팔꿈치 뒤로 솟은 뼈), 손발(손등 힘줄·마디 꺾인 손가락·검은 발톱)
#     팔다리 마디의 방향은 mon_pose가 정한다 (+z = 관절이 튀어나오는 바깥쪽) — 유니티 DemoMonster.cs도 같은 규칙
#   쓰는 곳: sp_house.py (데모용 SP_DemoActors.fbx: 엄마·미희·괴물), sp_npc_polish.py (작업실에서 뽑은 .dae: 아빠 포함 전부)
#   조각은 마디(관절) 기준 좌표, 목업 기준 (y가 위, 앞 = +z).
import bpy, bmesh, math
from mathutils import Vector, noise
import sp_furniture as F

UP = Vector((0, 1, 0)); X = Vector((1, 0, 0)); Z = Vector((0, 0, 1))


def pts_of(m):
    P = F._f32(m['P']); return [Vector(P[i:i + 3]) for i in range(0, len(P), 3)]


def elathe(prof, seg=16, c=(0, 0)):
    """물레 모양인데 단면이 타원: (x 반지름, z 반지름, 높이) 점들. 반지름이 0이면 뾰족하게 막음"""
    bm = bmesh.new(); rings = []
    for rx, rz, y in prof:
        rings.append([bm.verts.new((c[0], y, c[1]))] if max(rx, rz) < 1e-4 else [bm.verts.new((c[0] + math.cos(i / seg * math.tau) * rx, y, c[1] + math.sin(i / seg * math.tau) * rz)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1 and len(b) == 1: break
            f = (a[0], b[j], b[i]) if len(a) == 1 else (a[i], a[j], b[0]) if len(b) == 1 else (a[i], a[j], b[j], b[i])
            try: bm.faces.new(f)
            except ValueError: pass
    for r in (rings[0], rings[-1]):
        if len(r) > 1: bm.faces.new(r)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def fuse(parts, voxel, smooth=3):
    """덩어리 여러 개를 하나의 매끈한 살덩이로 녹여 붙인다 (블렌더의 복셀 리메시)"""
    bm = bmesh.new()
    for p in parts:
        me = bpy.data.meshes.new('t'); p.to_mesh(me); p.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new('sp_fuse'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('sp_fuse', me); bpy.context.scene.collection.objects.link(ob)
    me.remesh_voxel_size = voxel; me.remesh_voxel_adaptivity = 0
    bpy.context.view_layer.update()
    with bpy.context.temp_override(active_object=ob, object=ob, selected_objects=[ob], selected_editable_objects=[ob]): bpy.ops.object.voxel_remesh()
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for _ in range(smooth): bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    me = ob.data; bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(me)
    return bm


def ell(c, e, n=8, seg=14):
    """타원 공 (가운데 c, 반 크기 e)"""
    bm = F.ball(1, 1, n, seg)
    for v in bm.verts: v.co = Vector((c[0] + v.co.x * e[0], c[1] + v.co.y * e[1], c[2] + v.co.z * e[2]))
    return bm


# ---------------- 사람 ----------------

def limb(m, out):
    """팔·다리 한 마디: 원래 굵기 변화를 그대로 따르되 더 매끈하게(16각), 양 끝은 둥글게 막는다"""
    pts = pts_of(m); c, e = F.bbox(m); lev = {}
    for p in pts:
        k = round(p.y, 3); a = lev.setdefault(k, [0.0, 0.0]); a[0] = max(a[0], abs(p.x - c.x)); a[1] = max(a[1], abs(p.z - c.z))
    prof = [(rx, rz, y) for y, (rx, rz) in sorted(lev.items())]
    if len(prof) < 2: return False
    big = max(max(rx, rz) for rx, rz, y in prof)
    for end in (0, -1):
        rx, rz, y = prof[end]; r = min(rx, rz); d = -1 if end == 0 else 1
        if max(rx, rz) < 2e-3: continue
        cap = [(rx * .8, rz * .8, y + d * r * .45), (rx * .45, rz * .45, y + d * r * .75), (0, 0, y + d * r * .85)] if max(rx, rz) > big * .5 else [(0, 0, y + d * r * .3)]
        prof = (cap[::-1] + prof) if end == 0 else (prof + cap)
    out.add(m['mat'], elathe(prof, 16, (c.x, c.z)), sharp=75)
    return True


def hand(m, out):
    """손 (길쭉한 타원 공) → 손바닥 + 손가락 넷 + 엄지. 엄지가 앞(+z)"""
    c, e = F.bbox(m); t, L, w = e.x, e.y, e.z; r = t * .8
    out.add(m['mat'], F.rbox(t * .95, L * .5, w * .92, r, 3), (c.x, c.y + L * .47, c.z), sharp=80)
    fw = w * 1.84 / 4
    for i, k in enumerate((.92, 1.04, .98, .78)):
        fl = L * .98 * k; z = c.z + (1.5 - i) * fw
        out.add(m['mat'], F.rbox(t * .68, fl / 2, fw * .46, min(t * .6, fw * .4), 3), (c.x, c.y + L * .02 - fl / 2, z), sharp=80)
    a = math.radians(28); rot = (X, Vector((0, math.cos(a), -math.sin(a))), Vector((0, math.sin(a), math.cos(a))))
    out.add(m['mat'], F.rbox(t * .78, L * .36, w * .25, t * .6, 3), (c.x, c.y + L * .2, c.z + w * 1.02), rot=rot, sharp=80)
    return True


def shoe(m, out, heel=None):
    """신발 (타원 공) → 납작한 밑창 + 코가 낮고 좁은 신. heel: 굽 조각이 따로 있으면 가는 굽으로"""
    c, e = F.bbox(m)
    def body(k0, ylo, yhi):
        bm = F.ball(1, 1, 8, 16)
        for v in bm.verts:
            k = k0 / max(.3, math.sqrt(max(0.0, 1 - v.co.y ** 2))) if v.co.y < 0 else k0     # 아래쪽 반은 옆면이 곧게 내려오게
            x, y, z = v.co.x * k * e.x, v.co.y * e.y, v.co.z * k * e.z
            if y > 0: y *= 1 - .45 * max(0.0, z / e.z)                                         # 코 쪽은 낮게
            if z > 0: x *= 1 - .25 * min(1.0, z / e.z) ** 2                                    # 코는 살짝 좁게
            v.co = Vector((x, min(max(y, ylo), yhi), z))
        return bm
    out.add(m['mat'], body(1.0, -e.y + .012, 9), c, sharp=60)
    out.add(m['mat'], body(1.06, -e.y, -e.y + .013), c, sharp=50)                              # 밑창
    if heel:
        hc, he = F.bbox(heel[0]); out.add(m['mat'], F.lathe([(.01, hc.y - he.y), (.016, c.y - e.y + .01)], 8), (c.x, 0, c.z - e.z * .72), sharp=60)
    return True


def person(kind, ms):
    """사람의 팔다리 마디 하나 (kind: Hip·Knee·Shoulder·Elbow). 손·신발·팔다리를 찾아 다듬는다"""
    if kind not in ('Hip', 'Knee', 'Shoulder', 'Elbow'): return None          # 몸통(옷·얼굴·머리카락)은 작업실 모양 그대로
    out = F.world(); used = []
    bb = [(m,) + F.bbox(m) for m in ms]
    for m, c, e in bb:
        if kind == 'Elbow' and e.y > e.z * 1.4 and e.z > e.x * 1.4 and all(c.y <= c2.y + 1e-4 for _, c2, _ in bb): hand(m, out); used.append(m)
        elif kind == 'Knee' and e.z > e.x * 1.6 and e.z > e.y * 1.5:
            heel = [m2 for m2, c2, e2 in bb if m2 is not m and m2['mat'] == m['mat'] and max(e2) < .03 and c2.z < c.z]
            shoe(m, out, heel); used += [m] + heel
        elif e.y * 2 >= .15 and e.y > max(e.x, e.z) * 1.4 and m['n'] >= 30 and limb(m, out): used.append(m)
    return F.done(ms, used, out) if used else None


# ---------------- 괴물 ----------------
CLAW = None   # 발톱 재질 = 입 안의 검붉은 색 (새 재질을 만들지 않는다 — 인물만 다시 뽑을 때 집 쪽 재질 번호와 겹치지 않게)
TRI = 1.2      # 괴물 살갗 무늬: 1m에 이만큼 되풀이 (세 방향에서 비추듯 입힘 — 녹여 붙인 덩어리에는 원래의 무늬 좌표가 없다)


def mon_body(ms, out):
    """몸통: 덩어리들을 녹여 붙이고, 등뼈 마디와 갈비뼈가 살갗 밑으로 드러나게"""
    bb = sorted(((m,) + F.bbox(m) for m in ms), key=lambda q: -q[2].x * q[2].y * q[2].z)
    parts = [ell(c, e, 10, 18) for m, c, e in bb]
    (m0, c0, e0), (m1, c1, e1) = bb[0], bb[1]; chest, ce = (c0, e0) if c0.y > c1.y else (c1, e1); pel, pe = (c1, e1) if c0.y > c1.y else (c0, e0)
    for c, e, a0, a1, n in ((chest, ce, -45, 70, 7), (pel, pe, 5, 80, 5)):                    # 등뼈 마디 (등 = -z)
        for i in range(n):
            a = math.radians(a0 + (a1 - a0) * i / (n - 1))
            parts.append(ell((c.x, c.y + e.y * math.sin(a), c.z - e.z * math.cos(a) * 1.0), (.03, .034, .03), 5, 8))
    for h in (.5, .25, 0, -.25, -.5):                                                         # 갈비뼈: 가슴을 감는 대롱
        k = math.sqrt(max(0.05, 1 - h * h)); y = chest.y + h * ce.y
        for s in (-1, 1):
            ring = [Vector((chest.x + s * math.sin(t) * ce.x * k * 1.0, y - .05 * math.sin(t), chest.z + math.cos(t) * ce.z * k * 1.0)) for t in (math.radians(22 + i * 14) for i in range(11))]
            parts.append(F.tube(ring, .021, 6))
    for s in (-1, 1): parts.append(F.tube([Vector((chest.x + s * .02, chest.y + ce.y * .62, chest.z + ce.z * .72)), Vector((chest.x + s * ce.x * .8, chest.y + ce.y * .7, chest.z + ce.z * .3))], .022, 6))   # 빗장뼈
    out.add(m0['mat'], fuse(parts, .017, 2), sharp=80, tri=TRI)


def mon_head(ms, out):
    """머리: 길쭉한 머리통 + 눈두덩 + 턱 + 움푹한 눈구멍·볼. 눈(빛나는 틈)은 그대로"""
    skull = max(ms, key=lambda m: F.bbox(m)[1].y); c, e = F.bbox(skull); eyes = [m for m in ms if m is not skull]
    parts = [ell((c.x, c.y + e.y * .12, c.z - e.z * .08), (e.x * .98, e.y * .9, e.z * 1.05), 10, 18),            # 머리통
             ell((c.x, c.y - e.y * .5, c.z + e.z * .22), (e.x * .66, e.y * .5, e.z * .66), 8, 14),               # 턱
             F.tube([Vector((c.x - e.x * .75, c.y + e.y * .5, c.z + e.z * .55)), Vector((c.x, c.y + e.y * .56, c.z + e.z * .9)), Vector((c.x + e.x * .75, c.y + e.y * .5, c.z + e.z * .55))], .03, 6)]   # 눈두덩
    for s in (-1, 1): parts.append(ell((c.x + s * e.x * .72, c.y - e.y * .12, c.z + e.z * .3), (.03, .05, .04), 5, 8))    # 광대뼈
    bm = fuse(parts, .011, 2)
    dents = [(F.bbox(m)[0], .05, .028) for m in eyes] + [(Vector((c.x + s * e.x * .55, c.y - e.y * .42, c.z + e.z * .55)), .07, .022) for s in (-1, 1)]
    for v in bm.verts:                                                                        # 눈구멍·볼을 눌러 넣는다
        for dc, dr, dd in dents:
            d = (v.co - dc).length
            if d < dr * 2: v.co -= Vector((0, 0, 1)) * dd * math.exp(-(d / dr) ** 2 * 2)
    out.add(skull['mat'], bm, sharp=80, tri=TRI)
    for m in eyes:
        ec, ee = F.bbox(m); out.add(m['mat'], ell((ec.x, ec.y, ec.z - .02), (ee.x, ee.y * 1.2, ee.z), 6, 10), sharp=80)


def mon_neck(m, out):
    """목: 목뼈 마디가 불거진 기둥"""
    c, e = F.bbox(m); R = max(e.x, e.z); n = 5; prof = [(R * .8, c.y - e.y)]
    for i in range(n):
        y0 = c.y - e.y + 2 * e.y * i / n; h = 2 * e.y / n
        prof += [(R * .86, y0 + h * .2), (R * .98, y0 + h * .5), (R * .86, y0 + h * .8), (R * .7, y0 + h)]
    out.add(m['mat'], F.lathe(prof, 12), (c.x, 0, c.z), sharp=80, tri=TRI)


def mon_pose(r):
    """팔다리 마디의 방향을 정한다: +y = 마디가 뻗는 쪽, +z = 관절이 꺾여 튀어나오는 바깥쪽 (관절 조각은 +y가 바깥쪽).
    근육·팔꿈치 뼈가 늘 제자리에 오게 — 유니티(DemoMonster.Seg)도 같은 규칙으로 돌린다"""
    from mathutils import Matrix
    nd = {n['name']: n for n in r['nodes']}
    def put(n, ay, az):
        ay = ay.normalized(); az = (az - ay * az.dot(ay)).normalized(); q = Matrix((ay.cross(az), ay, az)).transposed().to_quaternion()
        n['quat'] = [round(q.x, 5), round(q.y, 5), round(q.z, 5), round(q.w, 5)]
    for i in range(4):
        if 'Up_%d' % i not in nd: continue
        E = Vector(nd['J_%d' % i]['pos']); S = Vector(nd['Up_%d' % i]['pos']) * 2 - E; Fo = Vector(nd['Hd_%d' % i]['pos']); o = E - (S + Fo) / 2
        put(nd['Up_%d' % i], E - S, o); put(nd['Lo_%d' % i], Fo - E, o); put(nd['J_%d' % i], o, Fo - S)


def rough(bm, seed, amp):
    """살갗을 울퉁불퉁하게 (큰 굴곡 + 잔 굴곡)"""
    bm.normal_update(); o = Vector((seed * 7.3 + 1, seed * 3.1, seed * 5.7))
    for v in bm.verts: v.co += v.normal * (noise.noise(v.co * 15 + o) * amp + noise.noise(v.co * 42 + o) * amp * .4)
    return bm


def cord(p0, p1, p2, r0, r1, n=7, seg=8, rm=None):
    """휘는 대롱 (근육·힘줄·뼈). 굵기는 r0 → (가운데 rm) → r1"""
    pts = F.curve(p0, p1, p2, n); rm = (r0 + r1) / 2 if rm is None else rm
    rr = [(r0 + (rm - r0) * t * 2) if t < .5 else (rm + (r1 - rm) * (t - .5) * 2) for t in (i / n for i in range(n + 1))]
    return F.tube(pts, rr, seg)


def loft(L, R, sx, base, bumps, bow=0.0, rings=46, seg=30):
    """살이 붙은 팔다리 한 마디: 길이 L의 굽은 기둥인데, 굵기가 자리마다 다르다.
    base(t) = 그 높이의 굵기 (R의 몇 배, t = 0 뿌리 … 1 끝). bumps = 근육·힘줄·골: (t, 각도°, 길이 쪽 퍼짐, 둘레 쪽 퍼짐°, 높이). 각도 90° = 바깥쪽(+z)"""
    bm = bmesh.new(); ring = []
    for i in range(rings + 1):
        t = i / rings; cap = min(1.0, math.sqrt(max(0.0, 1 - (1 - min(t / .07, 1)) ** 2)), math.sqrt(max(0.0, 1 - (1 - min((1 - t) / .07, 1)) ** 2))); r0 = R * base(t) * max(cap, .05); row = []
        for k in range(seg):
            a = math.degrees(k / seg * math.tau); d = 0.0
            for t0, a0, st, sa, amp in bumps:
                da = (a - a0 + 180) % 360 - 180; d += amp * math.exp(-((t - t0) / st) ** 2 / 2 - (da / sa) ** 2 / 2)
            r = r0 * max(.3, 1 + d); row.append(bm.verts.new((sx * math.cos(math.radians(a)) * r, -L / 2 + L * t, math.sin(math.radians(a)) * r + bow * R * 4 * t * (1 - t))))
        ring.append(row)
    for a, b in zip(ring, ring[1:]):
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(ring[0]); bm.faces.new(ring[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def loft(L, R, sx, base, bumps, bow=0.0, ext=(0, 0), rings=46, seg=30):
    """살이 붙은 팔다리 한 마디: 길이 L의 굽은 기둥인데, 굵기가 자리마다 다르다.
    base(t) = 그 높이의 굵기 (R의 몇 배, t = 0 뿌리 … 1 끝). bumps = 근육·힘줄·골: (t, 각도°, 길이 쪽 퍼짐, 둘레 쪽 퍼짐°, 높이). 각도 90° = 바깥쪽(+z). ext = 양 끝을 관절 너머로 더 내미는 길이 (R의 몇 배) — 이웃 마디와 겹쳐 이음매가 안 보이게"""
    bm = bmesh.new(); ring = []
    for i in range(rings + 1):
        t = i / rings; cap = min(1.0, math.sqrt(max(0.0, 1 - (1 - min(t / .11, 1)) ** 2)), math.sqrt(max(0.0, 1 - (1 - min((1 - t) / .11, 1)) ** 2))); r0 = R * base(t) * max(cap, .05); row = []
        for k in range(seg):
            a = math.degrees(k / seg * math.tau); d = 0.0
            for t0, a0, st, sa, amp in bumps:
                da = (a - a0 + 180) % 360 - 180; d += amp * math.exp(-((t - t0) / st) ** 2 / 2 - (da / sa) ** 2 / 2)
            r = r0 * max(.3, 1 + d); row.append(bm.verts.new((sx * math.cos(math.radians(a)) * r, -L / 2 - ext[0] * R + (L + (ext[0] + ext[1]) * R) * t, math.sin(math.radians(a)) * r + bow * R * 4 * t * (1 - t))))
        ring.append(row)
    for a, b in zip(ring, ring[1:]):
        for k in range(seg): bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(ring[0]); bm.faces.new(ring[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def mon_upper(m, out, L, sx, seed):
    """윗마디 (어깨 → 팔꿈치): 뿌리는 굵고 근육이 덮이고, 팔꿈치 쪽으로 가늘어지며 힘줄과 오금만 남는다. 끝에는 관절 머리 두 개"""
    c, e = F.bbox(m); R = max(e.x, e.z); h = L / 2; V = lambda x, y, z: Vector((sx * x * R, y, z * R))
    E = lambda x, y, z, a, b, cc: ell(V(x, y, z), (a * R, b, cc * R), 8, 12)
    base = lambda t: 1.4 - .58 * (t * t * (3 - 2 * t))
    bumps = [(.24, 90, .2, 40, .36), (.44, 270, .19, 38, .4), (.26, 185, .13, 26, .2), (.36, 0, .13, 26, .18), (.12, 300, .09, 34, .14),   # 근육
             (.35, 135, .3, 9, -.22), (.4, 45, .3, 9, -.22), (.45, 225, .25, 9, -.22), (.45, 315, .25, 9, -.22),                               # 근육 사이의 골
             (.74, 0, .16, 34, -.2), (.74, 180, .16, 34, -.2),                                                                            # 팔꿈치 위 양옆이 팬다
             (.72, 90, .2, 13, .2), (.8, 238, .2, 11, .24), (.8, 302, .2, 11, .24), (.86, 270, .13, 15, -.26),                             # 힘줄과 오금
             (.5, 130, .05, 14, .09), (.3, 40, .04, 12, .08)]                                                                             # 혹
    parts = [loft(L, R, sx, base, bumps, bow=.3, ext=(.2, .7)),
             E(0, -h + R * .15, .05, 1.5, R * 1.5, 1.5),                                                                                 # 어깨 (몸통의 어깨 덩어리를 덮는다)
             E(.6, h - R * .15, -.05, .58, R * .7, .8), E(-.6, h - R * .15, -.05, .58, R * .7, .8)]                                          # 관절 머리 둘
    bm = rough(fuse(parts, max(.0075, R * .1), 3), seed, .0035)
    for v in bm.verts: v.co.y /= L
    out.add(m['mat'], bm, sharp=80, tri=TRI * 2)


def mon_lower(m, out, L, sx, seed):
    """아랫마디 (팔꿈치 → 손목): 장딴지는 불룩하고 손목으로 갈수록 가죽만 남는다. 정강이 뼈 능선, 뒤꿈치 힘줄, 팔꿈치 뒤로 솟은 뼈"""
    c, e = F.bbox(m); R = max(e.x, e.z); h = L / 2; V = lambda x, y, z: Vector((sx * x * R, y, z * R))
    E = lambda x, y, z, a, b, cc: ell(V(x, y, z), (a * R, b, cc * R), 8, 12)
    base = lambda t: 1.32 - .7 * (t * t * (3 - 2 * t)) ** .8 + .3 * math.exp(-((t - 1) / .07) ** 2)
    bumps = [(.2, 270, .17, 60, .42), (.16, 60, .12, 40, .16), (.12, 150, .1, 40, .14),                                                    # 장딴지와 팔꿈치 아래 근육
             (.55, 90, .4, 11, .2),                                                                                                       # 정강이 뼈 능선
             (.62, 10, .25, 32, -.24), (.62, 170, .25, 32, -.24), (.2, 200, .16, 9, -.2), (.2, 340, .16, 9, -.2),                                                                            # 양옆이 팬다
             (.68, 270, .25, 10, .26), (.7, 238, .2, 13, -.14), (.7, 302, .2, 13, -.14),                                                    # 뒤꿈치 힘줄과 그 양옆 골
             (.93, 0, .04, 30, .3), (.9, 180, .04, 30, .24), (.4, 200, .04, 14, .1)]                                                       # 복사뼈, 혹
    parts = [loft(L, R, sx, base, bumps, bow=.45, ext=(.8, .25)),
             cord(V(0, -h + R * 1.0, .6), V(0, -h - R * .1, 1.2), V(0, -h - R * 1.0, 1.45), R * .75, R * .12, seg=8),                        # 팔꿈치 뒤로 솟은 뼈
             cord(V(.1, -L * .02, .95), V(.1, -L * .02 - R * .4, 1.5), V(.1, -L * .02 - R * 1.1, 1.75), R * .4, R * .08, seg=6)]              # 정강이의 뼈 가시 하나
    bm = rough(fuse(parts, max(.0066, R * .11), 3), seed, .0035)
    for v in bm.verts: v.co.y /= L
    out.add(m['mat'], bm, sharp=80, tri=TRI * 2)


def mon_joint(m, out, s, sx, seed):
    """관절: 두 마디 사이를 메우는 살갗 — 무릎뼈(+y = 꺾여 튀어나온 쪽)가 살짝 불거진다"""
    R = s * .5; V = lambda x, y, z: Vector((sx * x * R, y * R, z * R)); E = lambda x, y, z, a, b, cc: ell(V(x, y, z), (a * R, b * R, cc * R), 8, 12)
    parts = [E(0, -.1, 0, .66, .6, .7), E(0, .34, 0, .44, .36, .55)]
    bm = rough(fuse(parts, R * .11, 3), seed, R * .06)
    for v in bm.verts: v.co /= s
    out.add(m['mat'], bm, sharp=80, tri=TRI * 4)


def mon_hand(ms, out, sx, seed):
    """손발: 손목이 내려앉는 두툼한 손등 + 손등의 힘줄 + 마디마다 꺾이는 손가락 + 검은 갈고리 발톱. 바닥(y = 0)을 짚는다"""
    palm = max(ms, key=lambda m: m['n']); pc, pe = F.bbox(palm); fingers = [m for m in ms if m is not palm]; W = max(pe.x, pe.z)
    top = Vector((0, .075, -.005))
    parts = [ell((pc.x, .03, pc.z), (pe.x * .8, .03, pe.z * .8), 8, 14),                          # 손바닥
             ell((0, .045, -.005), (W * .5, .05, W * .52), 8, 12),                                 # 손목이 앉는 손등
             ell((0, .028, pc.z - pe.z * .7), (W * .4, .028, W * .36), 6, 10)]                     # 뒤꿈치
    claws = []; n = len(fingers); dirs = []
    for m in fingers:
        pts = pts_of(m); tip = max(pts, key=lambda p: (p - pc).length); dirs.append((Vector((tip.x - pc.x, 0, tip.z - pc.z)).normalized(), tip))
    back = Vector((-.6 * sx, 0, -.8)).normalized(); dirs.append((back, pc + back * (W * 1.0)))      # 뒤로 난 며느리발톱
    for k, (dn, tip) in enumerate(dirs):
        spur = k == n; Lf = (Vector((tip.x, 0, tip.z)) - Vector((pc.x, 0, pc.z))).length - min(pe.x, pe.z) * .55; Lf *= .9 if spur else 1.05
        r0 = max(.016, W * .14) * (.8 if spur else 1); b = pc + dn * min(pe.x, pe.z) * .6; b.y = .04
        k1 = b + dn * Lf * .42 + Vector((0, Lf * .3 + .015, 0)); k2 = b + dn * Lf * .78 + Vector((0, Lf * .12 + .012, 0)); end = b + dn * Lf; end.y = r0 * .6
        parts += [F.tube([b, (b + k1) / 2, k1], [r0 * 1.1, r0 * .8, r0 * .95], 8), F.tube([k1, (k1 + k2) / 2, k2], [r0 * .92, r0 * .68, r0 * .8], 8), F.tube([k2, end], [r0 * .78, r0 * .6], 8)]
        parts += [ell(b, (r0 * 1.2,) * 3, 6, 8), ell(k1 + Vector((0, r0 * .2, 0)), (r0 * 1.12,) * 3, 6, 8), ell(k2 + Vector((0, r0 * .15, 0)), (r0 * .95,) * 3, 6, 8), ell(end, (r0 * .68,) * 3, 6, 8)]   # 손가락 마디
        if not spur: parts.append(cord(top, (top + b) / 2 + Vector((0, .012, 0)), b + Vector((0, r0 * .5, 0)), r0 * .5, r0 * .45, seg=6))          # 손등의 힘줄
        c0 = end + Vector((0, r0 * .2, 0)); c2 = end + dn * (Lf * .32 + .03); c2.y = .0
        claws.append(cord(c0, c0 + dn * Lf * .2 + Vector((0, r0 * .9, 0)), c2, r0 * .58, .0015, n=6, seg=7))
    bm = fuse(parts, .0066, 3)
    for v in bm.verts: v.co.y = max(v.co.y, .002)
    out.add(palm['mat'], rough(bm, seed, .003), sharp=80, tri=TRI * 2)
    for c in claws: out.add(CLAW if CLAW is not None else palm['mat'], c, sharp=60)


def monster(node, ms):
    name = node['name']; out = F.world(); i = int(name[-1]) if name[-1].isdigit() else 0; sx = 1 if i % 2 == 0 else -1
    if name == 'Body': mon_body(ms, out)
    elif name == 'Head': mon_head(ms, out)
    elif name == 'Neck': mon_neck(ms[0], out)
    elif name[:3] == 'Up_': mon_upper(ms[0], out, node['scale'][1], sx, i + 1)
    elif name[:3] == 'Lo_': mon_lower(ms[0], out, node['scale'][1], sx, i + 11)
    elif name[:3] == 'Hd_': mon_hand(ms, out, sx, i + 21)
    elif name[:2] == 'J_': mon_joint(ms[0], out, node['scale'][1], sx, i + 31)
    else: return None
    return out.meshes(ms[0])


def remake(actor, node, ms, D=None):
    """인물 하나의 마디 하나(조각 묶음 ms)를 다듬어 돌려준다. 안 바꾸면 None"""
    if not ms or node is None: return None
    try:
        if actor == 'mon':
            global CLAW
            if D and CLAW is None: CLAW = next((m['mat'] for n in D['rigs']['mon']['nodes'] if n['name'] == 'Mouth' for m in n['meshes']), None)
            return monster(node, ms)
        return person(node['name'].split('_')[0], ms)
    except Exception as ex:
        print('ACTOR 실패 (원래 모양 유지):', actor, node['name'], repr(ex))
    return None
