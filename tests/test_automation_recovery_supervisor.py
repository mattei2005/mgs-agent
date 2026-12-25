import importlib.util
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

BASE=Path('/root/mgs-agent');sys.path.insert(0,str(BASE/'scripts'))
from mgs_automation_continuity import Queue
SUP=BASE/'scripts/mgs_automation_supervisor.py'


class SupervisorTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SUP.exists(),'Common recovery consumer is not implemented')
        spec=importlib.util.spec_from_file_location('supervisor',SUP);assert spec and spec.loader
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.q=Queue(Path(self.tmp.name)/'q.sqlite3');self.addCleanup(self.q.close)
        self.calls=[];self.notices=[]

    def add(self,key='native:zeus:abc',**fields):
        return self.q.enqueue(key,dict(kind='native',profile='zeus',job_id='abc',**fields),'timeout',now=100)

    def run_drive(self,obs=None,busy=False,active=False,result='Pendente: aguardando validação.'):
        def run(row,mode):self.calls.append((row['key'],mode));return result
        return self.m.drive(self.q,obs or {},run,lambda:busy,lambda s:active,lambda r,t:self.notices.append(t),now=200,max_jobs=1)

    def test_busy_queues_without_agent_call_and_no_failure_budget(self):
        j=self.add(resource='pc1');self.run_drive(busy=True)
        row=self.q.get(j['key']);self.assertEqual(row['state'],'waiting_resource');self.assertEqual(row['attempts'],0);self.assertFalse(self.calls)

    def test_resource_wait_preserves_verification_phase(self):
        j=self.add(resource='pc1');self.q.defer(j['key'],'verifying','await_readback',now=150,delay=1)
        self.run_drive(busy=True)
        self.assertEqual(self.q.get(j['key'])['state'],'verifying')
        self.assertFalse(self.calls)

    def test_resource_wait_never_shortens_existing_backoff(self):
        j=self.add(resource='pc1');self.q.defer(j['key'],'retry_scheduled','cooldown',now=150,delay=3600)
        due=self.q.get(j['key'])['due'];self.run_drive(busy=True)
        self.assertGreaterEqual(self.q.get(j['key'])['due'],due)
        self.assertFalse(self.calls)

    def test_newly_discovered_pc1_dependency_persists_without_reprobe_loop(self):
        j=self.add();self.run_drive(result='Pendente: PC1 ocupado por outra sessão.')
        self.run_drive(busy=True)
        self.assertEqual(len(self.calls),1)
        self.assertEqual(json.loads(self.q.get(j['key'])['source'])['resource'],'pc1')

    def test_release_causes_one_resume(self):
        j=self.add(resource='pc1');self.run_drive(busy=False)
        self.assertEqual(len(self.calls),1);self.assertEqual(self.q.get(j['key'])['state'],'retry_scheduled')

    def dec25_pc1_fixture(self):
        m=self.m;base=Path(self.tmp.name)
        cp=base/'reports/meta-manual-payments-runs/cron-20261225T1402/checkpoint-partial.json'
        cp.parent.mkdir(parents=True)
        cp.write_text(json.dumps(dict(source_key=m.DEC25_PC1_SOURCE,scheduled_at=m.DEC25_PC1_SLOT,
                                      state='waiting_resource_pc1_transport',pending_h_ids=['fixture'])))
        source=dict(kind='native',profile='zeus',job_id='2ee720363d7d',resource='pc1',
                    stage='pc1_outstanding_balance_and_card_events',scheduled_at=m.DEC25_PC1_SLOT,
                    contract_hash=m.DEC25_PC1_HASH,checkpoint=str(cp))
        row=dict(key=m.DEC25_PC1_KEY,source_key=m.DEC25_PC1_SOURCE,source=json.dumps(source),
                 observation='Pendente: PC1 offline no Tailscale.',needs_reconciliation=0)
        return base,source,row

    def test_dec25_explicit_offline_avoids_agent_after_native_guard(self):
        base,_,row=self.dec25_pc1_fixture()
        with patch.object(self.m,'build_prompt',return_value='validated') as guard, \
             patch.object(self.m,'pc1_peer_explicitly_offline',return_value=True), \
             patch.object(self.m.subprocess,'Popen') as spawn:
            result=self.m.run_worker(row,'resume_safe',base=base)
        guard.assert_called_once_with(row,'resume_safe',base)
        spawn.assert_not_called()
        self.assertEqual(self.m.disposition(result),'waiting_resource')

    def test_dec25_native_guard_still_blocks_before_offline_probe(self):
        base,_,row=self.dec25_pc1_fixture()
        with patch.object(self.m,'build_prompt',side_effect=self.m.ScopeBlocked), \
             patch.object(self.m,'pc1_peer_explicitly_offline') as probe:
            with self.assertRaises(self.m.ScopeBlocked):self.m.run_worker(row,'resume_safe',base=base)
        probe.assert_not_called()

    def test_dec25_offline_cannot_suppress_other_scopes_or_changed_phase(self):
        base,source,row=self.dec25_pc1_fixture()
        cases=[(row,'probe_only',source),(row,'verify_only',source),(row,'reconcile_first',source),
               (dict(row,key='other'),'resume_safe',source),
               (dict(row,needs_reconciliation=1),'resume_safe',source),
               (dict(row,observation='Pendente: validação final.'),'resume_safe',source),
               (row,'resume_safe',dict(source,contract_hash='changed'))]
        with patch.object(self.m,'pc1_peer_explicitly_offline',return_value=True) as probe:
            for target,mode,metadata in cases:
                with self.subTest(target=target['key'],mode=mode,metadata=metadata):
                    self.assertFalse(self.m.dec25_pc1_transport_only(target,mode,metadata,base))
        probe.assert_not_called()

    def test_pc1_overlay_requires_exact_peer_positive_offline(self):
        m=self.m
        peer=dict(HostName='PC1',TailscaleIPs=[m.DEC25_PC1_PEER],Online=False)
        healthy=dict(BackendState='Running',Self={'Online':True},Peer={'one':peer})
        for blob,expected in [(healthy,True),(dict(healthy,Peer={}),False),
                              (dict(healthy,Self={'Online':False}),False),
                              (dict(healthy,Peer={'one':dict(peer,Online=True)}),False),
                              (dict(healthy,Peer={'one':dict(peer,Online=None)}),False),
                              (dict(healthy,Peer={'one':peer,'duplicate':peer}),False),
                              (dict(healthy,Peer={'one':dict(peer,TailscaleIPs=['100.0.0.1'])}),False)]:
            with self.subTest(blob=blob), patch.object(m.subprocess,'run') as cmd:
                cmd.return_value.stdout=json.dumps(blob)
                self.assertIs(m.pc1_peer_explicitly_offline(),expected)
                cmd.assert_called_once_with(['tailscale','status','--json'],capture_output=True,text=True,timeout=5,check=True)
        with patch.object(m.subprocess,'run',side_effect=m.subprocess.TimeoutExpired('tailscale',5)):
            self.assertFalse(m.pc1_peer_explicitly_offline())

    def test_active_original_writer_prevents_duplicate(self):
        j=self.add();self.run_drive(active=True)
        self.assertFalse(self.calls);self.assertEqual(self.q.get(j['key'])['state'],'waiting_resource')

    def test_dtr_owner_is_rechecked_after_another_worker_outlives_deferral(self):
        source_key='producer:dtr-sb-daily-match-audit.sh'
        other=self.add()
        dtr=self.q.enqueue(source_key,dict(kind='producer',script='dtr-sb-daily-match-audit.sh'),
                           'unhealthy_observation',now=101)
        tick=[200]
        dtr_active=[True]
        def run(row,mode):
            self.calls.append((row['key'],mode))
            if row['key']==other['key']:tick[0]=600
            return 'Pendente: aguardando validação.'
        def active(source):return source.get('continuity_key')==dtr['key'] and dtr_active[0]
        with patch.object(self.m.time,'time',side_effect=lambda:tick[0]):
            self.m.drive(self.q,{},run,lambda:False,active,lambda r,t:None,max_jobs=2)
        row=self.q.get(dtr['key'])
        self.assertEqual(self.calls,[(other['key'],'resume_safe')])
        self.assertEqual((row['state'],row['cause'],row['attempts'],row['failures'],row['due']),
                         ('waiting_resource','original_writer_active',0,0,900))
        dtr_active[0]=False
        tick[0]=900
        verified={'status':'OK','verified':True,'target':source_key,'receipt':'same-slot DTR fixture','at':850}
        with patch.object(self.m.time,'time',side_effect=lambda:tick[0]):
            self.m.drive(self.q,{source_key:verified},run,lambda:False,active,lambda r,t:None,max_jobs=0)
        self.assertEqual(self.q.get(dtr['key'])['state'],'completed_validated')
        self.assertEqual(self.calls,[(other['key'],'resume_safe')])

    def test_llm_claim_cannot_close_without_real_validator(self):
        j=self.add();self.run_drive(result='Resolvido: tudo passou.')
        self.assertEqual(self.q.get(j['key'])['state'],'verifying');self.assertFalse(self.notices)

    def test_real_fresh_readback_closes_without_reexecution(self):
        j=self.add();obs={'native:zeus:abc':{'status':'OK','verified':True,'target':'abc','receipt':'real-fixture-readback','at':180}}
        self.run_drive(obs)
        self.assertEqual(self.q.get(j['key'])['state'],'completed_validated');self.assertFalse(self.calls)

    def test_active_owner_prevents_green_from_fresh_progress_log(self):
        j=self.add();obs={'native:zeus:abc':{'status':'OK','verified':True,'target':'abc','receipt':'fresh-progress','at':180}}
        self.run_drive(obs,active=True)
        self.assertEqual(self.q.get(j['key'])['state'],'waiting_resource')
        self.assertFalse(self.calls)

    def test_later_green_cannot_clear_explicit_decision_gate(self):
        j=self.add();self.q.defer(j['key'],'blocked_decision','late_report_authorization',now=150,delay=1)
        obs={'native:zeus:abc':{'status':'OK','verified':True,'target':'abc','receipt':'later-slot-fixture-only','at':180}}
        self.run_drive(obs)
        self.assertEqual(self.q.get(j['key'])['state'],'blocked_decision')
        self.assertFalse(self.calls)

    def test_later_full_dr_success_does_not_close_frozen_missing_slot(self):
        operation='4e7bbebc14436be93b366e26'
        key='native:zeus:f0222c3bfcf0'
        contract='c6127586210aaa2a260e37101c838afc2177211756b2f35b7b9ace9c074a3498'
        source=dict(kind='native',profile='zeus',job_id='f0222c3bfcf0',contract_hash=contract)
        row=self.q.enqueue(key,source,'unhealthy_observation',now=100)
        self.q.db.execute('UPDATE requests SET key=? WHERE key=?',(operation,row['key']))
        self.q.defer(operation,'retry_scheduled','resource',now=150,delay=100)
        obs={key:dict(status='OK',verified=True,target=key,receipt='monitor-predicate:later PASS',
                      at=180,source=source,slot='2026-12-04T04:15:00-05:00')}
        self.run_drive(obs)
        self.assertEqual(self.q.get(operation)['state'],'retry_scheduled')
        self.assertFalse(self.calls)
        self.assertFalse(self.notices)

    def test_old_success_cannot_close_new_incident(self):
        j=self.add();obs={'native:zeus:abc':{'status':'OK','verified':True,'target':'abc','receipt':'old','at':90}}
        self.run_drive(obs);self.assertNotEqual(self.q.get(j['key'])['state'],'completed_validated')

    def add_cpv13(self, now):
        m=self.m
        source=dict(kind='native',profile='ares',job_id='69dfca2b9719',
                    contract_hash=m.CPV13_CONTRACT,thread_id=m.CPV13_ORIGIN)
        row=self.q.enqueue(m.CPV13_SOURCE,source,'unhealthy_observation',now=now)
        self.q.db.execute('UPDATE requests SET key=? WHERE key=?',(m.CPV13_RECOVERY,row['key']))
        return source

    def test_expired_cpv13_stays_readback_only_without_starving_other_rows(self):
        m=self.m; now=m.epoch(m.CPV13_HOUR_END)
        source=self.add_cpv13(now-60)
        other=self.q.enqueue('native:ares:another',{'kind':'native','profile':'ares'},'timeout',now=now-10)
        generic=dict(status='OK',verified=True,target=m.CPV13_SOURCE,receipt='monitor-predicate: no-op',at=now,source=source)
        def run(row,mode):
            self.calls.append(row['key']); return 'Pendente: aguardando.'
        for stamp in (now,now+2,now+10):
            m.drive(self.q,{m.CPV13_SOURCE:generic},run,lambda:False,lambda s:False,lambda *a:None,now=stamp,max_jobs=2)
        row=self.q.get(m.CPV13_RECOVERY)
        self.assertEqual((row['state'],row['cause'],row['attempts'],row['owner']),('verifying',m.CPV13_VERIFY_CAUSE,0,None))
        self.assertEqual(self.calls,[other['key']])

    def test_cpv13_deadline_preserves_live_owner_and_allows_predeadline_claim(self):
        m=self.m; deadline=m.epoch(m.CPV13_HOUR_END)
        self.add_cpv13(deadline-60)
        def run(row,mode):
            self.calls.append((row['key'],mode)); return 'Pendente: aguardando.'
        m.drive(self.q,{},run,lambda:False,lambda s:False,lambda *a:None,now=deadline-1)
        self.assertEqual(self.calls,[(m.CPV13_RECOVERY,'resume_safe')])
        self.q.defer(m.CPV13_RECOVERY,'retry_scheduled','retry_scheduled',now=deadline-5,delay=1)
        self.q.claim('existing-owner',now=deadline-1)
        m.drive(self.q,{},run,lambda:False,lambda s:True,lambda *a:None,now=deadline+1)
        row=self.q.get(m.CPV13_RECOVERY)
        self.assertEqual((row['state'],row['owner']),('running','existing-owner'))
        self.assertEqual(len(self.calls),1)

    def test_cpv13_requires_exact_report_and_fresh_get_of_every_part(self):
        m=self.m; base=Path(self.tmp.name); now=m.epoch('2026-12-14T06:10:00+00:00')
        source=self.add_cpv13(now-3600)
        generic=dict(status='OK',verified=True,target=m.CPV13_SOURCE,receipt='monitor-predicate: no-op',at=now,source=source)
        self.assertFalse(m.completion_scope_matches(source,generic,operation=m.CPV13_RECOVERY))
        def unexpected_runner(*a):self.fail('An expired slot must not relaunch the producer or recovery worker')
        m.drive(self.q,{m.CPV13_SOURCE:generic},unexpected_runner,lambda:False,lambda s:False,lambda *a:None,now=now-2)
        self.assertEqual(self.q.get(m.CPV13_RECOVERY)['state'],'verifying')

        ids=['100','200']; texts=['Intraday original','Resumo']; hashes=[hashlib.sha256(t.encode()).hexdigest() for t in texts]
        state=base/'ares/state/creditoparaveiculo-report-deliveries.json'; state.parent.mkdir(parents=True)
        slot=dict(status='verified',thread_id=m.CPV13_REPORT_THREAD,message_ids=ids,message_sha256=hashes)
        state.write_text(json.dumps({'deliveries':{m.CPV13_SLOT:slot}}))
        artifact=base/'data/ares/meta-ads/reports/automated/Creditoparaveiculo-BR-CAR-BR/intraday/intraday-20261214T042000Z.json'
        artifact.parent.mkdir(parents=True)
        payload=dict(kind='intraday',generated_at_sp='2026-12-14T01:20:00-03:00',target_date='2026-12-14',
                     currency='USD',decision_mode='report_only_no_write',actions=[],discord_readback=dict(
                         thread_id=m.CPV13_REPORT_THREAD,message_ids=ids,ok=True,
                         messages=[dict(content_sha256=h) for h in hashes]))
        artifact.write_text(json.dumps(payload))
        by_id=dict(zip(ids,texts)); seen=[]
        def verify(*, mutate=lambda msg: msg, active=lambda source:False):
            def get(channel,mid):
                seen.append(mid)
                return mutate(dict(id=mid,channel_id=channel,author={'id':m.CPV13_BOT},
                                   timestamp='2026-12-14T04:21:00+00:00',content=by_id[mid]))
            observations={m.CPV13_SOURCE:generic}
            m.reconcile_cpv13_intraday(self.q,observations,get,active=active,base=base,profiles=base,now=now)
            return observations[m.CPV13_SOURCE]

        self.assertIs(verify(active=lambda source:True),generic); self.assertEqual(seen,[])
        self.assertIs(verify(mutate=lambda msg:{} if msg['id']=='200' else msg),generic)
        self.assertIs(verify(mutate=lambda msg:{**msg,'author':{'id':'999'}}),generic)
        self.assertIs(verify(mutate=lambda msg:{**msg,'content':'alterado'}),generic)
        payload['generated_at_sp']='2026-12-14T03:20:00-03:00'; artifact.write_text(json.dumps(payload))
        self.assertIs(verify(),generic)
        payload['generated_at_sp']='2026-12-14T01:20:00-03:00'; artifact.write_text(json.dumps(payload))
        seen.clear(); exact=verify()
        self.assertEqual(seen,ids)
        self.assertTrue(m.completion_scope_matches(source,exact,operation=m.CPV13_RECOVERY))
        m.drive(self.q,{m.CPV13_SOURCE:exact},unexpected_runner,lambda:False,lambda s:False,lambda *a:None,now=now,max_jobs=0)
        self.assertEqual(self.q.get(m.CPV13_RECOVERY)['state'],'completed_validated')

    def test_unknown_and_expired_job_only_diagnose(self):
        j=self.add(time_sensitive=True);self.run_drive();self.assertEqual(self.calls[0][1],'diagnose_only')

    def test_2fa_stays_visible_and_does_not_retry_blind_action(self):
        j=self.add();self.run_drive(result='Bloqueado: 2FA necessária no Facebook.')
        self.assertEqual(self.q.get(j['key'])['state'],'waiting_human');self.assertEqual(len(self.notices),1)
        self.calls.clear();self.run_drive();self.assertFalse(self.calls)

    def test_terminal_prefix_is_not_used_to_green_unknown(self):
        self.assertEqual(self.m.source_key_for_alert({'id':'100','embeds':[{'fields':[{'name':'Script','value':'`hermes:zeus:abc`'}]}]}),'native:zeus:abc')
        self.assertEqual(self.m.source_key_for_alert({'id':'101','embeds':[{'fields':[{'name':'Script','value':'`dtr-sb-daily-match-audit.sh`'}]}]}),'producer:dtr-sb-daily-match-audit.sh')

    def test_five_consecutive_dispatch_failures_stop_across_sources(self):
        for n in range(6):self.q.enqueue(f'fixture:job{n}',{'kind':'fixture'},'timeout',now=100+n)
        calls=[]
        def fail(*a):calls.append(a);raise TimeoutError('isolated fixture timeout')
        self.m.drive(self.q,{},fail,lambda:False,lambda s:False,lambda *a:None,now=200,max_jobs=6)
        self.assertEqual(len(calls),5)
        self.assertTrue(self.q.open())

    def test_busy_pc1_never_demotes_confirmation_gate(self):
        j=self.add();self.q.defer(j['key'],'blocked_decision','Critical Subset',now=150,delay=1)
        self.run_drive({},busy=True)
        self.assertEqual(self.q.get(j['key'])['state'],'blocked_decision')
        self.assertFalse(self.calls)

    def test_busy_pc1_keeps_auth_probe_only(self):
        j=self.add();self.q.enqueue(j['source_key'],{**json.loads(j['source']),'resource':'pc1'},'pc1_busy',now=150)
        self.q.defer(j['key'],'waiting_human','2FA',now=150,delay=1)
        self.run_drive({},busy=True)
        self.assertEqual(self.q.get(j['key'])['state'],'waiting_human')
        self.assertFalse(self.calls)

    def test_failed_blocker_notice_cannot_resume_business_work(self):
        j=self.add()
        def notify(*a):raise RuntimeError('fixture delivery unavailable')
        self.m.drive(self.q,{},lambda *a:'Bloqueado: 2FA necessária.',lambda:False,lambda s:False,notify,now=200,max_jobs=1)
        self.assertEqual(self.q.get(j['key'])['state'],'waiting_human')
        self.assertEqual(self.q.get(j['key'])['failures'],0)

    def test_dtr_no_post_validation_cannot_count_as_delivered_report(self):
        self.assertTrue(hasattr(self.m,'dtr_observation'),'Missing independent DTR delivery validator')
        obs=self.m.dtr_observation(base=Path(self.tmp.name),root=Path(self.tmp.name)/'delivery',now=200)
        self.assertEqual(obs['status'],'ERROR')
        self.assertFalse(obs['verified'])

    def test_collector_unavailable_is_explicit_not_empty_healthy(self):
        rows=self.m.monitor_observations('invalid monitor output',now=200)
        self.assertEqual(rows['service:monitor-observation']['status'],'UNKNOWN')


if __name__=='__main__':unittest.main()
