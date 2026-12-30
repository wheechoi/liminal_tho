// Surplus Person 화면 셰이더 (저해상도 게임 화면을 띄우는 RawImage에 사용).
// 레퍼런스(단면 저택 일러스트, 픽셀 어드벤처, 1비트 만화, 붉은 포스터 톤)의 공통점을 흉내낸다:
//  - 잉크 선: 색이 크게 바뀌는 경계를 어둡게 (화면 픽셀 기준 Sobel)
//  - 색 수 제한 + 4x4 Bayer 디더링
//  - 종이 질감 그레인, 약한 비네트
//  - _GradientAmount: 0이면 원래 색, 1이면 3색 그라데이션 맵 (뒤쪽 공포 장면용 손잡이)
//  - _Keep: 1이면 아주 진한 색(장기)만 색이 남음 — 흑백 방(_Saturation 0)에서 사용
//  - _Warp: 화면 일렁임(두통), _TintAmount·_TintColor: 색 덧씌우기(붉게/푸르게) — 이야기 연출용
//  - _GammaMath: 1이면 목업(three.js r128)처럼 감마 색으로 계산 — 데모 화면 재질이 켬. 0은 예전 씬 1-1의 모습 그대로
// 목업(SP_1-1_mockup.html)의 post 셰이더와 같은 순서·같은 숫자. 방별 값은 ScreenTone이 넣는다.
Shader "Liminal/IllustratedScreen"
{
    Properties
    {
        [PerRendererData] _MainTex ("Game View", 2D) = "black" {}
        _Levels ("Color Levels", Range(2, 32)) = 8
        _Dither ("Dither Strength", Range(0, 1.5)) = 0.55
        _Saturation ("Saturation", Range(0, 1.5)) = 0.9
        _Ink ("Ink Strength", Range(0, 1)) = 0.85
        _InkThreshold ("Ink Threshold", Range(0.01, 1)) = 0.16
        _InkColor ("Ink Color", Color) = (0.16, 0.11, 0.11, 1)
        _Grain ("Paper Grain", Range(0, 0.3)) = 0.02
        _PaperTint ("Paper Tint", Color) = (1, 0.97, 0.9, 1)
        _Vignette ("Vignette", Range(0, 1)) = 0.3
        _GradientAmount ("Gradient Map Amount", Range(0, 1)) = 0
        _GradShadow ("Gradient Shadow", Color) = (0.12, 0.06, 0.05, 1)
        _GradMid ("Gradient Mid", Color) = (0.62, 0.32, 0.26, 1)
        _GradLight ("Gradient Light", Color) = (0.95, 0.86, 0.72, 1)
        _Keep ("Keep Vivid Colors", Range(0, 1)) = 0
        _Warp ("Warp", Range(0, 2)) = 0
        _TintAmount ("Tint Amount", Range(0, 1)) = 0
        _Stat ("Static (monster near)", Range(0, 1)) = 0
        _Dark ("Dark (fade inside the screen)", Range(0, 1)) = 0
        _TintColor ("Tint Color", Color) = (0.55, 0.05, 0.05, 1)
        [Toggle] _GammaMath ("Gamma Math (like mockup)", Float) = 0
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Cull Off ZWrite Off ZTest Always
        Blend SrcAlpha OneMinusSrcAlpha

        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            sampler2D _MainTex;
            float4 _MainTex_TexelSize;
            float _Levels, _Dither, _Saturation, _Ink, _InkThreshold, _Grain, _Vignette, _GradientAmount, _Keep, _Warp, _TintAmount, _GammaMath, _Stat, _Dark;
            float4 _InkColor, _PaperTint, _GradShadow, _GradMid, _GradLight, _TintColor;

            struct appdata { float4 vertex : POSITION; float2 uv : TEXCOORD0; float4 color : COLOR; };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float4 color : COLOR; };

            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.uv;
                o.color = v.color;
                return o;
            }

            float Luma(float3 c) { return dot(c, float3(0.299, 0.587, 0.114)); }

            // 계산에 쓸 색 (_GammaMath면 감마 색으로 바꿔서)
            float3 Work(float3 c)
            {
            #ifndef UNITY_COLORSPACE_GAMMA
                if (_GammaMath > 0.5) c = LinearToGammaSpace(c);
            #endif
                return c;
            }
            float3 Sample(float2 uv) { return Work(tex2D(_MainTex, uv).rgb); }

            float Bayer4(float2 p)
            {
                int x = (int)fmod(p.x, 4), y = (int)fmod(p.y, 4);
                static const float m[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
                return (m[y * 4 + x] + 0.5) / 16.0;
            }

            float Hash(float2 p) { return frac(sin(dot(p, float2(12.9898, 78.233))) * 43758.5453); }

            float4 frag(v2f i) : SV_Target
            {
                float2 texel = _MainTex_TexelSize.xy;
                // 게임 화면 픽셀 중심에 맞춰 샘플 (포인트 필터 느낌 유지)
                float2 px = floor(i.uv * _MainTex_TexelSize.zw);
                float2 uv = (px + 0.5) * texel;
                // 두통: 화면이 일렁임
                float2 wuv = i.uv + _Warp * float2(sin(i.uv.y * 17 + _Time.y * 2.7) * 0.012, sin(i.uv.x * 13 + _Time.y * 2.1) * 0.009);
                // 지지직(_Stat): 괴물이 가까울수록 — 가로 줄이 찢겨 밀리고, 화면이 튀고, 잡음이 낌 (목업과 같은 식)
                float tb = floor(i.uv.y * _MainTex_TexelSize.w / 2), tt = floor(_Time.y * 24);
                wuv.x += _Stat * _Stat * step(1 - _Stat * 0.3, Hash(float2(tb, tt))) * (Hash(float2(tb * 3.1, tt + 7)) - 0.5) * 0.16;
                wuv.y += _Stat * _Stat * step(0.975, Hash(float2(floor(_Time.y * 11), 3))) * 0.06;
                float3 c = Sample((floor(wuv * _MainTex_TexelSize.zw) + 0.5) * texel);
                c = lerp(c, Work(_TintColor.rgb) * (0.4 + 0.6 * Luma(c)), _TintAmount);

                // 잉크 선 (Sobel)
                float l00 = Luma(Sample(uv + texel * float2(-1, -1)));
                float l10 = Luma(Sample(uv + texel * float2( 0, -1)));
                float l20 = Luma(Sample(uv + texel * float2( 1, -1)));
                float l01 = Luma(Sample(uv + texel * float2(-1,  0)));
                float l21 = Luma(Sample(uv + texel * float2( 1,  0)));
                float l02 = Luma(Sample(uv + texel * float2(-1,  1)));
                float l12 = Luma(Sample(uv + texel * float2( 0,  1)));
                float l22 = Luma(Sample(uv + texel * float2( 1,  1)));
                float gx = (l20 + 2 * l21 + l22) - (l00 + 2 * l01 + l02);
                float gy = (l02 + 2 * l12 + l22) - (l00 + 2 * l10 + l20);
                float edge = smoothstep(_InkThreshold, _InkThreshold * 1.6, sqrt(gx * gx + gy * gy));

                // 채도. _Keep = 1(흑백 방): 아주 진한 색(장기)만 색이 남음 (진한 정도는 목업처럼 감마 색으로 잰다)
                float y = Luma(c);
                float3 cg = c;
            #ifndef UNITY_COLORSPACE_GAMMA
                if (_GammaMath < 0.5) cg = LinearToGammaSpace(c);
            #endif
                float mx = max(cg.r, max(cg.g, cg.b)), mn = min(cg.r, min(cg.g, cg.b));
                float kp = _Keep * smoothstep(0.58, 0.68, (mx - mn) / max(mx, 0.001)) * step(0.12, mx);
                c = lerp(y.xxx, c, max(_Saturation, kp));

                // 그라데이션 맵 (공포 장면용)
                float3 grad = y < 0.5 ? lerp(Work(_GradShadow.rgb), Work(_GradMid.rgb), y * 2) : lerp(Work(_GradMid.rgb), Work(_GradLight.rgb), y * 2 - 1);
                c = lerp(c, grad, _GradientAmount);

                // 종이 질감
                c *= lerp(1, Work(_PaperTint.rgb), 0.6);
                if (_Saturation < 0.001 && kp < 0.5) c = Luma(c).xxx;   // 채도 0 = 종이 색도 빼고 완전 흑백
                c += (Hash(px) - 0.5) * _Grain;
                c *= 1 - _Dark;   // 화면 안에서 어두워짐 (암전 속에서도 잡음은 보임)
                c = lerp(c, Hash(px + tt * float2(17, 31)).xxx, _Stat * _Stat * (0.05 + 0.32 * step(0.62, Hash(float2(floor(tb * 0.21), floor(_Time.y * 13))))));

                // 색 수 제한 + 디더링
                float L = lerp(max(_Levels - 1, 1), 1, smoothstep(0.9, 1, _Stat));   // 바로 옆이면 흑백 2단계로 깨짐
                c = floor(saturate(c) * L + 0.5 + (Bayer4(px) - 0.5) * _Dither) / L;

                // 잉크
                c = lerp(c, Work(_InkColor.rgb), edge * _Ink);

                // 비네트
                float2 d = i.uv - 0.5;
                c *= 1 - _Vignette * smoothstep(0.35, 0.75, length(d * float2(1.1, 1)));

                c = saturate(c);
            #ifndef UNITY_COLORSPACE_GAMMA
                if (_GammaMath > 0.5) c = GammaToLinearSpace(c);
            #endif
                return float4(c, i.color.a);
            }
            ENDHLSL
        }
    }
}
