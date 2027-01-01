import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';

const source=readFileSync(new URL('../engine/WillRock/Source/WillRock/WRArsenal.h',import.meta.url),'utf8');
const clips=source.match(/Clips\[\] = \{([^}]+)}/)[1].match(/[A-Z_0-9]+/g);
const rows=[...source.matchAll(/^\s*\{"(\w+)","[^"]+","[^"]+",[^{}]+\{([\d,]+)}}/gm)];
test('every selectable rig has raise, lower, movement and attack timings',()=>{
  assert.equal(new Set(rows.map(row=>row[1])).size,11);
  for(const [,folder,values] of rows){
    const ms=values.split(',').map(Number);
    assert.ok(ms.length<=clips.length && ms.slice(0,5).every(n=>n>0),folder);
  }
});

const root=process.env.WR_ARSENAL_BUILD;
test('all weapon durations match the local source clips by name',{skip:!root},()=>{
  for(const [,folder,values] of rows){
    const known=Object.fromEntries(values.split(',').map((ms,i)=>[clips[i],+ms]).filter(([,n])=>n));
    for(const dir of folder==='Medusa81'?['medusa81','nuke83']:[folder==='FP87'?'pistol53':folder.toLowerCase()]){
      const rig=JSON.parse(readFileSync(join(root,dir,'arms.json'),'utf8'));
      assert.deepEqual(known,Object.fromEntries(rig.clips.map(c=>[c.name,c.ms])),dir);
    }
  }
});
