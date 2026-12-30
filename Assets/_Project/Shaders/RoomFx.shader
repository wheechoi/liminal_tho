// 방 연출용 조명 없는 재질 한 벌 (목업 SP_1-1_mockup.html의 tentMat · skyMat · GLITCH · 그림자 표시를 옮긴 것). _Mode로 고른다:
//   0 촉수   — 꼭짓점 색, 부풂이 가닥을 따라 흘러감 (uv.x = 가닥을 따라간 길이 m, _Wave = 속도·크기·파장), 방 안개
//   1 구름   — 검붉은 구름·안개가 비현실적으로 빠르게 흐르는 바깥 (세계 좌표로 계산, 안개 없음, _Center = 껍질 가운데)
//   2 글리치 — 깨진 리소스: 모양은 그대로, 겉이 색색의 네모 조각으로 깨져 줄 단위로 밀리며 깜빡임
//   3 그림자 — 바닥에 드리우는 공격 예고 (검은 그림자 + 붉은 테, 투명. _BaseColor.a = 진하기)
Shader "Liminal/RoomFx"
{
    Properties
    {
        _Mode ("Mode (0 tentacle, 1 cloud, 2 glitch, 3 shadow)", Float) = 0
        _BaseColor ("Color", Color) = (1, 1, 1, 1)
        _Wave ("Wave (speed, amp, length)", Vector) = (0.3, 0.05, 3, 0)
        _Center ("Cloud Center", Vector) = (0, 0, 0, 0)
        _FogColor ("Fog Color", Color) = (0, 0, 0, 1)
        _FogNear ("Fog Near", Float) = 38
        _FogFar ("Fog Far", Float) = 65
        [Enum(UnityEngine.Rendering.BlendMode)] _Src ("Src Blend", Float) = 1
        [Enum(UnityEngine.Rendering.BlendMode)] _Dst ("Dst Blend", Float) = 0
        _ZW ("ZWrite", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }

        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            Blend [_Src] [_Dst]
            ZWrite [_ZW]

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float _Mode;
                half4 _BaseColor;
                float4 _Wave;
                float4 _Center;
                half4 _FogColor;
                float _FogNear;
                float _FogFar;
                float _Src, _Dst, _ZW;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; half4 color : COLOR; };
            struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; half3 color : COLOR; float dist : TEXCOORD1; float3 ws : TEXCOORD2; };

            half3 ToWorking(half3 c)
            {
            #ifdef UNITY_COLORSPACE_GAMMA
                return c;
            #else
                return c * (c * (c * 0.305306011 + 0.682171111) + 0.012522878);   // sRGB → 리니어 (근사식)
            #endif
            }

            float H2(float2 p) { return frac(sin(dot(p, float2(12.9898, 78.233))) * 43758.5453); }
            float H3(float3 p) { return frac(sin(dot(p, float3(127.1, 311.7, 74.7))) * 43758.5453); }
            float N3(float3 p)
            {
                float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
                return lerp(lerp(lerp(H3(i), H3(i + float3(1, 0, 0)), f.x), lerp(H3(i + float3(0, 1, 0)), H3(i + float3(1, 1, 0)), f.x), f.y),
                            lerp(lerp(H3(i + float3(0, 0, 1)), H3(i + float3(1, 0, 1)), f.x), lerp(H3(i + float3(0, 1, 1)), H3(i + float3(1, 1, 1)), f.x), f.y), f.z);
            }
            float Fbm(float3 p) { float a = 0.5, s = 0; for (int i = 0; i < 5; i++) { s += a * N3(p); p = p * 2.03 + float3(1.7, 9.2, 3.1); a *= 0.5; } return s; }

            Varyings vert(Attributes v)
            {
                Varyings o;
                float3 pos = v.positionOS.xyz; half3 col = v.color.rgb;
                if (_Mode < 0.5)   // 촉수: 부풂이 가닥을 따라 흘러감
                {
                    float tw = sin(6.2832 * (v.uv.x - _Wave.x * _Time.y) / max(_Wave.z, 0.01));
                    pos += v.normalOS * _Wave.y * tw; col *= 1 + 0.35 * tw;
                }
                float3 ws = TransformObjectToWorld(pos);
                if (_Mode > 1.5 && _Mode < 2.5)   // 글리치: 가로 줄이 옆으로 찢겨 밀림
                {
                    float tt = floor(_Time.y * 14), h = H2(float2(floor(ws.y * 9), tt));
                    ws.x += step(0.8, h) * (h - 0.9) * 1.1; ws.z += step(0.9, h) * (h - 0.95) * 1.5;
                }
                o.positionCS = TransformWorldToHClip(ws);
                o.uv = v.uv; o.color = col; o.ws = ws;
                o.dist = distance(ws, _WorldSpaceCameraPos);
                return o;
            }

            half4 frag(Varyings i) : SV_Target
            {
                if (_Mode < 0.5)
                {
                    half3 c = ToWorking(saturate(i.color)) * _BaseColor.rgb;
                    half f = saturate((i.dist - _FogNear) / max(_FogFar - _FogNear, 0.001));
                    return half4(lerp(c, ToWorking(_FogColor.rgb), f), 1);
                }
                if (_Mode < 1.5)
                {
                    float t = _Time.y; float3 p = (i.ws - _Center.xyz) * 0.05, fl = float3(0.12, 0.3, 1) * t * 1.1;   // 구름이 복도를 따라 쓸려 감
                    float3 q = p + fl; float w = Fbm(q * 1.2 + float3(0, t * 0.4, 0)); float3 q2 = q + float3(w * 1.7, w * 0.9, -w * 1.3) + fl * 0.55;
                    float d = Fbm(q2 * 1.8), d2 = Fbm(q2 * 4.3 - fl * 1.4), cl = smoothstep(0.3, 0.78, d * 0.78 + d2 * 0.34);
                    float3 c = lerp(float3(0.03, 0.003, 0.005), float3(0.36, 0.022, 0.028), cl);
                    c = lerp(c, float3(0.98, 0.22, 0.08), pow(smoothstep(0.6, 0.95, d * 0.62 + d2 * 0.5), 2) * 0.75);
                    c *= 0.7 + 0.5 * clamp((i.ws.y - _Center.y) / 22, -1, 1);
                    return half4(ToWorking(saturate(c)), 1);
                }
                if (_Mode < 2.5)
                {
                    float t = _Time.y, tt = floor(t * 9);
                    float3 big = floor(i.ws * float3(1.7, 3.2, 1.7)), cell = lerp(floor(i.ws * float3(5, 12, 5) + float3(0, tt * 0.37, 0)), big, step(0.5, H3(big + tt * 0.13)));
                    float k = H3(cell + floor(t * 5) * float3(0.7, 0.3, 0.9));
                    float3 c = k < 0.14 ? float3(0, 1, 1) : k < 0.28 ? float3(1, 0, 1) : k < 0.40 ? float3(1, 1, 0) : k < 0.52 ? float3(1, 0, 0) : k < 0.64 ? float3(0, 0, 1) : k < 0.74 ? float3(0.6, 0, 0) : k < 0.87 ? float3(0, 0, 0) : float3(1, 1, 1);
                    c = lerp(c, 1 - c, step(0.93, H3(float3(floor(i.ws.y * 60), tt, 1))));
                    return half4(ToWorking(c), 1);
                }
                float r = length(i.uv - 0.5) * 2;   // 그림자: 검은 속 + 붉은 테
                half3 sc = lerp(half3(0.03, 0, 0), half3(0.78, 0.07, 0.085), smoothstep(0.5, 0.76, r));
                half a = (r < 0.76 ? lerp(1.0, 0.8, smoothstep(0.5, 0.76, r)) : 0.8 * (1 - smoothstep(0.76, 1.0, r))) * _BaseColor.a;
                return half4(ToWorking(sc), a);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            Cull Off ZWrite On ColorMask 0

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float _Mode;
                half4 _BaseColor;
                float4 _Wave;
                float4 _Center;
                half4 _FogColor;
                float _FogNear;
                float _FogFar;
                float _Src, _Dst, _ZW;
            CBUFFER_END
            float4 vert(float4 positionOS : POSITION) : SV_POSITION { return TransformObjectToHClip(positionOS.xyz); }
            half4 frag() : SV_Target { clip(_ZW - 0.5); return 0; }
            ENDHLSL
        }
    }
}
