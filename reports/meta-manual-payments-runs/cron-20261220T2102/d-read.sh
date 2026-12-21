#!/bin/bash
set -eu
umask 077
B=$(dirname "$(realpath "$0")")
P=$(python3 -c 'from pathlib import Path; import shutil; print(Path(shutil.which("hermes")).resolve().read_text().splitlines()[1].split()[1])')
read -r PID WID < <(python3 -c 'import sys,json; s=json.load(open(sys.argv[1])); print(s["pid"],s["window_id"])' "$B/surface.log")
for AID in "$@"; do
  [[ "$AID" =~ ^[0-9]+$ ]] || exit 2
  python3 -c 'import json,sys; assert sys.argv[2] in [r["account_id"] for r in json.load(open(sys.argv[1]))["pending_ui"]]' "${MGS_D_PENDING_LOG:-$B/refresh_workbook.log}" "$AID"
  variant=${MGS_D_VARIANT:-primary}
  out="$B/d/$AID/$variant"
  mkdir -p "$(dirname "$out")"; mkdir "$out"
  rc=0
  "$P" "$B/run.py" worker read_pc1_billing_history.py --pid "$PID" --window-id "$WID" --mode read --account-id "$AID" --history-scroll-ticks "${MGS_D_SCROLL_TICKS:-5}" > "$out/raw.log" 2> "$out/worker.stderr" || rc=$?
  python3 -c 'from pathlib import Path; import json,shutil,sys; d=Path(sys.argv[1]); aid=sys.argv[2]; r=json.loads((d/"raw.log").read_text()); print({k:r.get(k) for k in ("status","reason","account_requested","read_at","payment_controls")}); [shutil.copy2(r[k],d/f"{aid}{name}") for k,name in [("screenshot",".png"),("text_path",".txt"),("elements_path","-elements.json")] if r.get(k) and Path(r[k]).is_file()]; (d/"original.json").write_text(json.dumps(r,ensure_ascii=False)); print([(f.name,f.stat().st_size) for f in d.iterdir()])' "$out" "$AID"
  if [ "$rc" != 0 ]; then exit "$rc"; fi
done
