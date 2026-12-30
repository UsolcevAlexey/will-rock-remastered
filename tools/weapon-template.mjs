import assert from 'node:assert/strict';
// A section points to its absolute end in the file, including animation
// records after the model. Containers may have a four-byte count prefix.
const prefix = new Map([
  ...[740,240,263,753].map(id=>[id,0]),
  ...[341,262,243,265,260,267,750,744,745,742,761].map(id=>[id,4])
]);
function parse(b,start=0,limit=b.length,parentId=0) {
  const id=b.readUInt16LE(start), end=b.readUInt32LE(start+2);
  assert(end<=limit && end>=start+6);
  const children=[];
  let p=start+6;
  // Pickup LOD ranges on a node are raw records, unlike material groups.
  if(prefix.has(id) && !(parentId===240 && id===260)) {
    p+=prefix.get(id);
    for(let i=p;i<end;) {
      const c=parse(b,i,end,id);
      children.push(c);
      i=c.end;
    }
  } else p=end;
  return {id,end,bytes:Buffer.from(b.subarray(start+6,p)),children};
}
const child=(n,id)=>n.children.find(c=>c.id===id);
const count=n=>n.bytes.readUInt32LE(0);
export function readTemplate(tpl,expectedNodes=88) {
  const tree=parse(tpl);
  const nodes=new Map();
  function collect(n,parent) {
    const name=child(n,244).bytes.toString('latin1').split('\0')[0];
    nodes.set(name,{n,parent});
    for(const c of n.children) if(c.id===240) collect(c,name);
  }
  collect(child(tree,240));
  if(expectedNodes) assert.equal(nodes.size,expectedNodes);
  function serialize(root) {
    const pieces=[];
    let cursor=0;
    function emit({id,bytes,children}) {
      const header=Buffer.alloc(6);
      header.writeUInt16LE(id);
      pieces.push(header,bytes);
      cursor+=6+bytes.length;
      children.forEach(emit);
      header.writeUInt32LE(cursor,2);
    }
    emit(root);
    return Buffer.concat(pieces);
  }
  assert.deepEqual(serialize(tree),tpl);

  return {tree,nodes,child,count,serialize,parse};
}
