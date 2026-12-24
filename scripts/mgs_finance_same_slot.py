"""Independent reconciliation of same-slot financial evidence; never writes Sheets."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
import re
from zoneinfo import ZoneInfo


def verify(base, root, native, identity, contract, book):
    from mgs_finance_continuity import account_rows, authored, load, sha, sorted_view

    key, source, job_hash, slot, notice = identity
    state = base / 'data/meta-manual-payments'
    gid = contract['sheet_id']
    active, line = set(contract['account_ids']), set(contract['pay_now_account_ids'])
    archive = set(contract['archived_account_ids'])
    assert not (active & archive) and line <= active and contract['recurring_scope']['mode'] == 'active_tab_only'
    assert not contract['balance_views']['enabled'] and not contract['payments_authorized']
    stage = load(root / 'api-final-verified.json')
    assert (stage['operation_key'], stage['scheduled_at'], stage['stage'], stage['canonical_success']) == (key, slot, 'api-final', True)
    run = Path(stage['canonical_run']).resolve()
    assert run.parent == (base / 'reports/meta-manual-payments-runs').resolve() and re.fullmatch(r'\d{8}T\d{12}', run.name)
    metrics_path, structure_path = run / 'receipt.json', root / 'structural-final.json'
    metrics, structure = load(metrics_path), load(structure_path)
    plan, intent = load(run / 'plan.json'), load(run / 'same-slot-final-intent.json')
    original = load(native / 'contract-before.json')
    core = ('account_ids', 'pay_now_account_ids', 'archived_account_ids', 'recurring_scope', 'balance_views',
            'spreadsheet_id', 'sheet_id', 'business_id', 'h_source', 'month_since', 'month_until', 'payments_authorized')
    assert all(contract[name] == plan['contract'][name] == original[name] for name in core)
    assert (metrics['resumed_operation'], metrics['status'], metrics['full_grid_exact_readback']) == (key, 'updated_validated', True)
    assert metrics['pending_ui'] == plan['pending_ui'] == stage['pending_ui'] == []
    assert metrics['meta_writes'] == metrics['payment_actions'] == 0
    assert metrics['collected_at'] == plan['collected_at'] and datetime.fromisoformat(metrics['collected_at']) >= datetime.fromisoformat(slot)
    assert (structure['status'], structure['spreadsheet_id'], structure['sheet_id'], structure['business_id'], structure['currency']) == (
        'snapshot_readback_pass', contract['spreadsheet_id'], gid, contract['business_id'], 'USD')
    assert structure['all_account_billing_links_checked'] and structure['totals_validated_columns'] == list('FGHIJ')
    assert not any(structure[k] for k in ('google_write_calls', 'meta_calls', 'payments_executed', 'pending_new_h_rows'))

    def sheets(snapshot):
        assert snapshot['spreadsheetId'] == contract['spreadsheet_id']
        return {s['properties']['sheetId']: s for s in snapshot['sheets']}

    live = sheets(book)
    native_before = sheets(load(native / 'workbook-before.json'))
    before_h_delta = sheets(load(root / 'h-workbook.json'))
    assert live.keys() == native_before.keys() == before_h_delta.keys()
    frozen = set(live) - {gid}
    assert set(contract['recurring_scope']['frozen_sheet_ids']) <= frozen
    assert any(live[k]['properties']['title'] == 'Sheet1' for k in frozen)
    assert all(live[k] == native_before[k] == before_h_delta[k] for k in frozen)
    assert set(account_rows(live[contract['recurring_scope']['archive_sheet_id']])) == archive
    rows = account_rows(live[gid])
    assert len(rows) == len(plan['planned']) == len(active) == metrics['accounts'] == structure['accounts']
    planned = {p['id']: p for p in plan['planned']}
    assert set(rows) == set(planned) == active and intent['operation'] == key and intent['before'] == plan['before']
    expected = deepcopy(before_h_delta[gid]); erows = account_rows(expected)
    old_cells = intent['before']['sheets'][0]['data'][0]['rowData']
    new_cells = intent['expected']['sheets'][0]['data'][0]['rowData']
    target_pairs = set()
    for target in intent['targets']:
        ri, col = target['rowIndex'], target['columnIndex']
        assert target['sheetId'] == gid and ri > 0 and col in (6, 8)
        ref = old_cells[ri]['values'][0]['note']
        aid = next(p['id'] for p in plan['planned'] if p['row'] == ri)
        assert ref.splitlines()[0].strip() == 'ID da conta: ' + aid and (aid, col) not in target_pairs
        target_pairs.add((aid, col))
        previous, after = (tab[ri]['values'][col] for tab in (old_cells, new_cells))
        for field in ('userEnteredValue', 'userEnteredFormat', 'note'):
            assert erows[aid][col].get(field) == previous.get(field)
        assert (previous['userEnteredValue'], previous.get('note')) != (after['userEnteredValue'], after.get('note'))
        erows[aid][col].update(userEnteredValue=after['userEnteredValue'], note=after['note'])
    assert len(target_pairs) == metrics['sheet_writes']
    assert sorted_view(authored(expected)) == sorted_view(authored(live[gid])), 'unexpected_active_grid_delta'

    hpub = load(root / 'h-verified.json')
    pub_path = Path(hpub['publisher_receipt']).resolve()
    pub = load(pub_path)
    h = load(state / 'pc1-pay-now-ledger.json')
    h_dir = root / 'H'
    manifest = load(h_dir / 'visual-verification.json')
    assert (hpub['operation_key'], hpub['contract_hash'], hpub['other_sheets_exact']) == (key, job_hash, True)
    assert pub_path.parent == h_dir.resolve() and pub['full_grid_readback'] and pub['status'] == 'pay_now_updated_validated'
    assert h['run_dir'] == pub['run_dir'] == str(h_dir) and not (h['payments_executed'] or pub['payments_executed'])
    assert set(hpub['h_published_ids']) == set(h['fresh_account_ids']) == set(manifest['verified_account_ids']) == line
    d = load(state / 'pc1-card-ledger.json')['accounts']
    inv_stage = load(root / 'invoices-verified.json')
    assert (inv_stage['operation_key'], inv_stage['scheduled_at'], inv_stage['canonical_success']) == (key, slot, True)
    invoices = load(state / 'september-invoice-ledger.json')
    inv_run = Path(inv_stage['canonical_run']).resolve()
    assert inv_run.parent == run.parent and inv_run.name.startswith('september-')
    inv = load(inv_run / 'invoice-collection.json')
    inv_receipt = load(inv_run / 'receipt.json')
    assert inv_receipt['full_grid_readback'] and inv_receipt['prior_cells_preserved'] and not inv_receipt['payments_executed']
    assert inv == {k: invoices[k] for k in inv} and invoices['invoice_period'] == contract['invoice_current_period']
    assert Decimal(structure['september_due_usd']) == Decimal(invoices['tab_total_usd'])

    def value(cell):
        return cell.get('userEnteredValue', {})

    def number(cell):
        return Decimal(str(value(cell)['numberValue']))

    blanks, h_times, average, months, groups = [], {}, set(), set(), Counter()
    for aid, cells in rows.items():
        p = planned[aid]
        assert [value(cells[i]).get('stringValue') for i in (0, 1, 2)] == [p[k] for k in ('name', 'method', 'default')], ('A/B/C', aid)
        groups[p['method']] += 1
        assert (p['method'] == 'Linha de crédito') == (aid in line)
        assert all(number(cells[i]) == Decimal(p[k]) for i, k in ((6, 'average_daily'), (8, 'balance'), (9, 'month_spend'))), ('G/I/J', aid)
        avg, month = p['average_period'], p['month_period']
        local = datetime.fromisoformat(metrics['collected_at']).astimezone(ZoneInfo(p['timezone'])).date()
        assert (avg['since'], avg['until']) == ((local - timedelta(days=3)).isoformat(), (local - timedelta(days=1)).isoformat())
        assert (month['since'], month['until']) == (contract['month_since'], min(contract['month_until'], local.isoformat()))
        assert f"Média de {avg['since']} a {avg['until']}" in cells[6]['note']
        assert f"Gasto de {month['since']} a {month['until']}" in cells[9]['note']
        average.add((avg['since'], avg['until'])); months.add((month['since'], month['until']))
        invoice = invoices['by_account'].get(aid)
        if invoice:
            due = Decimal(invoice['due'])
            assert value(cells[4]).get('stringValue') == (invoice['invoice'] if due > 0 and invoice['status'] != 'Paid' else None), ('E', aid)
            assert number(cells[5]) == due and invoices['collected_at'] in cells[5]['note'], ('F', aid)
        else:
            assert not value(cells[4]) and value(cells[5]) == ({'numberValue': 0} if aid in line else {}), ('E/F', aid)
        if aid in line:
            hp = h['accounts'][aid]
            hrp = (h_dir / (aid + '-receipt.json')).resolve()
            assert hrp.parent == h_dir.resolve() and hrp == Path(hp['receipt']).resolve()
            hr = load(hrp); check = manifest['accounts_list_checks'][aid]
            assert (hr['account_id'], hr['business_id'], hr['name'], hr['source'], hr['read_at']) == (aid, contract['business_id'], p['name'], contract['h_source'], hp['read_at'])
            assert (check['row_account_id'], check['business_id'], check['name'], check['balance_label'], check['authority_message_id'], check['valid_billing_list']) == (aid, contract['business_id'], p['name'], 'Outstanding balance', '1570815017794674749', True)
            assert not any(hr[k] for k in ('payments_executed', 'meta_writes', 'sheets_writes'))
            for field in ('screenshot', 'text_path'):
                artifact = Path(hr[field]).resolve()
                assert artifact.parent == h_dir.resolve() and sha(artifact) == manifest['artifact_sha256'][aid][field]
            assert hp['visual_account_verified'] and hp['currency'] == 'USD' and hp['source'] == contract['h_source']
            assert number(cells[7]) == Decimal(hp['amount']) == Decimal(hr['amount']) == Decimal(check['balance_usd'])
            assert all(x in cells[7]['note'] for x in (hp['source'], hp['read_at'], aid, contract['business_id']))
            h_times[aid] = hp['read_at']
        else:
            assert not value(cells[7]), ('H out of scope', aid)
        dp = d.get(aid, {}); card = dp.get('latest_card')
        if value(cells[3]):
            assert card and card['status'] == 'Paid' and number(cells[3]) == Decimal(card['amount']), ('D value', aid)
            assert all(x in cells[3]['note'] for x in (dp['read_at'], card['date'], card['method'])), ('D proof', aid)
        else:
            assert not card, ('D missing verified payment', aid)
            blanks.append({'account_id': aid, 'name': p['name'], 'status': dp.get('status', 'no_instrument_proof')})
    assert dict(groups) == structure['groups'] and len(h_times) == structure['pay_now_values_present'] == len(line)
    return {'continuity_key': key, 'source_key': source, 'scheduled_at': slot, 'native_contract_hash': job_hash,
            'original_notice_id': notice, 'business_refresh_complete': True, 'accounts': len(active),
            'fresh_metrics_count': len(planned), 'fresh_h_count': len(h_times), 'h_read_times': h_times,
            'groups': dict(groups), 'pending_ui': [], 'validated_metrics_at': metrics['collected_at'],
            'average_periods': [list(x) for x in sorted(average)], 'month_periods': [list(x) for x in sorted(months)],
            'invoices': {'period': invoices['invoice_period'], 'pending': invoices['unpaid_in_current_tab'], 'due_usd': invoices['tab_total_usd']},
            'historical_blank_d': sorted(blanks, key=lambda x: x['account_id']), 'D_verified_published_ids': [],
            'source_to_live_sheet_cgij_exact': True, 'invoice_source_to_live_sheet_ef_exact': True,
            'h_source_to_live_sheet_and_note_exact': True, 'd_ledger_to_live_sheet_exact': True,
            'h_original_collection_times_preserved': True, 'other_sheet_data_unchanged': True,
            'frozen_tab_count': len(frozen), 'archived_accounts_preserved': len(archive), 'final_delta_cells': len(target_pairs),
            'payments_executed': 0, 'billing_changes': 0, 'meta_writes': 0, 'cron_changes': 0,
            'metrics_receipt': str(metrics_path), 'metrics_receipt_sha256': sha(metrics_path),
            'structural_receipt': str(structure_path), 'structural_receipt_sha256': sha(structure_path)}
