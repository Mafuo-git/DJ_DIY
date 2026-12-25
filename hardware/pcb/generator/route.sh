#!/bin/sh
# Autoroute one board with Freerouting 1.9.0 (needs Java and xvfb-run). $1 = board, $2 = freerouting jar
set -e
cd "$(dirname "$0")"
/usr/bin/python3 make_pcb.py place "$1"
cd build && rm -f "$1.ses"
timeout 100 xvfb-run -a java -jar "$2" -de "$1.dsn" -do "$1.ses" -mp 40 -mt 0 > "$1.log" 2>&1
cd .. && /usr/bin/python3 make_pcb.py finish "$1"
grep -E '^\[' "build/$1_drc.txt" | grep -v lib_footprint | sort | uniq -c
