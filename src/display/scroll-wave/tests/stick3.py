# five tracks: synthetic, ABBA, Crazy Gang, Let's Dance passages, and the synthetic one 14 dB quieter
import json,os,subprocess,sys,wave
src=open('/mnt/project-files/src/display/wave-view/tests/stick.py').read()
C='/mnt/project-files/research/listening-test/clips/stretch_'
real={'ABBA':'abba','GANG':'crazy-gang','DANCE':'bowie-lets-dance'}
grid={'ABBA':(139.67,.650),'GANG':(120.19,.255),'DANCE':(120.19,.836)}
a="stick.have_ffmpeg = lambda: True\nstick.render_audio = render\n"
assert a in src
src=src.replace(a,'''stick.have_ffmpeg = lambda: True
def render2(track,path):
    k=track['title']
    if k in real:
        subprocess.run(['ffmpeg','-v','error','-y','-t','27','-i',C+real[k]+'.mp3','-ar','44100','-b:a','320k','-map_metadata','-1','-id3v2_version','0',path],check=True); return True
    render(track,path)
    if k=='QUIET':
        subprocess.run(['ffmpeg','-v','error','-y','-i',path,'-af','volume=-14dB','-b:a','320k',path+'.x.mp3'],check=True); os.replace(path+'.x.mp3',path)
    return True
stick.render_audio = render2
SPEC['tracks']=[SPEC['tracks'][0]]+[{'title':k,'bpm':b,'first_downbeat':f,'bars':12,'key':'Am'} for k,(b,f) in [('GANG',grid['GANG'])]]+[{'title':'QUIET','bpm':128.0,'first_downbeat':.5,'bars':32,'key':'Am'}]
PHRASES={0:PHRASES[0]}
''').replace("which = 0 if 'One' in title else 1 if 'Two' in title else 2","which = 0 if 'One' in title else 2")
exec(compile(src,'stick','exec'))
