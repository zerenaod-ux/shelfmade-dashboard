"""Bounded pitch-preserving pacing before lip-sync; retains original voice assets."""
import json,os,shutil,subprocess,wave
from pathlib import Path

def duration(path):
 with wave.open(str(path),'rb') as audio:return audio.getnframes()/audio.getframerate()

def prepare(work):
 from render import dialogue_timeline
 from dialogue_quality import require_duration,MIN_SECONDS,MAX_SECONDS
 work=Path(work);story,timeline,total=dialogue_timeline(work)
 # 2026-12-13: an action story gets up to three silent action beats (render.ACTION_BEAT_MAX each) after this check,
 # so its talk alone may be that much shorter. Without this, 35-45 word action stories were held at 19-20 s of talk.
 from render import ACTION_BEAT_MAX
 action=bool(story.get('place') and os.environ.get('DOODLES_SPLIT','1')=='1' and os.environ.get('MODAL_TOKEN_ID'))
 from dialogue_quality import ACTION_SECONDS
 import action_make
 beats=len(action_make.pick(story))*ACTION_BEAT_MAX if action else 0.
 if action:MIN_SECONDS,MAX_SECONDS=ACTION_SECONDS   # 2026-12-13 owner: action Shorts are 40-60 s in all
 MIN_SECONDS,MAX_SECONDS=max(12.,MIN_SECONDS-beats),MAX_SECONDS-beats
 if MIN_SECONDS<=total<=MAX_SECONDS:return {'changed':False,'before':total,'after':total,'action_beats_expected':beats}
 # Natural pacing is allowed; silence padding, trimming spoken words and extreme
 # time compression are not. Larger failures go back to script/voice repair.
 target=MAX_SECONDS-3. if total>MAX_SECONDS else MIN_SECONDS+4.
 speech=sum(line['end']-line['start'] for shot in timeline for line in shot['lines'])
 overhead=total-speech;factor=speech/(target-overhead)
 if not .88<=factor<=1.20:raise ValueError('Dialogue needs script/voice repair beyond bounded natural pacing (total %.2fs, speech %.2fs, overhead %.2fs, target %.1fs, factor %.3f, allowed 0.88-1.20, words %d, lines %d)'%(total,speech,overhead,target,factor,sum(len(str(l.get('text','')).split()) for sh in story.get('shots',[]) for l in sh.get('lines',[])),sum(len(sh['lines']) for sh in timeline)))  # 2026-12-11: numbers logged; held artifacts can't be downloaded from every session
 if any(work.glob('ls_out/*.mp4')) or any(work.glob('lip_*.npz')):raise ValueError('Pacing must finish before lip-sync assets exist')
 originals=work/'voice-originals';originals.mkdir(exist_ok=True)
 changes=[]
 for si,shot in enumerate(story['shots']):
  for li,_ in enumerate(shot['lines']):
   path=work/f'line_{si:02d}_{li:02d}.wav';backup=originals/path.name
   if not backup.exists():shutil.copyfile(path,backup)
   old=duration(path);temp=path.with_suffix('.paced.wav')
   subprocess.run(['ffmpeg','-v','error','-y','-i',str(path),'-af',f'atempo={factor:.8f}','-ar','24000','-ac','1','-c:a','pcm_s16le',str(temp)],check=True,timeout=30)
   new=duration(temp)
   if not .5<new<60:raise ValueError('Paced voice length is invalid')
   temp.replace(path)
   alignment=work/f'align_{si:02d}_{li:02d}.json'
   if alignment.exists():
    saved=originals/alignment.name
    if not saved.exists():shutil.copyfile(alignment,saved)
    data=json.loads(alignment.read_text());ratio=new/old
    data['segs']=[[a*ratio,b*ratio,level] for a,b,level in data['segs']]
    alignment.write_text(json.dumps(data))
   changes.append({'file':path.name,'original_seconds':old,'paced_seconds':new})
 _,new_timeline,actual=dialogue_timeline(work);require_duration(actual+beats,new_timeline[-1]['lines'][-1]['end']+beats)
 report={'changed':True,'before':total,'after':actual,'speed_factor':factor,'method':'pitch-preserving atempo before lip-sync','originals_retained':True,'spoken_words_removed':False,'lines':changes}
 (work/'pacing-report.json').write_text(json.dumps(report,indent=2));return report
