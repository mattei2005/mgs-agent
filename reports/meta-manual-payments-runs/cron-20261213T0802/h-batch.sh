#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); P=$(python3 -c 'import re,pathlib,shutil; print(re.match(r"exec (\S+)",pathlib.Path(shutil.which("hermes")).read_text().splitlines()[1])[1])'); H=$(jq -er .run_dir "$D/h_prepare.log"); N=$1; shift
mapfile -t IDS < <(jq -r --argjson n "$N" '.[(($n-1)*6):($n*6)][].account_id' "$H/targets.json")
if (($#)); then IDS=("$@"); fi
(( ${#IDS[@]} > 0 && ${#IDS[@]} <= 6 ))
for i in "${IDS[@]}"; do test ! -e "$H/$i-receipt.json"; done
set +e
MGS_OCCURRENCE_SEARCH=uia_owned "$P" "$D/run.py" worker read_pc1_accounts_list.py --run-dir "$H" --account-ids "${IDS[@]}" >"$D/h-batch$N.log" 2>"$D/h-batch$N.stderr"; rc=$?
printf '%s\n' "${IDS[@]}"; jq -c 'select(.status)' "$D/h-batch$N.log"; if ((rc)); then python3 -c 'from pathlib import Path;import sys; print(Path(sys.argv[1]).read_text().splitlines()[-1:])' "$D/h-batch$N.stderr"; fi; exit "$rc"
