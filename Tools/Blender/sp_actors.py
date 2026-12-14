# 인물 다듬기 — 목업·작업실이 공·원통을 이어 만든 인물을 블렌더에서 손본다.
#   사람(엄마·미희·아빠·소희): 팔다리를 더 매끈하게(끝을 둥글게 막음), 손(손바닥 + 손가락 넷 + 엄지), 신발(밑창·코·굽)
#     얼굴·머리카락·옷은 작업실에서 정한 그대로 둔다 (작업실에서 색·차림을 바꾸면 따라감)
#   괴물: 몸통(덩어리들을 하나로 녹여 붙이고 등뼈·갈비뼈가 드러나게), 머리(눈두덩·눈구멍·턱), 목(목뼈 마디),
#     참고 그림대로: 처진 배와 주름진 몸통, 머리와 이어지는 굵은 목, 세로로 길게 벌어진 입, 아기 팔 같은 무른 팔다리, 사람 손. 살갗 무늬도 새로 그린다 (mon_skin)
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


def rough(bm, seed, amp):
    """살갗을 울퉁불퉁하게 (큰 굴곡 + 잔 굴곡)"""
    bm.normal_update(); o = Vector((seed * 7.3 + 1, seed * 3.1, seed * 5.7))
    for v in bm.verts: v.co += v.normal * (noise.noise(v.co * 15 + o) * amp + noise.noise(v.co * 42 + o) * amp * .4)
    return bm


def folds(bm, seed, amp, f=(13, 3.5, 13), sy=1.0):
    """늘어지고 주름진 살: 한쪽으로 길게 흐르는 주름 (f = 방향마다 주름이 촘촘한 정도 — 작은 쪽으로 길게 흐른다). sy: 마디가 늘어나는 배율(주름을 실제 크기로 계산)"""
    bm.normal_update(); o = Vector((seed * 5.1 + 2, seed * 2.3, seed * 4.7))
    for v in bm.verts:
        p = Vector((v.co.x * f[0], v.co.y * sy * f[1], v.co.z * f[2])) + o; w = noise.noise(p * .35) * 1.6               # 주름이 구불구불 흐르게
        r = 1 - abs(noise.noise(p + Vector((w, w * .5, -w)))); r2 = 1 - abs(noise.noise(p * 2.3 + Vector((7, w, 3))))
        v.co += v.normal * amp * (r * r - .45 + (r2 * r2 - .45) * .35)
    return bm


def cord(p0, p1, p2, r0, r1, n=7, seg=8, rm=None):
    """휘는 대롱 (근육·힘줄·뼈). 굵기는 r0 → (가운데 rm) → r1"""
    pts = F.curve(p0, p1, p2, n); rm = (r0 + r1) / 2 if rm is None else rm
    rr = [(r0 + (rm - r0) * t * 2) if t < .5 else (rm + (r1 - rm) * (t - .5) * 2) for t in (i / n for i in range(n + 1))]
    return F.tube(pts, rr, seg)


def loft(L, R, sx, base, bumps, bow=0.0, ext=(0, 0), rings=46, seg=30):
    """살이 붙은 팔다리 한 마디: 길이 L의 굽은 기둥인데, 굵기가 자리마다 다르다.
    base(t) = 그 높이의 굵기 (R의 몇 배, t = 0 뿌리 … 1 끝). bumps = 근육·힘줄·골: (t, 각도°, 길이 쪽 퍼짐, 둘레 쪽 퍼짐°, 높이). 각도 90° = 바깥쪽(+z).
    ext = 양 끝을 관절 너머로 더 내미는 길이 (R의 몇 배) — 이웃 마디와 겹쳐 이음매가 안 보이게"""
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


# 얼굴: 입은 얼굴을 세로로 길게 찢은 구멍 (머리 마디 기준 자리·반 크기). 입 안의 검붉은 덩어리(Mouth 마디)가 그 속을 채운다
MOUTH_C = (0, -.075, .0); MOUTH_W = .062; MOUTH_H = .175


def mon_pose(r):
    """마디의 자리·방향을 정한다 (유니티가 json의 rigs로 읽는다).
    팔다리: +y = 마디가 뻗는 쪽, +z = 관절이 꺾여 튀어나오는 바깥쪽 (관절 조각은 +y가 바깥쪽) — 유니티(DemoMonster.Seg)도 같은 규칙으로 돌린다.
    입: 길게 벌어진 입 구멍 속에 맞춘다"""
    from mathutils import Matrix
    nd = {n['name']: n for n in r['nodes']}
    def put(n, ay, az):
        ay = ay.normalized(); az = (az - ay * az.dot(ay)).normalized(); q = Matrix((ay.cross(az), ay, az)).transposed().to_quaternion()
        n['quat'] = [round(q.x, 5), round(q.y, 5), round(q.z, 5), round(q.w, 5)]
    for i in range(4):
        if 'Up_%d' % i not in nd: continue
        E = Vector(nd['J_%d' % i]['pos']); S = Vector(nd['Up_%d' % i]['pos']) * 2 - E; Fo = Vector(nd['Hd_%d' % i]['pos']); o = E - (S + Fo) / 2
        put(nd['Up_%d' % i], E - S, o); put(nd['Lo_%d' % i], Fo - E, o); put(nd['J_%d' % i], o, Fo - S)
    if 'Mouth' in nd: nd['Mouth']['pos'] = [0, MOUTH_C[1], .1]; nd['Mouth']['scale'] = [MOUTH_W * 2.3, MOUTH_H * 2.1, .11]


