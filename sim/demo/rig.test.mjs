// SPDX-License-Identifier: Apache-2.0
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { Vector3 } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { bindSilex } from './rig.mjs';
const bytes=await readFile(new URL('../silex.glb',import.meta.url));
const load=()=>new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
for (const duplicate of [false,true]) {
  test('rendered feet step and the water level changes'+(duplicate?' with a same-name scene':''), async()=>{
    const gltf=await load();
    if(duplicate){
      gltf.scene.name='SILEX';
      gltf.scene.children[0].name='SILEX_1';
    }
    const rig=bindSilex(gltf);
    assert.notEqual(rig.root,gltf.scene);
    const frames=[];
    for(let i=0;i<=48;i++) {
      rig.pose(i*.36/48,2-i/48);
      gltf.scene.updateMatrixWorld(true);
      const feet=['FL','FR','RL','RR'].map(key=>rig.root.getObjectByName(key+'_calf_foot').getWorldPosition(new Vector3()));
      frames.push(feet);
      assert.ok(Math.abs(rig.water.scale.y-(1-i/96))<1e-7);
    }
    for(let j=0;j<4;j++){
      const axis=k=>frames.map(feet=>feet[j][k]);
      const range=k=>Math.max(...axis(k))-Math.min(...axis(k));
      assert.ok(range('x')>.17);
      assert.ok(range('y')>.035);
      assert.ok(frames[0][j].distanceTo(frames.at(-1)[j])<1e-5);
      assert.ok(Math.abs(frames[12][j].y-frames[36][j].y)>.035);
    }
    for(const feet of frames){
      assert.ok(Math.abs(feet[0].y-feet[3].y)<1e-5);
      assert.ok(Math.abs(feet[1].y-feet[2].y)<1e-5);
    }
    rig.pose(.1,0,true);
    assert.equal(rig.water.visible,false);
    rig.pose(.3,2);
    assert.equal(rig.water.scale.y,1);
  });
}
