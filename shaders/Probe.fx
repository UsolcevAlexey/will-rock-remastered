texture Z : DEPTH;
sampler D { Texture = Z; };
texture C : COLOR;
sampler S { Texture = C; };
uniform float dt < source = "frametime"; >;
void VS(uint i:SV_VertexID,out float4 pos:SV_Position,out float2 uv:TEXCOORD){uv=float2(i==2?2:0,i==1?2:0);pos=float4(uv*float2(2,-2)+float2(-1,1),0,1);}
float4 PS(float4 p:SV_Position,float2 uv:TEXCOORD):SV_Target{
if(p.y<8)return float4(dt/100,0,1,1);
if(uv.x<0.5)return tex2D(S,uv);
float z=tex2D(D,uv).r;
return float4(z,frac(z*100),frac(z*1000),1);}
technique Probe {pass {VertexShader=VS;PixelShader=PS;}}
