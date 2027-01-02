// SPDX-License-Identifier: Apache-2.0
import { AnimationClip, AnimationMixer } from 'three';

// GLTFLoader can rename duplicate nodes. A scene wrapper can be called SILEX too.
export function bindSilex(gltf) {
  const root = gltf.scene.children.find(
    (child) => Number.isFinite(child.userData.strideM) && Number.isFinite(child.userData.tankL),
  );
  if (!root || !(root.userData.strideM > 0 && root.userData.tankL > 0))
    throw new Error('SILEX requires strideM and tankL on its robot node');
  const { strideM, tankL } = root.userData;
  const water = root.getObjectByName('Water');
  const nozzle = root.getObjectByName('Nozzle');
  const clip = AnimationClip.findByName(gltf.animations, 'Walk');
  if (!water || !nozzle || !clip?.duration) throw new Error('Incomplete SILEX model');
  const mixer = new AnimationMixer(root);
  const action = mixer.clipAction(clip).play();
  function pose(metres, litres, standing = false) {
    if (!Number.isFinite(metres) || !Number.isFinite(litres)) throw new TypeError('Invalid frame');
    action.enabled = !standing;
    mixer.setTime(((metres / strideM) % 1) * clip.duration);
    setWater(litres);
  }
  function setWater(litres) {
    water.visible = litres > 0.003;
    water.scale.y = Math.max(0.001, litres / tankL);
  }
  return { root, water, nozzle, pose, setWater };
}
