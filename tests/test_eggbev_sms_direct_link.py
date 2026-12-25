import base64
import http.client
import importlib.util
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

REPO=Path(__file__).resolve().parents[1]
APP=REPO/'plugins/mgs-eggbev-quiz-sms'

def load(name):
    spec=importlib.util.spec_from_file_location(name,APP/f'{name}.py')
    assert spec and spec.loader
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

bridge,worker=load('bridge'),load('worker')
DIRECT='https://card.eggbev.com/Check'
OLD='https://eggbev.com/rec-us-cc-bankamericard-card/'
TEMPLATE='Eggbev: Here is the article you requested: {link} Reply STOP to opt out.'

class DummyBox:
    def __init__(self, phone): self.phone=phone
    def decrypt(self, _): return self.phone.encode('ascii')

class DirectLinkTests(unittest.TestCase):
    def test_worker_sends_exact_url_with_no_rewrite(self):
        fixed=OLD+'?utm_source=sms#article'
        for link in [DIRECT,fixed]:
            with self.subTest(url=link), patch.object(worker,'api',side_effect=[(404,{}),(201,{'id':'fixture'})]) as mock:
                r=worker.deliver(DummyBox('2015550200'),'YQ==',None,None,TEMPLATE,direct_url=link)
                self.assertEqual(r,('accepted',201,'fixture'))
                self.assertEqual(mock.call_args.args[3]['text'],TEMPLATE.replace('{link}',link))
                self.assertEqual(mock.call_args.args[3]['mode'],'SINGLE_SMS_STRICTLY')

    def test_preserves_tracked_and_historical_fallback(self):
        for identifier,link in [('a'*32,'https://eggbev.com/s.php?k='+'a'*32),(None,OLD)]:
            with patch.object(worker,'api',side_effect=[(404,{}),(201,{'id':'fixture'})]) as mock:
                self.assertEqual(worker.deliver(DummyBox('2015550200'),'YQ==',None,None,TEMPLATE,track_id=identifier)[0],'accepted')
                self.assertEqual(mock.call_args.args[3]['text'],TEMPLATE.replace('{link}',link))

    def test_reserved_opt_out_and_invalid_destination(self):
        for unsafe in ['', 'https://other.invalid/rec-a/',OLD+'?utm_content='+'a'*180, 'https://card.eggbev.com/check']:
            with patch.object(worker,'api') as mock:
                self.assertEqual(worker.deliver(DummyBox('2015550200'),'YQ==',None,None,TEMPLATE,direct_url=unsafe)[0],'not_sent')
                mock.assert_not_called()
        with patch.object(worker,'api') as mock:
            self.assertEqual(worker.deliver(DummyBox('2015550100'),'YQ==',None,None,TEMPLATE,direct_url=DIRECT)[0],'fixture')
            mock.assert_not_called()
        with patch.object(worker,'api',return_value=(200,{'subscriptionStatus':'OPT_OUT'})) as mock:
            self.assertEqual(worker.deliver(DummyBox('2015550200'),'YQ==',None,None,TEMPLATE,direct_url=DIRECT)[0],'blocked')
            self.assertEqual(mock.call_count,1)

    def test_php_intake_claim_and_historical_clicks_in_isolation(self):
        with tempfile.TemporaryDirectory(prefix='egs-',dir=os.environ.get('TMPDIR')) as temp:
            root=Path(temp); spool=root/'spool';spool.mkdir(); web=root/'web';web.mkdir()
            (root/'live').touch(); (spool/'heartbeat').touch()
            cfg={'message':TEMPLATE,'delay':0,'url':DIRECT};(spool/'settings.json').write_text(json.dumps(cfg))
            for filename in ('settings.php','submit.php','click.php'):
                dest=root/filename if filename=='settings.php' else web/filename
                dest.write_text((APP/filename).read_text().replace('/var/lib/php/session/mgs-eggbev-quiz-sms',temp))
            (root/'intake.keys').write_bytes(subprocess.check_output(['php','-r','$pair=sodium_crypto_box_keypair();echo sodium_crypto_box_publickey($pair),random_bytes(32);']))
            db=sqlite3.connect(spool/'queue.sqlite');self.addCleanup(db.close);db.executescript(bridge.SCHEMA)
            now=int(time.time()); historical='a'*32
            db.execute("INSERT INTO queue(id,created,phone_hash,ip_hash,status,consent,template,destination) VALUES(?,?,?,?,'accepted','prior',?,?)",(historical,now,'fixture','fixture',TEMPLATE,OLD));db.commit()
            with socket.socket() as sock:
                sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
            with open(root/'php.log','w') as log:
                php=subprocess.Popen(['php','-S',f'127.0.0.1:{port}','-t',str(web)],stdout=log,stderr=log)
                try:
                    for _ in range(35):
                        try:
                            with socket.create_connection(('127.0.0.1',port),timeout=0.2):break
                        except OSError:time.sleep(0.05)
                    conn=http.client.HTTPConnection('127.0.0.1',port,timeout=3)
                    headers={'Host':'eggbev.com','Origin':'https://eggbev.com','Content-Type':'application/json'}
                    body=json.dumps({'consent':True,'phone':'2015550100','request_id':'ab3ae430-5fee-4f03-8f41-c56f86aa5402'})
                    for _ in range(2):
                        conn.request('POST','/submit.php',body,headers); req=conn.getresponse();self.assertEqual((req.status,json.loads(req.read())),(202,{'status':'queued'}))
                    rows=db.execute("SELECT id,direct_link,destination FROM queue WHERE status='queued'").fetchall();self.assertEqual(len(rows),1)
                    key,mode,url=rows[0];self.assertEqual((mode,url),(1,DIRECT))
                    # A later panel edit must not replace the snapshot in the queued payload.
                    (spool/'settings.json').write_text(json.dumps({**cfg,'url':OLD}))
                    task=bridge.rpc({'op':'claim'},db,int(time.time()),root)
                    self.assertEqual((task['id'],task['direct_url'],task['tracked']),(key,DIRECT,False))
                    with patch.object(worker,'api') as mock:
                        self.assertEqual(worker.deliver(DummyBox('2015550100'),task['cipher'],None,None,task['template'],None,task['direct_url'])[0],'fixture')
                        mock.assert_not_called()
                    db.execute("UPDATE queue SET status='accepted' WHERE id=?",(key,));db.commit()
                    conn.request('HEAD','/click.php?k='+historical);r=conn.getresponse();r.read();self.assertEqual((r.status,r.getheader('Location')),(303,OLD+'?utm_source=sms&utm_medium=sms&utm_campaign=eggbev-quiz'))
                    self.assertIsNone(db.execute('SELECT clicked_at FROM queue WHERE id=?',(historical,)).fetchone()[0])
                    for item in (key,historical,historical):
                        conn.request('GET','/click.php?k='+item);r=conn.getresponse();r.read();self.assertEqual(r.status,303)
                    self.assertIsNone(db.execute('SELECT clicked_at FROM queue WHERE id=?',(key,)).fetchone()[0])
                    self.assertIsNotNone(db.execute('SELECT clicked_at FROM queue WHERE id=?',(historical,)).fetchone()[0])
                    data=json.loads(subprocess.check_output(['php','-r',f"require $argv[1];echo json_encode(\\MGS\\EggbevSmsSettings\\analytics($argv[2]));",str(root/'settings.php'),str(spool)]))
                    self.assertEqual((data['accepted'],data['tracked'],data['clicks']),(2,1,1))
                    conn.close()
                finally:
                    php.terminate();php.wait(timeout=5)

if __name__=='__main__': unittest.main(verbosity=2)
