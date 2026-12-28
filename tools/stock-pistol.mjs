import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';

const [template,art,out]=process.argv.slice(2);
const pct=readFileSync(template);
assert.equal(createHash('sha256').update(pct).digest('hex'),
  'b723251fc65f175aaa38dab757172a028f421e746fd00495122d9254102ec793');
const bmp=readFileSync(art);
const size=1024;
assert.equal(bmp.toString('ascii',0,2),'BM');
assert.equal(bmp.readInt32LE(18),size);
assert.equal(bmp.readInt32LE(22),size);
assert.equal(bmp.readUInt16LE(28),32);
assert.equal(bmp.readUInt32LE(30),0);
const start=bmp.readUInt32LE(10);
assert.equal(start+size*size*4,bmp.length);

const result=Buffer.alloc(86+size*size/2);
pct.copy(result,0,0,86);
result.writeUInt32LE(size,16);
result.writeUInt32LE(size,20);
result.writeUInt32LE(result.length,66);
const rgb565=([r,g,b])=>(Math.round(r*31/255)<<11)|(Math.round(g*63/255)<<5)|Math.round(b*31/255);
const unpack=n=>[(n>>11)*255/31,((n>>5)&63)*255/63,(n&31)*255/31];
const distance=(a,b)=>(a[0]-b[0])**2+(a[1]-b[1])**2+(a[2]-b[2])**2;

// Fit each opaque BC1 block to the two most distant colors.
function block(pixels,offset) {
  let max=-1,lo,hi;
  for(let i=1;i<16;i++) for(let j=0;j<i;j++) {
    const d=distance(pixels[i],pixels[j]);
    if(d>max) {
      max=d;
      lo=rgb565(pixels[i]);
      hi=rgb565(pixels[j]);
    }
  }
  if(lo>hi) [lo,hi]=[hi,lo];
  const a=unpack(hi), b=unpack(lo);
  const palette=[a,b,a.map((v,i)=>(2*v+b[i])/3),b.map((v,i)=>(2*v+a[i])/3)];
  let bits=0;
  for(let i=0;i<16;i++){
    let best=0;
    for(let j=1;lo!==hi && j<4;j++)
      if(distance(pixels[i],palette[j])<distance(pixels[i],palette[best])) best=j;
    bits|=best<<(2*i);
  }
  result.writeUInt16LE(hi,offset);
  result.writeUInt16LE(lo,offset+2);
  result.writeUInt32LE(bits>>>0,offset+4);
}
let offset=86;
for(let y=0;y<size;y+=4) for(let x=0;x<size;x+=4){
  const pixels=[];
  for(let j=0;j<4;j++) for(let i=0;i<4;i++){
    const p=start+4*((size-1-y-j)*size+x+i);
    pixels.push([bmp[p+2],bmp[p+1],bmp[p]]);
  }
  block(pixels,offset);
  offset+=8;
}
writeFileSync(out,result,{flag:'wx'});
