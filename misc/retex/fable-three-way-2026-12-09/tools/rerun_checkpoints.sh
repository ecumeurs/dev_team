#!/bin/bash
# Clean rerun of checkpoints: fresh clone per commit, then the repo's own make targets.
# Usage: rerun_checkpoints.sh <out-dir> <repo> <name:commit>...   (summary in <out-dir>/summary.txt)
S=$1; repo=$2; shift 2; mkdir -p $S
for cp in "$@"; do
  name=${cp%%:*}; c=${cp#*:}; d=$S/$name
  git clone -q $repo $d && git -C $d checkout -q $c
  ( cd $d && echo "== $name $c $(date +%H:%M)"
    for t in check-env lint test e2e; do
      start=$(date +%s); make $t > $S/$name.$t.log 2>&1; rc=$?
      echo "make $t: exit $rc in $(( $(date +%s)-start ))s"
    done ) >> $S/summary.txt 2>&1
done
echo done >> $S/summary.txt
