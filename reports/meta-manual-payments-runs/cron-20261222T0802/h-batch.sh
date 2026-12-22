#!/bin/bash
set -eu
umask 077
B=$(dirname "$(realpath "$0")")
H=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["run_dir"])' "$B/publish_pay_now.log")
P=$(python3 -c 'from pathlib import Path; import shutil; print(Path(shutil.which("hermes")).resolve().read_text().splitlines()[1].split()[1])')
label=$1; index=$2; shift 2
mapfile -t ids < <(python3 -c 'from pathlib import Path; import sys,json; h=Path(sys.argv[1]); i=int(sys.argv[2]); print("\n".join(x["account_id"] for x in json.loads((h/"targets.json").read_text())[i:i+6] if not (h/(x["account_id"]+"-receipt.json")).exists()))' "$H" "$index")
if [ "${#ids[@]}" -eq 0 ]; then exit 0; fi
! test -e "$B/h-batch$label.log"
rc=0
"$P" "$B/run.py" worker read_pc1_accounts_list.py --run-dir "$H" --account-ids "${ids[@]}" > "$B/h-batch$label.log" 2> "$B/h-batch$label.stderr" || rc=$?
python3 -c 'from pathlib import Path; import json,sys; p=Path(sys.argv[1]); print([{k:v for k,v in x.items() if k in ("status","reason","screenshot","account_id","accounts","completed")} for l in p.read_text().splitlines() if l.strip() for x in [json.loads(l)]]); print([l for l in p.with_suffix(".stderr").read_text().splitlines()[-4:] if "Error" in l])' "$B/h-batch$label.log"
exit "$rc"