def rough(bm, seed, amp):
    """살갗을 울퉁불퉁하게 (큰 굴곡 + 잔 굴곡)"""
    bm.normal_update(); o = Vector((seed * 7.3 + 1, seed * 3.1, seed * 5.7))
    for v in bm.verts: v.co += v.normal * (noise.noise(v.co * 15 + o) * amp + noise.noise(v.co * 42 + o) * amp * .4)
    return bm


def folds(bm, seed, amp, f=(13, 3.5, 13), sy=1.0):
    """늘어지고 주름진 살: 한쪽으로 길게 흐르는 주름 (f = 방향마다 주름이 촘촘한 정도 — 작은 쪽으로 길게 흐른다). sy: 마디가 늘어나는 배율(주름을 실제 크기로 계산)"""
    bm.normal_update(); o = Vector((seed * 5.1 + 2, seed * 2.3, seed * 4.7))
    for v in bm.verts:
        p = Vector((v.co.x * f[0], v.co.y * sy * f[1], v.co.z * f[2])) + o; w = noise.noise(p * .35) * 1.6               # 주름이 구불구불 흐르게
        r = 1 - abs(noise.noise(p + Vector((w, w * .5, -w)))); r2 = 1 - abs(noise.noise(p * 2.3 + Vector((7, w, 3))))
        v.co += v.normal * amp * (r * r - .45 + (r2 * r2 - .45) * .35)
    return bm


def cord(p0, p1, p2, r0, r1, n=7, seg=8, rm=None):
    """휘는 대롱 (근육·힘줄·뼈). 굵기는 r0 → (가운데 rm) → r1"""
    pts = F.curve(p0, p1, p2, n); rm = (r0 + r1) / 2 if rm is None else rm
    rr = [(r0 + (rm - r0) * t * 2) if t < .5 else (rm + (r1 - rm) * (t - .5) * 2) for t in (i / n for i in range(n + 1))]
    return F.tube(pts, rr, seg)


def loft(L, R, sx, base, bumps, bow=0.0, ext=(0, 0), rings=46, seg=30):
    """살이 붙은 팔다리 한 마디: 길이 L의 굽은 기둥인데, 굵기가 자리마다 다르다.
    base(t) = 그 높이의 굵기 (R의 몇 배, t = 0 뿌리 … 1 끝). bumps = 근육·힘줄·골: (t, 각도°, 길이 쪽 퍼짐, 둘레 쪽 퍼짐°, 높이). 각도 90° = 바깥쪽(+z).
    ext = 양 끝을 관절 너머로 더 내미는 길이 (R의 몇 배) — 이웃 마디와 겹쳐 이음매가 안 보이게"""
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


# 얼굴: 입은 얼굴을 세로로 길게 찢은 구멍 (머리 마디 기준 자리·반 크기). 입 안의 검붉은 덩어리(Mouth 마디)가 그 속을 채운다
MOUTH_C = (0, -.075, .0); MOUTH_W = .062; MOUTH_H = .175


def mon_pose(r):
    """마디의 자리·방향을 정한다 (유니티가 json의 rigs로 읽는다).
    팔다리: +y = 마디가 뻗는 쪽, +z = 관절이 꺾여 튀어나오는 바깥쪽 (관절 조각은 +y가 바깥쪽) — 유니티(DemoMonster.Seg)도 같은 규칙으로 돌린다.
    입: 길게 벌어진 입 구멍 속에 맞춘다"""
    from mathutils import Matrix
    nd = {n['name']: n for n in r['nodes']}
    def put(n, ay, az):
        ay = ay.normalized(); az = (az - ay * az.dot(ay)).normalized(); q = Matrix((ay.cross(az), ay, az)).transposed().to_quaternion()
        n['quat'] = [round(q.x, 5), round(q.y, 5), round(q.z, 5), round(q.w, 5)]
    for i in range(4):
        if 'Up_%d' % i not in nd: continue
        E = Vector(nd['J_%d' % i]['pos']); S = Vector(nd['Up_%d' % i]['pos']) * 2 - E; Fo = Vector(nd['Hd_%d' % i]['pos']); o = E - (S + Fo) / 2
        put(nd['Up_%d' % i], E - S, o); put(nd['Lo_%d' % i], Fo - E, o); put(nd['J_%d' % i], o, Fo - S)
    if 'Mouth' in nd: nd['Mouth']['pos'] = [0, MOUTH_C[1], .1]; nd['Mouth']['scale'] = [MOUTH_W * 2.3, MOUTH_H * 2.1, .11]


def rough(bm, seed, amp):
    """살갗을 울퉁불퉁하게 (큰 굴곡 + 잔 굴곡)"""
    bm.normal_update(); o = Vector((seed * 7.3 + 1, seed * 3.1, seed * 5.7))
    for v in bm.verts: v.co += v.normal * (noise.noise(v.co * 15 + o) * amp + noise.noise(v.co * 42 + o) * amp * .4)
    return bm


def folds(bm, seed, amp, f=(13, 3.5, 13), sy=1.0):
    """늘어지고 주름진 살: 한쪽으로 길게 흐르는 주름 (f = 방향마다 주름이 촘촘한 정도 — 작은 쪽으로 길게 흐른다). sy: 마디가 늘어나는 배율(주름을 실제 크기로 계산)"""
    bm.normal_update(); o = Vector((seed * 5.1 + 2, seed * 2.3, seed * 4.7))
    for v in bm.verts:
        p = Vector((v.co.x * f[0], v.co.y * sy * f[1], v.co.z * f[2])) + o; w = noise.noise(p * .35) * 1.6               # 주름이 구불구불 흐르게
        r = 1 - abs(noise.noise(p + Vector((w, w * .5, -w)))); r2 = 1 - abs(noise.noise(p * 2.3 + Vector((7, w, 3))))
        v.co += v.normal * amp * (r * r - .45 + (r2 * r2 - .45) * .35)
    return bm


