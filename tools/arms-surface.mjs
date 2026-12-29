import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';

const dir=process.argv[2],dds=readFileSync(join(dir,'Arm.dds'));
assert.equal(dds.length,128+524288);
assert.equal(dds.toString('ascii',84,88),'DXT1');
const src=new Uint8Array(1024*1024*3);
const rgb=v=>[(v&31)/31,(v>>5&63)/63,(v>>11)/31];
for(let p=128;p<dds.length;p+=8){
  const k=(p-128)/8,a=dds.readUInt16LE(p),b=dds.readUInt16LE(p+2),c=rgb(a),d=rgb(b);
  for(let i=0;i<16;i++){
    const t=[0,1,a>b?1/3:.5,2/3][dds.readUInt32LE(p+4)>>(2*i)&3];
    const q=3*(1024*((k>>8)*4+(i>>2))+(k%256)*4+i%4);
    for(let j=0;j<3;j++)src[q+j]=Math.round(255*(c[j]*(1-t)+d[j]*t));
  }
}
const W=2048,N=W*W;
const [color,normal,mask]=Array.from({length:3},()=>Buffer.alloc(18+3*N));
const h=new Float32Array(N);
const sat=t=>Math.max(0,Math.min(1,t));
const byte=t=>Math.round(255*sat(t));
const bell=t=>Math.exp(-t*t);
function hash(x,y){
  let n=Math.imul(x,1597334677)^Math.imul(y,3812015801);
  n=Math.imul(n^(n>>>16),2246822519);
  return ((n^(n>>>13))>>>0)/4294967296-.5;
}
function noise(x,y){
  const i=Math.floor(x),j=Math.floor(y),a=x-i,b=y-j;
  return (1-b)*((1-a)*hash(i,j)+a*hash(i+1,j))+b*((1-a)*hash(i,j+1)+a*hash(i+1,j+1));
}
for(let p=0;p<N;p++){
  const x=p%W,y=p>>11,u=x/2,v=y/2,q=18+3*p;
  const cloth=u>=301&&v<716;
  const fine=hash(x,y),cloud=noise(u/18,v/18),pore=noise(x*.45,y*.45);
  const k=3*((x>>1)+(y>>1)*1024),dx=x%2&&x<W-1?3:0,dy=y%2&&y<W-1?3072:0;
  let l=0;
  for(let j=0;j<3;j++){
    const t=(src[k+j]+src[k+dx+j]+src[k+dy+j]+src[k+dx+dy+j])/1020;
    l+=t/3;
    color[q+j]=byte(t);
  }
  let rough,ao=1,detail;
  if(cloth){
    const fold=2*Math.sin(.032*u)+cloud;
    const weave=Math.sin(x*1.35+fold)*Math.cos(y*1.27+.3*fold);
    const seam=v-674-2*Math.sin(u*.06);
    const stitch=bell(seam/1.1)*sat(2*Math.cos(.78*u)+.7);
    const roll=bell((v-688)/10);
    const shade=.91+.115*cloud+.075*weave+.035*fine+.08*roll;
    for(let j=0;j<3;j++)color[q+j]=byte(color[q+j]/255*shade+.022+.12*stitch);
    detail=.32*weave+.14*fine+1.25*stitch+.8*roll+.9*l;
    rough=.79+.1*cloud-.08*weave;
    ao=.94+.055*weave;
  }else{
    // Nail beds and knuckle folds follow the four finger islands.
    let nail=0,crease=0;
    for(const [cx,cy] of [[61,235],[60,503],[60,776],[58,980],[628,971]]){
      const a=u-cx,b=v-cy;
      nail=Math.max(nail,sat((1-(a/29)**2-(b/18)**2)*4));
      for(const d of [69,79,128]){
        if(Math.abs(b+d)<16)crease+=bell((b+d+.008*a*a+1.5*cloud)/1.6)*bell(a/28);
      }
    }
    const blush=.07*cloud+.045*pore+.028*fine;
    for(let j=0;j<3;j++){
      const tone=color[q+j]/255;
      color[q+j]=byte(tone*[.86,.825,.91][j]+blush+.022*nail-.06*crease);
    }
    rough=.59+.06*cloud+.05*pore-.24*nail;
    detail=.105*fine+.18*pore+.32*nail-.45*crease+.56*l;
    ao=1-.12*crease;
  }
  h[p]=detail;
  mask[q+1]=byte(rough);
  mask[q+2]=byte(ao);
}
for(let p=0;p<N;p++){
  const q=18+p*3;
  const x=(h[p-(p%W>0)]-h[p+(p%W<W-1)])*.5;
  const y=(h[p-(p>=W)*W]-h[p+(p<N-W)*W])*.5;
  const z=1/Math.hypot(1,x,y);
  normal[q]=byte(.5+.5*z);
  normal[q+1]=byte(.5+.5*y*z);
  normal[q+2]=byte(.5+.5*x*z);
}
for(const [name,buf] of [['Hands',color],['Hands_N',normal],['Hands_ORM',mask]]){
  buf[2]=2;
  buf.writeUInt16LE(W,12);
  buf.writeUInt16LE(W,14);
  buf[16]=24;
  buf[17]=32;
  writeFileSync(join(dir,name+'.tga'),buf);
}
