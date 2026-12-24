#!/bin/bash
# run_frame.sh NAME [low]
python3 $(dirname "$0")/frames.py $1 $2 > /tmp/hdg/$1.json && python3 $(dirname "$0")/hdgun.py /tmp/hdg/$1.json 2>&1 | grep -E "Error|rror|PREVIEW_OK|MUZZLE" | tr '\n' ' '; echo " [$1]"
