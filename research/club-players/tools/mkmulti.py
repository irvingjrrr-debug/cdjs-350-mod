import struct,subprocess,os,zlib,uuid
D='/home/user/emu/stick/'
S=512
def part(img):
    m=open(img,'rb').read(512); lba,n=struct.unpack('<II',m[0x1BE+8:0x1BE+16])
    f=open(img,'rb'); f.seek(lba*S); return bytearray(f.read(n*S)),m[0x1BE+4]
fat,_=part(D+'fat32.img'); ex,_=part(D+'exfat.img')
os.makedirs(D+'fwsrc',exist_ok=True); open(D+'fwsrc/README.TXT','w').write('firmware partition\n')
import sys; sys.path.insert(0,'/mnt/project-files/Installers/CDJ-350 Tester/files')
from cdj350_tester import fat32
fat32.build(D+'fwsrc',D+'fw.img',label='FIRMWARE'); fw,_=part(D+'fw.img')
def fix(p,lba,exf):
    p=bytearray(p)
    if exf:
        p[64:72]=struct.pack('<Q',lba); c=0   # partition offset, then the boot checksum
        for i in range(11*S):
            if i in(106,107,112): continue
            c=((c>>1)|((c&1)<<31))+p[i]&0xffffffff
        p[11*S:12*S]=struct.pack('<I',c)*128; p[12*S:24*S]=p[:12*S]
    else:
        p[0x1C:0x20]=struct.pack('<I',lba); p[6*S:7*S]=p[:S]
    return p
def mbr(out,parts):
    m=bytearray(S); lba=2048; body=[]
    for i,(p,t) in enumerate(parts):
        p=fix(p,lba,t==7); m[0x1BE+16*i:0x1CE+16*i]=struct.pack('<B3sB3sII',0,b'\xfe\xff\xff',t,b'\xfe\xff\xff',lba,len(p)//S); body.append((lba,p)); lba+=(len(p)//S+2047)//2048*2048
    m[510:]=b'\x55\xaa'
    with open(out,'wb') as f:
        f.write(m)
        for l,p in body: f.seek(l*S); f.write(p)
        f.truncate(lba*S)
def gpt(out,p):
    p=fix(p,2048,False); n=2048+len(p)//S+2048
    m=bytearray(S); m[0x1BE:0x1CE]=struct.pack('<B3sB3sII',0,b'\0\2\0',0xEE,b'\xff'*3,1,n-1); m[510:]=b'\x55\xaa'
    e=uuid.UUID('EBD0A0A2-B9E5-4433-87C0-68B6B72699C7').bytes_le+uuid.uuid4().bytes_le+struct.pack('<QQQ',2048,2047+len(p)//S,0)+'MUSIC'.encode('utf-16le').ljust(72,b'\0'); e=e.ljust(128*128,b'\0')
    g=uuid.uuid4().bytes_le
    def h(a,b,t):
        x=b'EFI PART'+struct.pack('<IIIIQQQQ',0x10000,92,0,0,a,b,34,n-34)+g+struct.pack('<QIII',t,128,128,zlib.crc32(e))
        return (x[:16]+struct.pack('<I',zlib.crc32(x))+x[20:]).ljust(S,b'\0')
    with open(out,'wb') as f:
        f.write(m); f.write(h(1,n-1,2)); f.write(e); f.seek(2048*S); f.write(p); f.seek((n-33)*S); f.write(e); f.write(h(n-1,1,n-33))
mbr(D+'fw-ex-fat.img',[(fw,0xC),(ex,7),(fat,0xC)]); gpt(D+'gpt-fat32.img',fat)
