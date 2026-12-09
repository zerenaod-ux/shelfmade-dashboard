import sys,unittest
from pathlib import Path
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'doodles_engine'))
import eyes,eye_audit,performance as perf

def face(second=True,drop=0):
 """A large cartoon face with white eyes, brown irises and dark upper lashes."""
 a=np.full((420,520,3),(232,178,146),'uint8')
 for i,x in enumerate((180,320)):
  if i and not second:continue
  y=200+(drop if i else 0)
  cv2.ellipse(a,(x,y),(40,26),0,0,360,(247,245,242),-1,cv2.LINE_AA);cv2.circle(a,(x,y),19,(96,60,40),-1,cv2.LINE_AA);cv2.circle(a,(x,y),10,(22,16,14),-1,cv2.LINE_AA)
  cv2.ellipse(a,(x,y),(41,27),0,185,355,(40,24,22),4,cv2.LINE_AA)
 return a,{'x':90.,'y':60.,'w':340.,'h':320.,'eyes':((180.,200.),(320.,200.))}

class Eyes(unittest.TestCase):
 def test_both_eyes_are_measured_and_a_blink_stays_on_the_eyes(self):
  a,f=face();g=eyes.geom(a,f);self.assertTrue(all(e['fit'] for e in g))
  b=eyes.apply(a.copy(),g,1.);d=np.abs(b.astype(int)-a).max(2);self.assertGreater((d[180:220,160:200]>25).mean(),.5);self.assertGreater((d[180:220,300:340]>25).mean(),.5)
  self.assertEqual(int(d[:,240:262].max()),0)                       # the bridge of the nose is never painted
  self.assertEqual(int(d[:120].max()),0);self.assertEqual(int(d[260:].max()),0)
 def test_open_eyes_are_exactly_the_drawing(self):
  a,f=face();self.assertEqual(int(np.abs(eyes.apply(a.copy(),eyes.geom(a,f),0.).astype(int)-a).max()),0)
 def test_if_one_eye_cannot_be_read_neither_is_touched(self):
  for kw in ({'second':False},{'drop':60}):
   a,f=face(**kw);g=eyes.geom(a,f);self.assertTrue(all(e['fit'] is None for e in g));self.assertEqual(int(np.abs(eyes.apply(a.copy(),g,1.).astype(int)-a).max()),0)
 def test_expressions_never_stretch_the_eye(self):
  a,f=face();R=perf.rig(a,f,'leo') if False else None
  yy,xx=np.mgrid[0:420,0:520].astype('float32');R={'box':(0,0,520,420),'alpha':np.ones((420,520),'float32'),'X':xx,'Y':yy,'xx':xx,'yy':yy,'cx':250.,'cy':220.,'w':340.,'h':320.,'eyes':[(180.,200.),(320.,200.)],'d':140.,'who':'mia'}
  out=perf.apply(a,R,{'brow':1.,'inner':.6,'eye':.3,'tilt':0.,'nod':0.,'shrug':0.});self.assertLess(int(np.abs(out[176:230].astype(int)-a[176:230]).max()),3)

class Gate(unittest.TestCase):
 def run_gate(self,reports,render=lambda safe:True):
  seen=[]
  def r(safe):seen.append(safe);return render(safe)
  q=list(reports)
  def c(work):
   x=q.pop(0)
   if isinstance(x,Exception):raise x
   return x
  return eye_audit.gate('w',r,lambda *a:None,c),seen
 def rep(self,ok,mouth=()):return {'pass':ok,'errors':[] if ok else ['shot 1 mia: eyes do not keep their shape'],'mouth_errors':list(mouth)}
 def test_good_short_is_rendered_once(self):self.assertEqual(self.run_gate([self.rep(True)]),('',[False]))
 def test_unstable_eyes_get_one_safe_redo(self):self.assertEqual(self.run_gate([self.rep(False),self.rep(True)]),('',[False,True]))
 def test_still_unstable_is_held(self):
  why,seen=self.run_gate([self.rep(False),self.rep(False)]);self.assertIn('unstable eyes',why);self.assertEqual(seen,[False,True])
 def test_bad_mouths_are_held_without_another_render(self):
  why,seen=self.run_gate([self.rep(True,['mia: mouth drawn open in 6 of 6 shots'])]);self.assertIn('mouth',why);self.assertEqual(seen,[False])
 def test_render_failure_is_reported(self):self.assertEqual(self.run_gate([],render=lambda s:False)[0],'render failed')
 def test_mouth_rule_needs_half_the_shots(self):
  f=['shot %d mia'%i for i in range(1,7)];self.assertTrue(eye_audit.mouth_failures(f,6));self.assertFalse(eye_audit.mouth_failures(f[:2],6))

class Track(unittest.TestCase):
 def crops(self,change):
  a,f=face();base=eye_audit._crop(a,np.array([250.,200.]),0.,140.);out=[]
  for k in range(45):
   b=change(a.copy(),k);out.append(eye_audit._crop(b,np.array([250.,200.]),0.,140.))
  return out
 def test_short_blink_passes_but_a_line_over_the_nose_fails(self):
  a,f=face();g=eyes.geom(a,f);self.assertEqual(eye_audit.track(self.crops(lambda b,k:eyes.apply(b,g,1. if 20<=k<23 else 0.)),15)['problems'],[])
  def bad(b,k):
   if 20<=k<23:cv2.line(b,(150,215),(300,200),(40,25,25),7)
   return b
  self.assertTrue(eye_audit.track(self.crops(bad),15)['problems'])
 def test_sliding_eyes_fail(self):
  def slide(b,k):   # what the old glance did: the picture inside the opening moves, the lids do not
   if k>15:
    for x in (180,320):
     m=np.zeros(b.shape[:2],'uint8');cv2.ellipse(m,(x,200),(37,23),0,0,360,1,-1);q=np.roll(b,11,axis=1);b[m>0]=q[m>0]
   return b
  self.assertTrue(eye_audit.track(self.crops(slide),15)['problems'])
if __name__=='__main__':unittest.main()
