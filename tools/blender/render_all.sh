#!/bin/bash
for n in idle fire1 fire2 fire3 rl_half rl_tilt rl_out1 rl_out2 rl_empty rl_in1 rl_in2 rl_in3 rl_rack rl_back; do
  "$(dirname "$0")"/run_frame.sh $n
done
echo ALLDONE
