# 그늘 굽기 — 블렌더(Cycles)로 "구석·가구 밑의 그늘"과 "전등 그림자"를 계산해 그림 한 장(그늘 지도)으로 만든다.
#   유니티의 조명은 그림자가 없어서 벽·바닥이 밋밋하다 → 이 그림을 모델에 곱해 입체감을 준다 (옛 게임의 미리 그린 배경처럼).
#   쓰는 곳: sp_house.py (집), sp_room_common.py (방 모듈). 유니티 쪽: 셰이더의 _LightMap + DemoBakedShade.
#   모델에는 두 번째 질감 좌표(LM)가 생긴다 — 조각마다 겹치지 않게 펼친 것.
import bpy, math, time
import numpy as np


NO_LM = set()       # 그늘을 굽지 않을 재질 이름 (책처럼 자잘한 것): 그늘 지도에 자리를 주지 않고 흰 구석을 가리키게 한다
ONE_SIDED = set()   # 한쪽 면만 그리는 재질 이름 (집의 벽: 뒤에서는 안 보임) — 뒤쪽에서는 그늘·그림자도 만들지 않게 한다


def _mats(objs, img):
    """굽는 그림을 재질마다 '선택된 그림 칸'으로 넣는다 (블렌더가 여기에 굽는다)"""
    for o in objs:
        for m in o.data.materials:
            if m is None: continue
            if not m.use_nodes: m.use_nodes = True
            nt = m.node_tree
            if m.name in ONE_SIDED and not nt.nodes.get('sp_side'):      # 앞면 = 보통 표면, 뒷면 = 투명 (빛이 그냥 지나감)
                nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
                out = N('ShaderNodeOutputMaterial'); mix = N('ShaderNodeMixShader'); mix.name = 'sp_side'
                geo = N('ShaderNodeNewGeometry'); dif = N('ShaderNodeBsdfDiffuse'); tr = N('ShaderNodeBsdfTransparent')
                L(geo.outputs['Backfacing'], mix.inputs[0]); L(dif.outputs[0], mix.inputs[1]); L(tr.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs[0])
            n = nt.nodes.get('sp_bake') or nt.nodes.new('ShaderNodeTexImage')
            n.name = 'sp_bake'; n.image = img
            for k in nt.nodes: k.select = False
            n.select = True; nt.nodes.active = n


