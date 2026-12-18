"""Short-only dialogue and measured-media gates; no model or media generation."""
import json,math,re,subprocess
from pathlib import Path
POLICY='full-length-v1'   # was short-feeling-v1 (22-40 s), which was itself a mistake - see the record below
# ---------------------------------------------------------------------------------------------------------
# 2026-12-18. THE 22-40 s RULE WAS WRONG, AND HERE IS THE PROOF, READ OFF THE LIVE CHANNEL TODAY.
#
# The old note here said: "vidIQ 2026-12-09: 66 s Shorts kept 18-27% watched. Shorts are now 22-40 s."
# That 18-27% is RETENTION PERCENT - the share of each video people watched. It is NOT views. The length was
# cut on the strength of it and nobody checked views afterwards. Views, from the channel, by length:
#
#   EVERY video this channel has that passed 200 views is about 66 SECONDS long:
#     Dec 1  "Why One Rude Comment Ruins Your Day"   1:06   277 views
#     Dec 3  "How I Rate My Panic"                   1:06   267 views
#     Nov 29 "How Honest Feedback Hurts Cooking"      1:06   236 views
#     Nov 29 "Why Your Dinner Gets Low Rating"        1:08    78 views
#     Dec 2  "How Your Friend Blames Drivers"         1:08    66 views
#
#   EVERY Short since the 22-40 s switch on Dec 11, without exception:
#     Dec 11 38s 6 views | Dec 12 36s 4 | Dec 13 37s 2 | Dec 14 35s 1 | Dec 15 24s 7 | Dec 17 21s 4 | Dec 18 36s 0
#
# Hundreds against single digits. A short video keeps a higher PERCENTAGE of a much smaller audience, and we
# optimised the percentage while the audience disappeared. Caveat kept honestly: three big numbers inside four
# days could partly be an algorithmic push rather than length alone. The pattern is still one-sided.
#
# Owner's call 2026-12-18: 40 to 60 seconds, BOTH kinds - action stories and pure-conversation stories. The
# 66-second winners above were pure conversation, which is exactly the kind the old note argued against.
# ---------------------------------------------------------------------------------------------------------
MIN_SECONDS=40.0   # 2026-12-18 owner: was 22.0. See the view counts above.
MAX_SECONDS=60.0   # 2026-12-13 owner: action Shorts run 40-60 s (talk plus silent action beats)
ACTION_SECONDS=(40.0,60.0)
# Pure-conversation stories were 60-72 words, which measured 22-40 s. At the measured 1.5-1.8 words/s they
# need 95-115 words to land in 40-60 s. Raised with the seconds, in the same edit, because a word rule that
# disagrees with the second rule fails every build at the final media check.
MIN_WORDS=95
MAX_WORDS=115
ACTION_WORDS=(45,58)   # 2026-12-13 owner: 40-60 s videos. At about 1.5 words/s this is 30-39 s of talk, plus up to six 3 s action beats
MAX_TURNS=10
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
