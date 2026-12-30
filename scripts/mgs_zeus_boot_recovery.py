"""Read-only evidence for explicitly registered post-boot contention alerts."""
from dataclasses import dataclass, replace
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


@dataclass(frozen=True)
class Occurrence:
    key: str
    alert: str
    alert_at: str
    profile: str
    invocation: str
    active_enter: str
    restarts: int
    alert_delta: int
    active_at: str
    journal_until: str
    kind: str
    exit_statuses: tuple[int, ...] = ()
    repeat_of: str = ''
    original_delivery: str = ''

    @property
    def target(self):
        return f'alert:{self.alert}'


ZEUS = Occurrence(KEY, ALERT, ALERT_AT, 'zeus', INVOCATION, ACTIVE_ENTER, RESTARTS, 6,
                  '2026-12-29T23:31:31+00:00', '2026-12-29 23:31:32 UTC', KIND)
ATENA = Occurrence('2932d66ea35e8f76ad226887', '1587615208426438768',
                   '2026-12-29T23:36:02.153000+00:00', 'atena', '22c0a31d5ab2410e9b97bb97e885e63c',
                   'Tue 2026-12-29 18:32:27 EST', 12, 10, '2026-12-29T23:32:27+00:00',
                   '2026-12-29 23:32:28 UTC', 'atena_post_boot_startup_contention_recovered',
                   (75,) + (1,) + (75,) * 10)
ATENA_REPEAT = replace(ATENA, key='3ed7d466904ffc3490848160', alert='1587797663192059905',
                       alert_at='2026-12-30T11:41:02.759000+00:00',
                       kind='atena_post_boot_unchanged_monitor_warning', repeat_of=ATENA.key,
                       original_delivery='1587625860675018879')
RECOVERIES = {o.key: o for o in (ZEUS, ATENA, ATENA_REPEAT)}
BY_ALERT = {o.alert: o for o in RECOVERIES.values()}


def matches_source(source, occurrence=ZEUS):
    return (source.get('kind'), source.get('profile'), source.get('alert_id'),
            source.get('alert_channel')) == ('alert', 'zeus', occurrence.alert, CHANNEL)


def qualifies(source, observation, occurrence=ZEUS):
    receipt = observation.get('receipt')
    return (matches_source(source, occurrence) and observation.get('target') == occurrence.target
            and isinstance(receipt, dict)
            and (receipt.get('kind'), receipt.get('operation'), receipt.get('alert_id'),
                 receipt.get('boot_id'), receipt.get('invocation_id'), receipt.get('nrestarts'))
            == (occurrence.kind, occurrence.key, occurrence.alert, BOOT, occurrence.invocation, occurrence.restarts)
            and receipt.get('alert_get_verified') is True
            and receipt.get('discord_connected') is True
            and receipt.get('boot_contention_verified') is True
            and (not occurrence.exit_statuses or receipt.get('exit_statuses') == list(occurrence.exit_statuses))
            and (not occurrence.repeat_of or receipt.get('repeat_of') == {
                'operation': occurrence.repeat_of, 'alert_id': RECOVERIES[occurrence.repeat_of].alert,
                'delivery_id': occurrence.original_delivery, 'get_verified': True}))


def reconcile_repeat(occurrence, observed, prior, get_message):
    """Bind a repeat to the earlier closed occurrence and its exact delivery."""
    original = RECOVERIES[occurrence.repeat_of]
    if (not prior or prior['key'] != original.key or prior['source_key'] != original.target
            or prior['state'] != 'completed_validated' or prior['owner'] or not prior['evidence']):
        return None
    try:
        baseline = json.loads(prior['evidence'])
        if (baseline.get('verified') is not True or baseline.get('status') != 'OK'
                or not qualifies(json.loads(prior['source']), baseline, original)
                or not stamp(original.alert_at) <= float(baseline['at']) < stamp(occurrence.alert_at)):
            return None
        receipt = observed['receipt']
        for key in ('boot_id', 'invocation_id', 'pid', 'process_start_ticks', 'nrestarts', 'exit_statuses'):
            if receipt[key] != baseline['receipt'][key]:
                return None
        if not exact_alert(get_message(original.alert), original):
            return None
        delivered = get_message(occurrence.original_delivery)
        ref = delivered.get('message_reference') or {}
        embeds = delivered.get('embeds') or []
        if ((delivered.get('id'), delivered.get('channel_id'), delivered.get('author', {}).get('id'),
             ref.get('message_id'), ref.get('channel_id')) != (occurrence.original_delivery, CHANNEL, BOT,
                                                               original.alert, CHANNEL)
                or delivered.get('content') != '' or len(embeds) != 1
                or embeds[0].get('title') != '✅ ALERTA CORRIGIDO' or embeds[0].get('color') != 3066993
                or not stamp(original.alert_at) < stamp(delivered['timestamp']) < stamp(occurrence.alert_at)):
            return None
        return {**observed, 'receipt': {**receipt, 'repeat_of': {
            'operation': original.key, 'alert_id': original.alert,
            'delivery_id': occurrence.original_delivery, 'get_verified': True}}}
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def stamp(value):
    return datetime.fromisoformat(value).timestamp()


