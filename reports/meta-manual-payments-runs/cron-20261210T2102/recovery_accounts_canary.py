"""Single owned-tab Accounts recovery canary for this supervised occurrence."""
import json, os, re, shutil, subprocess, sys, time
from datetime import datetime
from pathlib import Path

os.umask(0o077)
B = Path(__file__).resolve().parent
ROOT = B.parents[2]
R = Path(shutil.which('hermes')).resolve().parents[2]
sys.path.insert(0, str(R))
from pm.environments import activate_dependencies
activate_dependencies(R)
from tools.computer_use import tool, cua_backend

tool._should_route_through_aux_vision = lambda: False
cua_backend._computer_use_max_image_dimension = lambda: 3200
cua_backend._cua_configured_ax_max_elements = lambda: 2400
os.environ['HERMES_CUA_DRIVER_CMD'] = str(ROOT / 'scripts/mgs-pc1-cua-driver-ssh.sh')
SESSION = os.environ['HERMES_SESSION_ID']
C = json.loads((ROOT / 'data/meta-manual-payments/digital-trust-workbook-contract.json').read_text())
BIND = json.loads((ROOT / 'data/meta-manual-payments/pc1-browser-surface.json').read_text())
LOCK = [sys.executable, str(ROOT / 'scripts/mgs-pc1-computer-use-lock.py')]
WHO = ['--agent', 'zeus', '--session-id', SESSION]
NATIVE = re.compile(r'^Windows Security$|passkey for Facebook|Confirm it.s you|Log in to Facebook|temporarily blocked|going too fast', re.I | re.M)
ERROR = 'technical error that we\'re working to get fixed'
META = re.compile(r'Billing|Meta Business', re.I)


def save(name, data):
    with (B / ('recovery-canary-' + name + '.json')).open('x') as out:
        json.dump(data, out, ensure_ascii=False)


def call(action, **kw):
    raw = tool.handle_computer_use({'action': action, 'pid': BIND['pid'], 'window_id': BIND['window_id'], **kw}, session_id=SESSION)
    if isinstance(raw, str):
        raw = json.loads(raw)
    return raw.get('meta', raw) if raw.get('_multimodal') else raw


def cap():
    result = call('capture', mode='ax')
    assert not result.get('error') and not result.get('code'), 'capture failed'
    tree = json.loads(Path(result['elements_file']).read_text()) if result.get('elements_file') else result
    return tree.get('elements', [])


def labels(es):
    return '\n'.join(e.get('label', '') for e in es)


def tabs(es):
    return [e for e in es if e.get('role') == 'TabItem' and 0 <= (e.get('bounds') or [0, 999])[1] < 45]


def titles(es):
    return [e['label'].split(' - Memory usage')[0] for e in tabs(es)]


def pixels(name):
    img = call('capture', mode='vision').get('screenshot_path')
    assert img and Path(img).is_file(), 'no screenshot'
    dst = B / ('recovery-canary-' + name + '.png')
    assert not dst.exists(), 'existing screenshot'
    shutil.copy2(img, dst)
    return str(dst)


def safe_result(name, result):
    save(name, {k: result.get(k) for k in ('ok', 'code', 'effect', 'delivery_mode')})


assert not (B / 'recovery-canary-receipt.json').exists(), 'canary already attempted'
assert C['recurring_scope']['mode'] == 'active_tab_only' and C['business_id'] == '155263197283282' and not C['payments_authorized']
status = {'started_at': datetime.now().astimezone().isoformat(), 'method': 'exact Accounts tab context Duplicate; no Enter or auth inputs', 'owned_tab_proven': False, 'owned_tab_closed': False, 'meta_writes': 0, 'sheet_writes': 0}
lease = subprocess.run(LOCK + ['acquire'] + WHO + ['--thread-id', C['thread_id'], '--ttl', '240'], capture_output=True, text=True, timeout=20)
if lease.returncode:
    status['result'] = 'pc1_lease_not_admitted'
    save('receipt', status)
    print(json.dumps(status)); sys.exit(2)
