import json, sys, wave, subprocess, os
import numpy as np
MEDIA="/home/user/fruitylemonade/cdj-850-emulator/scripts/media"
sys.path.insert(0, MEDIA)
import make_test_stick as stick
out="/home/user/work/sticks"
def render(track, path):
    r=44100; t=np.arange(round(stick.track_length(track)*r))/r
    ph=(t-track['first_downbeat'])%(60/track['bpm'])
    n=np.floor((t-track['first_downbeat'])/(60/track['bpm']))
    sig=0.6*np.sin(2*np.pi*55*ph)*np.exp(-25*ph)
    sig+=0.25*np.sin(2*np.pi*(1500)*ph)*np.exp(-60*ph)*((n%4)==0)
    s=np.rint(sig*32767).astype('<i2')
    w=path if path.endswith('.wav') else path+'.tmp.wav'
    with wave.open(w,'wb') as f:
        f.setparams((2,2,r,0,'NONE','x')); f.writeframes(np.repeat(s,2).tobytes())
    if w!=path:
        subprocess.run(['ffmpeg','-v','error','-y','-i',w,path],check=True); os.remove(w)
    return True
stick.have_ffmpeg=lambda:True; stick.render_audio=render
stick.file_name=lambda n,title: title+('.flac' if title.startswith('F') else '.wav')
os.makedirs(out,exist_ok=True)
T=[('Aria',128,.35,64,'Am',4),('Bongo Night',174,.5,48,'Fm',2),('Cold Water Music',100,.5,24,'C',5),('Echo',140,.4,48,'Em',3),('Dub',121.6,.4,48,'F#m',3),('Gold',96,.4,24,'Dm',1)]
spec={"device_name":"LAB","playlist":"Lab","tracks":[dict(title=a,bpm=b,first_downbeat=c,bars=d,key=e,rating=g) for a,b,c,d,e,g in T]}
json.dump(spec,open(out+'/spec.json','w'))
rc=stick.main(['--spec',out+'/spec.json','--out',out+'/s','--image',out+'/fat.img','--size-mb','128','--baken','/home/user/work/baken/bin/baken'])
print(rc)
