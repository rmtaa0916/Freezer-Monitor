import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {createFloorFinish,FLOOR_FINISH as f} from '../src/model/room-floor-finish.mjs';
test('floor finish is deterministic, dielectric, mipmapped, shared and disposable',()=>{
 const a=createFloorFinish(),b=createFloorFinish(),d=a.bumpMap;
 assert.equal(a.roughnessMap,d);assert.equal(a.metalness,0);
 assert.equal(d.image.width,f.tileResolution);assert.deepEqual(d.repeat.toArray(),f.repeat);
 assert.deepEqual(d.image.data,b.bumpMap.image.data);
 assert.equal(d.minFilter,T.LinearMipmapLinearFilter);assert.equal(d.generateMipmaps,true);
 assert.equal(d.colorSpace,T.NoColorSpace);
 let disposed=0;d.addEventListener('dispose',()=>disposed++);a.dispose();assert.equal(disposed,1);b.dispose();
});
