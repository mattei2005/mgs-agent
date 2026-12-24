"""Readback-only verification of the Digital Trust 22 Dec 14:02 occurrence."""
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo


def matches_events(events, prior, cutoff, later, checked, expected, zone):
    """Require bounded and uniquely identified Meta events, including later ones."""
    if len(events) != len(expected) or not prior < cutoff < later < checked:
        return False
    seen = set()
    for event in events:
        refs = event['references']
        if len(refs) != 1 or refs[0] in seen or refs[0] not in expected:
            return False
        ref = refs[0]
        seen.add(ref)
        timestamp = datetime.fromisoformat(event['time'])
        window = 'original' if timestamp <= cutoff else 'later' if timestamp <= later else 'after_latest_api'
        actual = (event['time'], event['local_date'], event['amount_minor'], window)
        if (not prior < timestamp <= checked or event['local_date'] != timestamp.astimezone(ZoneInfo(zone)).date().isoformat()
                or event['window'] != window or event['type'] != 'ad_account_billing_charge'
                or event['currency'] != 'USD' or actual != expected[ref]):
            return False
    return seen == set(expected)


def verify_dec22_afternoon(base, contract, book):
    import mgs_finance_continuity as f

    key = f.DEC22_AFTERNOON_KEY
    source, job_hash, slot, notice = f.ACTIVE_OCCURRENCES[key]
    root, native = base / f.DEC22_AFTERNOON_RUN, base / f.DEC22_AFTERNOON_NATIVE_RUN
    auth_path = root / 'resume-safe-attempt107-authority.json'
    events_path = root / 'resume-safe-attempt107-D-api-reconciliation.json'
    gate_path = native / 'gate-financial-validation.json'
    auth, d, gate = map(f.load, (auth_path, events_path, gate_path))
    assert all((r['operation_key'], r['source_key'], r['scheduled_at']) == (key, source, slot) for r in (auth, d))
    assert (auth['contract_hash'], auth['original_notice_id'], auth['checkpoint_sha256'], auth['tool_session_same']) == (job_hash, notice, f.sha(gate_path), True)
    assert set(auth['authority']) == {'1569193434189668453', '1563960055504838767', '1563960345826037821',
                                     '1575022093777637377', '1575252034100138135', '1579207862499155989', '1570815017794674749'}
    assert all(v['actor'] == '344196393512075265' and len(v['sha256']) == 64 for v in auth['authority'].values())
    assert auth['notice_get_verified'] and not auth['prior_delivery_candidates']
    assert d['meta_actor_verified'] and not d['unread_ids'] and not any(d[k] for k in ('meta_writes', 'payments', 'billing_changes'))
    assert gate['status'] == 'blocked_meta_passkey' and gate['scheduled_at'] == slot and gate['other_sheet_data_unchanged']
    old_plan = Path(gate['api_run_dir']) / 'plan.json'
    assert old_plan == Path(d['original_api_plan']) and f.sha(old_plan) == d['original_api_plan_sha256']
    old = f.load(old_plan)
    assert old['collected_at'] == gate['api_collected_at'] and old['pending_ui'] == gate['pending_ui']
    core = ('account_ids', 'pay_now_account_ids', 'archived_account_ids', 'recurring_scope', 'balance_views',
            'spreadsheet_id', 'sheet_id', 'business_id', 'h_source', 'month_since', 'month_until', 'payments_authorized')
    before = f.load(native / 'contract-before.json')
    assert all(contract[k] == before[k] == old['contract'][k] for k in core)
    assert contract['recurring_scope']['mode'] == 'active_tab_only' and not contract['payments_authorized']

    later, _ = f.validate(base, reader=lambda _: book, key=f.DEC24_MORNING_KEY)
    later_plan = Path(later['metrics_receipt']).with_name('plan.json')
    assert str(later_plan) == d['later_plan'] and f.sha(later_plan) == d['later_plan_sha256']
    assert f.load(later_plan)['pending_ui'] == later['pending_ui'] == []
    cutoff, later_at, checked = (datetime.fromisoformat(t) for t in (old['collected_at'], later['validated_metrics_at'], d['read_at']))
    assert set(gate['pending_h_account_ids']) == set(later['h_read_times']) == set(contract['pay_now_account_ids'])
    assert all(cutoff < datetime.fromisoformat(t) <= later_at for t in later['h_read_times'].values())
    sid = contract['sheet_id']
    original, current = ({s['properties']['sheetId']: s for s in b['sheets']} for b in (f.load(native / 'workbook-before.json'), book))
    assert set(original) == set(current) and len(set(current) - {sid}) == 3
    assert all(original[k] == current[k] for k in current if k != sid)
    rows, previous = f.account_rows(current[sid]), f.account_rows(old['before']['sheets'][0])

    card_proof, card_pub, card_binding = (Path(auth[n]) for n in ('card_proof', 'card_publisher_readback', 'card_event_binding'))
    assert all(p.resolve().is_relative_to(f.DEC22_QUEUE / 'runs') for p in (card_proof, card_pub, card_binding))
    proof, pub, binding = map(f.load, (card_proof, card_pub, card_binding))
    a = proof['account_requested']; v = proof['visual_verification']; credit = f.dec22_credit_proof(contract)
    assert credit is not None, 'Durable visual classification for advertising credit unavailable'
    c = credit['account_id']
    assert (v['business_id'], v['asset_id'], v['payment_account_id'], v['pixel_ax_parity']) == (contract['business_id'], a, a, True)
    assert all(f.sha(proof[name]) == proof['sha256'][suffix] for name, suffix in (('screenshot', 'png'), ('elements_path', 'ax')))
    assert all(f.sha(p) == h for p, h in auth['visual_sha256'].items())
    assert set(auth['visual_sha256']) == {str(p) for p in (card_proof, card_pub, card_binding, Path(proof['text_path']))}
    assert (pub['account_id'], pub['source'], pub['canonical_publisher_rc'], pub['d_exact_get_and_ledger'], pub['no_meta_mutation']) == (a, str(card_proof), 0, True, True)
    assert all(pub['frozen_authored_parity'].values())
    paid = pub['publisher_response']['latest_card']
    assert paid['status'] == 'Paid' and pub['publisher_response']['meta_writes'] == pub['publisher_response']['payments_executed'] == 0
    bound = binding['events'][a]
    assert bound['status'] == 'paid_card_unique_match' and bound['exact_matches'] == 1
    assert all(f.sha(p) == digest for p, digest in bound['evidence'].items())
    assert set(bound['evidence']) == {str(card_pub), proof['elements_path'], proof['screenshot']}
    old_event, = bound['events']; card_ref, = old_event['references']
    assert old_event['currency'] == 'USD' and proof['read_at'] == d['windows'][a]['current_proof_at']
    latest = [(ref, e) for e in d['windows'][a]['events'] if e['window'] == 'later' for ref in e['references']]
    (latest_ref, latest_event), = latest
    days = (datetime.strptime(paid['date'], '%b %d, %Y').date(), datetime.fromisoformat(old_event['local_date']).date())
    assert days[0] > days[1] and days[0].isoformat() == latest_event['local_date']
    text = Path(proof['text_path']).read_text()
    for day, cents in ((days[0], Decimal(paid['amount']) * 100), (days[1], Decimal(old_event['amount_minor']))):
        label = f'{day:%b} {day.day}, {day:%Y}'
        assert text.count(f"{label}\n{paid['method']}\n${cents / 100:,.2f}\nPaid\n") == 1
    expected = {a: {card_ref: (old_event['time'], old_event['local_date'], old_event['amount_minor'], 'original'),
                    latest_ref: (latest_event['time'], days[0].isoformat(), Decimal(paid['amount']) * 100, 'later')},
                c: {credit['ref']: (credit['event_time'], datetime.fromisoformat(credit['event_time']).astimezone(ZoneInfo(d['windows'][c]['tz'])).date().isoformat(),
                                    Decimal(credit['amount_usd']) * 100, 'original')}}
    assert set(d['windows']) == set(expected) == {x['account_id'] for x in gate['pending_ui']} <= set(rows)
    ledger_path = base / 'data/meta-manual-payments/pc1-card-ledger.json'
    assert f.sha(ledger_path) == d['current_D_ledger_sha256']
    ledger = f.load(ledger_path)['accounts']
    for account, window in d['windows'].items():
        assert window['pages'] >= 1 and window['original_through'] == old['collected_at']
        assert window['original_from'] in previous[account][3]['note'] and window['current_proof_at'] == ledger[account]['read_at']
        assert window['current_proof_at'] in rows[account][3]['note'] and f"Fuso Meta: {window['tz']}\n" in previous[account][0]['note'] + '\n'
        assert matches_events(window['events'], datetime.fromisoformat(window['original_from']), cutoff, later_at, checked, expected[account], window['tz'])
    assert bound['from_prior_card_proof'] == d['windows'][a]['original_from']
    assert ledger[a]['latest_card'] == paid and datetime.fromisoformat(latest_event['time']) < datetime.fromisoformat(proof['read_at'])
    assert rows[c][3].get('userEnteredValue') == previous[c][3].get('userEnteredValue')
    assert ledger[c]['latest_card']['status'] == 'Paid' and ledger[c]['latest_card']['amount'] == credit['prior_card_preserved']['amount_usd']

    snapshot = root / f.RECOVERIES[key][1]
    return later | {'continuity_key': key, 'source_key': source, 'scheduled_at': slot, 'original_notice_id': notice,
                    'native_contract_hash': job_hash, 'metrics_verified_accounts': len(rows), 'h_verified_accounts': len(later['h_read_times']),
                    'fresh_metrics_count': 0, 'fresh_h_count': 0, 'H_cross_slot_proofs_preserved': True,
                    'D_original_events_reconciled': sorted(expected), 'original_metrics_at': old['collected_at'],
                    'D_api_rechecked_at': d['read_at'], 'final_delta_cells': 0, 'sheets_writes': 0,
                    'evidence_sha256': {str(p): f.sha(p) for p in (auth_path, events_path, gate_path)},
                    **({'snapshot_sha256': f.sha(snapshot)} if snapshot.exists() else {})}
