import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

test('sidearm GLB has self-contained geometry and animation anchors', () => {
  const b = readFileSync(new URL('../assets-src/sidearm/sidearm.glb', import.meta.url));
  assert.equal(b.toString('ascii', 0, 4), 'glTF');
  assert.equal(b.readUInt32LE(4), 2);
  assert.equal(b.readUInt32LE(8), b.length);
  const end = 20 + b.readUInt32LE(12);
  const data = JSON.parse(b.toString('utf8', 20, end));
  assert.equal(data.buffers.length, 1);
  assert.equal(data.buffers[0].uri, undefined);
  assert.equal(end + 8 + data.buffers[0].byteLength, b.length);
  const node = name => data.nodes.find(n => n.name === name);
  for (const name of ['Frame','Slide','Magazine']) {
    assert.ok(node(name).children.some(i => data.nodes[i].mesh !== undefined));
  }
  for (const [part, marker] of [['Frame','tip'],['Slide','shell_source']]) {
    assert.ok(node(part).children.some(i => data.nodes[i].name === marker));
  }
  let triangles = 0;
  for (const mesh of data.meshes) for (const primitive of mesh.primitives) {
    const attr = primitive.attributes;
    const pos = data.accessors[attr.POSITION];
    assert.equal(pos.count, data.accessors[attr.NORMAL].count);
    assert.ok([...pos.min,...pos.max].every(Number.isFinite));
    const count = primitive.indices === undefined ? pos.count : data.accessors[primitive.indices].count;
    assert.equal(count % 3, 0);
    triangles += count / 3;
  }
  assert.ok(triangles > 0);
  console.log(triangles, 'triangles');
});
