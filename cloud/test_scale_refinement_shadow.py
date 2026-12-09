import unittest
import numpy as np
from panel_alignment import make_reference,CENTER
from scale_refinement_shadow import refine
def fixture():
    rng=np.random.default_rng(1234)
    a=rng.integers(30,225,(90,160),dtype=np.uint8).repeat(4,0).repeat(4,1).astype(float)
    for _ in range(2):
        a=(a+np.roll(a,1,0)+np.roll(a,-1,0)+np.roll(a,1,1)+np.roll(a,-1,1))/5
    return np.rint(a).astype(np.uint8)
def warp(base,x,y,z,a):
    yy,xx=np.indices(base.shape)
    angle=np.deg2rad(a)
    X=(xx-CENTER[0]-x)/z;Y=(yy-CENTER[1]-y)/z
    sx=CENTER[0]+np.cos(angle)*X+np.sin(angle)*Y
    sy=CENTER[1]-np.sin(angle)*X+np.cos(angle)*Y
    valid=(sx>=0)&(sx<639)&(sy>=0)&(sy<359)
    ix=np.floor(sx).astype(int).clip(0,638);iy=np.floor(sy).astype(int).clip(0,358)
    fx=(sx-ix).clip(0,1);fy=(sy-iy).clip(0,1)
    v=(base[iy,ix]*(1-fx)+base[iy,ix+1]*fx)*(1-fy)+(base[iy+1,ix]*(1-fx)+base[iy+1,ix+1]*fx)*fy
    return np.where(valid,np.rint(v),0).astype(np.uint8)
class RefineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=fixture();cls.ref=make_reference(cls.base.tobytes())
    def test_scale_angle_outside_existing_range(self):
        frame=warp(self.base,-76,8,1.14,4.5)
        r=refine(frame.tobytes(),self.ref,[-76,8,1.06,0])
        self.assertGreaterEqual(r['score'],.83)
        self.assertLessEqual(abs(r['params'][2]-1.14),.021)
        self.assertFalse(r['validated'])
        self.assertEqual(r['margin_scope'],'LOCAL_ONLY')
    def test_blank_and_wrong_scene_rejected(self):
        for frame in (bytes(230400),np.random.default_rng(31).integers(0,256,(360,640),dtype=np.uint8).tobytes()):
            self.assertEqual(refine(frame,self.ref,[-76,8,1.06,0])['status'],'SHADOW_GEOMETRY_UNCERTAIN')
    def test_seed_invalid(self):
        for seed in (None,[float('nan'),0,1,0],[1000,0,1,0],['bad',0,1,0]):
            self.assertEqual(refine(self.base.tobytes(),self.ref,seed)['status'],'SHADOW_GEOMETRY_UNCERTAIN')
