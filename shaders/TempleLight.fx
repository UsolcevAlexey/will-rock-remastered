// Temple Light v0.1 • ReShade 6 / D3D11
texture Scene : COLOR;
texture Depth : DEPTH;
sampler ColorSampler { Texture = Scene; };
sampler DepthSampler { Texture = Depth; };

uniform float Strength < ui_type = "slider"; ui_min = 0.0; ui_max = 1.0; > = 1.0;
uniform float Haze < ui_type = "slider"; ui_min = 0.0; ui_max = 0.4; > = 0.18;
uniform float Detail < ui_type = "slider"; ui_min = 0.0; ui_max = 0.8; > = 0.36;

void Fullscreen(uint id : SV_VertexID, out float4 pos : SV_Position, out float2 uv : TEXCOORD)
{
    uv = float2(id == 2 ? 2 : 0, id == 1 ? 2 : 0);
    pos = float4(uv * float2(2, -2) + float2(-1, 1), 0, 1);
}

float luma(float3 rgb) { return dot(rgb, float3(0.2126, 0.7152, 0.0722)); }

float3 ring(float2 uv, float radius)
{
    float2 d = radius / float2(BUFFER_WIDTH, BUFFER_HEIGHT);
    return 0.25 * (tex2D(ColorSampler, uv + d).rgb + tex2D(ColorSampler, uv - d).rgb
                 + tex2D(ColorSampler, uv + float2(d.x, -d.y)).rgb
                 + tex2D(ColorSampler, uv + float2(-d.x, d.y)).rgb);
}

float4 Grade(float4 pos : SV_Position, float2 uv : TEXCOORD) : SV_Target
{
    float4 src = tex2D(ColorSampler, uv);
    float z = tex2D(DepthSampler, uv).r;
    // The first-level HUD and reticle write zero depth. A missing depth
    // texture can also be uniformly zero or one, so fail closed at both ends.
    if (z <= 0.00001 || z >= 1.0 || Strength == 0.0)
        return src;

    float y = luma(src.rgb);
    float fine = y - luma(ring(uv, 1.15));
    float3 surround = ring(uv, 6.0);
    float broad = y - luma(surround);
    float relief = Detail * (clamp(fine, -0.065, 0.065) + 0.48 * clamp(broad, -0.10, 0.10));
    float3 c = src.rgb + relief * smoothstep(0.035, 0.22, y);

    // Open up shaded stone, cool the shadows, warm sunlit surfaces.
    float sun = smoothstep(0.24, 0.86, y);
    float3 tint = lerp(float3(-0.040, 0.010, 0.065), float3(0.075, 0.042, -0.018), sun);
    c += 4.0 * y * (1.0 - y) * (tint + 0.14 * (y - 0.36));
    c = lerp(luma(c).xxx, c, 1.08);
    c += 0.065 * max(surround - 0.72, 0.0) * (1.0 - saturate(c));

    // Nonlinear device depth, calibrated for the outdoor spawn only.
    float distanceFade = smoothstep(0.9984, 0.99995, z);
    float3 air = float3(0.62, 0.76, 0.87);
    c = lerp(c, air, Haze * distanceFade);
    return float4(lerp(src.rgb, saturate(c), Strength), src.a);
}

technique TempleLight
{
    pass { VertexShader = Fullscreen; PixelShader = Grade; }
}
