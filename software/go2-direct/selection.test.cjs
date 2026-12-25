const test = require('node:test')
const assert = require('node:assert/strict')
const {chooseGo2} = require('./selection.cjs')
const a = {sn:'B42DTEST0001A1B2'}, b = {sn:'B42DTEST0002C3D4'}
test('only the matching paired unit can be selected', () => {
  assert.equal(chooseGo2([a,b], 'c3d4'), b)
  assert.equal(chooseGo2([a], 'A1B2'), a)
})
test('reject missing, wrong family, malformed and ambiguous matches', () => {
  for (const items of [null, [], [a], [null,{}], [{sn:'OTHER0000000C3D4'}],
    [{sn:'B42DC3D4'}], [b, {sn:'B42DTEST0003C3D4'}]]) {
    assert.equal(chooseGo2(items,'C3D4'), null)
  }
  for (const s of ['','3D4','C.D4','0000C3D4']) assert.equal(chooseGo2([b],s),null)
})
