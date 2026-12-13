# 장기 모델 3개 (심장·눈·간) — 흑백 호텔 복도에서 되찾는, 색이 남은 물건.
#   만드는 법: 둥근 덩어리(타원체·굵기가 변하는 관)를 겹쳐 놓고 블렌더의 복셀 리메시로 한 덩어리로 녹여 붙인 뒤 매끈하게 다듬는다.
#   색은 꼭짓점마다: 가까운 덩어리의 색을 섞고, 위에서 비추는 빛의 밝기를 미리 칠해 둔다 (게임에서는 조명 없이 그대로 보임).
#   색은 전부 진하게(채도 0.7 이상) — 흑백 방의 화면 효과가 "진한 색만 남기기" 때문.
# 좌표: 목업 기준 (y가 위). 바닥 가운데 = (0,0,0), 앞 = +z. 크기는 게임에서 잘 보이게 실제보다 큼 (약 30cm).
# 단독 실행(확인용 그림): <블렌더>\blender.exe -b --factory-startup --python Tools\Blender\sp_organs.py -- --preview <폴더>
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix, noise

def _fuse(prims, voxel, smooth=5):
    bm = bmesh.new()
    def sph(c, r):
        m = Matrix.Translation((c[0], -c[2], c[1])) @ Matrix.Diagonal((r[0], r[2], r[1], 1.0))
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0, matrix=m)
    for p in prims:
        if p[0] == 'ell': sph(p[1], p[2])
        else:
            for (a, ra), (b, rb) in zip(p[1], p[1][1:]):
                n = max(2, int((Vector(b) - Vector(a)).length / (min(ra, rb) * .45)) + 1)
                for i in range(n + 1):
                    t = i / n; r = ra + (rb - ra) * t
                    sph(tuple(a[k] + (b[k] - a[k]) * t for k in range(3)), (r, r, r))
    me = bpy.data.meshes.new('organ'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('organ', me); bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new('remesh', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = voxel
    sm = ob.modifiers.new('smooth', 'SMOOTH'); sm.factor = .5; sm.iterations = smooth
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m2 = ev.to_mesh(); m2.calc_loop_triangles()
    verts = [(v.co.x, v.co.z, -v.co.y) for v in m2.vertices]
    norms = [(n.vector.x, n.vector.z, -n.vector.y) for n in m2.vertex_normals]
    tris = [tuple(t.vertices) for t in m2.loop_triangles]
    ev.to_mesh_clear(); bpy.data.objects.remove(ob, do_unlink=True)
    return verts, norms, tris

def _dist(p, prim):   # 덩어리 겉면까지의 거리 (겉면 = 1)
    P = Vector(p)
    if prim[0] == 'ell':
        c, r = prim[1], prim[2]; return math.sqrt(sum(((p[k] - c[k]) / r[k]) ** 2 for k in range(3)))
    best = 1e9
    for (a, ra), (b, rb) in zip(prim[1], prim[1][1:]):
        A, Bv = Vector(a), Vector(b); d = Bv - A; t = max(0.0, min(1.0, (P - A).dot(d) / max(d.length_squared, 1e-9)))
        best = min(best, (P - (A + d * t)).length / (ra + (rb - ra) * t))
    return best

LIGHT = Vector((.25, .8, .55)).normalized()
def _paint(verts, norms, prims, extra=None):
    cols = []
    for p, n in zip(verts, norms):
        acc, tot = [0.0, 0.0, 0.0], 0.0
        for pr in prims:
            w = (1.0 / max(_dist(p, pr), .3)) ** 8; c = pr[-1]
            acc = [acc[k] + c[k] * w for k in range(3)]; tot += w
        c = [a / tot for a in acc]
        if extra: c = list(extra(p, n, c))
        f = .5 + .5 * max(0.0, Vector(n).dot(LIGHT)) + .06 * noise.noise(Vector(p) * 40)     # 위에서 비추는 빛 + 살짝 얼룩
        cols.append(tuple(max(0.0, min(1.0, k * f)) for k in c))
    return cols

def cap(col, *pts): return ('cap', [((x, y, z), r) for (x, y, z, r) in pts], col)
def ell(col, c, r): return ('ell', c, r, col)
def mix(a, b, t): t = max(0.0, min(1.0, t)); return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
def sstep(a, b, x): t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def heart():
    red, red2, dk, blue, fat = (.86, .08, .10), (1.0, .22, .16), (.62, .04, .10), (.16, .34, .98), (1.0, .46, .22)
    P = [cap(red, (.02, .2, 0, .098), (-.045, .035, .01, .036)),                       # 왼심실 (아래로 뾰족)
         cap(red2, (-.055, .19, .04, .086), (-.05, .075, .03, .046)),                  # 오른심실 (앞쪽, 밝은 붉은색)
         ell(fat, (-.012, .135, .09), (.05, .062, .022)),                              # 앞면의 누런 지방
         ell(dk, (.08, .235, -.02), (.056, .05, .052)), ell(dk, (-.1, .225, 0), (.056, .062, .052)),   # 좌·우 심방
         cap((1.0, .12, .10), (-.005, .24, .01, .04), (0, .33, 0, .035), (.052, .345, -.03, .03)),      # 대동맥 (활 모양)
         cap((1.0, .12, .10), (-.02, .34, 0, .016), (-.048, .405, 0, .015)), cap((1.0, .12, .10), (.006, .35, -.005, .016), (.006, .42, -.005, .015)),
         cap((1.0, .12, .10), (.036, .345, -.02, .015), (.064, .405, -.02, .014)),                       # 대동맥에서 갈라지는 세 가지
         cap(blue, (-.04, .23, .052, .035), (.03, .29, .042, .029), (.105, .3, .02, .023)),              # 허파동맥 (푸른색)
         cap((.2, .4, 1.0), (-.108, .26, -.01, .027), (-.108, .355, -.01, .025)),                        # 대정맥 (푸른색)
         cap(blue, (.0, .215, .094, .013), (-.03, .12, .082, .012), (-.045, .06, .05, .011))]            # 앞면을 타고 내려가는 핏줄
    k = .8; P = [(p[0], [((x * k, y * k, z * k), r * k) for ((x, y, z), r) in p[1]], p[2]) if p[0] == 'cap' else (p[0], tuple(c * k for c in p[1]), tuple(c * k for c in p[2]), p[3]) for p in P]
    v, n, t = _fuse(P, .0075); return v, n, t, _paint(v, n, P)

def eye(axis=(0, .42, .91)):
    """axis = 눈동자가 보는 방향"""
    R, C = .125, (0, .125, 0); A = Vector(axis).normalized()
    P = [ell((.96, .94, .9), C, (R, R, R)), ell((.1, .4, 1.0), tuple(C[k] + A[k] * .088 for k in range(3)), (.066, .066, .066)),      # 눈알 + 볼록한 각막
         cap((.95, .1, .12), tuple(C[k] - A[k] * .1 for k in range(3)) + (.034,), tuple(C[k] - A[k] * .2 + (.02 if k == 1 else 0) * -1 for k in range(3)) + (.022,))]   # 뒤로 늘어진 붉은 시신경
    v, n, t = _fuse(P, .0065, smooth=3)
    def paint(p, nrm, c):
        d = Vector(p) - Vector(C); ang = math.acos(max(-1.0, min(1.0, d.normalized().dot(A))))
        if d.dot(A) < -.105: return (.95, .1, .12)                                                    # 시신경
        side = A.cross(Vector((0, 1, 0))).normalized(); az = math.atan2(d.dot(A.cross(side)), d.dot(side))
        if ang < .2: return (.0, .0, .0)                                                              # 동공
        if ang < .5:                                                                                  # 홍채: 동공 둘레는 호박색, 바깥은 푸른색, 방사 줄무늬
            c = mix((1.0, .62, .08), (.08, .38, 1.0), sstep(.22, .4, ang + .05 * math.sin(az * 9)))
            return mix(c, (.02, .1, .4), .45 * (.5 + .5 * math.sin(az * 31)))
        if ang < .56: return (.03, .08, .3)                                                           # 홍채 테두리
        base = mix((.97, .95, .91), (1.0, .7, .64), sstep(1.0, 2.4, ang))                             # 흰자 (뒤로 갈수록 발그레)
        vein = 1 - abs(noise.noise(Vector(p) * 22 + Vector((3, 7, 1))))
        return mix(base, (.92, .06, .08), sstep(.9, .97, vein) * sstep(.62, 1.1, ang))                # 붉은 실핏줄
    return v, n, t, _paint(v, n, P, paint)

def liver():
    lv, lv2, gb = (.95, .24, .18), (.86, .15, .12), (.74, .72, .08)
    P = [ell(lv, (-.09, .1, 0), (.165, .1, .115)),                                                    # 큰 오른엽
         cap(lv2, (-.02, .112, 0, .098), (.13, .125, 0, .062), (.225, .138, 0, .03)),                 # 왼쪽으로 가늘어지는 왼엽
         ell(lv, (-.13, .07, .06), (.1, .07, .07)),                                                   # 앞 아래로 처진 가장자리
         cap(gb, (-.03, .055, .085, .03), (-.065, .018, .125, .042)),                                 # 쓸개 (누런 초록)
         cap((1.0, .72, .16), (-.03, .058, .08, .014), (.03, .075, .07, .012))]                       # 쓸개관
    v, n, t = _fuse(P, .0085)
    def paint(p, nrm, c):
        if abs(p[0] - .065) < .011 and p[1] > .06: return (1.0, .86, .86)                             # 두 엽을 가르는 흰 인대 띠
        return mix(c, (.6, .06, .05), sstep(.07, .0, p[1]) * .7)                                      # 아랫면은 검붉게
    return v, n, t, _paint(v, n, P, paint)

BUILD = {'heart': heart, 'eye': eye, 'liver': liver}

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = argv[argv.index('--preview') + 1] if '--preview' in argv else None
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    for i, k in enumerate(('heart', 'eye', 'liver')):
        v, n, t, c = BUILD[k](); print('ORGAN', k, 'verts', len(v), 'tris', len(t))
        me = bpy.data.meshes.new(k); me.from_pydata([(x + (i - 1) * .42, -z, y) for (x, y, z) in v], [], t)
        at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', [q for col in c for q in (*col, 1.0)])
        me.shade_smooth(); sc.collection.objects.link(bpy.data.objects.new(k, me))
    if out:
        os.makedirs(out, exist_ok=True)
        sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'VERTEX'
        sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x, sc.render.resolution_y = 1200, 520
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
        for name, pos in (('organs_front', (0, -1.25, .42)), ('organs_side', (.9, -.95, .5))):
            cam.location = pos; cam.rotation_euler = (Vector((0, 0, .15)) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(48)
            sc.render.filepath = os.path.join(out, name + '.png'); bpy.ops.render.render(write_still=True)
