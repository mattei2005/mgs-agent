"""Read-only seal for the 26 Dec 21:02 occurrence after its exact predecessor."""
from datetime import datetime
from decimal import Decimal
from pathlib import Path


def verify(base, contract, book):
    import mgs_finance_continuity as f
    from mgs_finance_dec26_morning import _authored_without_delta

    key = f.DEC26_EVENING_KEY
    source, digest, slot, notice = f.ACTIVE_OCCURRENCES[key]
    root, native = base / f.DEC26_EVENING_RUN, base / f.DEC26_EVENING_NATIVE_RUN
    morning = base / f.DEC26_MORNING_RUN
    pub = root / 'd-canonical-publication'
    load, sha = f.load, f.sha
    cp = load(native / 'checkpoint-partial.json')
    old = load(native / 'contract-before.json')
    assert all(old[k] == contract[k] for k in ('account_ids', 'pay_now_account_ids', 'archived_account_ids', 'recurring_scope', 'balance_views', 'spreadsheet_id', 'sheet_id', 'business_id', 'thread_id', 'h_source', 'month_since', 'month_until', 'payments_authorized'))
    assert not contract['payments_authorized'] and not contract['balance_views']['enabled'] and contract['recurring_scope']['mode'] == 'active_tab_only'
    assert (cp['source_key'], cp['thread_id'], cp['scheduled_at']) == (source, f.THREAD, slot)
    auth_path = root / 'canonical-authority-readback.json'
    auth = load(auth_path)
    assert auth['operation_key'] == key
    assert set(auth['authority']) == {'1569193434189668453','1563960345826037821','1575022093777637377','1575252034100138135','1579207862499155989','1570815017794674749','1586594544970104953'}
    assert all(v['actor'] == '344196393512075265' and len(v['sha256']) == 64 and v['thread'] == ('1569185140502954077' if k == '1569193434189668453' else f.THREAD) for k,v in auth['authority'].items())
    previous_path = morning / 'recovery-financial-validation.json'
    previous = load(previous_path)
    delivery = load(morning / 'independent-delivery-readback.json')
    assert delivery['verified'] is True and delivery['operation'] == f.DEC26_MORNING_KEY and delivery['target'] == f.ACTIVE_OCCURRENCES[f.DEC26_MORNING_KEY][0]
    assert previous['business_refresh_complete'] and previous['validated_metrics_at'] == load(Path(previous['metrics_receipt']))['collected_at']
    assert previous['validated_metrics_at'] == load(Path(load(native / 'financial-validation-partial.json')['metrics_run']) / 'plan.json')['collected_at']
    for k in ('metrics_receipt','structural_receipt'):
        assert sha(previous[k]) == previous[k + '_sha256']
    read_path, bound_path, api_path = pub/'sheet-readback.json', pub/'event-binding.json', root/'d-remaining-event-api.json'
    read, binding, api = map(load, (read_path, bound_path, api_path))
    assert all((p['operation_key'], p['source_key']) == (key,source) for p in (read,binding,api))
    aid = read['account_id']
    h_ids = set(contract['pay_now_account_ids'])
    d_ids = {p['account_id'] for p in cp['pending_d_events']}
    prior_d = set(previous['D_original_events_reconciled'])
    assert set(cp['pending_h_ids']) == set(previous['h_read_times']) == set(read['H_already_validated']) == h_ids
    assert d_ids - prior_d == {aid} and prior_d == set(read['D_predecessor_already_validated'])
    assert read['status'] == 'D_published_GET_verified' and not read['D_account_ids_remaining'] and not (read['meta_writes'] or read['payments'])
    assert read['event_binding_sha256'] == sha(bound_path) and read['snapshot_sha256'] == sha(pub/'all-tabs-after.json')
    assert binding['account_id'] == aid and binding['business_id'] == contract['business_id'] and binding['exact_visual_asset_and_payment_account']
    assert all(sha(p) == h for p,h in binding['source_artifacts'].items()) and binding['source_artifacts'][str(api_path)] == sha(api_path)
    assert api['actor_verified'] and not api['meta_writes'] and api['pages'] >= 1 and api['cutoff'] == previous['validated_metrics_at']
    assert set(api['resolved']) == {aid}
    event_map = {e['transaction_id']: e for e in api['resolved'][aid]}
    assert len(event_map) == len(api['resolved'][aid]) and event_map == {r:v['event'] for r,v in binding['events'].items()}
    classes = {}
    for e in binding['events'].values():
        evt = e['event']; kind = e['classification']
        assert kind not in classes and evt['currency'] == 'USD' and evt['within_slot']
        assert datetime.fromisoformat(api['prior_proof_at']) < datetime.fromisoformat(evt['event_time']) <= datetime.fromisoformat(api['cutoff']) < datetime.fromisoformat(binding['read_at'])
        assert evt['local_date'] == datetime.strptime(e['date'],'%b %d, %Y').date().isoformat()
        assert Decimal(evt['amount_minor']) == Decimal(e['amount'].replace('$','').replace(',',''))*100
        classes[kind] = e
    assert set(classes) == {'paid_card','advertising_credit'} and classes['advertising_credit']['method'] == 'Ad credit'
    card = classes['paid_card']
    ledgers = base / 'data/meta-manual-payments'
    ledger_path = ledgers / 'pc1-card-ledger.json'
    ledger = load(ledger_path)['accounts']
    assert sha(ledger_path) == read['ledger_sha256']
    latest = ledger[aid]['latest_card']
    assert ledger[aid]['read_at'] == binding['read_at'] and (latest['date'], latest['method'], latest['status']) == (card['date'], card['method'], 'Paid')
    assert Decimal(latest['amount'])*100 == Decimal(card['event']['amount_minor'])
    sheets = lambda b: {s['properties']['sheetId']:s for s in b['sheets']}
    pre, morning_sheets, current = map(sheets,(load(native/'workbook-before.json'),load(morning/'historical-final-workbook.json'),book))
    gid = contract['sheet_id']; frozen=set(pre)-{gid}
    assert len(frozen)==3 and set(pre)==set(morning_sheets)==set(current)
    assert all(pre[i]==morning_sheets[i]==current[i] for i in frozen)
    assert set(f.account_rows(current[contract['recurring_scope']['archive_sheet_id']])) == set(contract['archived_account_ids'])
    assert _authored_without_delta(morning_sheets[gid],{aid}) == _authored_without_delta(current[gid],{aid})
    rows, before = (f.account_rows(b[gid]) for b in (current,morning_sheets))
    assert set(rows)==set(before)==set(contract['account_ids']) and api['prior_proof_at'] in before[aid][3]['note']
    assert all(row == before[i] for i,row in rows.items() if i!=aid)
    assert all(cell == before[aid][i] for i,cell in enumerate(rows[aid]) if i!=3)
    h = load(ledgers/'pc1-pay-now-ledger.json')['accounts']
    assert set(h) == h_ids
    for i,row in rows.items():
        charge = ledger.get(i,{}).get('latest_card')
        d = row[3].get('userEnteredValue')
        if d:
            assert charge and charge['status']=='Paid' and Decimal(str(d['numberValue'])) == Decimal(charge['amount'])
            assert all(v in row[3]['note'] for v in (charge['date'],charge['method'],ledger[i]['read_at']))
        else:
            assert not charge
        if i in h_ids:
            assert h[i]['source'] == contract['h_source'] and h[i]['read_at']==previous['h_read_times'][i] and Decimal(str(row[7]['userEnteredValue']['numberValue']))==Decimal(h[i]['amount'])
            assert all(v in row[7]['note'] for v in (i,h[i]['read_at'],h[i]['source'],contract['business_id']))
    assert str(pub/'activity-proof.json') in rows[aid][3]['note']
    struct = root/'canonical-final-structural.json'; s=load(struct)
    assert (s['status'],s['sheet_id'],s['accounts'],s['groups'],s['currency'])==('snapshot_readback_pass',gid,len(rows),previous['groups'],'USD')
    assert s['pay_now_values_present']==len(h_ids) and s['totals_validated_columns']==list('FGHIJ') and s['all_account_billing_links_checked']
    assert not any(s[k] for k in ('google_write_calls','meta_calls','payments_executed','pending_new_h_rows'))
    return previous | {'continuity_key':key,'source_key':source,'scheduled_at':slot,'native_contract_hash':digest,'original_notice_id':notice,
                       'D_original_events_reconciled':sorted(d_ids),'later_slot_pending_d':[], 'pending_ui':[],
                       'D_api_rechecked_at':api['checked_at'],'historical_blank_d':sorted(i for i,r in rows.items() if not r[3].get('userEnteredValue')),
                       'structural_receipt':str(struct),'structural_receipt_sha256':sha(struct),'sheet_delta_cells':1,
                       'snapshot_sha256':read['snapshot_sha256'],'evidence_sha256':{str(p):sha(p) for p in (auth_path,previous_path,read_path,bound_path,api_path,native/'checkpoint-partial.json')}}


