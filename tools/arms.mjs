import {readTracks} from './skin-tracks.mjs';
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
const template=readTemplate(input('pwp_clt.tpl',
  'f3370c3c4cfb2e731218befdf234fe0f28cb183f9e0f097676d5bd8d474b4ea6'));
const {bones,arms,clips}=readTracks(template,307,[0,3]);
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
