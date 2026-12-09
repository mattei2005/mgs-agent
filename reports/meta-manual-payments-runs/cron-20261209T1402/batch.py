import pathlib,json,subprocess,sys,os
os.umask(0o077)
b=pathlib.Path(__file__).resolve().parent; p=(b/'interpreter.txt').read_text().strip(); h=pathlib.Path(json.loads((b/'h_prepare.log').read_text())['run_dir']); t=json.loads((h/'targets.json').read_text()); n=int(sys.argv[1]); ids=[x['account_id'] for x in t][(n-1)*6:n*6]; assert ids
if len(sys.argv)>2:
 assert sys.argv[2]=='resume'; ids=[i for i in ids if not (h/(i+'-receipt.json')).exists()]; label='h-batch-'+str(n)+'-resume'
else:label='h-batch-'+str(n)
if not ids: print('no missing'); raise SystemExit(0)
(b/'progress.json').write_text(json.dumps({'status':'running','phase':'h_batch_'+str(n),'targets':ids}));
with (b/(label+'.log')).open('x') as o,(b/(label+'.stderr')).open('x') as e: rc=subprocess.run([p,str(b/'run.py'),'worker','read_pc1_accounts_list.py','--run-dir',str(h),'--account-ids',*ids],stdout=o,stderr=e,timeout=420).returncode
print('rc',rc); print((b/(label+'.log')).read_text()); raise SystemExit(rc)