base = None
try:
    w = subprocess.run([os.environ['HERMES_CUA_DRIVER_CMD'], 'call', 'list_windows'], capture_output=True, text=True, timeout=30, check=True)
    windows = json.loads(w.stdout)['windows']
    assert not any('credentialuibroker' in str(x.get('app_name', '')).casefold() or str(x.get('title', '')).casefold() in ('windows security', 'save as', 'salvar como') for x in windows), 'native dialog before input'
    assert sum(x.get('pid') == BIND['pid'] and x.get('window_id') == BIND['window_id'] and not x.get('minimized') and x.get('app_name', '').casefold() == 'chrome.exe' for x in windows) == 1, 'approved Chrome not live'
    pre = cap(); historical = json.loads((B / f"candidate-{BIND['window_id']}-surface-elements.json").read_text())['elements']; base = titles(pre)
    msg = labels(pre); assert 'Rodolfo' in msg and ERROR in msg and not NATIVE.search(msg), 'surface changed; inspect before input'
    assert base == titles(historical) and len(base) > 1 and len([s for s in base if META.search(s)]) == 1 and META.search(base[-1]), 'tab identity changed'
    result = call('right_click', element=tabs(pre)[-1]['index']); safe_result('right-click', result)
    after = cap(); options = [e for e in after if e.get('role') in ('MenuItem', 'Button') and e.get('label', '').strip().casefold() in ('duplicate', 'duplicar')]
    if not (titles(after) == base and len(options) == 1 and not NATIVE.search(labels(after))):
        status['screenshot'] = pixels('menu-readback')
        raise AssertionError('duplicate control not uniquely verified; no navigation input')
    result = call('click', element=options[0]['index']); safe_result('duplicate-click', result)
    # Duplicate itself loads the same URL. One bounded wait for readable content or a provider error.
    for _ in range(4):
        time.sleep(2)
        post = cap(); msg = labels(post); current = titles(post)
        status['observed_tab_count'] = len(current)
        status['owned_tab_proven'] = len(current) == len(base) + 1 and current[:-1] == base and bool(META.search(current[-1]))
        if NATIVE.search(msg) or (status['owned_tab_proven'] and (ERROR in msg or re.search(r'^Outstanding balance$', msg, re.I | re.M))):
            break
    save('post-ax', post)
    status['screenshot'] = pixels('post')
    if NATIVE.search(msg): status['result'] = 'possible_gate_inspect_pixels'
    elif not status['owned_tab_proven']: status['result'] = 'owned_tab_navigation_not_proven'
    elif ERROR in msg: status['result'] = 'accounts_technical_error_after_duplicate'
    else: status['result'] = 'inspect_exact_accounts_and_search'
except (AssertionError, subprocess.SubprocessError) as exc:
    status['result'] = str(exc) if isinstance(exc, AssertionError) else type(exc).__name__
finally:
    try:
        if status['owned_tab_proven'] and status.get('result') != 'possible_gate_inspect_pixels':
            post = cap(); current = titles(post)
            assert current[:-1] == base and len(current) == len(base) + 1 and META.search(current[-1]) and not NATIVE.search(labels(post)), 'owned suffix no longer proven'
            last = tabs(post)[-1]; x, y, w, h = last['bounds']
            close = [e for e in post if e.get('role') == 'Button' and e.get('label') == 'Close' and e.get('index') == last['index'] + 1 and x < e['bounds'][0] < x+w and e['bounds'][1] < 45]
            assert len(close) == 1, 'close not unique'
            safe_result('owned-close', call('click', element=close[0]['index']))
            time.sleep(1)
            status['owned_tab_closed'] = titles(cap()) == base
        elif base:
            status['tabs_match_baseline'] = titles(cap()) == base
    except (AssertionError, subprocess.SubprocessError) as exc:
        status['cleanup_issue'] = str(exc)
    finally:
        try:
            tool.release_computer_use_session(SESSION)
        finally:
            r = subprocess.run(LOCK + ['release'] + WHO, capture_output=True, text=True, timeout=15)
            status['lease_release_returncode'] = r.returncode
            status['finished_at'] = datetime.now().astimezone().isoformat()
            save('receipt', status)
            print(json.dumps(status, ensure_ascii=False))
