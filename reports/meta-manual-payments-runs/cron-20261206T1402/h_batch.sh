#!/bin/bash
set -eu
B=$(dirname "$(realpath "$0")"); read -r P < "$B/interpreter.txt"
H=$(python3 -c 'import sys,json;print(json.load(open(sys.argv[1]))["run_dir"])' "$B/h_prepare.log")
N=$1; shift
if [ "$#" = 0 ]; then mapfile -t IDS < <(python3 - "$H/targets.json" "$N" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]));n=int(sys.argv[2]);assert isinstance(x,list) and n>=1
for r in x[6*(n-1):6*n]:print(r['account_id'])
PY
); else IDS=("$@"); fi
[ ${#IDS[@]} -ge 1 ] && [ ${#IDS[@]} -le 6 ]
code=0
"$P" "$B/run.py" worker read_pc1_accounts_list.py --run-dir "$H" --account-ids "${IDS[@]}" > "$B/h-batch-$N.log" 2> "$B/h-batch-$N.stderr" || code=$?
python3 - "$H" "$B/h-batch-$N.log" "${IDS[@]}" <<'PY'
import json,sys
from pathlib import Path
h,p,*ids=sys.argv[1:];h=Path(h);p=Path(p)
try:
 d=json.loads(p.read_text().splitlines()[-1]); print({k:v for k,v in d.items() if k!='results'})
except (OSError,ValueError): print('no_worker_receipt')
for aid in ids:
 r=h/(aid+'-receipt.json')
 if r.exists():
  x=json.loads(r.read_text());print('|'.join(str(x.get(k,'')) for k in ('account_id','name','amount','screenshot')))
PY
exit "$code"
