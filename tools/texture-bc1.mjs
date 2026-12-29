import assert from 'node:assert/strict';
export function decode(src){
  const w=src.readUInt32LE(16),h=src.readUInt32LE(20),offset=70+src.readUInt32LE(70);
  assert(w%4===0 && h%4===0 && offset+w*h/2<=src.length);
  const bmp=Buffer.alloc(54+w*h*3);
  bmp.write('BM');
  for(const [p,v] of [[2,bmp.length],[10,54],[14,40],[18,w],[22,h],[26,1572865]])
    bmp.writeUInt32LE(v,p);
  const color=n=>[(n&31)*255/31,(n>>5&63)*255/63,(n>>11)*255/31];
  for(let i=0;i<w*h/16;i++){
    const p=offset+8*i,a=src.readUInt16LE(p),d=src.readUInt16LE(p+2);
    const c=color(a),e=color(d),bits=src.readUInt32LE(p+4);
    for(let j=0;j<16;j++){
      const idx=(bits>>>(2*j))&3,t=[0,1,a>d?1/3:.5,2/3][idx];
      const x=i%(w/4)*4+j%4,y=Math.floor(i/(w/4))*4+(j>>2);
      for(let k=0;k<3;k++) bmp[54+3*((h-1-y)*w+x)+k]=Math.round(c[k]*(1-t)+e[k]*t);
    }
  }
  return bmp;
}
