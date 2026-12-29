import {decode} from './texture-bc1.mjs';
// Only the observed local outdoor scene layout. No game data in the repository.
import {readFileSync,writeFileSync,readdirSync,mkdirSync} from 'node:fs';
import {basename,join} from 'node:path';
import assert from 'node:assert/strict';

const game='build/wrtest/dg', dir='build/level57';
mkdirSync(dir,{recursive:true});
const b=readFileSync(join(game,'scenes/lev_1_1_outdoor.lg'));
const u=i=>b.readUInt32LE(i), short=i=>b.readUInt16LE(i);
const str=i=>b.toString('latin1',i,b.indexOf(0,i));
const floats=(i,n)=>Array.from({length:n},(_,j)=>b.readFloatLE(i+4*j));
function records(start,end,id){
  const result=[];
  for(let p=start;p<end;p=u(p+2)){
    assert(u(p+2)>=p+6 && u(p+2)<=end);
    if(short(p)===id) result.push(p);
  }
  return result;
}
const sub=(p,id,skip=0)=>records(p+6+skip,u(p+2),id);
const one=(p,id)=>sub(p,id)[0];
function vectors(p,n){
  assert.equal(u(p+2),p+10+4*n*u(p+6));
  return Array.from({length:u(p+6)},(_,i)=>floats(p+10+i*n*4,n));
}

const textures=sub(0,342,4).map(p=>str(p+6));
const start=sub(records(0,b.length,440)[0],441,4).find(p=>str(p+10)==='start_pos');
const matrix=floats(u(start+2)-64,16);
const parts=[],used=new Set();
function visit(node){
  const m=one(node,249);
  if(m) assert.deepEqual(floats(m+6,16),[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);
  for(const child of sub(node,240)) visit(child);
  if(!one(node,241)) return;
  const name=str(one(node,244)+6), vertices=vectors(one(node,241),3);
  const group=one(node,263), uv=vectors(sub(one(group,243),259,4)[0],2);
  if(!uv.length) return;
  const tris=sub(one(node,262),255,4);
  const ranges=one(group,260);
  const faces=[];
  for(const p of sub(ranges,261,4)){
    const layers=u(p+2);
    assert.equal(short(layers),267);
    const tex=sub(layers,266,4)[0];
    const material=textures[u(tex+6)];
    assert(material && b[tex+18]===0);
    used.add(material);
    for(const tri of tris.slice(u(p+6),u(p+6)+u(p+10))){
      const mapping=u(tri+2);
      assert.equal(short(mapping),256);
      const corners=[0,1,2].map(j=>{
        const v=short(tri+6+j*2),t=short(mapping+10+j*2);
        assert(v<vertices.length && t<uv.length);
        return [v,t];
      });
      faces.push({material,corners});
    }
  }
  assert.equal(faces.length,tris.length);
  parts.push({name,vertices,uv,faces});
}
visit(records(0,b.length,240)[0]);
console.log(matrix,parts.length,used.size,parts.reduce((s,p)=>s+p.faces.length,0));
writeFileSync(join(dir,'scene.json'),JSON.stringify({matrix,parts}));

// Decode only mip zero from opaque BC1 PCT files.
const root=join(game,'textures'), paths=readdirSync(root,{recursive:true});
for(const name of used){
  const path=paths.find(x=>basename(x).toLowerCase()===name.toLowerCase()+'.pct');
  const src=readFileSync(join(root,path));
  if(name==="nebo_gorytile") continue;
  const bmp=decode(src);
  writeFileSync(join(dir,'T_'+name+'.bmp'),bmp);
}
