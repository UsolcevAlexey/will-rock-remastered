import {readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';
import {shade} from './pistol-surface.mjs';

// Bake the local HD artwork and procedural surface detail in atlas space.
const dir=process.argv[2], src=readFileSync(join(dir,'Restored.bmp'));
const game=process.argv.includes('--game');
assert.equal(src.readInt32LE(18),1024);
assert.equal(src.readInt32LE(22),1024);
const W=4096, size=W*W, offset=src.readUInt32LE(10);
const height=new Float32Array(size);
const color=Buffer.alloc(18+3*size), orm=Buffer.alloc(color.length), normal=Buffer.alloc(color.length);
const clamp=x=>Math.max(0,Math.min(1,x));
const byte=x=>Math.round(clamp(x)*255);
function cubic(a,b,c,d,t){
  return b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)));
}
const row=new Float32Array(1024*W*3);
for(let y=0;y<1024;y++)for(let x=0;x<W;x++){
  const u=(x-1.5)/4,i=Math.floor(u);
  const at=k=>offset+3*((1023-y)*1024+Math.max(0,Math.min(1023,i+k)));
  const a=at(-1),b=at(0),c=at(1),d=at(2);
  for(let j=0;j<3;j++)row[3*(y*W+x)+j]=cubic(src[a+j],src[b+j],src[c+j],src[d+j],u-i)/255;
}
let seed=47;
function noise(){
  seed=(Math.imul(1664525,seed)+1013904223)>>>0;
  return seed/4294967296-.5;
}
for(let y=0;y<W;y++){
  const v=(y-1.5)/4,i=Math.floor(v),streak=noise();
  const at=k=>3*W*Math.max(0,Math.min(1023,i+k));
  const a=at(-1),b=at(0),c=at(1),d=at(2);
  for(let x=0;x<W;x++){
    const u=(x-1.5)/4,p=y*W+x,q=18+3*p;
    const panel=u>784 && v>665 && u>784+.29*Math.max(0,v-745);
    // Feather the lettering fields and ignore dark grain between glyphs.
    const field=(x0,y0,x1,y1)=>clamp(Math.min(u-x0,x1-u,v-y0,y1-v)/3);
    const letters=Math.max(field(88,190,213,209),field(17,207,272,230),
                           field(184,451,525,477),field(228,477,405,502));
    const badge=panel&&Math.hypot(Math.max(0,Math.abs(u-878)-33),v-790)<22;
    const grain=noise(), brush=streak*Math.sin(x*.013+y)+noise()*.24;
    const variation=panel?grain*.064:grain*.036+brush*.034;
    let l=0;
    for(let j=0;j<3;j++){
      const k=x*3+j;
      const t=cubic(row[a+k],row[b+k],row[c+k],row[d+k],v-i);
      l+=t/3;
      color[q+j]=byte(t*(panel?1.01:1.12)+variation+.016);
    }
    const cut=letters*clamp((.137-l)*11);
    const ridge=badge?clamp((l-.38)*4):0;
    const knurl=panel&&!badge&&v>725?Math.cos(Math.PI*u/3)*Math.cos(Math.PI*v/5):0;
    height[p]=.17*grain+(panel ? .55*knurl : .085*brush)+.24*l-2.4*cut+1.15*ridge;
    // TGA stores BGR. Logical channels are occlusion, roughness, metallic.
    orm[q]=byte(panel ? .025 : .41+.23*l);
    orm[q+1]=byte((panel ? .68 : .49)-.24*l+variation*2+.14*cut);
    orm[q+2]=byte(1-.42*cut);
    if(game)height[p]=shade(u,v,l,grain,brush,cut,color,orm,q);
  }
}
for(let y=0;y<W;y++)for(let x=0;x<W;x++){
  const i=y*W+x,q=18+i*3;
  const dx=(height[i-(x>0)]-height[i+(x<W-1)])*.5;
  const dy=(height[i+(y<W-1)*W]-height[i-(y>0)*W])*.5;
  const nz=1/Math.sqrt(1+dx*dx+dy*dy);
  normal[q]=byte(.5+.5*nz);
  normal[q+1]=byte(.5-.5*dy*nz);
  normal[q+2]=byte(.5+.5*dx*nz);
}
for(const [name,buf] of [['Finish',color],['Finish_N',normal],['Finish_ORM',orm]]){
  buf[2]=2;
  buf.writeUInt16LE(W,12);
  buf.writeUInt16LE(W,14);
  buf[16]=24;
  buf[17]=32;
  writeFileSync(join(dir,(game?name.replace('Finish','Game'):name)+'.tga'),buf);
}