def cord(p0, p1, p2, r0, r1, n=7, seg=8, rm=None):
    """휘는 대롱 (근육·힘줄·뼈). 굵기는 r0 → (가운데 rm) → r1"""
    pts = F.curve(p0, p1, p2, n); rm = (r0 + r1) / 2 if rm is None else rm
    rr = [(r0 + (rm - r0) * t * 2) if t < .5 else (rm + (r1 - rm) * (t - .5) * 2) for t in (i / n for i in range(n + 1))]
    return F.tube(pts, rr, seg)


def loft(L, R, sx, base, bumps, bow=0.0, ext=(0, 0), rings=46, seg=30):
    """살이 붙은 팔다리 한 마디: 길이 L의 굽은 기둥인데, 굵기가 자리마다 다르다.
    base(t) = 그 높이의 굵기 (R의 몇 배, t = 0 뿌리 … 1 끝). bumps = 근육·힘줄·골: (t, 각도°, 길이 쪽 퍼짐, 둘레 쪽 퍼짐°, 높이). 각도 90° = 바깥쪽(+z).
    ext = 양 끝을 관절 너머로 더 내미는 길이 (R의 몇 배) — 이웃 마디와 겹쳐 이음매가 안 보이게"""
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


# 얼굴: 입은 얼굴을 세로로 길게 찢은 구멍 (머리 마디 기준 자리·반 크기). 입 안의 검붉은 덩어리(Mouth 마디)가 그 속을 채운다
MOUTH_C = (0, -.075, .0); MOUTH_W = .062; MOUTH_H = .175


def mon_pose(r):
    """마디의 자리·방향을 정한다 (유니티가 json의 rigs로 읽는다).
    팔다리: +y = 마디가 뻗는 쪽, +z = 관절이 꺾여 튀어나오는 바깥쪽 (관절 조각은 +y가 바깥쪽) — 유니티(DemoMonster.Seg)도 같은 규칙으로 돌린다.
    입: 길게 벌어진 입 구멍 속에 맞춘다"""
    from mathutils import Matrix
    nd = {n['name']: n for n in r['nodes']}
    def put(n, ay, az):
        ay = ay.normalized(); az = (az - ay * az.dot(ay)).normalized(); q = Matrix((ay.cross(az), ay, az)).transposed().to_quaternion()
        n['quat'] = [round(q.x, 5), round(q.y, 5), round(q.z, 5), round(q.w, 5)]
    for i in range(4):
        if 'Up_%d' % i not in nd: continue
        E = Vector(nd['J_%d' % i]['pos']); S = Vector(nd['Up_%d' % i]['pos']) * 2 - E; Fo = Vector(nd['Hd_%d' % i]['pos']); o = E - (S + Fo) / 2
        put(nd['Up_%d' % i], E - S, o); put(nd['Lo_%d' % i], Fo - E, o); put(nd['J_%d' % i], o, Fo - S)
    if 'Mouth' in nd: nd['Mouth']['pos'] = [0, MOUTH_C[1], .1]; nd['Mouth']['scale'] = [MOUTH_W * 2.3, MOUTH_H * 2.1, .11]


def rough(bm, seed, amp):
    """살갗을 울퉁불퉁하게 (큰 굴곡 + 잔 굴곡)"""
    bm.normal_update(); o = Vector((seed * 7.3 + 1, seed * 3.1, seed * 5.7))
    for v in bm.verts: v.co += v.normal * (noise.noise(v.co * 15 + o) * amp + noise.noise(v.co * 42 + o) * amp * .4)
    return bm


def folds(bm, seed, amp, f=(13, 3.5, 13), sy=1.0):
    """늘어지고 주름진 살: 한쪽으로 길게 흐르는 주름 (f = 방향마다 주름이 촘촘한 정도 — 작은 쪽으로 길게 흐른다). sy: 마디가 늘어나는 배율(주름을 실제 크기로 계산)"""
    bm.normal_update(); o = Vector((seed * 5.1 + 2, seed * 2.3, seed * 4.7))
    for v in bm.verts:
        p = Vector((v.co.x * f[0], v.co.y * sy * f[1], v.co.z * f[2])) + o; w = noise.noise(p * .35) * 1.6               # 주름이 구불구불 흐르게
        r = 1 - abs(noise.noise(p + Vector((w, w * .5, -w)))); r2 = 1 - abs(noise.noise(p * 2.3 + Vector((7, w, 3))))
        v.co += v.normal * amp * (r * r - .45 + (r2 * r2 - .45) * .35)
    return bm


def cord(p0, p1, p2, r0, r1, n=7, seg=8, rm=None):
    """휘는 대롱 (근육·힘줄·뼈). 굵기는 r0 → (가운데 rm) → r1"""
    pts = F.curve(p0, p1, p2, n); rm = (r0 + r1) / 2 if rm is None else rm
    rr = [(r0 + (rm - r0) * t * 2) if t < .5 else (rm + (r1 - rm) * (t - .5) * 2) for t in (i / n for i in range(n + 1))]
    return F.tube(pts, rr, seg)


def loft(L, R, sx, base, bumps, bow=0.0, ext=(0, 0), rings=46, seg=30):
    """살이 붙은 팔다리 한 마디: 길이 L의 굽은 기둥인데, 굵기가 자리마다 다르다.
    base(t) = 그 높이의 굵기 (R의 몇 배, t = 0 뿌리 … 1 끝). bumps = 근육·힘줄·골: (t, 각도°, 길이 쪽 퍼짐, 둘레 쪽 퍼짐°, 높이). 각도 90° = 바깥쪽(+z).
    ext = 양 끝을 관절 너머로 더 내미는 길이 (R의 몇 배) — 이웃 마디와 겹쳐 이음매가 안 보이게"""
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


