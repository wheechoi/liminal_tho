# 인물 다듬기 — 목업·작업실이 공·원통을 이어 만든 인물을 블렌더에서 손본다.
#   사람(엄마·미희·아빠·소희): 팔다리를 더 매끈하게(끝을 둥글게 막음), 손(손바닥 + 손가락 넷 + 엄지), 신발(밑창·코·굽)
#     얼굴·머리카락·옷은 작업실에서 정한 그대로 둔다 (작업실에서 색·차림을 바꾸면 따라감)
#   괴물: 몸통(덩어리들을 하나로 녹여 붙이고 등뼈·갈비뼈가 드러나게), 머리(눈두덩·눈구멍·턱), 목(목뼈 마디), 뼈가 드러난 팔다리, 관절, 갈고리 손가락
#   쓰는 곳: sp_house.py (데모용 SP_DemoActors.fbx: 엄마·미희·괴물), sp_npc_polish.py (작업실에서 뽑은 .dae: 아빠 포함 전부)
#   조각은 마디(관절) 기준 좌표, 목업 기준 (y가 위, 앞 = +z).
import bpy, bmesh, math
from mathutils import Vector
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


def mon_bone(m, out):
    """팔다리 마디 (길이 1짜리 원통, 마디가 길이를 늘림): 가운데가 가늘고 양 끝 관절 쪽이 불거진 뼈"""
    c, e = F.bbox(m); R = max(e.x, e.z); prof = []
    for i in range(13):
        t = -1 + 2 * i / 12; k = .58 + .42 * abs(t) ** 2.4 + (.16 if abs(t) > .8 else 0)
        prof.append((R * k, c.y + e.y * t))
    out.add(m['mat'], F.lathe(prof, 10), (c.x, 0, c.z), sharp=80, tri=TRI * 2)
    out.add(m['mat'], F.tube([Vector((c.x + R * .5, c.y - e.y * .9, c.z)), Vector((c.x + R * .62, c.y, c.z)), Vector((c.x + R * .5, c.y + e.y * .9, c.z))], R * .22, 5), sharp=80, tri=TRI * 2)   # 힘줄


def mon_hand(ms, out):
    """손: 납작한 손바닥 + 마디가 꺾인 갈고리 손가락"""
    palm = max(ms, key=lambda m: m['n']); pc, pe = F.bbox(palm)
    bm = ell(pc, (pe.x * .95, pe.y * .8, pe.z), 8, 14)
    for v in bm.verts:
        if v.co.y < pc.y - pe.y * .45: v.co.y = pc.y - pe.y * .45
    out.add(palm['mat'], bm, sharp=70, tri=TRI * 2)
    for m in ms:
        if m is palm: continue
        pts = pts_of(m); tip = max(pts, key=lambda p: (p - pc).length); cen = sum(pts, Vector()) / len(pts); base = cen + (cen - tip) * .9
        dn = Vector((tip.x - pc.x, 0, tip.z - pc.z)).normalized(); base = pc + dn * min(pe.x, pe.z) * .8 + Vector((0, pe.y * .2, 0))
        d = tip - base; L = d.length; k1 = base + d * .45 + Vector((0, L * .22, 0)); k2 = base + d * .8 + Vector((0, L * .1, 0)); end = tip + d * .12 - Vector((0, L * .2, 0))
        path = F.curve(base, k1 + Vector((0, L * .1, 0)), k2, 4)[:-1] + F.curve(k2, k2 + d * .12, end, 3)
        r0 = max(.011, L * .07); rr = [r0 * (1.1 if i in (0, 2, 4) else .85) * (1 - .1 * i) for i in range(len(path))]; rr[-1] = .002; rr[-2] = r0 * .35
        out.add(m['mat'], F.tube(path, rr, 6), sharp=80, tri=TRI * 2)


def monster(node, ms):
    name = node['name']; out = F.world()
    if name == 'Body': mon_body(ms, out)
    elif name == 'Head': mon_head(ms, out)
    elif name == 'Neck': mon_neck(ms[0], out)
    elif name[:3] in ('Up_', 'Lo_'): mon_bone(ms[0], out)
    elif name[:3] == 'Hd_': mon_hand(ms, out)
    elif name[:2] == 'J_': c, e = F.bbox(ms[0]); out.add(ms[0]['mat'], ell(c, (e.x * .9, e.y, e.z * 1.05), 8, 14), sharp=80, tri=TRI * 4)
    else: return None
    return out.meshes(ms[0])


def remake(actor, node, ms, D=None):
    """인물 하나의 마디 하나(조각 묶음 ms)를 다듬어 돌려준다. 안 바꾸면 None"""
    if not ms or node is None: return None
    try:
        if actor == 'mon': return monster(node, ms)
        return person(node['name'].split('_')[0], ms)
    except Exception as ex:
        print('ACTOR 실패 (원래 모양 유지):', actor, node['name'], repr(ex))
    return None
