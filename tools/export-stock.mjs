import {readTemplate} from './weapon-template.mjs';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import assert from 'node:assert/strict';

const [game,hd,dir]=process.argv.slice(2);
assert(dir,'Expected a clean copy, HD PCT and new output directory');
function checked(file,digest){
  const b=readFileSync(file);
  assert.equal(createHash('sha256').update(b).digest('hex'),digest);
  return b;
}
const {nodes,child,count}=readTemplate(checked(join(game,'database/pwp_clt.tpl'),
  'f3370c3c4cfb2e731218befdf234fe0f28cb183f9e0f097676d5bd8d474b4ea6'));
function world(name,v){
  if(name==='null97') return v;
  const {n,parent}=nodes.get(name);
  const a=i=>child(n,249).bytes.readFloatLE(i*4);
  return world(parent,v.map((_,i)=>a(12+i)+v.reduce((s,x,j)=>s+x*a(4*j+i),0)));
}
function vectors(record,size){
  assert.equal(record.bytes.length,4+count(record)*4*size);
  return Array.from({length:count(record)},(_,i)=>
    Array.from({length:size},(_,j)=>record.bytes.readFloatLE(4*(1+i*size+j))));
}
const parts=['obj15','obj19','obj20_nospec','clip','obj_47'].map(name=>{
  const n=nodes.get(name).n,record=child(n,262);
  const positions=vectors(child(n,241),3).map(p=>world(name,p));
  const uv=vectors(child(child(child(n,263),243),259),2);
  assert.equal(record.children.length,count(record)*3);
  const faces=Array.from({length:count(record)},(_,i)=>{
    const entries=record.children.slice(i*3,i*3+3);
    assert.deepEqual(entries.map(c=>c.id),[255,256,1]);
    return [0,1,2].map(j=>{
      const v=entries[0].bytes.readUInt16LE(2*j),t=entries[1].bytes.readUInt16LE(4+2*j);
      assert(v<positions.length && t<uv.length);
      return [v,t];
    });
  });
  return {name,positions,uv,faces};
});
assert.equal(parts.reduce((s,p)=>s+p.faces.length,0),598);
const markers={};
for(const name of ['tip','shell_source']){
  const origin=world(name,[0,0,0]);
  const axes=[0,1,2].map(k=>world(name,[0,1,2].map(j=>+(j===k))).map((x,i)=>x-origin[i]));
  markers[name]={origin,axes};
}

// The two known opaque PCTs contain one BC1 level at offset 86.
function bitmap(src){
  const w=src.readUInt32LE(16);
  assert.equal(src.length,86+w*w/2);
  const bmp=Buffer.alloc(54+w*w*3);
  bmp.write('BM');
  for(const [offset,value] of [[2,bmp.length],[10,54],[14,40],[18,w],[22,w],[26,1572865]])
    bmp.writeUInt32LE(value,offset);
  const color=n=>[(n&31)*255/31,(n>>5&63)*255/63,(n>>11)*255/31];
  for(let p=86;p<src.length;p+=8){
    const block=(p-86)/8,a=src.readUInt16LE(p),b=src.readUInt16LE(p+2);
    const c=color(a),d=color(b);
    for(let i=0;i<16;i++){
      const index=(src.readUInt32LE(p+4)>>(2*i))&3;
      assert(a>b || index!==3);
      const t=[0,1,a>b?1/3:.5,2/3][index];
      const x=block%(w/4)*4+i%4,y=Math.floor(block/(w/4))*4+(i>>2);
      for(let j=0;j<3;j++)bmp[54+3*((w-1-y)*w+x)+j]=Math.round(c[j]*(1-t)+d[j]*t);
    }
  }
  return bmp;
}
const original=bitmap(checked(join(game,'textures/weapons/new_gun1.pct'),
  'b723251fc65f175aaa38dab757172a028f421e746fd00495122d9254102ec793'));
const restored=bitmap(checked(hd,'4cfb7b103267496fc8f050fef56110cb04cf36a05d7025b61dfe63d1b1296c36'));
mkdirSync(dir);
for(const [file,data] of [['Stock.bmp',original],['Restored.bmp',restored],
  ['pistol.json',JSON.stringify({parts,markers})]])writeFileSync(join(dir,file),data,{flag:'wx'});