# 얼굴: 입은 얼굴을 세로로 길게 찢은 구멍 (머리 마디 기준 자리·반 크기). 입 안의 검붉은 덩어리(Mouth 마디)가 그 속을 채운다
MOUTH_C = (0, -.075, .0); MOUTH_W = .062; MOUTH_H = .175


def mon_pose(r):
    """마디의 자리·방향을 정한다 (유니티가 json의 rigs로 읽는다).
    팔다리: +y = 마디가 뻗는 쪽, +z = 관절이 꺾여 튀어나오는 바깥쪽 (관절 조각은 +y가 바깥쪽) — 유니티(DemoMonster.Seg)도 같은 규칙으로 돌린다.
    입: 길게 벌어진 입 구멍 속에 맞춘다"""
    from mathutils import Matrix
    nd = {n['name']: n for n in r['nodes']}
    def put(n, ay, az):
        ay = ay.normalized(); az = (az - ay * az.dot(ay)).normalized(); q = Matrix((ay.cross(az), ay, az)).transposed().to_quaternion()
        n['quat'] = [round(q.x, 5), round(q.y, 5), round(q.z, 5), round(q.w, 5)]
    for i in range(4):
        if 'Up_%d' % i not in nd: continue
        E = Vector(nd['J_%d' % i]['pos']); S = Vector(nd['Up_%d' % i]['pos']) * 2 - E; Fo = Vector(nd['Hd_%d' % i]['pos']); o = E - (S + Fo) / 2
        put(nd['Up_%d' % i], E - S, o); put(nd['Lo_%d' % i], Fo - E, o); put(nd['J_%d' % i], o, Fo - S)
    if 'Mouth' in nd: nd['Mouth']['pos'] = [0, MOUTH_C[1], .1]; nd['Mouth']['scale'] = [MOUTH_W * 2.3, MOUTH_H * 2.1, .11]


def rough(bm, seed, amp):
    """살갗을 울퉁불퉁하게 (큰 굴곡 + 잔 굴곡)"""
    bm.normal_update(); o = Vector((seed * 7.3 + 1, seed * 3.1, seed * 5.7))
    for v in bm.verts: v.co += v.normal * (noise.noise(v.co * 15 + o) * amp + noise.noise(v.co * 42 + o) * amp * .4)
    return bm


def folds(bm, seed, amp, f=(13, 3.5, 13), sy=1.0):
    """늘어지고 주름진 살: 한쪽으로 길게 흐르는 주름 (f = 방향마다 주름이 촘촘한 정도 — 작은 쪽으로 길게 흐른다). sy: 마디가 늘어나는 배율(주름을 실제 크기로 계산)"""
    bm.normal_update(); o = Vector((seed * 5.1 + 2, seed * 2.3, seed * 4.7))
    for v in bm.verts:
        p = Vector((v.co.x * f[0], v.co.y * sy * f[1], v.co.z * f[2])) + o; w = noise.noise(p * .35) * 1.6               # 주름이 구불구불 흐르게
        r = 1 - abs(noise.noise(p + Vector((w, w * .5, -w)))); r2 = 1 - abs(noise.noise(p * 2.3 + Vector((7, w, 3))))
        v.co += v.normal * amp * (r * r - .45 + (r2 * r2 - .45) * .35)
    return bm


def cord(p0, p1, p2, r0, r1, n=7, seg=8, rm=None):
    """휘는 대롱 (근육·힘줄·뼈). 굵기는 r0 → (가운데 rm) → r1"""
    pts = F.curve(p0, p1, p2, n); rm = (r0 + r1) / 2 if rm is None else rm
    rr = [(r0 + (rm - r0) * t * 2) if t < .5 else (rm + (r1 - rm) * (t - .5) * 2) for t in (i / n for i in range(n + 1))]
    return F.tube(pts, rr, seg)


def loft(L, R, sx, base, bumps, bow=0.0, ext=(0, 0), rings=46, seg=30):
    """살이 붙은 팔다리 한 마디: 길이 L의 굽은 기둥인데, 굵기가 자리마다 다르다.
    base(t) = 그 높이의 굵기 (R의 몇 배, t = 0 뿌리 … 1 끝). bumps = 근육·힘줄·골: (t, 각도°, 길이 쪽 퍼짐, 둘레 쪽 퍼짐°, 높이). 각도 90° = 바깥쪽(+z).
    ext = 양 끝을 관절 너머로 더 내미는 길이 (R의 몇 배) — 이웃 마디와 겹쳐 이음매가 안 보이게"""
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


# 얼굴: 입은 얼굴을 세로로 길게 찢은 구멍 (머리 마디 기준 자리·반 크기). 입 안의 검붉은 덩어리(Mouth 마디)가 그 속을 채운다
MOUTH_C = (0, -.075, .0); MOUTH_W = .062; MOUTH_H = .175


