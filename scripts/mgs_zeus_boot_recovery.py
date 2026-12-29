"""Read-only evidence for the exact Zeus post-boot startup contention alert."""
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
import time

KEY = '282719d0aa751cda66ab4290'
ALERT = '1587615205032992811'
TARGET = f'alert:{ALERT}'
CHANNEL = '1498132022634483894'
BOT = '1496296175014252634'
ALERT_AT = '2026-12-29T23:36:01.344000+00:00'
BOOT = 'f66c35623bbd46aaaef704b045c62721'
INVOCATION = 'a5336f39101a4faa8982371adab1a335'
ACTIVE_ENTER = 'Tue 2026-12-29 18:31:31 EST'
RESTARTS = 7
KIND = 'zeus_post_boot_startup_contention_recovered'


def matches_source(source):
    return (source.get('kind'), source.get('profile'), source.get('alert_id'),
            source.get('alert_channel')) == ('alert', 'zeus', ALERT, CHANNEL)


def qualifies(source, observation):
    receipt = observation.get('receipt')
    return (matches_source(source) and observation.get('target') == TARGET
            and isinstance(receipt, dict)
            and (receipt.get('kind'), receipt.get('operation'), receipt.get('alert_id'),
                 receipt.get('boot_id'), receipt.get('invocation_id'), receipt.get('nrestarts'))
            == (KIND, KEY, ALERT, BOOT, INVOCATION, RESTARTS)
            and receipt.get('alert_get_verified') is True
            and receipt.get('discord_connected') is True
            and receipt.get('boot_contention_verified') is True)


def stamp(value):
    return datetime.fromisoformat(value).timestamp()


def live_service():
    raw = subprocess.check_output([
        'systemctl', 'show', 'zeus-gateway.service', '-p', 'MainPID', '-p', 'ActiveState',
        '-p', 'SubState', '-p', 'Result', '-p', 'NRestarts', '-p', 'InvocationID',
        '-p', 'ActiveEnterTimestamp',
    ], text=True, timeout=10)
    return dict(line.split('=', 1) for line in raw.splitlines())


def boot_journal():
    raw = subprocess.check_output([
        'journalctl', '-b', BOOT, '-u', 'zeus-gateway.service', '--utc', '-q',
        '--since', '2026-12-29 23:29:15 UTC', '--until', '2026-12-29 23:31:32 UTC',
        '--no-pager', '-o', 'json', '--output-fields=MESSAGE',
    ], text=True, timeout=10)
    return [json.loads(line).get('MESSAGE') for line in raw.splitlines()]


def exact_alert(message):
    embeds = message.get('embeds') or []
    if ((message.get('id'), message.get('channel_id'), message.get('timestamp'))
            != (ALERT, CHANNEL, ALERT_AT) or message.get('content') != ''
            or message.get('author', {}).get('id') != BOT or len(embeds) != 1):
        return False
    embed = embeds[0]
    return (embed.get('title') == 'Service reiniciando em excesso' and embed.get('color') == 15158332
            and [(f.get('name'), f.get('value')) for f in embed.get('fields', [])]
            == [('Service', '`zeus-gateway`'), ('Reinícios', '6x'), ('Janela', '24h'),
                ('Ação', 'Investigar logs e causa do restart.')])


def observe(message, *, profiles, now=None, service=live_service, journal=boot_journal,
            boot_path=Path('/proc/sys/kernel/random/boot_id'), proc=Path('/proc')):
    now = time.time() if now is None else now
    try:
        if not exact_alert(message) or boot_path.read_text().strip().replace('-', '') != BOOT:
            return None
        svc = service()
        if any(svc.get(k) != v for k, v in {
            'ActiveState': 'active', 'SubState': 'running', 'Result': 'success',
            'InvocationID': INVOCATION, 'NRestarts': str(RESTARTS),
            'ActiveEnterTimestamp': ACTIVE_ENTER,
        }.items()):
            return None
        pid = int(svc['MainPID'])
        if pid <= 1:
            return None
        status = json.loads((profiles / 'zeus/gateway_state.json').read_text())
        discord = status['platforms']['discord']
        ticks = int((proc / str(pid) / 'stat').read_text().rsplit(')', 1)[1].split()[19])
        fresh = stamp(status['updated_at'])
        if (status['pid'] != pid or status['start_time'] != ticks or status['gateway_state'] != 'running'
                or status.get('restart_requested') is not False or discord['state'] != 'connected'
                or not stamp('2026-12-29T23:31:31+00:00') <= stamp(discord['updated_at']) <= fresh
                or not stamp(ALERT_AT) + 600 <= fresh <= now + 5 or fresh < now - 180):
            return None
        rows = [s for s in journal() if isinstance(s, str)]
        contention = sum('A gateway already owns this host and has not published its served set yet.' in s
                         for s in rows)
        retries = [int(m[1]) for s in rows if (m := re.fullmatch(
            r'zeus-gateway\.service: Scheduled restart job, restart counter is at (\d+)\.', s))]
        if contention != RESTARTS or retries != list(range(1, RESTARTS + 1)) or service() != svc:
            return None
        return {'status': 'OK', 'verified': True, 'target': TARGET, 'at': fresh,
                'receipt': {'kind': KIND, 'operation': KEY, 'alert_id': ALERT, 'boot_id': BOOT,
                            'invocation_id': INVOCATION, 'nrestarts': RESTARTS, 'pid': pid,
                            'process_start_ticks': ticks, 'alert_get_verified': True,
                            'discord_connected': True, 'boot_contention_verified': True}}
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return None
