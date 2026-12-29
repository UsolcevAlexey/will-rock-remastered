import {readTemplate} from './weapon-template.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {join} from 'node:path';

const dir=process.argv[2];
function input(name,hash){
  const bytes=readFileSync(join(dir,name));
  assert.equal(createHash('sha256').update(bytes).digest('hex'),hash);
  return bytes;
}
const {tree,nodes,child,count}=readTemplate(input('pwp_clt.tpl',
  'f3370c3c4cfb2e731218befdf234fe0f28cb183f9e0f097676d5bd8d474b4ea6'));
const floats=(n,offset=0)=>Array.from({length:(n.bytes.length-offset)/4},(_,i)=>n.bytes.readFloatLE(offset+4*i));
const tracks=child(tree,744).children.filter(c=>c.id===745);
const bones=[];
for(const [name,{n,parent}] of nodes){
  const id=child(n,246).bytes.readUInt16LE(), index=child(n,250).bytes.readInt32LE();
  const bone={name,id,parent,bind:floats(child(n,249))};
  if(index>=0){
    const t=tracks[index];
    for(const [key,constant,animated,width] of [['pos',762,746,3],['rot',763,747,4],
                                              ['scale',764,748,3],['visible',0,749,1]]){
      const keys=child(t,animated);
      if(keys){
        const data=floats(keys,8);
        assert.equal(data.length,(width+1)*307);
        bone[key]=Array.from({length:307},(_,i)=>{
          const k=i*(width+1);
          assert.equal(data[k],i);
          return data.slice(k+1,k+1+width);
        });
      }else if(constant)bone[key]=[floats(child(t,constant))];
    }
  }
  bones.push(bone);
}
const clips=child(tree,742).children.filter(n=>n.id===743).map(n=>{
  const end=n.bytes.indexOf(0);
  const [start,stop,ms]=floats(n,end+1);
  return {name:n.bytes.toString('ascii',0,end),start,stop,ms};
});
const skin=child(tree,750).children;
const arms=[0,3].map(j=>{
  const sizes=skin[j].bytes,weights=skin[j+1].bytes,local=child(skin[j+2],754);
  const end=local.bytes.indexOf(0),name=local.bytes.toString('ascii',0,end);
  const {n}=nodes.get(name);
  const xyz=floats(local,end+1);
  let k=0;
  const vertices=Array.from({length:count(skin[j])},(_,i)=>{
    const influences=Array.from({length:sizes.readUInt32LE(12+4*i)},()=>{
      const idx=k++;
      return [weights.readUInt32LE(idx*8),weights.readFloatLE(idx*8+4),xyz.slice(3*idx,3*idx+3)];
    });
    assert(Math.abs(influences.reduce((s,a)=>s+a[1],0)-1)<.001);
    return influences;
  });
  assert.equal(k*8,weights.length);
  const uv=floats(child(child(child(n,263),243),259),4);
  const f=child(n,262);
  const faces=Array.from({length:count(f)},(_,i)=>[0,1,2].map(l=>{
    const v=f.children[3*i].bytes.readUInt16LE(2*l);
    const t=f.children[3*i+1].bytes.readUInt16LE(4+2*l);
    assert(v<vertices.length && 2*t+1<uv.length);
    return [v,uv[t*2],1-uv[t*2+1]];
  }));
  return {name,vertices,faces,bind:floats(child(n,241),4)};
});
writeFileSync(join(dir,'arms.json'),JSON.stringify({bones,arms,clips}));
const pct=input('Arm01.pct','f308588e10c97b2d93dd22e2e4291965976e995dc45a29a6203dc5ea4b8b765e');
const start=70+pct.readUInt32LE(70);
assert.equal(pct.readUInt32LE(74)-pct.readUInt32LE(70),524288);
const dds=Buffer.alloc(128);
dds.write('DDS ');
for(const [i,v] of [[4,124],[8,0x81007],[12,1024],[16,1024],[20,524288],[76,32],[80,4],[108,4096]])dds.writeUInt32LE(v,i);
dds.write('DXT1',84);
writeFileSync(join(dir,'Arm.dds'),Buffer.concat([dds,pct.subarray(start,start+524288)]));
console.log(clips,bones.filter(b=>b.visible).map(b=>b.name));
