#!/usr/bin/env python3
import json, os, re, subprocess, sys
from pathlib import Path

ROOT='/home/runcloud/webapps/eggbev'
WP=['sudo','-n','-u','runcloud','/RunCloud/Packages/php83rc/bin/php','/RunCloud/Packages/RunCloudAgent/bin/wp-cli','--path='+ROOT]
CODE=r"$d=json_decode(stream_get_contents(STDIN),true,10,JSON_THROW_ON_ERROR); echo wp_json_encode(\MGS\EggbevPilot\worker($d));"

def handle(obj):
    assert os.uname().nodename=='MatteiInc01'
    op=obj.get('op')
    if op not in ('claim','finish','probe'): raise ValueError('op')
    p=subprocess.run(WP+['eval',CODE],cwd=ROOT,input=json.dumps(obj),text=True,capture_output=True,timeout=14)
    if p.returncode: raise RuntimeError('WP-CLI bridge failure')
    r=json.loads(p.stdout)
    if not isinstance(r,dict) or 'status' not in r: raise ValueError('response')
    return r

if __name__=='__main__':
    for line in sys.stdin:
        try:
            if len(line)>1024: raise ValueError('input')
            x=handle(json.loads(line))
        except Exception:
            x={'status':'bridge_error'}
        print(json.dumps(x,separators=(',',':')),flush=True)
