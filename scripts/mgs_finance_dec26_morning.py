"""Rebuild the Dec 26 08:02 Digital Trust seal from canonical readbacks."""
from datetime import datetime
from decimal import Decimal
from pathlib import Path
import re


def _sheets(book):
    return {s['properties']['sheetId']: s for s in book['sheets']}


def _cell(row, column):
    return row[column].get('userEnteredValue', {}) if column < len(row) else {}


def _number(row, column):
    return Decimal(str(_cell(row, column)['numberValue']))


def _authored_without_delta(sheet, d_ids):
    from mgs_finance_continuity import authored
    result = authored(sheet)
    for grid in result['data']:
        for row in grid['rowData']:
            cells = row.get('values', [])
            aid = re.match(r'^ID da conta: (\d+)\b', cells[0].get('note', '')) if cells else None
            if len(cells) > 7:
                cells[7] = {}
            if aid and aid[1] in d_ids:
                cells[3] = {}
            while cells and not cells[-1]:
                cells.pop()
            if not cells:
                row.pop('values', None)
    return result


def verify(base, contract, book):
    import mgs_finance_continuity as f
    key = f.DEC26_MORNING_KEY
    source, digest, slot, notice = f.ACTIVE_OCCURRENCES[key]
    root = base / f.DEC26_MORNING_RUN
    native = base / f.DEC26_MORNING_NATIVE_RUN
    successor = native.with_name('cron-20261226T2102')
    state = base / 'data/meta-manual-payments'
    h_root, d_root = (root / n for n in ('h-canonical-publication', 'd-canonical-publication'))
    load, sha = f.load, f.sha
    checkpoint, latest_receipt = native / 'checkpoint-partial.json', successor / 'financial-validation-partial.json'
    original = load(checkpoint)
    latest = load(latest_receipt)
    assert (original['source_key'], original['scheduled_at'], original['thread_id']) == (source, slot, f.THREAD)
    assert (latest['scheduled_at'], latest['contract_hash'], latest['status']) == (f.DEC26_MORNING_SUCCESSOR, digest, 'validated_partial_pc1_unavailable')
    auth = load(root / 'canonical-authority-readback.json')
    assert (auth['operation_key'], auth['source_key'], auth['checkpoint_sha256'], auth['original_notice_id']) == (key, source, sha(checkpoint), notice)
    assert all(v['actor'] == '344196393512075265' and len(v['sha256']) == 64 for v in auth['authority'].values())
    assert set(auth['authority']) == {'1569193434189668453','1563960345826037821','1575022093777637377','1575252034100138135','1579207862499155989','1570815017794674749'}
    core = ('account_ids','pay_now_account_ids','archived_account_ids','recurring_scope','balance_views',
            'spreadsheet_id','sheet_id','business_id','thread_id','h_source','month_since','month_until','payments_authorized')
    latest_contract, original_contract = (load(r / 'contract-before.json') for r in (successor, native))
    assert all(contract[k] == latest_contract[k] == original_contract[k] for k in core)
    assert contract['recurring_scope']['mode'] == 'active_tab_only' and contract['balance_views']['enabled'] is False and contract['payments_authorized'] is False
    h_ids = set(contract['pay_now_account_ids'])
    d_ids = {p['account_id'] for p in original['pending_d_events']}
    later_ids = {p['account_id'] for p in latest['pending_ui']}
    assert d_ids < later_ids <= set(contract['account_ids']) and h_ids == set(original['pending_h_ids'])
    h_read = load(h_root / 'operation-readback.json')
    d_read = load(d_root / 'operation-readback.json')
    assert (h_read['operation_key'], d_read['operation_key'], h_read['status'], d_read['status']) == (key, key, 'H_published_GET_verified','D_published_GET_verified')
    assert set(h_read['verified_ids']) == h_ids and set(d_read['verified_ids']) == d_ids
    h_ledger, d_ledger = (state / n for n in ('pc1-pay-now-ledger.json','pc1-card-ledger.json'))
    assert h_read['ledger_sha256'] == sha(h_ledger) and d_read['ledger_sha256'] == sha(d_ledger)
    assert d_read['final_api_sha256'] == sha(d_root / 'final-api.json')
    h_pub = load(h_root / 'publisher-result.json')
    assert h_pub['status'] == 'pay_now_updated_validated' and h_pub['full_grid_readback'] and h_pub['other_sheet_properties_unchanged'] and not h_pub['inserted_column'] and not h_pub['payments_executed']
    assert h_read['snapshot_sha256'] == sha(h_root / 'all-tabs-after.json')
    api = load(d_root / 'final-api.json')
    assert (api['operation_key'],api['source_key'],api['actor_verified'],api['meta_writes']) == (key,source,True,0)
    assert not api['unmatched_events'] and set(api['sources']) == set(api['resolved']) == d_ids
    later_book = load(successor / 'workbook-partial-readback.json')
    assert later_book == load(h_root / 'all-tabs-before.json')
    initial, before, after_h, live = map(_sheets, (load(native / 'workbook-before.json'), later_book, load(h_root / 'all-tabs-after.json'), book))
    sid = contract['sheet_id']
    frozen = set(initial) - {sid}
    assert set(initial) == set(before) == set(after_h) == set(live) and sorted(frozen) == h_read['untouched_gids'] == d_read['untouched_gids']
    assert all(initial[g] == before[g] == after_h[g] == live[g] for g in frozen)
    assert set(f.account_rows(live[contract['recurring_scope']['archive_sheet_id']])) == set(contract['archived_account_ids'])
    assert _authored_without_delta(before[sid], set()) == _authored_without_delta(after_h[sid], set())
    assert _authored_without_delta(after_h[sid], d_ids) == _authored_without_delta(live[sid], d_ids)
    rows, prior = (f.account_rows(b[sid]) for b in (live, before))
    assert set(rows) == set(prior) == set(contract['account_ids'])
    metrics = Path(latest['metrics_run']) / 'receipt.json'
    m = load(metrics)
    plan = load(metrics.with_name('plan.json'))
    assert m['full_grid_exact_readback'] and not m['meta_writes'] and not m['payment_actions'] and m['pending_ui'] == plan['pending_ui'] == latest['pending_ui']
    assert m['collected_at'] == plan['collected_at'] and datetime.fromisoformat(m['collected_at']) >= datetime.fromisoformat(latest['scheduled_at'])
    invoice = Path(latest['invoice_run']) / 'invoice-collection.json'
    inv = load(invoice)
    inv_ledger = load(state / 'september-invoice-ledger.json')
    assert all(inv_ledger[k] == inv[k] for k in inv)
    assert inv['invoice_period'] == latest['invoice_period'] == contract['invoice_current_period']
    structural = root / 'canonical-final-structural.json'
    s = load(structural)
    assert (s['status'],s['sheet_id'],s['accounts'],s['groups'],s['currency']) == ('snapshot_readback_pass',sid,len(rows),latest['groups'],'USD')
    assert s['pay_now_values_present'] == len(h_ids) and s['totals_validated_columns'] == list('FGHIJ') and s['all_account_billing_links_checked']
    assert not any(s[k] for k in ('google_write_calls','meta_calls','payments_executed','pending_new_h_rows'))
    planned = {p['id']:p for p in plan['planned']}
    assert set(planned) == set(rows) and len(planned) == len(plan['planned'])
    h, d = (load(p)['accounts'] for p in (h_ledger,d_ledger))
    assert set(h) == h_ids
    blanks, invoices, times = [], [], {}
    for aid, row in rows.items():
        p = planned[aid]
        assert all(_cell(row,i).get('stringValue') == p[k] for i,k in ((0,'name'),(1,'method'),(2,'default')))
        assert all(_number(row,i) == Decimal(p[k]) for i,k in ((6,'average_daily'),(8,'balance'),(9,'month_spend')))
        inv_row = inv['by_account'].get(aid)
        if inv_row:
            due = Decimal(inv_row['due'])
            number = inv_row['invoice'] if due > 0 and inv_row['status'] != 'Paid' else None
            assert _cell(row,4).get('stringValue') == number and _number(row,5) == due
            assert inv['collected_at'] in row[5]['note']
            if number:
                invoices.append(due)
        else:
            assert not _cell(row,4) and _cell(row,5) == ({'numberValue':0} if aid in h_ids else {})
        if aid in h_ids:
            entry = h[aid]
            assert entry['source'] == contract['h_source'] and entry['visual_account_verified'] and _number(row,7) == Decimal(entry['amount'])
            assert all(x in row[7]['note'] for x in (aid,entry['read_at'],entry['source'],contract['business_id']))
            h_source = load(entry['receipt'])
            assert h_source['read_at'] == entry['read_at'] and Decimal(h_source['amount']) == Decimal(entry['amount'])
            times[aid] = entry['read_at']
        else:
            assert not _cell(row,7)
        if aid in d_ids:
            src = api['sources'][aid]
            event = api['resolved'][aid]['event']
            assert api['resolved'][aid]['pages'] >= 1 and src['event'] | {'amount_minor':str(src['event']['amount_minor'])} == event
            assert datetime.fromisoformat(event['event_time']) <= datetime.fromisoformat(load(Path(load(native/'financial-validation-partial.json')['metrics_run'])/'receipt.json')['collected_at'])
            assert Decimal(event['amount_minor']) == Decimal(src['amount']) * 100 and event['currency'] == 'USD'
            assert sha(src['proof']['path']) == src['proof']['sha256']
            result = load(d_root / aid / 'canonical-result.json')
            assert result['status'] == 'pc1_proof_recorded_and_sheet_readback_pass' and result['latest_card'] == d[aid]['latest_card']
            assert not result['meta_writes'] and not result['payments_executed'] and src['read_at'] == d[aid]['read_at']
        else:
            assert row[3] == prior[aid][3]
        card = d.get(aid,{}).get('latest_card')
        if _cell(row,3):
            assert card and card['status'] == 'Paid' and _number(row,3) == Decimal(card['amount'])
            assert all(field in row[3]['note'] for field in (card['date'],card['method'],d[aid]['read_at']))
        else:
            assert not card
            blanks.append(aid)
    assert len(invoices) == latest['invoices_pending'] and sum(invoices) == Decimal(latest['invoice_due_usd'])
    return {'continuity_key':key,'source_key':source,'scheduled_at':slot,'original_notice_id':notice,'native_contract_hash':digest,
            'business_refresh_complete':True,'accounts':len(rows),'groups':s['groups'],'pending_ui':[],
            'metrics_verified_accounts':len(rows),'h_verified_accounts':len(h_ids),'h_read_times':times,
            'validated_metrics_at':m['collected_at'],'H_cross_slot_proofs_preserved':True,
            'metrics_receipt':str(metrics),'metrics_receipt_sha256':sha(metrics),'structural_receipt':str(structural),
            'structural_receipt_sha256':sha(structural),'historical_blank_d':sorted(blanks),
            'D_original_events_reconciled':sorted(d_ids),'later_slot_pending_d':sorted(later_ids-d_ids),
            'average_periods':latest['average_periods'],'month_periods':latest['month_periods'],
            'invoices':{'pending':len(invoices),'due_usd':str(sum(invoices)),'period':inv['invoice_period']},
            'source_to_live_sheet_cgij_exact':True,'invoice_source_to_live_sheet_ef_exact':True,
            'h_source_to_live_sheet_and_note_exact':True,'d_ledger_to_live_sheet_exact':True,
            'h_original_collection_times_preserved':True,'other_sheet_data_unchanged':True,
            'payments_executed':0,'billing_changes':0,'meta_writes':0,'cron_changes':0}
