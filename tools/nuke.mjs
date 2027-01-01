import assert from 'node:assert/strict';
import {readFileSync,readdirSync,mkdirSync,writeFileSync} from 'node:fs';
import {readTemplate} from './weapon-template.mjs';
import {readTracks} from './skin-tracks.mjs';
import {parts} from './weapon-parts.mjs';
import {decode} from './texture-bc1.mjs';

const game='build/wrtest/dg',dir='build/nuke83';
mkdirSync(dir,{recursive:true});
const save=(name,data)=>writeFileSync(dir+'/'+name+'.json',JSON.stringify(data));
const source=suffix=>readFileSync(game+'/database/pwp_nuke'+suffix+'.tpl');

// Legacy chunk 254 embeds the material in every triangle. Normalize its
// single populated layer in memory for the shared geometry and skin readers.
function legacy(buffer,countNodes){
  const t=readTemplate(buffer,countNodes);
  const {parse,child,count}=t;
  function unpack(record,skip){
    const out=[];
    for(let i=record.end-record.bytes.length+skip;i<record.end;){
      const c=parse(buffer,i,record.end);
      out.push(c);
      i=c.end;
    }
    return out;
  }
  for(const {n} of t.nodes.values()){
    const raw=child(n,254);
    if(!count(raw))continue;
    const records=unpack(raw,4);
    assert.equal(records.length,count(raw)*3);
    const uv=unpack(child(n,257),0);
    assert.deepEqual(uv.map(c=>c.id),[258,259,259,259]);
    assert(count(uv[1]) && !count(uv[2]) && !count(uv[3]));
    const material=records[1].bytes.subarray(4,8);
    for(let j=0;j<records.length;j+=3){
      const [v,f,end]=records.slice(j,j+3);
      assert.deepEqual([v.id,f.id,end.id],[255,256,1]);
      assert.equal(count(f),3);
      assert.deepEqual(f.bytes.subarray(4,8),material);
      assert.equal(f.bytes.readInt32LE(14),-1);
      assert.equal(f.bytes.readInt32LE(24),-1);
      f.bytes=f.bytes.subarray(4,14);
    }
    const range=Buffer.alloc(8);
    range.writeUInt32LE(count(raw),4);
    n.children.push({id:262,bytes:raw.bytes,children:records},
      {id:263,children:[{id:243,children:[uv[1]]},{id:260,children:[
        {bytes:range},{children:[{id:266,bytes:material}]},{id:1}]}]});
  }
  return t;
}

const fp=legacy(source(''),83),item=legacy(source('_item'),14),ammo=legacy(source('_ammo'),4);
assert(source('_ammo').equals(source('_pjl')));
const ids=t=>t.child(t.tree,741).bytes.toString('latin1',4).split('\0').filter(Boolean);
assert.deepEqual(ids(fp),['pwp_mdg','pwp_nuke']);
assert.deepEqual(ids(item),['pwp_mdg_item','item']);
const files=folder=>readdirSync(game+'/'+folder);
const references={};
for(const folder of ['levels','scenes']){
  const list=files(folder).filter(n=>/\.(dsl|lg)$/i.test(n));
  const stats={files:list.length,templates:[],medusa:[],effects:[]};
  for(const n of list){
    const bytes=readFileSync(game+'/'+folder+'/'+n);
    const text=bytes.toString('latin1').toLowerCase();
    if(text.includes('pwp_nuke')||bytes.includes(Buffer.from('pwp_nuke','utf16le')))stats.templates.push(n);
    if(text.includes('pwp_mdg'))stats.medusa.push(n);
    if(text.includes('sfx_nuke_burn'))stats.effects.push(n);
  }
  references[folder]=stats;
}
references.sounds=files('sounds').filter(n=>/nuke|wpn_medusa/i.test(n));
console.log(references);
save('audit',{ids:ids(fp),itemIds:ids(item),ammoMatchesProjectile:true,...references});
const tracks=readTracks(fp,335,[0,3],1);
const names=['flame_txt','obj8','obj4','ballon','obj2'];
const models={fp:parts(fp,names),pickup:parts(item,names.map(n=>n==='ballon'?'polySurface4':n)),
              ammo:parts(ammo,['polySurface4'])};
const matrices=t=>Object.fromEntries([...t.nodes].map(([name,{n,parent}])=>
  [name,{parent,bind:Array.from({length:16},(_,i)=>t.child(n,249).bytes.readFloatLE(i*4))}]));
save('bind',{pickup:matrices(item),ammo:matrices(ammo)});
save('arms',tracks);
save('model',models);
for(const name of ['meduza01','meduza02','newhand01']){
  const src=readFileSync(game+'/textures/weapons/'+name+'.pct');
  assert.equal(src.readUInt32LE(30),12);
  writeFileSync(dir+'/'+name+'.bmp',decode(src));
}
