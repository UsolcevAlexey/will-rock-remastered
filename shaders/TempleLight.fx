// Temple Light v0.2 • ReShade 6 / D3D11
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

uniform float Contact < ui_type = "slider"; ui_min = 0.0; ui_max = 1.0; > = 0.0;
uniform float SoftLight < ui_type = "slider"; ui_min = 0.0; ui_max = 1.0; > = 0.0;
uniform float Smoothing < ui_type = "slider"; ui_min = 0.0; ui_max = 1.0; > = 0.0;

// Opposing taps cancel the slope on flat surfaces in device depth.
// Reject HUD, sky and large depth steps instead of outlining silhouettes.
float cavity(float2 uv, float2 delta, float z)
{
    float a = tex2Dlod(DepthSampler, float4(uv + delta, 0, 0)).r;
    float b = tex2Dlod(DepthSampler, float4(uv - delta, 0, 0)).r;
    float scale = max(1.0 - z, 0.00012);
    float gap = max(abs(a - z), abs(b - z)) / scale;
    float bend = ((z - a) + (z - b)) / scale;
    return smoothstep(0.022, 0.18, bend) * (1.0 - smoothstep(0.22, 0.60, gap));
}

float contactShade(float2 uv, float z)
{
    float2 px = float2(1.0 / BUFFER_WIDTH, 1.0 / BUFFER_HEIGHT);
    float sum = 0.0;
    [unroll] for (int i = 0; i < 3; ++i)
    {
        float2 d = px * (2.0 + i * i * 2.5) * (BUFFER_HEIGHT / 1080.0);
        sum += cavity(uv, float2(d.x, 0), z) + cavity(uv, float2(0, d.y), z);
        sum += cavity(uv, d * 0.7071, z) + cavity(uv, float2(d.x, -d.y) * 0.7071, z);
    }
    return saturate(sum / 6.0);
}

// Filter the contact estimate separately so the color pass stays sharp.
texture ContactMap { Width = BUFFER_WIDTH / 2; Height = BUFFER_HEIGHT / 2; Format = R8; };
sampler ContactSampler { Texture = ContactMap; MinFilter = LINEAR; MagFilter = LINEAR; };

float Estimate(float4 pos : SV_Position, float2 uv : TEXCOORD) : SV_Target
{
    float z = tex2Dlod(DepthSampler, float4(uv, 0, 0)).r;
    if (z <= 0.00001 || z >= 1.0 || Contact == 0.0)
        return 0.0;
    return contactShade(uv, z);
}

float filteredShade(float2 uv)
{
    float2 d = float2(1.6 / BUFFER_WIDTH, 1.6 / BUFFER_HEIGHT);
    return 0.25 * (tex2D(ContactSampler, uv + d).r + tex2D(ContactSampler, uv - d).r
                 + tex2D(ContactSampler, uv + float2(-d.x, d.y)).r
                 + tex2D(ContactSampler, uv + float2(d.x, -d.y)).r);
}

// Blend along the lower-gradient axis only on high-contrast edges.
float3 smoothEdge(float2 uv, float3 center, out float edge)
{
    float2 px = float2(1.0 / BUFFER_WIDTH, 1.0 / BUFFER_HEIGHT);
    float3 l = tex2D(ColorSampler, uv - float2(px.x, 0)).rgb;
    float3 r = tex2D(ColorSampler, uv + float2(px.x, 0)).rgb;
    float3 u = tex2D(ColorSampler, uv - float2(0, px.y)).rgb;
    float3 d = tex2D(ColorSampler, uv + float2(0, px.y)).rgb;
    float dx = abs(luma(l - r)), dy = abs(luma(u - d));
    edge = Smoothing * smoothstep(0.08, 0.30, max(dx, dy));
    float3 along = dx > dy ? u + d : l + r;
    return lerp(center, along * 0.5, edge * 0.55);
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
    float edge;
    float3 base = smoothEdge(uv, src.rgb, edge);
    float3 c = base + (1.0 - edge) * relief * smoothstep(0.035, 0.22, y);

    // Open up shaded stone, cool the shadows, warm sunlit surfaces.
    float sun = smoothstep(0.24, 0.86, y);
    float3 tint = lerp(float3(-0.040, 0.010, 0.065), float3(0.075, 0.042, -0.018), sun);
    c += 4.0 * y * (1.0 - y) * (tint + 0.14 * (y - 0.36));
    c = lerp(luma(c).xxx, c, 1.08);
    c += 0.065 * max(surround - 0.72, 0.0) * (1.0 - saturate(c));

    if (Contact > 0.0)
        c *= 1.0 - Contact * filteredShade(uv);

    // Broad warm bounce from bright neighbors, limited to shaded pixels.
    if (SoftLight > 0.0)
    {
        float3 nearby = ring(uv, 16.0) * 0.6 + ring(uv, 31.0) * 0.4;
        float light = smoothstep(0.38, 0.79, luma(nearby));
        c += SoftLight * light * (1.0 - saturate(c)) * float3(0.18, 0.135, 0.075);
    }

    // Nonlinear device depth, calibrated for the outdoor spawn only.
    float distanceFade = smoothstep(0.9984, 0.99995, z);
    float3 air = float3(0.62, 0.76, 0.87);
    c = lerp(c, air, Haze * distanceFade);
    return float4(lerp(src.rgb, saturate(c), Strength), src.a);
}

technique TempleLight
{
    pass { VertexShader = Fullscreen; PixelShader = Estimate; RenderTarget = ContactMap; }
    pass { VertexShader = Fullscreen; PixelShader = Grade; }
}
