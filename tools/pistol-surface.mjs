// Authored in the 1024-unit UV layout, sampled at four times the density.
const sat=t=>Math.max(0,Math.min(1,t));
const mix=(a,b,t)=>a+(b-a)*t;
const byte=t=>Math.round(255*sat(t));
const band=(d,w)=>sat(1-Math.abs(d)/w);
function hash(x,y){
  let n=Math.imul(x,1597334677)^Math.imul(y,3812015801);
  n=Math.imul(n^(n>>>16),2246822519);
  return ((n^(n>>>13))>>>0)/4294967296-.5;
}
function noise(x,y){
  const i=Math.floor(x),j=Math.floor(y);
  let u=x-i,v=y-j;
  u*=u*(3-2*u);
  v*=v*(3-2*v);
  return mix(mix(hash(i,j),hash(i+1,j),u),mix(hash(i,j+1),hash(i+1,j+1),u),v);
}
function surface(c,m,i,r,g,b,metal,rough,ao){
  c[i]=byte(b); c[i+1]=byte(g); c[i+2]=byte(r);
  m[i]=byte(metal); m[i+1]=byte(rough); m[i+2]=byte(ao);
}
export function shade(x,y,l,grain,brush,cut,c,m,i){
  const cloud=noise(x/27,y/24), pores=noise(x/2,y/2);
  const u=x-.305*(y-760);
  if(y>665 && x>784 && u>797){
    // Leave the original horse, roundel, badge and sculpted border legible.
    const top=703-19*sat((x-835)/15);
    const edge=Math.min(u-817,942-u,y-top,1004-y);
    const badge=Math.hypot(Math.max(0,Math.abs(x-878)-33),y-790)-22;
    const horse=Math.hypot((x-933)*.94,y-934)-37;
    const pin=Math.hypot(x-943,y-863)-17;
    const clear=Math.min(badge,horse,pin,Math.hypot(x-863,y-736)-12,Math.hypot(x-942,y-986)-13);
    const field=sat(edge/3)*sat(clear/6);
    const line=band(edge-2,1.1)*sat(clear/3);
    const veins=noise(u*.54+cloud*2,y*.023)+.45*noise(u*1.6,y*.047);
    const a=Math.abs(Math.sin(Math.PI*(u/5.3+y/8.4)));
    const b=Math.abs(Math.sin(Math.PI*(u/5.3-y/8.4)));
    const diamond=Math.min(a,b);
    const facet=Math.pow(diamond,.65);
    const walnut=.295+.115*veins+.074*cloud+.023*grain;
    const tone=mix(.045+l*.84,walnut*(.69+.51*facet),field)+.095*line;
    const inlay=sat((l-.44)*4)*(1-field);
    surface(c,m,i,tone*1.11,tone*.81+.12*inlay,tone*.625+.19*inlay,
            .035+.36*inlay,.55-.16*field*facet-.19*inlay+.055*veins,1-.28*field*(1-facet));
    return field*(1.85*facet+.13*veins)+.48*line+(1-field)*1.6*l+.06*grain;
  }
  // Follow the long axis of the blue cylindrical islands. Preserve their hue.
  const blue=x>650&&y<366;
  const longitudinal=blue?y:x, cross=blue?x:y;
  const satin=noise(longitudinal/34,cross*3.1)+.52*noise(longitudinal/9,cross*2);
  const scratch=Math.max(0,noise(longitudinal/12,(cross+.11*longitudinal)*1.5)-.32)*4;
  const wear=sat((l-.43)*3.2+pores*.23);
  const dark=sat((.14-l)*9);
  const fine=.056*satin+.018*grain+.03*cloud+.065*scratch;
  const steel=.31+.23*l+.28*wear-.265*dark+fine;
  const tint=sat((c[i]-c[i+2])/86);
  const original=blue ? .87 : 0;
  const screw=x>304&&x<334&&y>614&&y<644;
  const t=screw ? .72+fine : steel;
  const ink=1-.63*cut;
  surface(c,m,i,ink*mix(t*.87,c[i+2]/255+fine,original),
          ink*mix(t,c[i+1]/255+fine,original),
          ink*mix(t*1.13,c[i]/255+fine,original),
          .53+.24*wear+.08*tint,.47-.12*wear+.08*cloud+.078*satin+.10*cut-.07*scratch,
          1-.46*cut-.12*dark);
  return .11*grain+.23*satin-.32*scratch+.38*wear-2.7*cut+.04*brush;
}
