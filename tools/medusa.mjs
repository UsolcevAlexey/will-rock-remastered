import {parts} from './weapon-parts.mjs';
import {readTracks} from './skin-tracks.mjs';
import {readTemplate} from './weapon-template.mjs';
import {readFileSync,writeFileSync,mkdirSync,copyFileSync} from 'node:fs';
import {decode} from './texture-bc1.mjs';
import assert from 'node:assert/strict';

const dir='build/medusa81', game='build/wrtest/dg';
mkdirSync(dir,{recursive:true});
const template=(name,n)=>readTemplate(readFileSync(game+'/database/'+name+'.tpl'),n);

const fp=template('pwp_mdg',85);
const tracks=readTracks(fp,315,[0,3]);
assert.equal(tracks.clips.length,7);
const assets={
  fp:parts(fp,['flame_txt','obj13','obj17','obj16','pCylinder8','ballon','obj2']),
  pickup:parts(template('pwp_mdg_item',9),['item1&lod','bak1&lod'],true),
  ammo:parts(template('pwp_mdg_ammo',7),['ammo1&lod'],true),
  clip:parts(template('pwp_mdg_clip',4),['bak'],true)
};
for(const name of new Set(Object.values(assets).flat().flatMap(p=>p.faces.map(f=>f.tex)))){
  assert(['meduza01','meduza02','meduza03','meduza02it','itemmedu01','itemmedu01a'].includes(name));
  const src=readFileSync(game+'/textures/weapons/'+name+'.pct');
  assert.equal(src.readUInt32LE(30),12);
  writeFileSync(dir+'/'+name+'.bmp',decode(src));
}
writeFileSync(dir+'/arms.json',JSON.stringify(tracks));
writeFileSync(dir+'/model.json',JSON.stringify(assets));
copyFileSync('build/pistol53/Arm.dds',dir+'/Arm.dds');