def mon_pose(r):
    """마디의 자리·방향을 정한다 (유니티가 json의 rigs로 읽는다).
    팔다리: +y = 마디가 뻗는 쪽, +z = 관절이 꺾여 튀어나오는 바깥쪽 (관절 조각은 +y가 바깥쪽) — 유니티(DemoMonster.Seg)도 같은 규칙으로 돌린다.
    입: 길게 벌어진 입 구멍 속에 맞춘다"""
    from mathutils import Matrix
    nd = {n['name']: n for n in r['nodes']}
    def put(n, ay, az):
        ay = ay.normalized(); az = (az - ay * az.dot(ay)).normalized(); q = Matrix((ay.cross(az), ay, az)).transposed().to_quaternion()
        n['quat'] = [round(q.x, 5), round(q.y, 5), round(q.z, 5), round(q.w, 5)]
    for i in range(4):
        if 'Up_%d' % i not in nd: continue
        E = Vector(nd['J_%d' % i]['pos']); S = Vector(nd['Up_%d' % i]['pos']) * 2 - E; Fo = Vector(nd['Hd_%d' % i]['pos']); o = E - (S + Fo) / 2
        put(nd['Up_%d' % i], E - S, o); put(nd['Lo_%d' % i], Fo - E, o); put(nd['J_%d' % i], o, Fo - S)
    if 'Mouth' in nd: nd['Mouth']['pos'] = [0, MOUTH_C[1], .1]; nd['Mouth']['scale'] = [MOUTH_W * 2.3, MOUTH_H * 2.1, .11]


def rough(bm, seed, amp):
    """살갗을 울퉁불퉁하게 (큰 굴곡 + 잔 굴곡)"""
    bm.normal_update(); o = Vector((seed * 7.3 + 1, seed * 3.1, seed * 5.7))
    for v in bm.verts: v.co += v.normal * (noise.noise(v.co * 15 + o) * amp + noise.noise(v.co * 42 + o) * amp * .4)
    return bm


def folds(bm, seed, amp, f=(13, 3.5, 13), sy=1.0):
    """늘어지고 주름진 살: 한쪽으로 길게 흐르는 주름 (f = 방향마다 주름이 촘촘한 정도 — 작은 쪽으로 길게 흐른다). sy: 마디가 늘어나는 배율(주름을 실제 크기로 계산)"""
    bm.normal_update(); o = Vector((seed * 5.1 + 2, seed * 2.3, seed * 4.7))
    for v in bm.verts:
        p = Vector((v.co.x * f[0], v.co.y * sy * f[1], v.co.z * f[2])) + o; w = noise.noise(p * .35) * 1.6               # 주름이 구불구불 흐르게
        r = 1 - abs(noise.noise(p + Vector((w, w * .5, -w)))); r2 = 1 - abs(noise.noise(p * 2.3 + Vector((7, w, 3))))
        v.co += v.normal * amp * (r * r - .45 + (r2 * r2 - .45) * .35)
    return bm


def cord(p0, p1, p2, r0, r1, n=7, seg=8, rm=None):
    """휘는 대롱 (근육·힘줄·뼈). 굵기는 r0 → (가운데 rm) → r1"""
    pts = F.curve(p0, p1, p2, n); rm = (r0 + r1) / 2 if rm is None else rm
    rr = [(r0 + (rm - r0) * t * 2) if t < .5 else (rm + (r1 - rm) * (t - .5) * 2) for t in (i / n for i in range(n + 1))]
    return F.tube(pts, rr, seg)


def loft(L, R, sx, base, bumps, bow=0.0, ext=(0, 0), rings=46, seg=30):
    """살이 붙은 팔다리 한 마디: 길이 L의 굽은 기둥인데, 굵기가 자리마다 다르다.
    base(t) = 그 높이의 굵기 (R의 몇 배, t = 0 뿌리 … 1 끝). bumps = 근육·힘줄·골: (t, 각도°, 길이 쪽 퍼짐, 둘레 쪽 퍼짐°, 높이). 각도 90° = 바깥쪽(+z).
    ext = 양 끝을 관절 너머로 더 내미는 길이 (R의 몇 배) — 이웃 마디와 겹쳐 이음매가 안 보이게"""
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


# 얼굴: 입은 얼굴을 세로로 길게 찢은 구멍 (머리 마디 기준 자리·반 크기). 입 안의 검붉은 덩어리(Mouth 마디)가 그 속을 채운다
MOUTH_C = (0, -.075, .0); MOUTH_W = .062; MOUTH_H = .175


def mon_pose(r):
    """마디의 자리·방향을 정한다 (유니티가 json의 rigs로 읽는다).
    팔다리: +y = 마디가 뻗는 쪽, +z = 관절이 꺾여 튀어나오는 바깥쪽 (관절 조각은 +y가 바깥쪽) — 유니티(DemoMonster.Seg)도 같은 규칙으로 돌린다.
    입: 길게 벌어진 입 구멍 속에 맞춘다"""
    from mathutils import Matrix
    nd = {n['name']: n for n in r['nodes']}
    def put(n, ay, az):
        ay = ay.normalized(); az = (az - ay * az.dot(ay)).normalized(); q = Matrix((ay.cross(az), ay, az)).transposed().to_quaternion()
        n['quat'] = [round(q.x, 5), round(q.y, 5), round(q.z, 5), round(q.w, 5)]
    for i in range(4):
        if 'Up_%d' % i not in nd: continue
        E = Vector(nd['J_%d' % i]['pos']); S = Vector(nd['Up_%d' % i]['pos']) * 2 - E; Fo = Vector(nd['Hd_%d' % i]['pos']); o = E - (S + Fo) / 2
        put(nd['Up_%d' % i], E - S, o); put(nd['Lo_%d' % i], Fo - E, o); put(nd['J_%d' % i], o, Fo - S)
    if 'Mouth' in nd: nd['Mouth']['pos'] = [0, MOUTH_C[1], .1]; nd['Mouth']['scale'] = [MOUTH_W * 2.3, MOUTH_H * 2.1, .11]