def _select(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def unwrap(objs, pad=0.03, margin=0.0012):
    """조각들을 한 장에 겹치지 않게 펼친다 (크기 비율 유지). 왼쪽·아래 pad만큼은 비워 둠 — (0,0) 구석은 '그늘 없음(흰색)' 자리"""
    skipped = []
    for o in objs:
        me = o.data; lm = me.uv_layers.get('LM') or me.uv_layers.new(name='LM', do_init=False); me.uv_layers.active = lm
        no = {i for i, m in enumerate(me.materials) if m and m.name in NO_LM}
        for p in me.polygons:                                # 그늘을 안 굽는 재질의 면은 숨겨 두면 펼칠 때 빠진다
            if p.material_index in no: p.hide = True; skipped.append((o, p.index))
    _select(objs)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, area_weight=0.0, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in objs:
        d = o.data.uv_layers['LM'].data; a = np.empty(len(d) * 2, np.float32); d.foreach_get('uv', a)
        d.foreach_set('uv', a * (1 - pad) + pad)
        o.data.uv_layers.active = o.data.uv_layers[0]
    for o, i in skipped:
        p = o.data.polygons[i]; p.hide = False
        for li in p.loop_indices: o.data.uv_layers['LM'].data[li].uv = (0.008, 0.008)


def blank_uv(objs):
    """그늘을 안 굽는 조각 (움직이는 문짝): 흰 구석을 가리키게"""
    for o in objs:
        me = o.data; lm = me.uv_layers.get('LM') or me.uv_layers.new(name='LM', do_init=False)
        lm.data.foreach_set('uv', [0.008] * (len(lm.data) * 2))


def _bake(objs, res, kind, samples):
    img = bpy.data.images.new('sp_bake_' + kind, res, res, alpha=True, float_buffer=True)
    img.generated_color = (0, 0, 0, 0); img.pixels.foreach_set(np.zeros(res * res * 4, np.float32))
    _mats(objs, img); _select(objs)
    bpy.context.scene.cycles.samples = samples
    if kind == 'AO': bpy.ops.object.bake(type='AO', margin=0, use_clear=False, uv_layer='LM')
    else: bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT'}, margin=0, use_clear=False, uv_layer='LM')
    px = np.empty(res * res * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(res, res, 4)
    bpy.data.images.remove(img)
    return px[..., :3].mean(-1), px[..., 3] > 0.5


def _spread(v, ok, n):
    """빈 칸을 옆 칸 값으로 채워 넓힌다 (조각 가장자리에서 검은 줄이 생기지 않게)"""
    v = np.where(ok, v, 0.0).astype(np.float32); ok = ok.copy()
    for _ in range(n):
        s = np.zeros_like(v); c = np.zeros_like(v)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            s += np.roll(np.where(ok, v, 0), (dy, dx), (0, 1)); c += np.roll(ok, (dy, dx), (0, 1))
        new = ~ok & (c > 0); v[new] = s[new] / c[new]; ok |= new
    return v, ok


def _blur(v, ok):
    """채워진 칸끼리만 살짝 섞는다 (자잘한 점 무늬 없애기)"""
    s = np.zeros_like(v); c = np.zeros_like(v)
    for dy, dx, w in ((0, 0, 4), (0, 1, 2), (0, -1, 2), (1, 0, 2), (-1, 0, 2), (1, 1, 1), (1, -1, 1), (-1, 1, 1), (-1, -1, 1)):
        s += np.roll(np.where(ok, v, 0), (dy, dx), (0, 1)) * w; c += np.roll(ok, (dy, dx), (0, 1)) * w
    return np.where(ok, s / np.maximum(c, 1e-6), v)


def bake(objs, out_png, res=2048, flat=(), lights=(), no_shadow=(), ao_dist=1.8, ao_power=1.0, shadow=0.55, floor=0.18, samples=32):
    """objs: 구울 조각들 (이미 unwrap 한 것). flat: 그중 바닥·벽에 붙은 납작한 것 (러그·그림) — 남에게 그늘을 드리우지 않게 따로 굽는다.
    lights: [(자리(블렌더 좌표), 세기)] — 전등 그림자용 (없으면 구석 그늘만). no_shadow: 그림자를 드리우지 않을 조각 (전등 자신).
    shadow: 전등 그림자 세기 0~1, floor: 가장 어두운 곳의 밝기. 결과: 흑백 PNG (흰색 = 그대로, 어두울수록 그늘)"""
    t0 = time.time(); sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False
    w = sc.world or bpy.data.worlds.new('W'); sc.world = w; w.light_settings.distance = ao_dist
    flat = [o for o in flat if o in objs]; solid = [o for o in objs if o not in flat]

    def passes(kind, n):
        for o in flat: o.hide_render = True
        v, ok = _bake(solid, res, kind, n)
        for o in flat: o.hide_render = False
        if flat:
            v2, ok2 = _bake(flat, res, kind, n); v = np.where(ok2, v2, v); ok = ok | ok2
        return v, ok

    ao, ok = passes('AO', samples)
    shade = np.clip(ao, 0, 1) ** ao_power
    if lights and shadow > 0:
        made = []
        for p, k in lights:
            ld = bpy.data.lights.new('sp_bake_l', 'POINT'); ld.energy = 100 * k; ld.shadow_soft_size = 0.3
            lo = bpy.data.objects.new('sp_bake_l', ld); lo.location = p; sc.collection.objects.link(lo); made.append(lo)
        for o in no_shadow: o.visible_shadow = False
        lit, _ = passes('LIT', samples * 2)
        for lo in made: lo.data.use_shadow = False
        full, _ = passes('LIT', 8)
        for o in no_shadow: o.visible_shadow = True
        for lo in made: ld = lo.data; bpy.data.objects.remove(lo, do_unlink=True); bpy.data.lights.remove(ld)
        eps = max(float(np.percentile(full[ok], 60)) * 0.08, 1e-5)      # 빛이 거의 안 닿는 곳은 그림자도 없는 것으로
        ratio = np.clip((lit + eps) / (full + eps), 0, 1)
        shade = shade * (1 - shadow + shadow * ratio)
    shade = floor + (1 - floor) * shade
    shade = _blur(shade, ok)
    shade, ok2 = _spread(shade, ok, 6)
    shade = np.where(ok2, shade, 1.0)
    pad = max(2, int(res * 0.02)); shade[:pad, :] = 1.0; shade[:, :pad] = 1.0                      # (0,0) 구석 = 흰색
    out = bpy.data.images.new('sp_bake_out', res, res, alpha=False)
    rgba = np.ones((res, res, 4), np.float32); rgba[..., :3] = shade[..., None]
    out.colorspace_settings.name = 'Non-Color'; out.pixels.foreach_set(rgba.ravel())
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'BW'; sc.render.image_settings.color_depth = '8'
    sc.view_settings.view_transform = 'Raw'
    out.save_render(out_png, scene=sc); bpy.data.images.remove(out)
    for o in objs:
        for m in o.data.materials:
            if m and m.node_tree and m.node_tree.nodes.get('sp_bake'): m.node_tree.nodes.remove(m.node_tree.nodes['sp_bake'])
    print('BAKE %s %dpx objs %d flat %d lights %d covered %.0f%% mean %.2f  %.0fs' % (out_png, res, len(objs), len(flat), len(lights), ok.mean() * 100, float(shade[ok].mean()), time.time() - t0))
