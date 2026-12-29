import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';

for(const [variant,dir] of [['Finish',process.env.WR_PBR_DIR],['Game',process.env.WR_GAME_DIR]]){
test(variant+' uses normalized vectors and separates grip, metal and lettering', {skip:!dir},()=>{
  function map(name){
    const data=readFileSync(join(dir,name+'.tga'));
    assert.equal(data.length,18+4096**2*3);
    assert.deepEqual([...data.subarray(12,18)],[0,16,0,16,24,32]);
    return data;
  }
  map(variant);
  const normals=map(variant+'_N'),orm=map(variant+'_ORM');
  for(let i=18;i<normals.length;i+=3){
    const z=normals[i]/127.5-1,y=normals[i+1]/127.5-1,x=normals[i+2]/127.5-1;
    if(z<0 || Math.abs(1-Math.sqrt(x*x+y*y+z*z))>.007)assert.fail('Invalid normal at '+i);
  }
  const sample=(x,y,j)=>orm[18+12*(4096*y+x)+j];
  assert.ok(sample(877,841,0)<10);
  assert.ok(sample(80,60,0)>100);
  assert.equal(sample(60,200,2),255);
  let min=255;
  for(let x=95;x<200;x++)for(let y=195;y<205;y++)min=Math.min(min,sample(x,y,2));
  assert.ok(min<200);
});
}
