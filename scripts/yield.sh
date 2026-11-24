#!/bin/bash
# Yield to other users: watch this machine's memory while our parse run (process group PG) is alive.
# Memory tight (MemAvailable < LOW_GB, or swap grew by > SWAP_GB since start): stop the whole run (SIGSTOP)
# and kill our largest ACE in it, so its memory is freed (pydelphin records that item as a crash, which a
# later tier retries). Resume (SIGCONT) once MemAvailable >= HIGH_GB for 5 checks in a row (2.5 min).
PG=$1; LOG=$2; LOW=${LOW_GB:-40}; HIGH=${HIGH_GB:-80}; SWAP=${SWAP_GB:-4}
gb() { awk -v k="$1" '$1==k":"{print int($2/1048576)}' /proc/meminfo; }
swap0=$(( $(gb SwapTotal) - $(gb SwapFree) )); state=run; ok=0
echo "$(date -Is) watching pgid $PG: low ${LOW}G high ${HIGH}G swap +${SWAP}G (start ${swap0}G)" >> "$LOG"
# Runs in its own session (setsid), so it is not stopped by its own SIGSTOP; ends with the run leader.
while kill -0 "$PG" 2>/dev/null; do
  avail=$(gb MemAvailable); swap=$(( $(gb SwapTotal) - $(gb SwapFree) ))
  if [ "$state" = run ] && { [ "$avail" -lt "$LOW" ] || [ "$swap" -gt $((swap0 + SWAP)) ]; }; then
    kill -STOP -- -"$PG"; state=paused; ok=0
    big=$(ps -eo pid=,pgid=,rss=,comm= | awk -v g="$PG" '$2==g && $4=="ace"{print $3, $1}' | sort -rn | head -1 | cut -d" " -f2)
    [ -n "$big" ] && kill -KILL "$big"
    echo "$(date -Is) PAUSE avail=${avail}G swap=${swap}G killed ace ${big:-none}" >> "$LOG"
  elif [ "$state" = paused ]; then
    if [ "$avail" -ge "$HIGH" ] && [ "$swap" -le $((swap0 + SWAP)) ]; then ok=$((ok+1)); else ok=0; fi
    if [ "$ok" -ge 5 ]; then kill -CONT -- -"$PG"; state=run; echo "$(date -Is) RESUME avail=${avail}G swap=${swap}G" >> "$LOG"; fi
  fi
  sleep 30
done
echo "$(date -Is) run ended" >> "$LOG"
