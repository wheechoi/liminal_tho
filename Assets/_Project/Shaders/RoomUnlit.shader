// 방 모듈용 셰이더 (블렌더에서 뽑은 방·장기 모델: Tools/Blender/sp_room_*.py).
//  - 조명 없이 "꼭짓점 색 × 질감" 그대로 (밝기는 모델에 미리 칠해져 있음 — 목업의 MeshBasicMaterial과 같은 방식)
//  - 방마다 다른 안개: 카메라에서 _FogNear ~ _FogFar 거리 사이에서 _FogColor로 묻힘 (끝없는 복도·계단)
//  - 꼭짓점 색·안개 색은 화면에 보일 값(sRGB)으로 적혀 있어서, 리니어 색 공간 프로젝트에서는 리니어로 바꿔 쓴다
Shader "Liminal/RoomUnlit"
{
    Properties
    {
        _BaseMap ("Texture", 2D) = "white" {}
        _BaseColor ("Color", Color) = (1, 1, 1, 1)
        _FogColor ("Fog Color", Color) = (0, 0, 0, 1)
        _FogNear ("Fog Near", Float) = 38
        _FogFar ("Fog Far", Float) = 65
        [NoScaleOffset] _LightMap ("Baked Shade (UV2)", 2D) = "white" {}
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }

        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            Cull Off

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_LightMap); SAMPLER(sampler_LightMap);   // 블렌더에서 구운 그늘 지도 (두 번째 질감 좌표, 흰색 = 그늘 없음)
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
                half4 _FogColor;
                float _FogNear;
                float _FogFar;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; float2 uv : TEXCOORD0; float2 uv2 : TEXCOORD1; half4 color : COLOR; };
            struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; half3 color : COLOR; float dist : TEXCOORD1; float2 uv2 : TEXCOORD2; };

            half3 ToWorking(half3 c)
            {
            #ifdef UNITY_COLORSPACE_GAMMA
                return c;
            #else
                return c * (c * (c * 0.305306011 + 0.682171111) + 0.012522878);   // sRGB → 리니어 (근사식)
            #endif
            }

            Varyings vert(Attributes v)
            {
                Varyings o;
                float3 ws = TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(ws);
                o.uv = TRANSFORM_TEX(v.uv, _BaseMap);
                o.color = v.color.rgb;
                o.uv2 = v.uv2;
                o.dist = distance(ws, _WorldSpaceCameraPos);
                return o;
            }

            half4 frag(Varyings i) : SV_Target
            {
                half3 c = ToWorking(i.color) * SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).rgb * _BaseColor.rgb;
                c *= ToWorking(SAMPLE_TEXTURE2D(_LightMap, sampler_LightMap, i.uv2).rrr);
                half f = saturate((i.dist - _FogNear) / max(_FogFar - _FogNear, 0.001));
                return half4(lerp(c, ToWorking(_FogColor.rgb), f), 1);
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
            float4 vert(float4 positionOS : POSITION) : SV_POSITION { return TransformObjectToHClip(positionOS.xyz); }
            half4 frag() : SV_Target { return 0; }
            ENDHLSL
        }
    }
}
