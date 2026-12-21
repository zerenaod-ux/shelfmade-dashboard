#!/bin/bash
# Run doodles_engine/cutout/stills_kernel.py on Kaggle's free GPU with a jobs file from this repo (must be pushed first).
# usage: kaggle_stills.sh <jobs path under doodles_engine/cutout/> <out dir> <kernel slug> <max queue minutes>
set -e
JOBS="$1"; OUTD="$2"; SLUG="$3"; QMIN="${4:-90}"
case "$JOBS$SLUG" in *[!A-Za-z0-9_./-]*) echo bad; exit 1;; esac
K=$(mktemp -d); mkdir -p "$OUTD"; ST=$(mktemp -d)
sed "s#^JOBS = 'stills_jobs.json'#JOBS = '$JOBS'#" doodles_engine/cutout/stills_kernel.py > $K/stills_kernel.py && grep -n '^JOBS' $K/stills_kernel.py
echo "{\"id\":\"$SLUG\",\"title\":\"${SLUG#*/}\",\"code_file\":\"stills_kernel.py\",\"language\":\"python\",\"kernel_type\":\"script\",\"is_private\":true,\"enable_gpu\":true,\"enable_internet\":true,\"dataset_sources\":[],\"competition_sources\":[],\"kernel_sources\":[],\"model_sources\":[]}" > $K/kernel-metadata.json
kaggle kernels push -p $K
t0=$(date +%s)
while true; do
  sleep 45; s=$(kaggle kernels status $SLUG 2>&1 | tail -1 | tr 'A-Z' 'a-z'); echo "$(date +%T) $s"
  case "$s" in *complete*) break;; *error*|*cancel*|*fail*) kaggle kernels output $SLUG -p $ST || true; tail -40 $ST/*.log 2>/dev/null; exit 1;; esac
  if echo "$s" | grep -q queued && [ $(( $(date +%s) - t0 )) -gt $(( QMIN * 60 )) ]; then echo "queued too long"; exit 1; fi
done
kaggle kernels output $SLUG -p $ST
d=$ST/out; [ -d "$d" ] || d=$ST; cp $d/*.png "$OUTD"/; ls "$OUTD"
