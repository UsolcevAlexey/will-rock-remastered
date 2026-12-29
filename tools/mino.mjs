import {decode} from './texture-bc1.mjs';
import {readTracks} from './skin-tracks.mjs';
import {readTemplate} from './weapon-template.mjs';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';

const game='build/wrtest/dg',dir='build/mino69';
mkdirSync(dir,{recursive:true});
const tpl=readTemplate(readFileSync(join(game,'database/ai_mino.tpl')),105);
const {child,count,nodes,tree}=tpl;
const data=readTracks(tpl,807,[0,3,6]);
const ring=nodes.get('koltzo1_2').n;
const floats=n=>Array.from({length:(n.bytes.length-4)/4},(_,i)=>n.bytes.readFloatLE(4+i*4));
const vertices=child(ring,241),uv=floats(child(child(child(ring,263),243),259)),f=child(ring,262);
const pos=floats(vertices);
data.arms.push({name:'koltzo1_2',
  vertices:Array.from({length:count(vertices)},(_,i)=>[[17,1,pos.slice(i*3,i*3+3)]]),
  faces:Array.from({length:count(f)},(_,i)=>[0,1,2].map(j=>{
    const v=f.children[3*i].bytes.readUInt16LE(2*j);
    const t=f.children[3*i+1].bytes.readUInt16LE(4+2*j);
    return [v,uv[2*t],1-uv[2*t+1]];
  }))});
const used=child(tree,341).children.slice(4).map(n=>n.bytes.toString('ascii').split('\0')[0]);
for(const part of data.arms){
  const blocks=child(child(nodes.get(part.name).n,263),260).children;
  part.slots=[];
  for(let i=0;i<blocks.length;i+=3){
    const group=blocks[i];
    assert.equal(count(group),part.slots.length);
    part.slots.push(...Array(group.bytes.readUInt32LE(4)).fill(count(child(blocks[i+1],266))-4));
  }
  assert.equal(part.slots.length,part.faces.length);
}
writeFileSync(join(dir,'model.json'),JSON.stringify(data));
const root=join(game,'textures/opponents/mino');
for(const name of used){
  const src=readFileSync(join(root,name+'.pct'));
  assert.equal(src.readUInt32LE(30),12);
  writeFileSync(join(dir,name+'.bmp'),decode(src));
}
for(const name of used){
  const key=name+'Ston';
  writeFileSync(join(dir,key+'.bmp'),decode(readFileSync(join(root,key+'.pct'))));
}
