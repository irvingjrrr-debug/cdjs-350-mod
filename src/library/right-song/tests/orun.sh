cd /root/w/t; PY=/root/w/ws/cdj-850-emulator/.venv/bin/python; v=$1
o(){ SYMS=../fw/v$v.sym UPD=../fw/v$v.UPD timeout 110 $PY order.py "$@" > o-$v-$n.log 2>&1 </dev/null & n=$((n+1)); }
n=0; o sort:0 pick:1 sort:1 sort:0; o sort:1 sort:2 pick:0 next; o filter:0 filter:1 next prev; o sortnext next sort:0 prev; wait; cat o-$v-*.log