def mon_skin(D, size=128):
    """괴물 살갗 무늬를 새로 그린다 (목업의 네모 얼룩 대신): 불그스름한 살색 바탕에 검붉은 얼룩과 가는 핏줄, 사방으로 이어 붙여도 티가 안 나게.
    목업에서 온 그 질감 자리(괴물만 씀)에 바꿔 넣는다 — 재질 색이 곱해지므로 조금 밝게 그린다"""
    import os, tempfile, base64
    t = next((D['mats'][m['mat']]['tex'] for n in D['rigs']['mon']['nodes'] if n['name'] == 'Body' for m in n['meshes']), -1)
    if t < 0: return
    def tile(fn, u, v):                                             # 네 귀퉁이를 섞어 이어 붙는 무늬로
        return fn(u, v) * (1 - u) * (1 - v) + fn(u - 1, v) * u * (1 - v) + fn(u, v - 1) * (1 - u) * v + fn(u - 1, v - 1) * u * v
    blot = lambda u, v: noise.noise(Vector((u * 3.1, v * 3.1, 1.7))) + .5 * noise.noise(Vector((u * 7.3, v * 7.3, 4.2)))
    vein = lambda u, v: 1 - abs(noise.noise(Vector((u * 4.4 + 9, v * 4.4, 2.9)) + Vector((noise.noise(Vector((u * 9, v * 9, 0))) * .35, 0, 0))))
    fine = lambda u, v: noise.noise(Vector((u * 26, v * 26, 8.8)))
    px = []
    for j in range(size):
        for i in range(size):
            u, v = i / size, j / size; b = tile(blot, u, v); w = tile(vein, u, v); f = tile(fine, u, v)
            k = min(1.0, max(0.0, .5 + b * .95)) ** 1.3; c = [1.0 - .34 * k, .84 - .4 * k, .78 - .4 * k]                  # 살색 ↔ 불그죽죽한 얼룩
            s = max(0.0, (w - .8) / .2) ** 1.5 * .8; c = [c[0] * (1 - s * .45), c[1] * (1 - s * .8), c[2] * (1 - s * .7)]   # 핏줄
            c = [min(1.0, x * (1 + f * .06)) for x in c]; px += c + [1.0]
    im = bpy.data.images.new('sp_mon_skin', size, size); im.pixels = px; p = os.path.join(tempfile.gettempdir(), 'sp_mon_skin.png')
    im.filepath_raw = p; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
    D['texs'][t].update(w=size, h=size, png='data:image/png;base64,' + base64.b64encode(open(p, 'rb').read()).decode('ascii'))


def mon_body(ms, out):
    """몸통: 아래로 갈수록 퍼지며 축 늘어진 살덩이 — 처진 배, 목으로 이어지는 굵은 어깨, 등줄기의 불거진 뼈, 흘러내리는 주름"""
    bb = sorted(((m,) + F.bbox(m) for m in ms), key=lambda q: -q[2].x * q[2].y * q[2].z)
    parts = [ell(c, e * (1 if i < 2 or abs(c.x) > .2 else .5), 10, 18) for i, (m, c, e) in enumerate(bb)]     # 가슴·엉덩이·어깨 덩어리 + 작아진 혹
    (m0, c0, e0), (m1, c1, e1) = bb[0], bb[1]; chest, ce = (c0, e0) if c0.y > c1.y else (c1, e1); pel, pe = (c1, e1) if c0.y > c1.y else (c0, e0)
    top = chest.y + ce.y; front = chest.z + ce.z
    parts += [ell((0, pel.y * .98, front - ce.z * .7), (ce.x * 1.12, pel.y * .7, ce.z * 1.15), 10, 18),                     # 처진 배
              ell((ce.x * .2, pel.y * .66, front - ce.z * .35), (ce.x * .7, pel.y * .42, ce.z * .8), 8, 14),                   # 배 밑의 늘어진 살
              ell((0, (chest.y + pel.y) / 2, (chest.z + pel.z) / 2), (ce.x * 1.02, ce.y * .8, (ce.z + pe.z) * .5), 10, 18),    # 가슴과 엉덩이 사이를 메우는 옆구리
              cord((0, top - ce.y * .55, chest.z + .02), (0, top - ce.y * .15, chest.z + .02), (0, top + .13, chest.z + .04), ce.x * .88, .15, n=10, seg=16, rm=.2),   # 목으로 이어지는 어깨
              ell((0, (chest.y + pel.y) / 2 + .02, front - ce.z * .75), (ce.x * .98, ce.y * .7, ce.z * .95), 10, 16)]             # 가슴에서 배로 이어지는 살
    for c, e, a0, a1, n in ((chest, ce, -40, 75, 7), (pel, pe, 10, 80, 4)):                                                   # 등줄기: 살을 밀고 나온 뼈 (등 = -z), 크기가 들쭉날쭉
        for i in range(n):
            a = math.radians(a0 + (a1 - a0) * i / (n - 1)); k = .8 + .5 * abs(math.sin(i * 2.4 + c.y * 9))
            parts.append(ell((c.x + .012 * math.sin(i * 1.7), c.y + e.y * math.sin(a), c.z - e.z * math.cos(a) * 1.02), (.026 * k, .05 * k, .04 * k), 5, 8))
    bm = fuse(parts, .013, 7)
    for v in bm.verts: v.co.y = max(v.co.y, .012)
    out.add(m0['mat'], folds(bm, 3, .009, (9, 2.6, 9)), sharp=80, tri=TRI)


