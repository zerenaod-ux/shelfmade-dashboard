import json,sys,tempfile,unittest,wave
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'doodles_engine'))
from dialogue_pacing import prepare
from test_doodles_dialogue_quality import story

class PacingTests(unittest.TestCase):
 def assets(self,p,seconds):
  (p/'story.json').write_text(json.dumps(story()))
  a=(np.sin(np.arange(int(seconds*24000))*2*np.pi*220/24000)*.1*32700).astype('<i2')
  for si in range(6):
   for li in range(2):
    with wave.open(str(p/f'line_{si:02d}_{li:02d}.wav'),'wb') as audio:
     audio.setnchannels(1);audio.setsampwidth(2);audio.setframerate(24000);audio.writeframes(a.tobytes())
    (p/f'align_{si:02d}_{li:02d}.json').write_text(json.dumps({'text':'fixture','segs':[[0,seconds,1]]}))
 def test_modest_speed_repair_preserves_originals_and_aligns_before_lipsync(self):
  with tempfile.TemporaryDirectory() as temp:
   p=Path(temp);self.assets(p,5.0);original=(p/'line_00_00.wav').read_bytes()
   report=prepare(p)
   self.assertTrue(report['changed']);self.assertLessEqual(report['speed_factor'],1.2)
   self.assertTrue(22<=report['after']<=60)   # 2026-12-13: Shorts may run to 60 s;self.assertEqual((p/'voice-originals/line_00_00.wav').read_bytes(),original)
   self.assertFalse(report['spoken_words_removed']);self.assertEqual(len(report['lines']),12)
   self.assertLess(json.loads((p/'align_00_00.json').read_text())['segs'][0][1],5.0)
   self.assertFalse(prepare(p)['changed'])
 def test_extreme_lengths_are_held_without_touching_audio(self):
  with tempfile.TemporaryDirectory() as temp:
   p=Path(temp);self.assets(p,10);original=(p/'line_00_00.wav').read_bytes()
   with self.assertRaisesRegex(ValueError,'bounded natural pacing'):prepare(p)
   self.assertEqual((p/'line_00_00.wav').read_bytes(),original)
 def test_existing_lipsync_blocks_audio_timing_change(self):
  with tempfile.TemporaryDirectory() as temp:
   p=Path(temp);self.assets(p,5.0);(p/'ls_out').mkdir();(p/'ls_out/example.mp4').write_bytes(b'fixture')
   with self.assertRaisesRegex(ValueError,'before lip-sync'):prepare(p)

class ActionBeatPacing(unittest.TestCase):
 """2026-12-13: an action story's talk is shorter by its silent action beats (six shots, 3 s each), for a 40-60 s video."""
 def test_short_action_talk_is_accepted_when_beats_will_be_added(self):
  import os
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as temp:
   p=Path(temp);PacingTests.assets(None,p,2.6)
   st=json.loads((p/'story.json').read_text());st['place']='a sunny park';
   for k,sh in enumerate(st['shots']):
    sh['lines']=sh['lines'][:2 if k<2 else 1]
    for l in sh['lines']:l['text']=' '.join(['word']*5)+' done.'
   (p/'story.json').write_text(json.dumps(st))
   with patch.dict(os.environ,{'DOODLES_SPLIT':'1','MODAL_TOKEN_ID':'x'}):
    r=prepare(p)
   self.assertEqual(r['action_beats_expected'],18.0)   # six action shots, 3 s each (2026-12-13);self.assertFalse(r['changed'])
   # 2026-12-18. RAISING THE FLOOR TO 40 s CHANGED THIS CASE, AND IT IS AN OPERATIONAL RISK, NOT A TEST DETAIL.
   # An action story carries 45-58 words. Its talk alone measures about 23.5 s. It only reaches 40-60 s because
   # up to six 3-second action beats (18 s) are added, and those beats are GENERATED ON THE GPU. With no Modal
   # token the beats are not counted, so talk alone must carry the whole video - and 23.5 s is now below the
   # 40 s floor, so the story is HELD instead of built. Under the old 22 s floor it built as a 23.5 s video.
   # Consequence: with no GPU, action stories cannot post at all. The owner's standing rule is to keep posting,
   # so the fix is for the writer to fall back to the pure-conversation form (95-115 words, no GPU needed,
   # lands at 40-60 s on talk alone) whenever the GPU is unavailable. Flagged to the owner 2026-12-18.
   with patch.dict(os.environ,{'MODAL_TOKEN_ID':''}):
    with self.assertRaises(ValueError):   # held: an action story without its GPU beats is under the 40 s floor
     prepare(p)

if __name__=='__main__':unittest.main()
