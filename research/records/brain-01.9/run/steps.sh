#!/bin/bash
# Runs one step in N parts side by side: steps.sh LABEL N script.py args... ; the part number and N are added at the end. Stops on the first error.
PY=<local>
cd <local>; LABEL="$1"; N=$2; shift 2; P=()
for ((k=0;k<N;k++)); do $PY -B clock.py "$LABEL, part $k" "$@" $k $N </dev/null & P+=($!); done
R=0; for p in "${P[@]}"; do wait $p || R=1; done; exit $R
