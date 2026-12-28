import unittest
from unittest.mock import patch
import cv2
import numpy as np
from segment_direct_fullframe import locate_direct


def display():
    p=np.full((110,160,3),65,np.uint8)
    cv2.rectangle(p,(1,1),(158,108),(205,205,205),2)
    # Synthetic sign and two bright LED lanes, not a real patient/lab image.
    for (x0,y0,x1,y1) in [(46,29,59,36),(69,14,90,51),(97,15,114,51)]:
        cv2.rectangle(p,(x0-2,y0-2),(x1+2,y1+2),(55,70,220),-1)
        cv2.rectangle(p,(x0,y0),(x1,y1),(215,225,255),-1)
    return p


def frame_at(x,y):
    a=np.full((360,640,3),140,np.uint8)
    # Use a 1:1 panel, then relocate it in the frame.
    a[y:y+110,x:x+160]=display()
    return a


class DirectFullFrameTest(unittest.TestCase):
    def test_position_not_camera_roi(self):
        for x,y in ((20,20),(410,185),(235,115)):
            a=frame_at(x,y)
            found=locate_direct(a)
            self.assertIsNotNone(found,(x,y))
            b=found[1]
            self.assertLess(abs(b[0]-x),5)
            self.assertLess(abs(b[1]-y),5)

    def test_unsigned_distractor_rejected(self):
        a=frame_at(100,90)
        a[90+14:90+60,100+28:100+64]=65
        self.assertIsNone(locate_direct(a))

    def test_multiple_sign_panels_rejected(self):
        a=frame_at(20,20)
        a[200:310,440:600]=display()
        self.assertIsNone(locate_direct(a))

    @patch("segment_reflected.reflected_votes", return_value=None)
    @patch("segment_reader.read_panel",return_value=(None,)*4)
    @patch("segment_direct_fullframe.direct_votes")
    def test_direct_route_requires_all_four(self, votes, old, reflected):
        from segment_shadow import choose
        a=frame_at(100,90)
        votes.return_value=("81",)*4
        self.assertEqual(choose(a,None,[object(),object()]),("direct",("81",)*4,"81"))
        votes.return_value=("81","81","81","61")
        self.assertEqual(choose(a,None,[object(),object()])[2],None)

    @patch("segment_reader.infer",return_value="81")
    def test_fixed_model_preprocessing_returns_four_votes(self, infer):
        from segment_direct_fullframe import direct_votes
        a=frame_at(100,90)
        r=locate_direct(a)
        self.assertIsNotNone(r)
        self.assertEqual(direct_votes(r[0],[object(),object()]),("81",)*4)
        self.assertEqual(infer.call_count,4)

    def test_no_display_rejected(self):
        self.assertIsNone(locate_direct(np.zeros((360,640,3),np.uint8)))

    def test_malformed_geometry_rejected(self):
        self.assertIsNone(locate_direct(np.zeros((200,200,3),np.uint8)))


if __name__=="__main__":
    unittest.main()
