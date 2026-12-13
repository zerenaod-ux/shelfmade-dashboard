"""Short-only dialogue and measured-media gates; no model or media generation."""
import json,math,re,subprocess
from pathlib import Path
POLICY='short-feeling-v1'   # was complete-conversation-v1 (40-70 s); older stories in the pool are skipped, new ones are written
# vidIQ 2026-12-09 (docs/vidiq/doodles-2026-12-09.md): 66 s Shorts kept 18-27% watched. Shorts are now 22-40 s (target 25-35 s).
MIN_SECONDS=22.0
MAX_SECONDS=40.0
MIN_WORDS=60
MAX_WORDS=72
ACTION_WORDS=(35,45)   # 2026-12-13: action stories (12 short turns, 67 words) measured 44.3 s of speech (1.51 words/s), factor 1.30, held. 50-60 words and at most 10 turns fit with room for the moves.
MAX_TURNS=8   # 2026-12-13: plus up to three silent 3 s action beats, the video still fits 40 s
# 2026-12-11: 83 words measured 45.5 s of speech (1.82 words/s), factor 1.33, held 4 runs in a row. 72 words at 1.8 words/s fits the 1.20 pacing limit. Earlier note: 2026-12-10: the voice speaks about 2 words/s. 84 words measured 42.2 s (paced to 37 s, OK); 92 words needed more than the 1.20 pacing limit and was held twice, wasting the free GPU.
REACTION_SECONDS=0.9
def story_errors(story,require_review=False):
    errors=[];shots=story.get('shots',[])
    if len(shots)!=6:return ['Short needs six story beats']
    lines=[line for shot in shots for line in shot.get('lines',[])]
    if not lines:return ['Dialogue is empty']
    if any(not 1<=len(shot.get('lines',[]))<=3 for shot in shots):errors.append('Each shot needs one to three conversational turns')
    if any(not 1<=len(str(line.get('text','')).split())<=16 for line in lines):errors.append('Each turn needs one to sixteen words')
    words=sum(len(str(line.get('text','')).split()) for line in lines)
    lo,hi=ACTION_WORDS if story.get('place') else (MIN_WORDS,MAX_WORDS)   # action stories (they name a place) leave time for the moves
    if story.get('place') and len(lines)>MAX_TURNS:errors.append('Short needs at most %d turns; each turn adds pauses'%MAX_TURNS)
    if not lo<=words<=hi:errors.append('Short dialogue needs %d–%d spoken words; measured duration remains authoritative'%(lo,hi))
    final=str(lines[-1].get('text','')).strip().rstrip('"\'')
    if not final or re.search(r'(?:\.\.\.|…|—|-)$',final) or not final.endswith(('.','!')):errors.append('Final reply must be a complete sentence, not a dangling loop')
    if re.search(r'\b(to be continued|part two tomorrow|find out next time)\b',final,re.I):errors.append('Resolve this short instead of postponing its ending')
    if require_review:
        if story.get('dialogue_policy')!=POLICY:errors.append('Story predates the complete-conversation policy')
        review=story.get('dialogue_review') or {}
        if review.get('complete') is not True or review.get('natural') is not True:errors.append('Dialogue needs a completed naturalness and resolution review')
        try:
            scores=[float(review.get(k,0)) for k in ('spoken','ending')]
            if any(not math.isfinite(v) or v<7 for v in scores):errors.append('Spoken delivery and ending must score at least seven')
        except (TypeError,ValueError):errors.append('Dialogue review scores are invalid')
    return errors
def require_story(story):
    errors=story_errors(story,True)
    if errors:raise ValueError('; '.join(errors))
def require_duration(seconds,last_line_end=None):
    if not math.isfinite(seconds) or not MIN_SECONDS<=seconds<=MAX_SECONDS:
        raise ValueError('Animation Doodles short must measure %d–%d seconds; repair dialogue, never pad silence or cut speech'%(MIN_SECONDS,MAX_SECONDS))
    if last_line_end is not None and seconds-last_line_end<0.7:
        raise ValueError('Final spoken reply needs a brief reaction before the video ends')
def verify_encoded(work,total,last_line_end):
    work=Path(work)
    raw=subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(work/'short.mp4')])
    media=json.loads(raw);streams=media.get('streams',[])
    video=next((s for s in streams if s.get('codec_type')=='video'),None)
    audio=next((s for s in streams if s.get('codec_type')=='audio'),None)
    if not video or not audio:raise ValueError('Finished short must contain both audio and video')
    seconds=float(media['format']['duration']);require_duration(seconds,last_line_end)
    for track in (audio,video):
        end=float(track.get('duration',seconds))
        if end<last_line_end+0.65:raise ValueError('Encoded track ends before the final reply and reaction finish')
    if abs(seconds-total)>.12:raise ValueError('Encoded duration differs from the complete dialogue timeline')
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(work/'short.mp4'),'-f','null','-'],check=True,timeout=180)
    report={'policy':POLICY,'duration':seconds,'last_line_end':last_line_end,'reaction_seconds':seconds-last_line_end,'complete_media_decode':True,'human_listening_completed':False}
    (work/'dialogue-quality.json').write_text(json.dumps(report,indent=2))
    return report