def verify_prior_slot(base, contract, book, *, key):
    """Bind a pinned earlier slot to the verified 26 Dec publication, without replay."""
    import mgs_finance_continuity as f
    from zoneinfo import ZoneInfo

    assert key in f.DEC26_PRIOR_SCOPES
    source, digest, slot, notice = f.ACTIVE_OCCURRENCES[key]
    root, native = base / f.RECOVERIES[key][0], base / f.HISTORICAL_FINANCE[key][0]
    load, sha = f.load, f.sha
    evidence_path = root / 'same-slot-reconciliation.json'
    evidence = load(evidence_path)
    assert (evidence['operation_key'], evidence['source_key'], evidence['contract_hash'], evidence['scheduled_at'], evidence['original_notice_id']) == (key, source, digest, slot, notice)
    assert evidence['status'] == 'live_sheet_and_original_D_api_reconciled' and evidence['live_successor_full_readback']
    assert not any(evidence[k] for k in ('prior_delivery_candidates','D_pending','meta_writes','sheets_writes','discord_writes'))
    authority = evidence['authority']
    assert set(authority) == {'1569193434189668453','1563960055504838767','1563960345826037821','1575022093777637377','1575252034100138135','1579207862499155989','1570815017794674749'}
    assert all(v['actor']=='344196393512075265' and v['thread']==('1569185140502954077' if a=='1569193434189668453' else f.THREAD) and len(v['sha256'])==64 for a,v in authority.items())
    cp_path = native / 'checkpoint-partial.json'
    cp, old, partial = map(load, (cp_path, native/'contract-before.json', native/'financial-validation-partial.json'))
    assert (cp['source_key'], cp['thread_id'], cp['scheduled_at'], sha(cp_path)) == (source, f.THREAD, slot, evidence['original_checkpoint_sha256'])
    core = ('account_ids','pay_now_account_ids','archived_account_ids','recurring_scope','balance_views','spreadsheet_id','sheet_id','business_id','thread_id','h_source','month_since','month_until','payments_authorized')
    assert all(old[k] == contract[k] for k in core)
    plan_path = Path(partial['metrics_run'])/'plan.json'
    assert str(plan_path) == evidence['original_metrics_plan'] and sha(plan_path) == evidence['original_metrics_plan_sha256']
    plan = load(plan_path)
    assert plan['pending_ui'] == partial['pending_ui'] == cp['pending_d_events']
    cutoff = datetime.fromisoformat(plan['collected_at'])
    assert plan['collected_at'] == evidence['original_metrics_collected_at'] and datetime.fromisoformat(slot) <= cutoff

    successor_dir = base / f.DEC26_EVENING_RUN
    successor, _ = f.validate(base, reader=lambda _:book, key=f.DEC26_EVENING_KEY)
    assert successor == verify(base, contract, book)
    delivered = load(successor_dir/'independent-delivery-readback.json')
    assert delivered['verified'] and (delivered['operation'],delivered['target'],delivered['message_id']) == (f.DEC26_EVENING_KEY, successor['source_key'], evidence['successor_report_verified_id'])
    tabs = lambda b:{s['properties']['sheetId']:s for s in b['sheets']}
    initial, current = tabs(load(native/'workbook-before.json')), tabs(book)
    sid = contract['sheet_id']
    frozen = set(initial)-{sid}
    assert set(initial)==set(current) and sorted(frozen)==evidence['frozen_gids'] and all(initial[g]==current[g] for g in frozen)
    assert set(f.account_rows(current[contract['recurring_scope']['archive_sheet_id']])) == set(contract['archived_account_ids'])
    h_ids = set(cp['pending_h_ids'])
    assert h_ids == set(evidence['H_already_validated']) == set(contract['pay_now_account_ids']) == set(successor['h_read_times'])
    assert all(datetime.fromisoformat(t)>cutoff for t in successor['h_read_times'].values())
    ledgers = {str(base/'data/meta-manual-payments'/n) for n in ('pc1-pay-now-ledger.json','pc1-card-ledger.json','september-invoice-ledger.json')}
    assert set(evidence['ledger_sha256']) == ledgers and all(sha(p)==h for p,h in evidence['ledger_sha256'].items())

    api_path = root/'final-api.json'
    api = load(api_path)
    assert (str(api_path),sha(api_path),api['operation_key'],api['source_key']) == (evidence['final_api'],evidence['final_api_sha256'],key,source)
    assert api['actor_verified'] and not api['unmatched_events'] and not api['meta_writes']
    if key in (f.DEC25_MORNING_KEY, f.DEC25_AFTERNOON_KEY):
        assert (api['original_cutoff'],api['original_plan_sha256']) == (plan['collected_at'],sha(plan_path))
    ids = {d['account_id'] for d in cp['pending_d_events']}
    assert ids == set(evidence['D_original_events_verified']) == set(api['sources']) == set(api['resolved']) <= set(successor['D_original_events_reconciled'])
    morning_dir = base / f.DEC26_MORNING_RUN
    proved = load(morning_dir/'d-canonical-publication/final-api.json')['sources']
    before, rows = f.account_rows(plan['before']['sheets'][0]), f.account_rows(current[sid])
    by_id = {p['id']:p for p in plan['planned']}
    refs = set()
    for aid, src in api['sources'].items():
        assert src == proved[aid] and f.sha(src['proof']['path']) == src['proof']['sha256']
        evt = api['resolved'][aid]['event']
        assert evt == src['event'] | {'amount_minor':str(src['event']['amount_minor'])} and api['resolved'][aid]['pages'] >= 1
        ref = evt['transaction_id']
        assert ref and ref not in refs
        refs.add(ref)
        at = datetime.fromisoformat(evt['event_time'])
        assert datetime.fromisoformat(src['start']) < at <= cutoff < datetime.fromisoformat(src['read_at']) <= datetime.fromisoformat(api['checked_at'])
        assert src['start'] in before[aid][3]['note'] and src['timezone'] == by_id[aid]['timezone']
        assert evt['local_date'] == at.astimezone(ZoneInfo(src['timezone'])).date().isoformat() and evt['currency']=='USD'
        assert Decimal(evt['amount_minor']) == Decimal(src['amount'])*100 == Decimal(str(rows[aid][3]['userEnteredValue']['numberValue']))*100
        assert all(v in rows[aid][3]['note'] for v in (src['date'],src['method'],src['read_at']))
        proof = load(src['proof']['path'])
        assert proof['ax_and_pixels_verified'] and (proof['business_id'],proof['account_id'],proof['payment_account_id'],proof['api_event']) == (contract['business_id'],aid,aid,src['event'])
        for p,h in (proof.get('evidence') or {src['ax']:proof['ax_sha256'],src['screenshot']:proof['pixels_sha256']}).items():
            assert Path(p).resolve().is_relative_to(morning_dir) and sha(p)==h

    return successor | {'continuity_key':key,'source_key':source,'scheduled_at':slot,'native_contract_hash':digest,
                        'original_notice_id':notice,'original_metrics_at':plan['collected_at'],'sheet_delta_cells':0,
                        'D_original_events_reconciled':sorted(ids),'D_api_rechecked_at':api['checked_at'],
                        'snapshot_sha256':sha(root/f.RECOVERIES[key][1]) if (root/f.RECOVERIES[key][1]).exists() else None,
                        'evidence_sha256':{str(p):sha(p) for p in (evidence_path,api_path,cp_path,plan_path)}}
