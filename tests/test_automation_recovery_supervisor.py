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
from mgs_finance_continuity import RECOVERIES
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

    def dec25_pc1_fixture(self, evening=False):
        m=self.m;base=Path(self.tmp.name)
        key,source_key,slot,directory=(
            ('95c0fc0195c3eb8265be07d8','native:zeus:2ee720363d7d:20261225T2102',
             '2026-12-25T21:02:00-05:00','cron-20261225T2102') if evening else
            (m.DEC25_PC1_KEY,m.DEC25_PC1_SOURCE,m.DEC25_PC1_SLOT,'cron-20261225T1402'))
        # An accepted production seal must never take the fixture's offline
        # transport branch into the live delivery adapter.
        self.enterContext(patch.dict(RECOVERIES, {key:(base/'runs'/key,'fixture-final-workbook.json')}))
        cp=base/'reports/meta-manual-payments-runs'/directory/'checkpoint-partial.json'
        cp.parent.mkdir(parents=True)
        cp.write_text(json.dumps(dict(source_key=source_key,scheduled_at=slot,
                                      state='waiting_resource_pc1_transport',pending_h_ids=['fixture'])))
        source=dict(kind='native',profile='zeus',job_id='2ee720363d7d',resource='pc1',
                    stage='pc1_outstanding_balance_and_card_events',scheduled_at=slot,
                    contract_hash=m.DEC25_PC1_HASH,checkpoint=str(cp))
        if evening:
            source.update(authority_message_id='1579207862499155989',thread_id='1563926766286803004',
                          origin_thread_id='1563926766286803004')
        row=dict(key=key,source_key=source_key,source=json.dumps(source),
                 observation='Pendente: PC1 offline no Tailscale.',needs_reconciliation=0)
        return base,source,row

    def test_dec25_explicit_offline_avoids_agent_after_native_guard(self):
        base,_,row=self.dec25_pc1_fixture()
        with patch.object(self.m,'build_prompt',return_value='validated') as guard, \
             patch.object(self.m,'pc1_peer_explicitly_offline',return_value=True), \
             patch.dict(self.m.os.environ,{'MGS_CONTINUITY_RUN_ROOT':str(base/'runs')}), \
             patch.object(self.m.subprocess,'Popen',side_effect=AssertionError('unexpected agent dispatch')) as spawn:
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

    def test_dec25_evening_explicit_offline_keeps_same_queue_without_agent(self):
        base,source,row=self.dec25_pc1_fixture(evening=True)
        profiles=base/'profiles';jobs=profiles/'zeus/cron/jobs.json';jobs.parent.mkdir(parents=True)
        jobs.write_text(json.dumps({'jobs':[{'id':source['job_id'],'last_dispatch':{'scheduled_at':source['scheduled_at']}}]}))
        with patch.object(self.m,'PROFILES',profiles), patch.object(self.m,'build_prompt',return_value='validated') as guard, \
             patch.object(self.m,'pc1_peer_explicitly_offline',return_value=True), \
             patch.dict(self.m.os.environ,{'MGS_CONTINUITY_RUN_ROOT':str(base/'runs')}), \
             patch.object(self.m.subprocess,'Popen',side_effect=AssertionError('unexpected agent dispatch')) as spawn:
            result=self.m.run_worker(row,'resume_safe',base=base)
        guard.assert_called_once_with(row,'resume_safe',base)
        spawn.assert_not_called()
        self.assertEqual(self.m.disposition(result),'waiting_resource')

    def test_dec25_evening_shortcut_cannot_mask_later_dispatch_or_other_authority(self):
        base,source,row=self.dec25_pc1_fixture(evening=True)
        profiles=base/'profiles';jobs=profiles/'zeus/cron/jobs.json';jobs.parent.mkdir(parents=True)
        with patch.object(self.m,'PROFILES',profiles), \
             patch.object(self.m,'pc1_peer_explicitly_offline',return_value=True) as probe:
            jobs.write_text(json.dumps({'jobs':[{'id':source['job_id'],'last_dispatch':{'scheduled_at':'2026-12-26T08:02:00-05:00'}}]}))
            self.assertFalse(self.m.dec25_pc1_transport_only(row,'resume_safe',source,base))
            jobs.write_text(json.dumps({'jobs':[{'id':source['job_id'],'last_dispatch':{'scheduled_at':source['scheduled_at']}}]}))
            self.assertFalse(self.m.dec25_pc1_transport_only(row,'resume_safe',dict(source,authority_message_id='other'),base))
        probe.assert_not_called()

    def test_dec25_evening_reconciled_wait_keeps_reconcile_gate_and_rejects_drift(self):
        base,source,row=self.dec25_pc1_fixture(evening=True)
        q=self.q
        q.db.execute('INSERT INTO requests(key,source_key,source,state,cause,created,updated,due,observation,needs_reconciliation) VALUES(?,?,?,?,?,?,?,?,?,?)',
                     (row['key'],row['source_key'],row['source'],'retry_scheduled','retry_scheduled',100,100,200,row['observation'],1))
        row=q.get(row['key'])
        profiles=base/'profiles';jobs=profiles/'zeus/cron/jobs.json';jobs.parent.mkdir(parents=True)
        job={'id':source['job_id'],'last_dispatch':{'scheduled_at':source['scheduled_at']}}
        jobs.write_text(json.dumps({'jobs':[job]}))
        runs=base/'runs';work=runs/row['key'];work.mkdir(parents=True)
        state=base/'data/meta-manual-payments';state.mkdir(parents=True)
        ledger_names=('pc1-pay-now-ledger.json','pc1-card-ledger.json')
        for name in ledger_names:(state/name).write_bytes(b'{}')
        worker={'pid':123,'start_ticks':'42','started':199}
        worker_file=work/'worker.json'
        worker_file.write_text(json.dumps(dict(worker,state='finished',returncode=0)))
        checkpoint=Path(source['checkpoint']);before=checkpoint.read_bytes()
        with patch.object(self.m,'PROFILES',profiles), patch.object(self.m,'build_prompt',return_value='validated'), \
             patch.dict(self.m.os.environ,{'MGS_CONTINUITY_RUN_ROOT':str(runs)}), \
             patch.object(self.m,'pc1_peer_explicitly_offline',return_value=True) as offline, \
             patch.object(self.m.subprocess,'Popen',side_effect=AssertionError('unexpected agent dispatch')):
            gate=self.m.dec25_pc1_transport_only
            self.assertFalse(gate(row,'reconcile_first',source,base))
            (work/'pc1-offline-reconciliation.json').write_text(json.dumps(dict(
                status='readback_verified_pc1_offline',source_key=row['source_key'],contract_hash=source['contract_hash'],
                worker=worker,checkpoint_sha256=hashlib.sha256(before).hexdigest(),
                ledger_sha256={name:hashlib.sha256(b'{}').hexdigest() for name in ledger_names})))
            self.assertEqual(self.m.drive(q,{},lambda r,mode:self.m.run_worker(r,mode,base=base),
                                          lambda:False,lambda _:False,lambda *_:self.fail('notified'),now=200),1)
            waiting=q.get(row['key'])
            self.assertEqual((waiting['state'],waiting['needs_reconciliation'],waiting['due'],waiting['delivery_id']),
                             ('waiting_resource',1,500,None))
            offline.return_value=False
            self.assertFalse(gate(waiting,'reconcile_first',source,base))
            offline.return_value=True
            self.assertFalse(gate(waiting,'probe_only',source,base))
            self.assertFalse(gate(dict(waiting,delivery_id='accepted'),'reconcile_first',source,base))
            jobs.write_text(json.dumps({'jobs':[dict(job,fire_claim={'by':'native'})]}))
            self.assertFalse(gate(waiting,'reconcile_first',source,base))
            jobs.write_text(json.dumps({'jobs':[job]}))
            worker_file.write_text(json.dumps(dict(worker,started=201,state='finished',returncode=0)))
            self.assertFalse(gate(waiting,'reconcile_first',source,base))
            worker_file.write_text(json.dumps(dict(worker,state='finished',returncode=0)))
            checkpoint.write_bytes(before+b'\n')
            self.assertFalse(gate(waiting,'reconcile_first',source,base))
            checkpoint.write_bytes(before)
            (state/ledger_names[0]).write_bytes(b'{"fresh":true}')
            self.assertFalse(gate(waiting,'reconcile_first',source,base))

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

    def test_dec25_evening_reconciled_successor_defers_only_with_exact_readback(self):
        base,source,row=self.dec25_pc1_fixture(evening=True)
        row['needs_reconciliation']=1
        profiles=base/'profiles';jobs=profiles/'zeus/cron/jobs.json';jobs.parent.mkdir(parents=True)
        dispatch={'scheduled_at':self.m.DEC25_EVENING_RECONCILED_SUCCESSOR,'kind':'on_time'}
        job={'id':source['job_id'],'last_dispatch':dispatch,'last_run_at':'2026-12-26T08:06:25-05:00'}
        jobs.write_text(json.dumps({'jobs':[job]}))
        runs=base/'runs';work=runs/row['key'];work.mkdir(parents=True)
        checkpoint=Path(source['checkpoint']);state=base/'data/meta-manual-payments';state.mkdir(parents=True)
        ledgers=('pc1-pay-now-ledger.json','pc1-card-ledger.json')
        for name in ledgers:(state/name).write_bytes(b'{}')
        worker={'pid':123,'start_ticks':'42','started':199}
        (work/'worker.json').write_text(json.dumps(dict(worker,state='finished',returncode=0)))
        periods=('cron-20261225T2102','cron-20261226T0802')
        for period in periods:
            p=checkpoint.parent.parent/period/'financial-validation-partial.json'
            p.parent.mkdir(exist_ok=True);p.write_text(period)
        common=dict(status='readback_verified_pc1_offline',source_key=row['source_key'],contract_hash=source['contract_hash'],
                    worker=worker,checkpoint_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
                    ledger_sha256={name:hashlib.sha256(b'{}').hexdigest() for name in ledgers})
        proof=dict(common,last_dispatch=dispatch,last_run_at=job['last_run_at'],original_partial_matches_successor_baseline=True,
                   live_matches_successor_partial=True,frozen_gids=[271321738,554305337,1293802358],final_delivery_present=False,
                   partial_receipt_sha256={p:hashlib.sha256(p.encode()).hexdigest() for p in periods})
        (work/'pc1-offline-reconciliation.json').write_text(json.dumps(common))
        successor=work/'pc1-offline-reconciliation-after-20261226T0802.json'
        with patch.object(self.m,'PROFILES',profiles),patch.object(self.m,'build_prompt',return_value='validated'), \
             patch.dict(self.m.os.environ,{'MGS_CONTINUITY_RUN_ROOT':str(runs)}), \
             patch.object(self.m,'pc1_peer_explicitly_offline',return_value=True) as offline, \
             patch.object(self.m.subprocess,'Popen',side_effect=AssertionError('unexpected agent dispatch')):
            gate=lambda: self.m.dec25_pc1_transport_only(row,'reconcile_first',source,base)
            self.assertFalse(gate())
            successor.write_text(json.dumps(proof))
            offline.return_value=False
            self.assertFalse(gate())
            offline.return_value=True
            self.assertEqual(self.m.disposition(self.m.run_worker(row,'reconcile_first',base=base)),'waiting_resource')
            self.assertFalse(self.m.dec25_pc1_transport_only(dict(row,needs_reconciliation=0),'resume_safe',source,base))
            for change in ({'live_matches_successor_partial':False},{'final_delivery_present':True},{'frozen_gids':[]}):
                successor.write_text(json.dumps(dict(proof,**change)))
                self.assertFalse(gate())
            successor.write_text(json.dumps(proof))
            for change in ({'last_dispatch':dict(dispatch,kind='changed')},
                           {'last_dispatch':{'scheduled_at':'2026-12-26T14:02:00-05:00'}},
                           {'fire_claim':{'by':'new-native-writer'}},{'last_run_at':'changed'}):
                jobs.write_text(json.dumps({'jobs':[dict(job,**change)]}));self.assertFalse(gate())
            jobs.write_text(json.dumps({'jobs':[job]}))
            (checkpoint.parent.parent/periods[1]/'financial-validation-partial.json').write_text('changed')
            self.assertFalse(gate())

    def test_dec26_morning_offline_wait_is_bound_to_reconciled_worker_and_scope(self):
        m=self.m;base=Path(self.tmp.name);q=self.q
        run=base/'reports/meta-manual-payments-runs/cron-20261226T0802';run.mkdir(parents=True)
        root=base/'runs'/m.DEC26_MORNING_PC1_KEY;root.mkdir(parents=True)
        profiles=base/'profiles';jobs=profiles/'zeus/cron/jobs.json';jobs.parent.mkdir(parents=True)
        job=dict(id='2ee720363d7d',enabled=True,state='scheduled',last_dispatch={'scheduled_at':m.DEC26_MORNING_PC1_SLOT},last_run_at='finished-run')
        jobs.write_text(json.dumps({'jobs':[job]}));digest=m.native_contract_hash(job)
        checkpoint=run/'checkpoint-partial.json'
        checkpoint.write_text(json.dumps(dict(source_key=m.DEC26_MORNING_PC1_SOURCE,scheduled_at=m.DEC26_MORNING_PC1_SLOT,
                                              state='waiting_resource_pc1_transport',pending_h_ids=['h'],pending_d_events=['d'])))
        source=dict(kind='native',profile='zeus',job_id=job['id'],resource='pc1',stage='pc1_outstanding_balance_and_card_events',
                    authority_message_id='1579207862499155989',thread_id='1563926766286803004',origin_thread_id='1563926766286803004',
                    scheduled_at=m.DEC26_MORNING_PC1_SLOT,contract_hash=digest,checkpoint=str(checkpoint),time_sensitive=False)
        row=dict(key=m.DEC26_MORNING_PC1_KEY,source_key=m.DEC26_MORNING_PC1_SOURCE,source=json.dumps(source),
                 previous_state='retry_scheduled',observation='Pendente: o PC1 continua offline.')
        q.db.execute('INSERT INTO requests(key,source_key,source,state,cause,created,updated,due,observation) VALUES(?,?,?,?,?,?,?,?,?)',
                     (row['key'],row['source_key'],row['source'],'retry_scheduled','retry_scheduled',100,100,200,row['observation']))
        files={'checkpoint':checkpoint,'partial_receipt':run/'financial-validation-partial.json',
               'partial_workbook':run/'workbook-partial-readback.json'}
        state=base/'data/meta-manual-payments';state.mkdir(parents=True)
        files.update({name:state/name for name in ('digital-trust-workbook-contract.json','pc1-pay-now-ledger.json','pc1-card-ledger.json')})
        for name,path in files.items():
            if name!='checkpoint':path.write_text(name)
        worker={'pid':123,'start_ticks':'42','started':175}
        worker_file=root/'worker.json';worker_file.write_text(json.dumps(dict(worker,state='finished',returncode=0)))
        proof=dict(operation_key=row['key'],source_key=row['source_key'],contract_hash=digest,worker=worker,last_dispatch=job['last_dispatch'],
                   last_run_at=job['last_run_at'],live_matches_partial=True,frozen_gids=[271321738,554305337,1293802358],
                   partial_delivery_id='1586369599836786809',final_delivery_present=False,
                   sha256={name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in files.items()})
        receipt=root/m.DEC26_MORNING_PC1_READBACK
        with patch.object(m,'PROFILES',profiles),patch.object(m,'DEC25_PC1_HASH',digest), \
             patch.dict(RECOVERIES,{row['key']:(root,'test-final-workbook.json')}), \
             patch.dict(m.os.environ,{'MGS_CONTINUITY_RUN_ROOT':str(root.parent)}), \
             patch.object(m,'pc1_peer_explicitly_offline',return_value=True) as offline, \
             patch.object(m.subprocess,'Popen',side_effect=AssertionError('unexpected agent dispatch')) as spawn:
            gate=lambda r=row,mode='resume_safe',s=source:m.dec26_morning_pc1_transport_only(r,mode,s,base)
            self.assertFalse(gate())
            receipt.write_text(json.dumps(proof))
            self.assertEqual(m.drive(q,{},lambda r,mode:m.run_worker(r,mode,base=base),lambda:False,lambda _:False,
                                     lambda *_:self.fail('notified'),now=200,max_jobs=1),1)
            wait=q.get(row['key']); self.assertEqual((wait['state'],wait['due'],wait['failures'],wait['delivery_id']),('waiting_resource',500,0,None))
            spawn.assert_not_called()
            offline.return_value=False
            self.assertFalse(gate())
            offline.return_value=True
            for mode in ('probe_only','verify_only','reconcile_first','diagnose_only'):self.assertFalse(gate(mode=mode))
            self.assertFalse(gate(dict(row,needs_reconciliation=1)))
            self.assertFalse(gate(dict(row,delivery_id='accepted')))
            self.assertFalse(gate(s=dict(source,authority_message_id='other')))
            self.assertFalse(gate(s=dict(source,stage='final_delivery')))
            for change in ({'fire_claim':{'by':'writer'}},{'enabled':False},{'prompt':'changed'},
                           {'last_dispatch':{'scheduled_at':'2026-12-26T14:02:00-05:00'}}):
                jobs.write_text(json.dumps({'jobs':[dict(job,**change)]}));self.assertFalse(gate())
            jobs.write_text(json.dumps({'jobs':[job]}))
            for change in ({'state':'running'},{'returncode':1},{'started':199}):
                worker_file.write_text(json.dumps({**worker,'state':'finished','returncode':0,**change}));self.assertFalse(gate())
            worker_file.write_text(json.dumps(dict(worker,state='finished',returncode=0)))
            receipt.write_text(json.dumps(dict(proof,final_delivery_present=True)));self.assertFalse(gate())
            receipt.write_text(json.dumps(proof))
            for path in files.values():
                original=path.read_bytes();path.write_bytes(original+b' ');self.assertFalse(gate());path.write_bytes(original)
            self.assertTrue(gate())
            # A completed native successor explains the changed partial grid and
            # regroup pointer; its own partial notice can never close the morning.
            later=run.parent/'cron-20261226T1402';later.mkdir()
            regroup=run.parent/'regroup-20261226T140409891904';regroup.mkdir()
            later_job={**job,'last_dispatch':{'scheduled_at':m.DEC26_MORNING_RECONCILED_SUCCESSOR},
                       'last_status':'ok','last_run_at':'later-finished-run'}
            jobs.write_text(json.dumps({'jobs':[later_job]}))
            self.assertFalse(gate())
            contract='digital-trust-workbook-contract.json'
            before={'sheet_id':794137639,'last_regroup_report':'morning'}
            (later/'contract-before.json').write_text(json.dumps(before));files[contract].write_text(json.dumps(before))
            proof['sha256'][contract]=hashlib.sha256(files[contract].read_bytes()).hexdigest()
            receipt.write_text(json.dumps(proof))
            files[contract].write_text(json.dumps({**before,'last_regroup_report':str(regroup)}))
            log=json.dumps(dict(run_dir=str(regroup),status='regroup_validated',changes=[],meta_writes=0,payments_executed=0))
            (later/'regroup_funding.log').write_text(log);(regroup/'receipt.json').write_text(log)
            for name in ('checkpoint-partial.json','financial-validation-partial.json','workbook-before.json','workbook-partial-readback.json'):
                (later/name).write_text(name)
            _,inputs,_=m.dec26_morning_successor_inputs(run)
            newer=dict(proof,authority_message_id=source['authority_message_id'],checkpoint=str(checkpoint),
                       last_dispatch=later_job['last_dispatch'],last_run_at=later_job['last_run_at'],
                       original_partial_matches_successor_baseline=True,live_matches_successor_partial=True,
                       successor_partial_delivery_id='1586460213672804392',
                       sha256={n:hashlib.sha256(p.read_bytes()).hexdigest() for n,p in files.items()},
                       successor_sha256={n:hashlib.sha256(p.read_bytes()).hexdigest() for n,p in inputs.items()})
            successor_receipt=root/m.DEC26_MORNING_SUCCESSOR_READBACK
            successor_receipt.write_text(json.dumps(newer))
            self.assertTrue(gate())
            self.assertEqual(m.drive(q,{},lambda r,mode:m.run_worker(r,mode,base=base),lambda:False,lambda _:False,
                                     lambda *_:self.fail('notified'),now=500,max_jobs=1),1)
            wait=q.get(row['key']); self.assertEqual((wait['state'],wait['failures'],wait['delivery_id']),('waiting_resource',0,None))
            spawn.assert_not_called()
            for field,value in (('live_matches_successor_partial',False),('original_partial_matches_successor_baseline',False),
                                ('successor_partial_delivery_id','1586369599836786809'),('last_run_at','unknown')):
                successor_receipt.write_text(json.dumps({**newer,field:value})); self.assertFalse(gate())
            successor_receipt.write_text(json.dumps(newer))
            for path in inputs.values():
                raw=path.read_bytes();path.write_bytes(raw+b' ');self.assertFalse(gate());path.write_bytes(raw)
            (later/'financial-validation.json').write_text('{}');self.assertFalse(gate())
            (later/'financial-validation.json').rename(later/'fixture-final-marker')

            # A second later partial must chain through the first; it does not
            # discharge H/D or substitute its notice for the original report.
            latest_slot='2026-12-26T21:02:00-05:00'
            latest=run.parent/'cron-20261226T2102';latest.mkdir()
            latest_regroup=run.parent/'regroup-20261226T210401687855';latest_regroup.mkdir()
            latest_job={**later_job,'last_dispatch':{'scheduled_at':latest_slot},'last_run_at':'latest-finished-run'}
            jobs.write_text(json.dumps({'jobs':[latest_job]}))
            first_baseline=inputs['successor_baseline']
            first_baseline.write_bytes(files['partial_workbook'].read_bytes())
            newer['successor_sha256']['successor_baseline']=hashlib.sha256(first_baseline.read_bytes()).hexdigest()
            successor_receipt.write_text(json.dumps(newer))
            (latest/'contract-before.json').write_bytes(files[contract].read_bytes())
            files[contract].write_text(json.dumps({**before,'last_regroup_report':str(latest_regroup)}))
            latest_log=json.dumps(dict(run_dir=str(latest_regroup),status='regroup_validated',changes=[],meta_writes=0,payments_executed=0))
            (latest/'regroup_funding.log').write_text(latest_log);(latest_regroup/'receipt.json').write_text(latest_log)
            for name in ('checkpoint-partial.json','financial-validation-partial.json','workbook-partial-readback.json'):
                (latest/name).write_text('latest '+name)
            (latest/'workbook-before.json').write_bytes(inputs['successor_partial_workbook'].read_bytes())
            _,latest_inputs,_=m.dec26_morning_successor_inputs(run,'2102')
            latest_receipt=root/'pc1-offline-reconciliation-after-20261226T2102.json'
            self.assertFalse(gate())
            last=dict(newer,last_dispatch=latest_job['last_dispatch'],last_run_at=latest_job['last_run_at'],
                      first_successor_partial_matches_latest_baseline=True,
                      first_successor_partial_delivery_id=newer['successor_partial_delivery_id'],
                      first_successor_proof_sha256=hashlib.sha256(successor_receipt.read_bytes()).hexdigest(),
                      successor_partial_delivery_id='1586565852260466781',
                      sha256={n:hashlib.sha256(p.read_bytes()).hexdigest() for n,p in files.items()},
                      successor_sha256={n:hashlib.sha256(p.read_bytes()).hexdigest() for n,p in latest_inputs.items()})
            latest_receipt.write_text(json.dumps(last))
            self.assertTrue(gate())
            self.assertEqual(m.drive(q,{},lambda r,mode:m.run_worker(r,mode,base=base),lambda:False,lambda _:False,
                                    lambda *_:self.fail('notified'),now=800,max_jobs=1),1)
            wait=q.get(row['key']);self.assertEqual((wait['state'],wait['due'],wait['failures'],wait['delivery_id']),('waiting_resource',1100,0,None))
            spawn.assert_not_called()
            offline.return_value=False
            self.assertFalse(gate())
            offline.return_value=True
            for field,value in (('first_successor_proof_sha256','wrong'),('first_successor_partial_delivery_id','1586565852260466781'),
                                ('first_successor_partial_matches_latest_baseline',False),('final_delivery_present',True)):
                latest_receipt.write_text(json.dumps({**last,field:value}));self.assertFalse(gate())
            baseline=latest_inputs['successor_baseline'];original=baseline.read_bytes()
            baseline.write_bytes(original+b'drift')
            latest_receipt.write_text(json.dumps({**last,'successor_sha256':{**last['successor_sha256'],
                                                   'successor_baseline':hashlib.sha256(baseline.read_bytes()).hexdigest()}}))
            self.assertFalse(gate())
            baseline.write_bytes(original);latest_receipt.write_text(json.dumps(last))
            self.assertTrue(gate())

    def test_worker_cleanup_rejects_reserved_or_coercible_process_ids(self):
        class CoerciblePID:
            def __index__(self):return 1
        base=Path(self.tmp.name);row=dict(key='fixture',source_key='fixture:pid',source='{"profile":"zeus"}')
        with patch.object(self.m,'build_prompt',return_value='validated'), \
             patch.dict(self.m.os.environ,{'MGS_CONTINUITY_RUN_ROOT':str(base/'runs')}), \
             patch.object(self.m.subprocess,'Popen') as spawn, \
             patch.object(self.m.os,'killpg',side_effect=AssertionError('unexpected signal')) as kill:
            for pid in (0,1,-1,True,CoerciblePID()):
                with self.subTest(pid=pid):
                    spawn.return_value.pid=pid
                    with self.assertRaisesRegex(RuntimeError,'invalid isolated worker PID'):
                        self.m.run_worker(row,'resume_safe',base=base)
            spawn.return_value.communicate.assert_not_called()
        kill.assert_not_called();self.assertFalse((base/'runs/fixture/worker.json').exists())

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