def live_service(occurrence=ZEUS):
    raw = subprocess.check_output([
        'systemctl', 'show', f'{occurrence.profile}-gateway.service', '-p', 'MainPID', '-p', 'ActiveState',
        '-p', 'SubState', '-p', 'Result', '-p', 'NRestarts', '-p', 'InvocationID',
        '-p', 'ActiveEnterTimestamp',
    ], text=True, timeout=10)
    return dict(line.split('=', 1) for line in raw.splitlines())


def boot_journal(occurrence=ZEUS):
    raw = subprocess.check_output([
        'journalctl', '-b', BOOT, '-u', f'{occurrence.profile}-gateway.service', '--utc', '-q',
        '--since', '2026-12-29 23:29:15 UTC', '--until', occurrence.journal_until,
        '--no-pager', '-o', 'json', '--output-fields=MESSAGE',
    ], text=True, timeout=10)
    return [json.loads(line).get('MESSAGE') for line in raw.splitlines()]


def exact_alert(message, occurrence=ZEUS):
    embeds = message.get('embeds') or []
    if ((message.get('id'), message.get('channel_id'), message.get('timestamp'))
            != (occurrence.alert, CHANNEL, occurrence.alert_at) or message.get('content') != ''
            or message.get('author', {}).get('id') != BOT or len(embeds) != 1):
        return False
    embed = embeds[0]
    return (embed.get('title') == 'Service reiniciando em excesso' and embed.get('color') == 15158332
            and [(f.get('name'), f.get('value')) for f in embed.get('fields', [])]
            == [('Service', f'`{occurrence.profile}-gateway`'), ('Reinícios', f'{occurrence.alert_delta}x'), ('Janela', '24h'),
                ('Ação', 'Investigar logs e causa do restart.')])


def observe(message, *, profiles, occurrence=ZEUS, now=None, service=None, journal=None,
            boot_path=Path('/proc/sys/kernel/random/boot_id'), proc=Path('/proc')):
    now = time.time() if now is None else now
    service = service or (lambda: live_service(occurrence))
    journal = journal or (lambda: boot_journal(occurrence))
    try:
        if not exact_alert(message, occurrence) or boot_path.read_text().strip().replace('-', '') != BOOT:
            return None
        svc = service()
        if any(svc.get(k) != v for k, v in {
            'ActiveState': 'active', 'SubState': 'running', 'Result': 'success',
            'InvocationID': occurrence.invocation, 'NRestarts': str(occurrence.restarts),
            'ActiveEnterTimestamp': occurrence.active_enter,
        }.items()):
            return None
        pid = int(svc['MainPID'])
        if pid <= 1:
            return None
        status = json.loads((profiles / occurrence.profile / 'gateway_state.json').read_text())
        discord = status['platforms']['discord']
        ticks = int((proc / str(pid) / 'stat').read_text().rsplit(')', 1)[1].split()[19])
        fresh = stamp(status['updated_at'])
        if (status['pid'] != pid or status['start_time'] != ticks or status['gateway_state'] != 'running'
                or status.get('restart_requested') is not False or discord['state'] != 'connected'
                or not stamp(occurrence.active_at) <= stamp(discord['updated_at']) <= fresh
                or not stamp(occurrence.alert_at) + 600 <= fresh <= now + 5 or fresh < now - 180):
            return None
        if occurrence.exit_statuses and (discord.get('writer_pid'), discord.get('writer_start_time')) != (pid, ticks):
            return None
        rows = [s for s in journal() if isinstance(s, str)]
        contention = sum('A gateway already owns this host and has not published its served set yet.' in s
                         for s in rows)
        prefix = re.escape(f'{occurrence.profile}-gateway.service: ')
        retries = [int(m[1]) for s in rows if (m := re.fullmatch(
            prefix + r'Scheduled restart job, restart counter is at (\d+)\.', s))]
        exits = [int(m[1]) for s in rows if (m := re.fullmatch(
            prefix + r'Main process exited, code=exited, status=(\d+)/[A-Z]+', s))]
        if (contention != occurrence.restarts or retries != list(range(1, occurrence.restarts + 1))
                or (occurrence.exit_statuses and tuple(exits) != occurrence.exit_statuses) or service() != svc):
            return None
        return {'status': 'OK', 'verified': True, 'target': occurrence.target, 'at': fresh,
                'receipt': {'kind': occurrence.kind, 'operation': occurrence.key, 'alert_id': occurrence.alert,
                            'boot_id': BOOT, 'invocation_id': occurrence.invocation,
                            'nrestarts': occurrence.restarts, 'pid': pid, 'exit_statuses': exits,
                            'process_start_ticks': ticks, 'alert_get_verified': True,
                            'discord_connected': True, 'boot_contention_verified': True}}
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return None
