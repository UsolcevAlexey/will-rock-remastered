import assert from 'node:assert/strict';
export function readTracks({tree,nodes,child,count},frames,indices,firstKey=0){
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
          if(key==='visible' && data.length===2 && data[0]===0){
            // Some models have a single visibility key for the full timeline.
            bone.visible=Array.from({length:frames},()=>[data[1]]);
            continue;
          }
          assert.equal(data.length,(width+1)*frames);
          bone[key]=Array.from({length:frames},(_,i)=>{
            const k=i*(width+1);
            assert.equal(data[k],i+firstKey);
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
    return {name:n.bytes.toString('ascii',0,end),start:start-firstKey,stop:stop-firstKey,ms};
  });
  const skin=child(tree,750).children;
  const arms=indices.map(j=>{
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
  return {bones,arms,clips};
}
