#!/bin/bash
# Launch the four main batches on Kaggle, at most two at a time, and download each when it ends. Safe to rerun:
# a batch that already exists on Kaggle is never launched again. Usage: run_batches.sh <kaggle-username>
cd "$(dirname "$0")/.."; U=$1
st() { kaggle kernels status "$U/mle-main-$1" 2>&1; }
for i in $(seq 1 3000); do
  busy=0; done=0; next=""
  for b in 0 1 2 3; do
    s=$(st $b)
    case "$s" in
      *RUNNING*|*QUEUED*) busy=$((busy+1));;
      *COMPLETE*|*ERROR*|*CANCEL*) done=$((done+1)); d=logs/raw/main$b
        if [ ! -e $d/.done ]; then mkdir -p $d; kaggle kernels output "$U/mle-main-$b" -p $d >/dev/null 2>&1; [ -n "$(find $d -name dry_run.jsonl)" ] && touch $d/.done; echo "$(date +%H:%M) batch $b: $s"; fi;;
      *404*|*"not found"*|*403*|*ermission*) [ -z "$next" ] && next=$b;;                 # not created yet
      *) echo "$(date +%H:%M) batch $b: unclear status, waiting: ${s:0:150}"; busy=9;;
    esac
  done
  [ $done = 4 ] && { echo "ALL FOUR BATCHES ENDED"; exit 0; }
  if [ -n "$next" ] && [ $busy -lt 2 ]; then echo "$(date +%H:%M) launching batch $next"; kaggle kernels push -p kaggle/build/mle-main-$next -t 36000 2>&1; sleep 60; [ "$ONCE" ] && [ $next = 1 ] && exit 0; else sleep 60; fi
done
