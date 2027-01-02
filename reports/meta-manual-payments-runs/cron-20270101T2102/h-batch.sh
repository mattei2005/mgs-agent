#!/bin/bash
set -euo pipefail
umask 077
R=$(dirname "$(realpath "$0")")
PY=$(<"$R/interpreter.txt")
H=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["run_dir"])' "$R/prepare.log")
for n in "$@"; do
 mapfile -t ids < <(python3 - "$R" "$H" "$n" <<'EOF'
import json,sys
from pathlib import Path
r,h,n=Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]); ids=json.loads((r/'h-batches.json').read_text())[n-1]; assert 0<len(ids)<=6
for i in ids:
 if not (h/(i+'-receipt.json')).exists():print(i)
EOF
 )
 if ((${#ids[@]})); then
  attempt=$(date +%H%M%S%N)
  if MGS_RESUME_H_SEARCH_CHIP=1 MGS_H_USE_UIA=1 "$PY" "$R/run.py" worker read_pc1_accounts_list.py --run-dir "$H" --account-ids "${ids[@]}" > "$R/h-batch$n-$attempt.log" 2> "$R/h-batch$n-$attempt.stderr"; then :; else printf 'batch_failed %s\n' "$n"; exit 1; fi
  python3 - "$R/h-batch$n-$attempt.log" <<'EOF'
import json,sys
rows=[json.loads(line) for line in open(sys.argv[1]) if line.lstrip().startswith('{')]; assert rows and any(x.get('status')=='account_search_batch_captured' for x in rows); print('captured',len(rows)-1)
EOF
 fi
 "$PY" "$R/run.py" worker validate_workbook_readonly.py --help > /dev/null
 "$PY" -c 'import sys,shutil,runpy;from pathlib import Path;r=Path(shutil.which("hermes")).resolve().parents[2];sys.path.insert(0,str(r));from pm.environments import activate_dependencies;activate_dependencies(r);sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name="__main__")' "$R/h-region.py" "$n"
done
