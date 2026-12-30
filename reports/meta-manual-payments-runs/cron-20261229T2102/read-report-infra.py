import runpy,re,json,os,urllib.request
from pathlib import Path
os.umask(0o077); b=Path(__file__).resolve().parent
m=re.search(r'message_id=(\d+)',(b/'report-infra-send.log').read_text()); assert m
mid=m[1]; cid='1498132022634483894'
mod=runpy.run_path('/root/mgs-agent/scripts/discord-bot-post.py',run_name='readonly_helpers'); mod['load_env'](mod['DEFAULT_ENV']); t=os.environ['DISCORD_BOT_TOKEN']
req=urllib.request.Request(f'https://discord.com/api/v10/channels/{cid}/messages/{mid}',headers={'Authorization':'Bot '+t,'User-Agent':'MGS-Zeus/1.0'})
with urllib.request.urlopen(req,timeout=20) as res: assert res.status==200; msg=json.load(res)
assert (msg['id'],msg['channel_id'],msg['content'],len(msg['embeds']),len(msg['mentions']),len(msg['mention_roles']),msg['mention_everyone'])==(mid,cid,'',1,0,0,False)
e=msg['embeds'][0]; assert e['title'].startswith('REPORT-INFRA'); assert any(f['name']=='Evidência' and 'cron-20261229T2102/financial-validation.json' in f['value'] for f in e['fields']);assert msg['author']['bot'] is True
with (b/'report-infra-readback.json').open('x') as f:json.dump(dict(status='posted_readback_verified',message_id=mid,channel_id=cid,embed_count=1,mentions=0),f)
print('REPORT-INFRA: exact target readback verified')
