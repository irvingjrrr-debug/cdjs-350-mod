# A stick for stress tests: eight 60-second tracks of loud, dense sound (320 kbit/s MP3 and 24-bit FLAC), then 600 short ones, all in one playlist.
import json,sys,wave,subprocess,os,random
import numpy as np
from concurrent.futures import ThreadPoolExecutor
MEDIA='/home/user/fruitylemonade/cdj-850-emulator/scripts/media'; sys.path.insert(0,MEDIA)
import make_test_stick as stick
out='/home/user/work/big'
rng=np.random.default_rng(1); random.seed(1)
def render(track,path):
    r=44100; n=round(stick.track_length(track)*r); t=np.arange(n)/r
    if track['title'].startswith('S'):
        subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','anoisesrc=d=%.2f:a=0.05:r=44100'%(n/r),'-ac','2','-b:a','64k',path],check=True); return True
    ph=(t-track['first_downbeat'])%(60/track['bpm'])
    x=np.stack([.35*np.sin(2*np.pi*55*ph)*np.exp(-25*ph)]*2,1)+.12*rng.standard_normal((n,2))
    for f in (220,277,330,1108,4433): x+=.05*np.sin(2*np.pi*f*t)[:,None]
    x=np.clip(x,-.98,.98); w=path+'.wav'
    if 'F24' in track['title'] :
        d=np.rint(x*8388607).astype('<i4').reshape(-1,1).view('u1').reshape(-1,4)[:,:3].tobytes(); b=3
    else: d=np.rint(x*32767).astype('<i2').tobytes(); b=2
    with wave.open(w,'wb') as f: f.setparams((2,b,r,0,'NONE','x')); f.writeframes(d)
    subprocess.run(['ffmpeg','-v','error','-y','-i',w]+(['-b:a','320k'] if path.endswith('mp3') else ['-c:a','flac'])+[path],check=True); os.remove(w); return True
stick.have_ffmpeg=lambda:True; stick.render_audio=render
stick.file_name=lambda n,title:'%03d '%n+title+('.flac' if title.startswith('F') else '.mp3')
keys=['Am','Em','Bm','F#m','C#m','G#m','D#m','Bbm','Fm','Cm','Gm','Dm','C','G','D','A','E','B','F#','Db','Ab','Eb','Bb','F']
T=[dict(title='%s'%n,bpm=128,first_downbeat=.35,bars=32,key='Am',rating=3) for n in ('M320 a','M320 b','M320 c','F24 a','F24 b','F16 a','F16 b','M320 d')]
T+=[dict(title='S%03d song'%i,bpm=random.randint(800,1750)/10,first_downbeat=.3,bars=4,key=random.choice(keys),rating=random.randint(1,5)) for i in range(600)]
json.dump(dict(device_name='BIG',playlist='Big',tracks=T),open(out+'/spec.json','w'))
print(stick.main(['--spec',out+'/spec.json','--out',out+'/s','--image',out+'/big.img','--size-mb','512','--baken','/home/user/work/baken/bin/baken']))