def mon_neck(m, out):
    """목: 머리만큼 굵은 줄기 — 머리와 한 덩어리로 보이게. 위아래로 힘줄과 주름이 흘러내린다 (아래는 어깨 속, 위는 머리 속에 묻힘)"""
    c, e = F.bbox(m); R = max(e.x, e.z); L = e.y * 2 + .26
    bumps = [(.5, a, .6, 9, k) for a, k in ((25, .1), (65, .13), (115, .13), (155, .1), (200, .08), (250, .12), (290, .12), (335, .08))] + [(.5, 90, .5, 30, -.08)]
    bm = loft(L, R, 1, lambda t: 1.92 - .6 * t, bumps, ext=(0, 0), seg=36)
    for v in bm.verts: v.co += Vector((c.x, c.y + .06, c.z - .035))                 # 머리 뒤통수와 한 줄로 이어지고, 앞쪽은 입 구멍 뒤로 물러난다
    out.add(m['mat'], folds(bm, 5, .006, (16, 4, 16)), sharp=80, tri=TRI)


def mon_head(ms, out):
    """머리: 길쭉한 민머리 + 세로로 길게 찢어져 벌어진 입 + 눈두덩 밑에 꺼진 작은 눈. 눈(빛나는 틈)은 그대로"""
    skull = max(ms, key=lambda m: F.bbox(m)[1].y); c, e = F.bbox(skull); eyes = [m for m in ms if m is not skull]
    my = MOUTH_C[1]
    parts = [ell((c.x, c.y + e.y * .36, c.z - e.z * .12), (e.x * 1.0, e.y * .92, e.z * 1.1), 12, 20),                              # 머리통
             ell((c.x, my - .005, c.z + .03), (e.x * .95, MOUTH_H * 1.5, e.z * 1.02), 12, 18),                                    # 길게 늘어진 얼굴·턱
             ell((c.x, my - MOUTH_H * .8, c.z + .02), (e.x * .9, .13, e.z * .95), 8, 12),                                         # 턱 밑 살
             F.tube([Vector((c.x - e.x * .7, c.y + e.y * .62, c.z + e.z * .5)), Vector((c.x, c.y + e.y * .66, c.z + e.z * .92)), Vector((c.x + e.x * .7, c.y + e.y * .62, c.z + e.z * .5))], .028, 6)]   # 눈두덩
    for s in (-1, 1): parts.append(ell((c.x + s * e.x * .62, c.y + e.y * .05, c.z + e.z * .5), (.03, .06, .04), 5, 8))             # 광대뼈
    parts.append(ell((c.x, c.y - e.y * .5, c.z - e.z * .3), (e.x * .95, e.y * 1.0, e.z * .85), 10, 16))                             # 아래로 길게 내려오는 뒤통수 (목을 감싼다)
    bm = fuse(parts, .0095, 3)
    for v in bm.verts:                                                                                                          # 입: 타원 안쪽을 깊게 파고, 가장자리는 입술처럼 살짝 말아 올린다
        if v.co.z < c.z + .05: continue
        q = ((v.co.x - c.x) / MOUTH_W) ** 2 + ((v.co.y - my) / MOUTH_H) ** 2
        if q < 1: v.co.z = max(v.co.z - .085 * math.sqrt(1 - q) - .012, c.z + .04)
        elif q < 2.6: v.co.z += .012 * math.exp(-((q - 1.25) / .45) ** 2)
    rim = [v for v in bm.verts if v.co.z > c.z + .05 and .6 < ((v.co.x - c.x) / MOUTH_W) ** 2 + ((v.co.y - my) / MOUTH_H) ** 2 < 1.7]
    for _ in range(3): bmesh.ops.smooth_vert(bm, verts=rim, factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)   # 입 가장자리의 깔쭉깔쭉한 턱을 다듬는다
    dents = [(F.bbox(m)[0], .045, .03) for m in eyes]
    for v in bm.verts:                                                                                                          # 눈구멍을 눌러 넣는다
        for dc, dr, dd in dents:
            d = (v.co - dc).length
            if d < dr * 2: v.co -= Vector((0, 0, 1)) * dd * math.exp(-(d / dr) ** 2 * 2)
    bm.normal_update(); o = Vector((3, 7, 1))
    for v in bm.verts:                                                                                                          # 잔주름 (입 안쪽은 건드리지 않음)
        if ((v.co.x - c.x) / MOUTH_W) ** 2 + ((v.co.y - my) / MOUTH_H) ** 2 > 1.3 or v.co.z < c.z:
            p = Vector((v.co.x * 17, v.co.y * 5, v.co.z * 17)) + o; r = 1 - abs(noise.noise(p)); v.co += v.normal * .0045 * (r * r - .45)
    out.add(skull['mat'], bm, sharp=80, tri=TRI)
    for m in eyes:
        ec, ee = F.bbox(m); out.add(m['mat'], ell((ec.x, ec.y, ec.z - .026), (ee.x * .8, ee.y * 1.3, ee.z), 6, 10), sharp=80)


def mon_upper(m, out, L, sx, seed):
    """윗마디 (어깨 → 팔꿈치): 사람 아기 팔처럼 통통하고 무른 살. 어깨 쪽이 굵고, 팔꿈치 안쪽에 접힌 주름"""
    c, e = F.bbox(m); R = max(e.x, e.z); h = L / 2; V = lambda x, y, z: Vector((sx * x * R, y, z * R))
    E = lambda x, y, z, a, b, cc: ell(V(x, y, z), (a * R, b, cc * R), 8, 12)
    base = lambda t: 1.55 - .33 * (t * t * (3 - 2 * t))
    bumps = [(.25, 90, .22, 50, .16), (.45, 270, .2, 50, .2), (.3, 180, .16, 40, .1), (.36, 0, .16, 40, .1),                       # 무른 근육
             (.88, 270, .05, 60, -.2), (.6, 90, .25, 12, .06)]                                                                   # 팔꿈치 안쪽의 접힌 주름
    parts = [loft(L, R, sx, base, bumps, bow=.25, ext=(1.0, .8))]                                                                 # 뿌리는 몸통 속에 묻힌다
    bm = folds(fuse(parts, max(.0075, R * .1), 3), seed, .0045, (16, 5, 16))
    for v in bm.verts: v.co.y /= L
    out.add(m['mat'], bm, sharp=80, tri=TRI * 2)


