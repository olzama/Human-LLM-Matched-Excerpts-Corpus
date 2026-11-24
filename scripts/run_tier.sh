#!/bin/bash
# One parsing tier at low priority (nice 19, idle I/O) with the yield.sh memory watchdog. Env: SRC DST WORKERS TIMEOUT MB [RETRY=1] NAME.
# Copy next to env.sh, yield.sh and scripts/ on the parsing machine. Start via: setsid nohup ./run_tier.sh > logs/$NAME.log 2>&1 &  (this script's PID is the process group;
# yield.sh is started alongside to pause the run when other users need the memory). Restartable.
cd "$(dirname "$0")" && . ./env.sh
PY=$(command -v python3 || command -v python)
setsid ./yield.sh $$ logs/$NAME.yield.log < /dev/null > /dev/null 2>&1 &
exec nice -n 19 ionice -c 3 $PY scripts/parse_tiered.py run ${RETRY:+--retry} --src $SRC --dst $DST \
  --workers $WORKERS --timeout $TIMEOUT --chart-mb $MB --unpack-mb $MB --oom-first --flush 10 --log-sentences
