import json, os, re, runpy, sys, urllib.request
from pathlib import Path

os.umask(0o077)
root = Path(__file__).resolve().parent
intent = json.loads((root / 'report-infra-intent.json').read_text())
log = (root / 'report-infra-send.log').read_text()
ids = re.findall(r'\bmessage_id=(\d{17,20})\b', log)
assert len(ids) == 1
message_id = ids[0]
channel = '1498132022634483894'
poster = runpy.run_path('/root/mgs-agent/scripts/discord-bot-post.py')
assert not os.getenv('MGS_DISCORD_API_URL_OVERRIDE') and not os.getenv('MGS_DISCORD_BOT_TOKEN_OVERRIDE')
poster['load_env'](Path(os.environ.get('MGS_DISCORD_BOT_ENV', str(poster['DEFAULT_ENV']))))
token = os.environ['DISCORD_BOT_TOKEN']
req = urllib.request.Request(f'https://discord.com/api/v10/channels/{channel}/messages/{message_id}', headers={'Authorization': 'Bot ' + token, 'User-Agent': 'MGS-Zeus/1.0'})
with urllib.request.urlopen(req, timeout=20) as res:
    assert res.status == 200
    data = json.load(res)
assert data['id'] == message_id and data['channel_id'] == channel and data['content'] == ''
assert not data['mentions'] and not data['mention_everyone'] and not data['mention_roles'] and len(data['embeds']) == 1
embed, = data['embeds']
assert embed['title'] == 'REPORT-INFRA — ' + intent['Ação']
fields = {field['name']: field['value'] for field in embed['fields']}
assert all(fields[k] == v for k, v in intent.items())
result = {'status': 'posted_readback_verified', 'message_id': message_id, 'channel_id': channel, 'embed_only': True, 'mentions': 0}
with (root / 'report-infra-readback.json').open('x') as out:
    json.dump(result,out)
print(json.dumps(result))
