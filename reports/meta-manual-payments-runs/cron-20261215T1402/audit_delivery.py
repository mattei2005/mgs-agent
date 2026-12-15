import importlib.util
import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

os.umask(0o077)
B = Path(__file__).resolve().parent
ROOT = Path('/root/mgs-agent')
load = lambda p: json.loads(p.read_text())
r = load(B/'financial-validation.json')
assert r['status']=='completed_validated' and load(B/'closure-state-readback.json')['status']=='verified'
fields = {'Ação':'modificada', 'Tipo':'dados operacionais / skill / auditoria', 'Path':'data/meta-manual-payments/digital-trust-workbook-contract.json; data/agent-checkpoints.json; data/infra-inventory.json; meta-manual-payments-planning/references/accounts-list-search.md', 'Motivo':'Registrar a validação da rodada agendada Digital Trust de 15/12/2026 14:02 EST, somente na aba ativa. Documentar navegação na aba própria por pixel em background quando Windows recusa o foreground. Escopo, cron e billing inalterados.', 'Evidência':f"{r['evidence']}: {r['accounts']} contas ativas; {r['fresh_h_count']} H, {r['renewed_d_count']} D novo, 15 alvos restantes recuperados via background com readback, referência sincronizada, abas congeladas preservadas e nenhum pagamento ou write Meta."}
log=B/'report-infra-send.log'
if sys.argv[1]=='post':
    assert not log.exists()
    argv=['bash',str(ROOT/'scripts/send-report-infra-embed.sh')]
    for k, flag in zip(fields, ('action','type','path','reason','evidence')):
        argv.extend(['--'+flag,fields[k]])
    with log.open('x') as out,(B/'report-infra-send.stderr').open('x') as err:
        cp=subprocess.run(argv,stdout=out,stderr=err,timeout=90)
    assert cp.returncode==0, 'Infra post not confirmed; check stored response before any retry'
match=re.search(r'discord_bot_post=ok http=20[01] message_id=(\d+)',log.read_text()); assert match
mid=match[1]; channel='1498132022634483894'
spec=importlib.util.spec_from_file_location('canonical_poster',ROOT/'scripts/discord-bot-post.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.load_env(Path(os.environ.get('MGS_DISCORD_BOT_ENV',str(m.DEFAULT_ENV))))
tok=os.environ.get('MGS_DISCORD_BOT_TOKEN_OVERRIDE') or os.environ.get('DISCORD_BOT_TOKEN'); assert tok
req=urllib.request.Request(f'https://discord.com/api/v10/channels/{channel}/messages/{mid}',headers={'Authorization':'Bot '+tok,'Content-Type':'application/json','User-Agent':'MGS-Zeus/1.0'})
with urllib.request.urlopen(req,timeout=20) as resp: data=json.load(resp)
assert data['id']==mid and data['channel_id']==channel and data['content']=='' and len(data['embeds'])==1 and not data['mentions'] and not data.get('mention_roles') and not data.get('mention_everyone')
e=data['embeds'][0]; assert e['title']=='REPORT-INFRA — '+fields['Ação']; got={f['name']:f['value'] for f in e['fields']}; assert all(got[k]==v for k,v in fields.items())
with (B/'report-infra-readback.json').open('x') as f:
    json.dump({'status':'posted_readback_verified','channel_id':channel,'message_id':mid,'verified_at':datetime.now().astimezone().isoformat()},f)
print('Infra audit embed verified; no report sent to the operational thread.')