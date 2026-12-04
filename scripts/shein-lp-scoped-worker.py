"""Private worker loaded over pinned SSH; stdin is provided only by the MGS broker."""
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

OLD = b"        if ( ! preg_match( '/^[a-z]{2}$/', $country ) || ! preg_match( '/^sh[123]-g[0-9]{3,}$/', $slug ) ) {"
NEW = b"""        // MGS audited clone metadata. Native administrative write capability is unchanged.
        $mgs_variant = isset( $item['mgs_clone_source_id'], $item['mgs_clone_request'] )
            && (string) $item['mgs_clone_source_id'] !== ''
            && preg_match( '/^[0-9a-f]{24}$/D', (string) $item['mgs_clone_request'] )
            && preg_match( '/^sh[123]-[1-9][0-9]{0,2}-g[0-9]{3,6}$/D', $slug );
        if ( ! preg_match( '/^[a-z]{2}$/', $country ) || ( ! $mgs_variant && ! preg_match( '/^sh[123]-g[0-9]{3,}$/', $slug ) ) ) {"""
SLUG = re.compile(r"sh([123])(?:-[1-9][0-9]{0,2})?-(g[0-9]{3,6})\Z")

def sha(content):
    return hashlib.sha256(content).hexdigest()

def atom(path, raw, st):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.mgs-clone-', delete=False) as f:
        f.write(raw); f.flush(); os.fsync(f.fileno())
        os.fchown(f.fileno(), st.st_uid, st.st_gid); os.fchmod(f.fileno(), stat.S_IMODE(st.st_mode))
    temp = Path(f.name)
    subprocess.run(['/usr/bin/php', '-l', str(temp)], capture_output=True, check=True, timeout=10)
    temp.replace(path)
    if path.read_bytes() != raw:
        raise RuntimeError('plugin_patch_readback_mismatch')

def wp(root, request, php, apply):
    payload = dict(request, apply=apply)
    literal = json.dumps(payload, ensure_ascii=True, separators=(',', ':')).replace('\\','\\\\').replace("'", "\\'")
    code = "$mgs_request=json_decode('" + literal + "',true,32,JSON_THROW_ON_ERROR);\n" + php.removeprefix('<?php')
    p = subprocess.run(['sudo','-n','-u','runcloud','wp','--path='+str(root),'--url=https://'+request['host'], '--skip-plugins=mgs-direct-quiz','eval',code],capture_output=True,text=True,timeout=30)
    if p.returncode:
        m = re.search(r'^Error: ([a-z_]{3,90})\s*$',p.stderr,re.M)
        raise RuntimeError(m.group(1) if m else 'wordpress_command_failed_no_replay')
    return json.loads(p.stdout)

@contextlib.contextmanager
def lease(folder, enabled):
    if not enabled:
        yield
        return
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (folder/'publish.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield

def run(data):
    request, php = data['request'], data['php']
    host, slug, dest, country, uid = (request[k] for k in ('host','source','destination','country','request_id'))
    a, b = SLUG.fullmatch(slug), SLUG.fullmatch(dest)
    if not re.fullmatch(r'[a-z0-9-]+\.com',host) or not re.fullmatch(r'[a-z]{2}',country) or not re.fullmatch(r'[0-9a-f]{24}',uid) or not a or not b or a.groups()!=b.groups() or slug==dest:
        raise RuntimeError('invalid_exact_route_pair')
    if a.groups() != (request['model'],request['manager']):
        raise RuntimeError('invalid_model_or_manager')
    root = Path('/home/runcloud/webapps') / host.removesuffix('.com')
    plugin = root/'wp-content/plugins/mgs-direct-quiz/includes/class-mgs-direct-quiz.php'
    if root.resolve(strict=True)!=root or plugin.resolve(strict=True)!=plugin:
        raise RuntimeError('unexpected_webroot_or_plugin_symlink')
    holder = Path('/var/lib/mgs-shein-lp-publication')/host
    apply = data['mode']=='publish'
    with lease(holder,apply):
        original = plugin.read_bytes(); stamp = plugin.stat()
        if original.count(NEW)==1:
            baseline=original.replace(NEW,OLD,1)
            if sha(baseline)!=request['baseline_class_sha256']:
                raise RuntimeError('unexpected_managed_class_hash')
            patched=original
        else:
            if original.count(OLD)!=1 or sha(original)!=request['baseline_class_sha256']:
                raise RuntimeError('unapproved_plugin_snapshot')
            patched=original.replace(OLD,NEW,1)
        source = wp(root,request,php,False)
        if source['state']=='already_published' or not apply:
            return source | {'compatible_plugin':True,'write_performed':False}
        if source['state']!='ready':
            raise RuntimeError('destination_not_ready')
        slot = holder/uid
        slot.mkdir(mode=0o700, exist_ok=True)
        before = slot/'class-before.php'
        if not before.exists():
            with before.open('xb') as f: f.write(original); f.flush(); os.fsync(f.fileno())
            before.chmod(0o600)
        option = slot/'option-before.json'
        if not option.exists():
            snap = subprocess.run(['sudo','-n','-u','runcloud','wp','--path='+str(root),'--url=https://'+host,'--skip-plugins=mgs-direct-quiz','option','get','mgs_direct_quiz_landings','--format=json'],capture_output=True,text=True,check=True,timeout=20)
            baseline_rows = json.loads(snap.stdout)
            if not isinstance(baseline_rows,list) or len(baseline_rows)!=source.get('rows'):
                raise RuntimeError('option_backup_inconsistent')
            with option.open('x',encoding='utf-8') as f:
                f.write(snap.stdout); f.flush(); os.fsync(f.fileno()); os.fchmod(f.fileno(),0o600)
        if patched!=original:
            atom(plugin,patched,stamp)
        try:
            committed=wp(root,request,php,True)
        except Exception:
            # Never revert plugin support on an ambiguous outcome; it may already serve the variant.
            state = wp(root,request,php,False)
            if state.get('state')=='already_published':
                return state | {'compatible_plugin':True,'reconciled_after_command_error':True,'write_performed':True}
            if state.get('state')=='ready' and patched!=original and plugin.read_bytes()==patched:
                atom(plugin,original,stamp)
            raise
        readback=wp(root,request,php,False)
        if readback.get('state')!='already_published' or any(committed.get(k)!=readback.get(k) for k in ('id','source_sha256','destination_sha256')):
            raise RuntimeError('commit_needs_readback_no_replay')
        return committed | {'compatible_plugin':True,'write_performed':True,'plugin_backup':str(before),'option_backup':str(option),'option_readback':True}

def main():
    try:
        print(json.dumps(run(json.load(sys.stdin))),flush=True)
    except Exception as e:
        code=str(e)
        print(json.dumps({'state':'blocked','code':code if re.fullmatch(r'[a-z_]{3,100}',code) else type(e).__name__}),flush=True)
        raise SystemExit(2)

if __name__=='__main__':
    main()
