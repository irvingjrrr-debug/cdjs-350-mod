export CDJ850_SH_ELF=/usr/bin/sh-elf-
F=/home/user/fruitylemonade
rm -rf /tmp/ba; cp -r /mnt/project-files/src/audio/bass-apart /tmp/ba
sed -i "s#^shutil.rmtree(work)#import json; json.dump({k.lstrip('_'): v for k, v in payloadbuild.build(list(mods), 'cdj350').symbols.items()}, open(out + '.sym', 'w'))\nshutil.rmtree(work)#" /tmp/ba/build.py
cd /tmp && python3 /tmp/ba/build.py /tmp/w/fw/C350MAIN.UPD $F/cdj-850-mods $F/cdj-350-mods ${1:-0.22} ${2:-/home/user/work/fw/lv.UPD} experimental 2>&1 | grep -v "^patch_main" | cut -c1-300 | tail -8
