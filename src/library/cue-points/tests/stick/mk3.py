import sys,wave,subprocess,os
import numpy as np
sys.path.insert(0,'/root/cues/cdj-850-emulator/scripts/media')
import make_test_stick as stick
# every bar has its own tone so the place can be heard: bar n -> 200+10n Hz during beat 2..4, click on each beat
def render(track,path):
    r=44100; t=np.arange(round(stick.track_length(track)*r))/r; b=60/track['bpm']
    u=t-track['first_downbeat']; ph=u%b; n=np.floor(u/b); bar=np.floor(n/4)
    s=0.5*np.sin(2*np.pi*1500*ph)*np.exp(-60*ph)+0.25*np.sin(2*np.pi*(200+10*bar)*t)*(u>=0)
    s=np.rint(s*32767).astype('<i2'); w=path+'.tmp.wav'
    with wave.open(w,'wb') as f: f.setparams((2,2,r,0,'NONE','x')); f.writeframes(np.repeat(s,2).tobytes())
    subprocess.run(['ffmpeg','-v','error','-y','-i',w]+(['-q:a','3'] if 'Vbr' in path else ['-b:a','320k'] if path.endswith('mp3') else [])+[path],check=True); os.remove(w); return True
import re
_doc=stick.collection_xml.document
def doc(*a,**k):
    x=_doc(*a,**k); L=x.split('<TRACK '); names=iter(['Warm up','Vocal in','Intro','Drop \u2605 1','Break with long name'])
    for i,t in enumerate(L):
        if 'Name="Bongo Three"' in t: L[i]=re.sub(r'(<POSITION_MARK [^>]*?Name=")[^"]*',lambda q:q.group(1)+next(names),t)
    return '<TRACK '.join(L)
stick.collection_xml.document=doc
stick.audio_expr=lambda t:'0.5*sin(2*PI*(300*t+5*t*t))'
stick.have_ffmpeg=lambda:True; stick.render_audio=render
stick.file_name=lambda n,title: title+('.mp3' if title[0] in 'ABV' else '.wav')
print(stick.main(['--spec','/root/work/st/spec3.json','--out','/root/work/st/s3','--image','/root/work/st/fat3.img','--size-mb','192','--baken','/root/work/baken/bin/baken']))