def mon_lower(m, out, L, sx, seed):
    """아랫마디 (팔꿈치 → 손목): 통통한 팔뚝이 손목에서 잘록해진다. 팔꿈치는 뭉툭하게 불거짐"""
    c, e = F.bbox(m); R = max(e.x, e.z); h = L / 2; V = lambda x, y, z: Vector((sx * x * R, y, z * R))
    E = lambda x, y, z, a, b, cc: ell(V(x, y, z), (a * R, b, cc * R), 8, 12)
    base = lambda t: 1.58 - .4 * (t * t * (3 - 2 * t)) - .2 * math.exp(-((t - .9) / .035) ** 2)
    bumps = [(.25, 270, .2, 60, .2), (.2, 80, .14, 45, .12), (.55, 90, .3, 12, .07), (.6, 0, .25, 34, -.08), (.6, 180, .25, 34, -.08)]
    parts = [loft(L, R, sx, base, bumps, bow=.35, ext=(.9, .3)),
             E(0, -h - R * .1, .55, .9, R * .9, .9)]                                                                            # 뭉툭한 팔꿈치
    bm = folds(fuse(parts, max(.0068, R * .12), 3), seed, .004, (17, 5, 17))
    for v in bm.verts: v.co.y /= L
    out.add(m['mat'], bm, sharp=80, tri=TRI * 2)


def mon_joint(m, out, s, sx, seed):
    """관절: 두 마디 사이를 메우는 살"""
    R = s * .5; V = lambda x, y, z: Vector((sx * x * R, y * R, z * R)); E = lambda x, y, z, a, b, cc: ell(V(x, y, z), (a * R, b * R, cc * R), 8, 12)
    parts = [E(0, -.05, 0, .86, .8, .9), E(0, .3, 0, .6, .5, .7)]
    bm = rough(fuse(parts, R * .11, 3), seed, R * .05)
    for v in bm.verts: v.co /= s
    out.add(m['mat'], bm, sharp=80, tri=TRI * 4)


def mon_hand(ms, out, sx, seed):
    """손발: 사람 손 — 도톰한 손등, 짧고 통통한 손가락(마디가 있고 끝이 둥글다)과 옆으로 벌어진 엄지, 작은 손톱. 바닥(y = 0)을 짚는다"""
    palm = max(ms, key=lambda m: m['n']); pc, pe = F.bbox(palm); fingers = [m for m in ms if m is not palm]; W = max(pe.x, pe.z)
    parts = [ell((pc.x, .03, pc.z + pe.z * .1), (pe.x * .84, .03, pe.z * .8), 8, 14),                # 손바닥
             ell((0, .05, -.005), (W * .62, .06, W * .6), 8, 12),                                    # 손목이 앉는 손등
             ell((0, .03, pc.z - pe.z * .62), (W * .5, .03, W * .42), 6, 10)]                        # 손바닥 뒤쪽 두툼한 살
    nails = []; n = len(fingers); dirs = []
    for m in fingers:
        pts = pts_of(m); tip = max(pts, key=lambda p: (p - pc).length); dirs.append((Vector((tip.x - pc.x, 0, tip.z - pc.z)).normalized(), tip))
    side = Vector((-sx * .92, 0, .38)).normalized(); dirs.append((side, pc + side * (W * 1.25)))       # 엄지 (몸 안쪽으로)
    for k, (dn, tip) in enumerate(dirs):
        thumb = k == n; Lf = ((Vector((tip.x, 0, tip.z)) - Vector((pc.x, 0, pc.z))).length - min(pe.x, pe.z) * .55) * (.8 if thumb else .78)
        r0 = max(.019, W * .17) * (1.05 if thumb else 1); b = pc + dn * min(pe.x, pe.z) * .62; b.y = .036
        k1 = b + dn * Lf * .45 + Vector((0, Lf * .16 + .008, 0)); k2 = b + dn * Lf * .8 + Vector((0, Lf * .05 + .004, 0)); end = b + dn * Lf; end.y = r0 * .7
        parts += [F.tube([b, k1], [r0 * 1.05, r0 * .95], 8), F.tube([k1, k2], [r0 * .92, r0 * .85], 8), F.tube([k2, end], [r0 * .84, r0 * .74], 8)]
        parts += [ell(b, (r0 * 1.15,) * 3, 6, 8), ell(k1, (r0 * 1.08,) * 3, 6, 8), ell(k2, (r0 * .96,) * 3, 6, 8), ell(end, (r0 * .8,) * 3, 6, 8)]   # 손가락 마디, 둥근 끝
        up = Vector((0, 1, 0)); sd = dn.cross(up)
        nb = bmesh.new(); bmesh.ops.create_uvsphere(nb, u_segments=8, v_segments=5, radius=1)
        for v in nb.verts: q = v.co.copy(); v.co = end + dn * (r0 * .28 + q.x * r0 * .5) + sd * (q.y * r0 * .5) + up * (r0 * .62 + q.z * r0 * .16)
        nails.append(nb)
    bm = fuse(parts, .0066, 3)
    for v in bm.verts: v.co.y = max(v.co.y, .002)
    out.add(palm['mat'], rough(bm, seed, .0025), sharp=80, tri=TRI * 2)
    for nb in nails: out.add(CLAW if CLAW is not None else palm['mat'], nb, sharp=80)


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
