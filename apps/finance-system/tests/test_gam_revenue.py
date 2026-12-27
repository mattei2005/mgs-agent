import json
import datetime as dt
import pathlib
import tempfile
import unittest
from copy import deepcopy
from decimal import Decimal
from unittest.mock import patch

from openpyxl import Workbook

import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from gam_revenue import REPORTS, build_plan, load_rules as _canonical_load_rules

def load_rules(path=None):
    candidate = pathlib.Path(__file__).resolve().parents[1] / "finance-gam-revenue-rules.json"
    return _canonical_load_rules(path or candidate) if path or candidate.exists() else _canonical_load_rules()
from finance_gam_revenue_sync import blocker_body, healthy_state_fields, missing_pair_is_overdue, run_spend_step, run_sms_step, scheduled_slot, sender_allowed, should_skip_scheduled_run, spend_ready, sms_ready


class GamRevenuePlanTests(unittest.TestCase):
    def test_eggbev_sms_exact_medium_supplement_and_replay(self):
        rules = load_rules()
        authority = '1586594687479709779'
        self.assertEqual(rules['exact_medium_tag_by_domain_country']['eggbev.com|us']['sms'], {'manager_tag':'g006-s','from_date':'2026-12-25','authority':authority})
        for day in ['2026-12-25','2026-12-26','2027-01-01']:
            with self.subTest(day=day), tempfile.TemporaryDirectory() as td:
                previous = deepcopy(rules)
                previous.pop('exact_medium_tag_by_domain_country')
                usd = [[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]]
                cad = [[day,'pl_digital-trust_eggbev_us',m,'eggbev-quiz','x',v] for m,v in [('g006-d',2),('g006-s',3),('q1-s',4),('sms',0.047300218355273364),('g001-s',5),('-',6),('',7)]]
                old = self.pair(td,usd,cad,previous)
                self.assertEqual(len(old['blockers']),1)
                self.assertEqual(old['blockers'][0]['medium'],'sms')
                plan = self.replan(td,old,rules)
                self.assertEqual(plan['blockers'],[])
                self.assertEqual(plan['mapping_authority_message_id'],authority)
                current = {e['id']:e for e in plan['entries']}
                for entry in old['entries']:
                    self.assertEqual(current[entry['id']],entry)
                delta = [e for e in plan['entries'] if e['id'] not in {x['id'] for x in old['entries']}]
                self.assertEqual(len(delta),1)
                self.assertEqual((delta[0]['country'],delta[0]['source_vertical'],delta[0]['manager'],delta[0]['source_manager_tag']),('US','us-cc-en','nicolas','g006-s'))
                self.assertTrue(delta[0]['id'].endswith('|unidentified-'+authority))
                self.assertEqual(Decimal(delta[0]['gross']),Decimal(old['blockers'][0]['revenue']))
                for key in ['source_totals','source_import_id','source_bundle_sha256','source_hashes']:
                    self.assertEqual(plan[key],old[key])
                self.assertEqual(plan['entries'],self.replan(td,plan,rules)['entries'])
                sms = next(x for x in plan['lineage'] if x['source_medium']=='sms')
                self.assertEqual(sms['manager_route'],'confirmed_exact_medium')
                self.assertEqual(sms['campaign'],'eggbev-quiz')
                for row in plan['lineage']:
                    if row['domain']=='eggbev.com' and row['source_medium'] in {'','-'}:
                        self.assertEqual(row['manager_tag'],'g006-d')

    def test_eggbev_sms_preserves_history_countries_and_unknown_media(self):
        rules = load_rules()
        previous = deepcopy(rules)
        previous.pop('exact_medium_tag_by_domain_country')
        cases = [('2026-12-24','pl_digital-trust_eggbev_us','sms'),('2026-12-25','pl_digital-trust_eggbev_gb','sms'),('2026-12-25','pl_digital-trust_eggbev_br','sms'),('2026-12-25','pl_digital-trust_eggbevfinanzas_us','sms'),('2026-12-25','pl_digital-trust_eggbev_ca','sms'),('2026-12-25','pl_digital-trust_eggbev_us','unknown'),('2026-12-25','pl_digital-trust_eggbev_us','SMS')]
        for day,placement,medium in cases:
            with self.subTest(day=day,placement=placement,medium=medium), tempfile.TemporaryDirectory() as td:
                old = self.pair(td,[[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]],[[day,placement,m,'c','x',1] for m in ['g006-d','g006-s',medium]],previous)
                plan = self.replan(td,old,rules)
                for key in ['entries','lineage','blockers','source_totals','source_import_id','mapping_authority_message_id']:
                    self.assertEqual(plan[key],old[key])

    def test_exact_medium_rules_reject_canonical_empty_and_invalid_authority(self):
        for medium in ['', '-', 'g006-s', 'q1-d']:
            with self.subTest(medium=medium),tempfile.TemporaryDirectory() as td:
                rules=load_rules()
                rule=rules['exact_medium_tag_by_domain_country']['eggbev.com|us'].pop('sms')
                rules['exact_medium_tag_by_domain_country']['eggbev.com|us'][medium]=rule
                p=pathlib.Path(td)/'rules.json';p.write_text(json.dumps(rules))
                with self.assertRaises(AssertionError):load_rules(p)
        with tempfile.TemporaryDirectory() as td:
            rules=load_rules()
            rules['exact_medium_tag_by_domain_country']['eggbev.com|us']['sms']['authority']='1111111111111111111'
            p=pathlib.Path(td)/'rules.json';p.write_text(json.dumps(rules))
            with self.assertRaises(AssertionError):load_rules(p)

    def test_eggbev_gb_unidentified_bot_immutable_supplement(self):
        rules = load_rules()
        authority = '1584946603188424796'
        self.assertEqual(rules['unidentified_operation_by_domain_country']['eggbev.com|gb'], {'suffix':'d','from_date':'2026-12-20','authority':authority})
        for day in ['2026-12-20','2026-12-21','2027-01-01']:
            with self.subTest(day=day), tempfile.TemporaryDirectory() as td:
                old_rules = deepcopy(rules)
                old_rules['unidentified_operation_by_domain_country'].pop('eggbev.com|gb')
                usd = [[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]]
                cad = [[day,'pl_digital-trust_eggbev_gb',m,'-','x',v] for m,v in [('g006-d',2),('g006-s',3),('q1-s',4),('-',0.6399883879470376),('g001-s',5)]]
                old = self.pair(td,usd,cad,old_rules)
                self.assertEqual(old['blockers'][0]['type'],'ambiguous_missing_manager_operation')
                plan = self.replan(td,old,rules)
                self.assertEqual(plan['blockers'],[])
                self.assertEqual(plan['mapping_authority_message_id'],authority)
                current = {e['id']:e for e in plan['entries']}
                for entry in old['entries']:
                    self.assertEqual(current[entry['id']],entry)
                delta = [e for e in plan['entries'] if e['id'] not in {x['id'] for x in old['entries']}]
                self.assertEqual(len(delta),1)
                self.assertEqual((delta[0]['country'],delta[0]['source_vertical'],delta[0]['manager'],delta[0]['source_manager_tag']),('GB','gb-cc-en','nicolas','g006-d'))
                self.assertTrue(delta[0]['id'].endswith('|unidentified-'+authority))
                self.assertEqual(Decimal(delta[0]['gross']),Decimal(old['blockers'][0]['revenue']))
                for key in ['source_totals','source_import_id','source_bundle_sha256','source_hashes']:
                    self.assertEqual(plan[key],old[key])
                self.assertEqual(plan['entries'],self.replan(td,plan,rules)['entries'])
                self.assertEqual(next(x for x in plan['lineage'] if x['source_medium']=='-')['manager_route'],'confirmed_unidentified_operation')

    def test_eggbev_gb_rule_preserves_other_scopes_and_history(self):
        rules = load_rules()
        previous = deepcopy(rules)
        previous['unidentified_operation_by_domain_country'].pop('eggbev.com|gb')
        previous['authority'].pop('eggbev_gb_unidentified_bot')
        cases = [('2026-12-19','pl_digital-trust_eggbev_gb'),('2026-12-20','pl_digital-trust_eggbev_us'),('2026-12-20','pl_digital-trust_eggbev_br'),('2026-12-20','pl_digital-trust_eggbevfinanzas_us'),('2026-12-20','pl_digital-trust_eggbev_ca')]
        for day,placement in cases:
            with self.subTest(day=day,placement=placement),tempfile.TemporaryDirectory() as td:
                old = self.pair(td,[[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]],[[day,placement,m,'c','x',1] for m in ['g006-d','g006-s','-']],previous)
                plan = self.replan(td,old,rules)
                for key in ['entries','lineage','blockers','source_totals','source_import_id','mapping_authority_message_id']:
                    self.assertEqual(plan[key],old[key])

    def test_eggbev_gb_unknown_nonempty_medium_stays_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            day='2026-12-20'
            plan=self.pair(td,[[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]],[[day,'pl_digital-trust_eggbev_gb',m,'c','x',1] for m in ['g006-d','g006-s','unknown']],load_rules())
            self.assertEqual(len(plan['blockers']),1)
            self.assertEqual(plan['blockers'][0]['medium'],'unknown')
            self.assertEqual(plan['blockers'][0]['type'],'ambiguous_missing_manager_operation')

    def test_ihaby_g007_from_december_preserves_earlier_attribution(self):
        for day in ['2026-11-30','2026-12-01','2027-01-01']:
            with self.subTest(day=day),tempfile.TemporaryDirectory() as td:
                plan=self.pair(td,[[day,'pl_digital-trust_creditoparaveiculo_br','g007-s','c','x',1]],[[day,'pl_digital-trust_yolokfx_us','g007-d','c','x',2]],load_rules())
                self.assertFalse(plan['blockers'])
                self.assertEqual({e['manager'] for e in plan['entries']},{'ihaby'} if day>='2026-12-01' else {'SEM_COMISSAO'})
                self.assertEqual(plan['source_totals'],plan['mapped_totals'])
                self.assertEqual(plan['entries'],self.replan(td,plan,load_rules())['entries'])

    def test_games_always_direct_source_tags_not_operation(self):
        rules=load_rules()
        for day in ['2026-09-01','2026-12-15','2027-01-01']:
            with self.subTest(day=day), tempfile.TemporaryDirectory() as td:
                media=['g002-d','g002-s','-','','unknown','g001-d']
                plan=self.pair(td,[[day,'pl_digital-trust_gamezonead_br',m,'c','x',1] for m in media],[[day,'pl_digital-trust_gamingadx_us',m,'c','x',1] for m in media],rules)
                self.assertFalse(plan['blockers'])
                self.assertEqual(plan['mapping_authority_message_id'],'1582762028031021087')
                self.assertEqual(plan['source_totals'],plan['mapped_totals'])
                for row in plan['lineage']:
                    self.assertTrue(row['manager_tag'].endswith('-s'))
                    if row['domain']=='gamingadx.com':
                        self.assertEqual(row['vertical'],'us-game-en')
                        self.assertEqual(row['manager_tag'],'g001-s' if row['source_medium']=='g001-d' else 'g002-s')
                    else:
                        self.assertEqual(row['vertical'],'br-game-br')
                        self.assertEqual(row['manager_tag'],'g002-s')
                self.assertEqual({r['source_medium'] for r in plan['lineage']},set(media))

    def test_games_direct_does_not_classify_unknown_country(self):
        with tempfile.TemporaryDirectory() as td:
            day='2026-12-15'
            plan=self.pair(td,[[day,'pl_digital-trust_gamezonead_br','g002-d','c','x',1]],[[day,'pl_digital-trust_gamingadx_br','g002-d','c','x',1]],load_rules())
            self.assertEqual(plan['blockers'][0]['type'],'new_domain_country')
            self.assertEqual(plan['blockers'][0]['domain'],'gamingadx.com')

    def test_eggbev_source_suffix_and_empty_bot(self):
        rules = load_rules()
        authority = '1583204768309055549'
        self.assertNotIn('eggbev.com|us', rules['operation_override_by_domain_country'])
        self.assertEqual(rules['source_medium_by_domain_country']['eggbev.com|us'], {'from_date':'2026-12-14','authority':authority})
        expected = {'g006-d':'g006-d','g006-s':'g006-s','q1-d':'g006-d','q1-s':'g006-s','-':'g006-d','':'g006-d','g001-d':'g001-d','g001-s':'g001-s'}
        for day in ['2026-12-14','2026-12-17','2027-01-01']:
            with self.subTest(day=day), tempfile.TemporaryDirectory() as td:
                plan=self.pair(td,[[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]],[[day,'pl_digital-trust_eggbev_us',m,'c','x',1] for m in expected],rules)
                self.assertFalse(plan['blockers'])
                self.assertEqual(plan['mapping_authority_message_id'],authority)
                rows=[x for x in plan['lineage'] if x['domain']=='eggbev.com']
                self.assertEqual(len(rows),len(expected))
                for row in rows:
                    self.assertEqual(row['manager_tag'],expected[row['source_medium']])
                    self.assertEqual(row['vertical'],'us-cc-en')
                self.assertEqual({r['source_medium'] for r in rows},set(expected))
                self.assertEqual(plan['source_totals'],plan['mapped_totals'])
                replay=self.replan(td,plan,rules)
                for key in ['entries','lineage','source_import_id','source_bundle_sha256']:
                    self.assertEqual(plan[key],replay[key])

    def test_eggbev_unknown_nonempty_suffix_is_not_blank(self):
        with tempfile.TemporaryDirectory() as td:
            day='2026-12-17'
            plan=self.pair(td,[[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]],[[day,'pl_digital-trust_eggbev_us',m,'c','x',1] for m in ['g006-d','g006-s','g006-x','unknown']],load_rules())
            self.assertEqual({b['medium'] for b in plan['blockers']},{'g006-x','unknown'})
            self.assertTrue(all(b['type']=='ambiguous_missing_manager_operation' for b in plan['blockers']))

    def test_eggbev_suffix_preserves_prior_dates_and_other_pairs(self):
        rules=load_rules();previous=deepcopy(rules)
        previous.pop('source_medium_by_domain_country')
        previous.pop('exact_medium_tag_by_domain_country')
        previous['authority'].pop('eggbev_us_sms_direct')
        previous['authority'].pop('eggbev_us_suffix_and_empty_bot')
        previous['operation_override_by_domain_country']['eggbev.com|us']={'suffix':'s','from_date':'2026-12-14','authority':'1582051553483952129'}
        cases=[('2026-12-11','pl_digital-trust_eggbev_us'),('2026-12-12','pl_digital-trust_eggbev_us'),('2026-12-13','pl_digital-trust_eggbev_us'),('2026-12-17','pl_digital-trust_eggbev_br'),('2026-12-17','pl_digital-trust_eggbev_gb'),('2026-12-17','pl_digital-trust_eggbevfinanzas_us')]
        for day,placement in cases:
            with self.subTest(day=day,placement=placement),tempfile.TemporaryDirectory() as td:
                usd=[[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]]
                cad=[[day,placement,m,'c','x',1] for m in ['g006-d','g006-s','-']]
                old=self.pair(td,usd,cad,previous);new=self.replan(td,old,rules)
                for key in ['entries','lineage','blockers','source_totals','mapped_totals','mapping_authority_message_id']:
                    self.assertEqual(new[key],old[key],key)

    def test_eggbev_source_policy_validation(self):
        for key,value in [('from_date','2026-13-14'),('authority','unapproved')]:
            with self.subTest(key=key),tempfile.TemporaryDirectory() as td:
                rules=load_rules();rules['source_medium_by_domain_country']['eggbev.com|us'][key]=value
                path=pathlib.Path(td)/'invalid.json';path.write_text(json.dumps(rules))
                with self.assertRaises((AssertionError,ValueError)):load_rules(path)
        with tempfile.TemporaryDirectory() as td:
            rules=load_rules()
            rules['operation_override_by_domain_country']['eggbev.com|us']={'suffix':'s','from_date':'2026-12-14','authority':'1582051553483952129'}
            path=pathlib.Path(td)/'conflict.json';path.write_text(json.dumps(rules))
            with self.assertRaises(AssertionError):load_rules(path)

    def test_eggbev_us_unidentified_bot_scope_and_immutable_partial_groups(self):
        rules = load_rules()
        authority = '1581723327616122921'
        self.assertEqual(rules['unidentified_operation_by_domain_country']['eggbev.com|us'], {'suffix':'d','from_date':'2026-12-12','authority':authority})
        for day in ['2026-12-12', '2026-12-13']:
            with tempfile.TemporaryDirectory() as td:
                usd = [[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]]
                cad = [[day,'pl_digital-trust_eggbev_us',m,'c','x',v] for m,v in [('g006-d',2),('g006-s',3),('q1-s',4),('-',0.001),('g001-s',5)]]
                old_rules = deepcopy(rules)
                old_rules.pop('unidentified_operation_by_domain_country')
                old = self.pair(td, usd, cad, old_rules)
                self.assertEqual(old['blockers'][0]['type'], 'ambiguous_missing_manager_operation')
                plan = self.replan(td, old, rules)
                self.assertEqual(plan['blockers'], [])
                self.assertEqual(plan['mapping_authority_message_id'], authority)
                current = {x['id']:x for x in plan['entries']}
                for entry in old['entries']:
                    self.assertEqual(current[entry['id']], entry)
                delta = [x for x in plan['entries'] if x['id'] not in {e['id'] for e in old['entries']}]
                self.assertEqual(len(delta), 1)
                self.assertEqual((delta[0]['manager'], delta[0]['source_manager_tag'], delta[0]['gross']), ('nicolas','g006-d','0.001'))
                self.assertTrue(delta[0]['id'].endswith('|unidentified-'+authority))
                self.assertEqual(plan['source_totals'], old['source_totals'])
                self.assertEqual(plan['source_import_id'], old['source_import_id'])
                self.assertEqual(plan['entries'], self.replan(td, plan, rules)['entries'])
                self.assertEqual(next(x for x in plan['lineage'] if x['source_medium']=='-')['manager_route'], 'confirmed_unidentified_operation')

    def test_eggbev_unidentified_rule_does_not_spread_to_history_country_or_subdomain(self):
        for day,placement in [('2026-12-11','pl_digital-trust_eggbev_us'),('2026-12-12','pl_digital-trust_eggbev_gb'),('2026-12-12','pl_digital-trust_eggbev_br'),('2026-12-12','pl_digital-trust_eggbevfinanzas_us')]:
            with self.subTest(day=day,placement=placement), tempfile.TemporaryDirectory() as td:
                plan = self.pair(td, [[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [[day,placement,m,'c','x',1] for m in ['g006-d','g006-s','-']], load_rules())
                self.assertEqual(plan['blockers'][0]['type'], 'ambiguous_missing_manager_operation')
                self.assertEqual(plan['summary']['blocked_rows'],1)

    def test_eggbev_unknown_medium_is_not_silently_blank(self):
        day='2026-12-12'
        with tempfile.TemporaryDirectory() as td:
            plan=self.pair(td, [[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [[day,'pl_digital-trust_eggbev_us',m,'c','x',1] for m in ['g006-d','g006-s','unknown']], load_rules())
            self.assertEqual(plan['blockers'][0]['type'],'ambiguous_missing_manager_operation')

    def test_eggbev_rule_invalid_suffix_date_or_authority_fail_closed(self):
        for key,value in [('suffix','x'),('from_date','2026-13-12'),('authority','unapproved')]:
            with self.subTest(key=key), tempfile.TemporaryDirectory() as td:
                rules=load_rules();rules['unidentified_operation_by_domain_country']['eggbev.com|us'][key]=value
                path=pathlib.Path(td)/'invalid.json';path.write_text(json.dumps(rules))
                with self.assertRaises((AssertionError,ValueError)):
                    load_rules(path)

    def test_cephyric_us_standard_repeats_preserves_fr_and_manager(self):
        rules = load_rules()
        self.assertEqual(rules['authority']['cephyric_us_cc_en_mgs'], '1566204324680302656')
        for day in ['2026-10-30', '2026-10-31']:
            with tempfile.TemporaryDirectory() as td:
                p = self.pair(td, [[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [[day,'pl_digital-trust_cephyric_us','mg99-d','c','x',2],[day,'pl_digital-trust_cephyric_us','g001-s','c','x',3],[day,'pl_digital-trust_cephyric_fr','g002-d','c','x',4]], rules)
                self.assertEqual(p['blockers'], [])
                self.assertEqual(p['mapping_authority_message_id'], '1566204324680302656')
                rows = [e for e in p['entries'] if e['site']=='Cephyric']
                self.assertEqual({(e['country'],e['source_vertical'],e['source_manager_tag'],e['manager'],e['gross']) for e in rows}, {('US','us-cc-en','g002-d','SEM_COMISSAO','2'),('US','us-cc-en','g001-s','george','3'),('FR','fr-cc-fr','g002-d','SEM_COMISSAO','4')})
                self.assertTrue(p['summary']['currency_totals_reconciled'])
        with tempfile.TemporaryDirectory() as td:
            p = self.pair(td, [['2026-10-31','pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [['2026-10-31','pl_digital-trust_cephyric_us','-','c','x',2]], rules)
            row = next(e for e in p['entries'] if e['site']=='Cephyric')
            self.assertEqual(row['source_manager_tag'], 'g002-d')
        for suffix in ['gb','de','br']:
            with tempfile.TemporaryDirectory() as td:
                p = self.pair(td, [['2026-10-31','pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [['2026-10-31','pl_digital-trust_cephyric_'+suffix,'g002-d','c','x',2]], rules)
                self.assertEqual(p['blockers'][0]['type'], 'new_domain_country')
                self.assertEqual(p['summary']['blocked_rows'], 1)

    def test_newsoun_financiamento_br_standard_mapping_and_boundaries(self):
        rules = load_rules()
        self.assertEqual(rules['authority']['newsoun_financiamentoautoadx_br_car'], '1564993480487342243')
        for day in ['2026-10-27', '2026-10-28']:
            with tempfile.TemporaryDirectory() as td:
                p = self.pair(td, [[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [[day,'pl_digital-trust_newsoun_br','mg99-d','c','x',2],[day,'pl_digital-trust_financiamentoautoadx_br','mg99-s','c','x',3],[day,'pl_digital-trust_financiamentoautoadx_br','g001-d','c','x',4],[day,'pl_digital-trust_newsoun_br','g006-s','c','x',5],[day,'pl_digital-trust_newsoun_us','g005-d','c','x',6]], rules)
                self.assertEqual(p['blockers'], [])
                self.assertEqual(p['mapping_authority_message_id'], '1566204324680302656')
                rows = [e for e in p['entries'] if e['country']=='BR' and e['site'] in ['Newsoun','FinanciamentoAutoAdx']]
                self.assertEqual({(e['site'],e['source_vertical'],e['source_manager_tag'],e['manager'],e['gross']) for e in rows}, {('Newsoun','br-car-br','g005-d','kelly','2'),('Newsoun','br-car-br','g006-s','nicolas','5'),('FinanciamentoAutoAdx','br-car-br','g002-s','SEM_COMISSAO','3'),('FinanciamentoAutoAdx','br-car-br','g001-d','george','4')})
                self.assertEqual(next(e for e in p['entries'] if e['site']=='Newsoun' and e['country']=='US')['source_vertical'], 'us-cc-en')
                self.assertTrue(p['summary']['currency_totals_reconciled'])
        for placement in ['pl_digital-trust_newsoun_fr','pl_digital-trust_financiamentoautoadx_fr','pl_digital-trust_financiamentoautoadx_us']:
            with tempfile.TemporaryDirectory() as td:
                p = self.pair(td, [['2026-10-28','pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [['2026-10-28',placement,'g002-s','c','x',2]], rules)
                self.assertEqual(p['blockers'][0]['type'], 'new_domain_country')
                self.assertEqual(p['summary']['blocked_rows'], 1)
                body = blocker_body(p, confirmed_applied=True)
                self.assertNotIn('diga se a regra', body)
                self.assertIn('será o padrão', body)

    def test_autocreditadx_us_car_mgs_exact_mapping(self):
        rules = load_rules()
        self.assertEqual(rules['authority']['autocreditadx_us_car_en'], '1561373355704320192')
        for day in ['2026-10-16', '2026-10-17']:
            with tempfile.TemporaryDirectory() as td:
                p = self.pair(td, [[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [[day,'pl_digital-trust_autocreditadx_us','mg99-s','c','x',2],[day,'pl_digital-trust_autocreditadx_us','g001-d','c','x',3]], rules)
                self.assertEqual(p['blockers'], [])
                self.assertEqual(p['mapping_authority_message_id'], rules['authority'].get('cephyric_us_cc_en_mgs') or rules['authority'].get('newsoun_financiamentoautoadx_br_car') or '1561373355704320192')
                rows = [e for e in p['entries'] if e['site']=='AutoCreditAdx']
                self.assertEqual({(e['country'],e['source_vertical'],e['source_manager_tag'],e['manager'],e['gross']) for e in rows}, {('US','us-car-en','g002-s','SEM_COMISSAO','2'),('US','us-car-en','g001-d','george','3')})
                self.assertTrue(p['summary']['currency_totals_reconciled'])
        with tempfile.TemporaryDirectory() as td:
            p = self.pair(td, [['2026-10-17','pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [['2026-10-17','pl_digital-trust_autocreditadx_fr','g002-s','c','x',2]], rules)
            self.assertEqual(p['blockers'][0]['type'], 'new_domain_country')

    def test_zytiva_finanzas_es_repeats_and_preserves_us(self):
        rules = load_rules()
        self.assertEqual(rules['authority']['zytiva_finanzas_es'], '1559930340628242484')
        for day in ['2026-10-13', '2026-10-14']:
            with tempfile.TemporaryDirectory() as td:
                p = self.pair(td, [[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [[day,'pl_digital-trust_zytivafinanzas_es','-','c','x',2],[day,'pl_digital-trust_zytivafinanzas_us','g003-d','c','x',3],[day,'pl_digital-trust_zytiva_us','g003-d','c','x',4]], rules)
                self.assertEqual(p['mapping_authority_message_id'], rules['authority'].get('cephyric_us_cc_en_mgs') or rules['authority'].get('newsoun_financiamentoautoadx_br_car') or rules['authority'].get('autocreditadx_us_car_en') or '1559930340628242484')
                self.assertEqual(p['blockers'], [])
                rows = [e for e in p['entries'] if e['site']=='Zytiva Finanzas']
                self.assertEqual({(e['country'],e['source_vertical'],e['source_manager_tag'],e['manager'],e['gross']) for e in rows}, {('ES','es-cc-es','g003-d','isliago','2'),('US','us-cc-es','g003-d','isliago','3')})
                self.assertTrue(p['summary']['currency_totals_reconciled'])
                principal = next(e for e in p['entries'] if e['site']=='Zytiva')
                self.assertEqual(principal['source_vertical'], 'us-cc-en')
        for placement in ['pl_digital-trust_zytivafinanzas_fr', 'pl_digital-trust_zytiva_es']:
            with tempfile.TemporaryDirectory() as td:
                p = self.pair(td, [['2026-10-14','pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [['2026-10-14',placement,'g003-d','c','x',2]], rules)
                self.assertEqual(p['blockers'][0]['type'], 'new_domain_country')
                self.assertEqual(p['summary']['blocked_rows'], 1)

    def test_six_shein_us_sites_permanent_with_source_attribution_preserved(self):
        candidate = pathlib.Path(__file__).resolve().parents[1] / 'finance-gam-revenue-rules.json'
        rules = load_rules(candidate) if candidate.exists() else load_rules()
        mapping = {'yolokfx':'us-shein-en','vizioid':'us-shein-en','escalatepower':'us-shein-en','growpowerhub':'us-shein-en','mavroa':'us-shein-es','boostingecon':'us-shein-es'}
        for brand, vertical in mapping.items():
            domain = rules['brand_domains'][brand]
            self.assertEqual(rules['vertical_by_domain_country'][domain+'|us'], vertical)
            with tempfile.TemporaryDirectory() as td:
                p = self.pair(td, [['2026-10-06','pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [['2026-10-06','pl_digital-trust_'+brand+'_us','g001-s','c','x',2]], rules)
                self.assertEqual(p['blockers'], [])
                self.assertEqual(p['mapping_authority_message_id'], rules['authority'].get('cephyric_us_cc_en_mgs') or rules['authority'].get('newsoun_financiamentoautoadx_br_car') or rules['authority'].get('autocreditadx_us_car_en') or rules['authority'].get('zytiva_finanzas_es', '1557024816031342732'))
                e = next(e for e in p['entries'] if e['site']==rules['dashboard_sites'][domain])
                self.assertEqual((e['country'],e['source_vertical'],e['gross'],e['currency']),('US',vertical,'2','CAD'))
                self.assertEqual(e['source_manager_tag'], 'g002-d' if brand=='boostingecon' else 'g001-s')
        self.assertEqual(rules['vertical_by_domain_country']['growpowerhub.com|de'],'de-cc-de')

    def test_growpowerhub_us_shein_permanent_and_de_preserved(self):
        candidate_rules = pathlib.Path(__file__).resolve().parents[1] / 'finance-gam-revenue-rules.json'
        rules = load_rules(candidate_rules) if candidate_rules.exists() else load_rules()
        self.assertEqual(rules['authority']['growpowerhub_us_shein_en'], '1557017566923325465')
        self.assertEqual(rules['vertical_by_domain_country']['growpowerhub.com|us'], 'us-shein-en')
        self.assertEqual(rules['vertical_by_domain_country']['growpowerhub.com|de'], 'de-cc-de')
        for day in ['2026-10-05', '2026-10-06']:
            with tempfile.TemporaryDirectory() as td:
                plan = self.pair(td, [[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [[day,'pl_digital-trust_growpowerhub_us','g001-s','c','x',2],[day,'pl_digital-trust_growpowerhub_us','mg01-d','c','x',3],[day,'pl_digital-trust_growpowerhub_de','mg01-d','c','x',4]], rules)
                self.assertEqual(plan['blockers'], [])
                self.assertEqual(plan['mapping_authority_message_id'], rules['authority'].get('cephyric_us_cc_en_mgs') or rules['authority'].get('newsoun_financiamentoautoadx_br_car') or rules['authority'].get('autocreditadx_us_car_en') or rules['authority'].get('zytiva_finanzas_es') or rules['authority'].get('shein_sites_us','1557017566923325465'))
                rows = [e for e in plan['entries'] if e['site']=='Growpowerhub']
                self.assertEqual({(e['country'],e['source_vertical'],e['source_manager_tag'],e['gross']) for e in rows}, {('US','us-shein-en','g001-s','2'),('US','us-shein-en','g002-d','3'),('DE','de-cc-de','g002-d','4')})
                self.assertTrue(plan['summary']['currency_totals_reconciled'])
        for suffix in ['fr','gb','br']:
            with tempfile.TemporaryDirectory() as td:
                plan = self.pair(td, [['2026-10-06','pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [['2026-10-06','pl_digital-trust_growpowerhub_'+suffix,'mg01-d','c','x',2]], rules)
                self.assertEqual(plan['blockers'][0]['type'],'new_domain_country')
                self.assertFalse(any(e['site']=='Growpowerhub' for e in plan['entries']))

    def test_growpowerhub_confirmed_de_repeats_other_suffixes_block(self):
        rules = deepcopy(load_rules())
        rules['authority'].pop('cephyric_us_cc_en_mgs', None); rules['authority'].pop('newsoun_financiamentoautoadx_br_car', None)
        rules['authority'].pop('autocreditadx_us_car_en', None)
        rules['authority'].pop('zytiva_finanzas_es', None)
        rules['authority'].pop('shein_sites_us', None)
        rules['authority'].pop('growpowerhub_us_shein_en', None)
        rules['vertical_by_domain_country'].pop('growpowerhub.com|us', None)
        rules['authority']['growpowerhub_de_mgs'] = '1554828914424156170'
        rules['brand_domains']['growpowerhub'] = 'growpowerhub.com'
        rules['dashboard_sites']['growpowerhub.com'] = 'Growpowerhub'
        rules['vertical_by_domain_country']['growpowerhub.com|de'] = 'de-cc-de'
        rules['site_owner_manager']['growpowerhub.com'] = 'g002'
        rules['default_operation_suffix']['growpowerhub.com'] = 'd'
        for day in ['2026-09-29', '2026-09-30']:
            with tempfile.TemporaryDirectory() as td:
                p = self.pair(td, [[day,'pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [[day,'pl_digital-trust_growpowerhub_de','mg01-d','-','x',5.2511353190111]], rules)
                self.assertEqual(p['blockers'], [])
                self.assertEqual(p['mapping_authority_message_id'], '1554828914424156170')
                row = next(e for e in p['entries'] if e['site']=='Growpowerhub')
                self.assertEqual((row['country'],row['source_vertical'],row['source_manager_tag'],row['manager'],row['currency']),('DE','de-cc-de','g002-d','SEM_COMISSAO','CAD'))
                self.assertEqual(next(x for x in p['lineage'] if x['site']=='Growpowerhub')['source_medium'],'mg01-d')
                self.assertTrue(p['summary']['currency_totals_reconciled'])
        for suffix in ['us','fr','gb','br']:
            with tempfile.TemporaryDirectory() as td:
                p = self.pair(td, [['2026-09-30','pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [['2026-09-30','pl_digital-trust_growpowerhub_'+suffix,'mg01-d','c','x',2]], rules)
                self.assertEqual(p['blockers'][0]['type'], 'new_domain_country')
                self.assertEqual(p['blockers'][0]['country'], suffix)
                self.assertFalse(any(e['site']=='Growpowerhub' for e in p['entries']))
                self.assertTrue(p['summary']['source_partition_reconciled'])
        with tempfile.TemporaryDirectory() as td:
            p = self.pair(td, [['2026-09-30','pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]], [['2026-09-30','pl_digital-trust_growpowerhub_de','g001-s','c','x',2]], rules)
            self.assertEqual(next(e for e in p['entries'] if e['site']=='Growpowerhub')['source_manager_tag'],'g001-s')

    def test_wavesbee_principal_finanzas_separation_and_manager_fallback(self):
        rules = deepcopy(load_rules())
        rules['authority'].pop('cephyric_us_cc_en_mgs', None); rules['authority'].pop('newsoun_financiamentoautoadx_br_car', None)
        rules['authority'].pop('autocreditadx_us_car_en', None)
        rules['authority'].pop('zytiva_finanzas_es', None)
        rules['authority'].pop('shein_sites_us', None)
        rules['authority'].pop('growpowerhub_us_shein_en', None)
        rules['authority'].pop('growpowerhub_de_mgs', None)
        rules['authority']['wavesbee_finanzas_us_split'] = '1553019425706217652'
        rules['brand_domains']['wavesbeefinanzas'] = 'finanzas.wavesbee.com'
        rules['dashboard_sites']['finanzas.wavesbee.com'] = 'WavesBee Finanzas'
        rules['vertical_by_domain_country']['finanzas.wavesbee.com|us'] = 'us-cc-es'
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(td,
                [['2026-09-24','pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]],
                [['2026-09-24','pl_digital-trust_wavesbeefinanzas_us','-','c','x',0.012742353809102358],
                 ['2026-09-24','pl_digital-trust_wavesbee_us','-','c','x',1],
                 ['2026-09-24','pl_digital-trust_wavesbeefinanzas_us','g001-s','c','x',2]], rules)
            self.assertEqual(plan['blockers'], [])
            self.assertEqual(plan['mapping_authority_message_id'], '1553019425706217652')
            fin = [e for e in plan['entries'] if e['site']=='WavesBee Finanzas']
            main = [e for e in plan['entries'] if e['site']=='WavesBee']
            self.assertEqual(len(fin),2)
            self.assertTrue(all(e['country']=='US' and e['source_vertical']=='us-cc-es' and e['currency']=='CAD' for e in fin))
            self.assertEqual({e['source_manager_tag'] for e in fin}, {'g003-s','g001-s'})
            self.assertEqual(len(main),1)
            self.assertEqual((main[0]['source_vertical'],main[0]['source_manager_tag']), ('us-cc-en','g003-d'))
            self.assertTrue(plan['summary']['currency_totals_reconciled'])
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(td,
                [['2026-09-24','pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]],
                [['2026-09-24','pl_digital-trust_wavesbeefinanzas_fr','-','c','x',1]], rules)
            self.assertEqual(plan['blockers'][0]['type'],'new_domain_country')

    def test_topfeed_br_financeadx_ar_confirmed_verticals_preserve_managers(self):
        rules = deepcopy(load_rules())
        rules['authority'].pop('cephyric_us_cc_en_mgs', None); rules['authority'].pop('newsoun_financiamentoautoadx_br_car', None)
        rules['authority'].pop('autocreditadx_us_car_en', None)
        rules['authority'].pop('zytiva_finanzas_es', None)
        rules['authority'].pop('shein_sites_us', None)
        rules['authority'].pop('growpowerhub_us_shein_en', None)
        rules['authority'].pop('growpowerhub_de_mgs', None)
        rules['authority'].pop('wavesbee_finanzas_us_split', None)
        rules['authority']['topfeed_br_financeadx_ar'] = '1552302899483254856'
        rules['vertical_by_domain_country'].update({'finance.topfeed.fun|br':'br-car-br', 'financeadx.com|ar':'ar-cc-es'})
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(td,
                [['2026-09-22','pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]],
                [['2026-09-22','pl_digital-trust_topfeed_br','-','c','x',1.185705108781502],
                 ['2026-09-22','pl_digital-trust_financeadx_ar','-','c','x',0.0011544944890569291],
                 ['2026-09-22','pl_digital-trust_topfeed_br','g001-s','c','x',2]], rules)
            self.assertEqual(plan['blockers'], [])
            self.assertEqual(plan['mapping_authority_message_id'], '1552302899483254856')
            top = [e for e in plan['entries'] if e['site']=='FinanceTopFeed']
            self.assertTrue(all(e['country']=='BR' and e['source_vertical']=='br-car-br' and e['currency']=='CAD' for e in top))
            self.assertEqual({e['source_manager_tag'] for e in top}, {'g004-s','g001-s'})
            adx = next(e for e in plan['entries'] if e['site']=='FinanceAdx')
            self.assertEqual((adx['country'],adx['source_vertical'],adx['source_manager_tag'],adx['currency']),('AR','ar-cc-es','g006-d','CAD'))
            self.assertTrue(plan['summary']['currency_totals_reconciled'])
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(td,
                [['2026-09-22','pl_digital-trust_creditoparaveiculo_br','g002-s','c','x',1]],
                [['2026-09-22','pl_digital-trust_financeadx_fr','-','c','x',1]], rules)
            self.assertEqual(plan['blockers'][0]['type'],'new_domain_country')

    def test_notice_plain_text_complete_deterministic_and_bounded(self):
        import finance_gam_revenue_sync as sync
        body = "\n\n".join(f"{i}. site-{i}.com — confirmar vertical" for i in range(120))
        payloads = sync.notice_payloads('Receita GAM', body, attention=True, signature='fixture')
        self.assertGreater(len(payloads), 1)
        self.assertEqual(''.join(p['content'] for p in payloads), '<@344196393512075265>\n**Receita GAM**\n\n' + body)
        self.assertEqual(payloads, sync.notice_payloads('Receita GAM', body, attention=True, signature='fixture'))
        self.assertEqual(len({p['nonce'] for p in payloads}), len(payloads))
        for index, payload in enumerate(payloads):
            self.assertLessEqual(len(payload['content']), 1900)
            self.assertEqual(payload['embeds'], [])
            self.assertEqual(payload['allowed_mentions']['parse'], [])
            self.assertEqual(payload['allowed_mentions']['users'], ['344196393512075265'] if index == 0 else [])
        long = sync.notice_payloads('GAM', 'x' * 8000, attention=False, signature='other')
        self.assertEqual(''.join(p['content'] for p in long), '**GAM**\n\n' + 'x' * 8000)
        self.assertTrue(all(len(p['content']) <= 1900 for p in long))

    def test_notice_delivers_and_verifies_every_part(self):
        import finance_gam_revenue_sync as sync
        from types import SimpleNamespace
        with patch.object(sync.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout='message_id=123456789')) as send, patch.object(sync, 'verify_notice', return_value={'message_id':'123456789','channel_id':'thread','readback':True}) as verify:
            receipt = sync.notice({'thread_id':'thread'}, 'GAM', 'x' * 4500, attention=True, signature='fixture')
            self.assertEqual(send.call_count, verify.call_count)
            self.assertEqual(len(receipt['messages']), send.call_count)
            self.assertGreater(send.call_count, 1)
            self.assertEqual(json.loads(send.call_args.kwargs['input'])['embeds'], [])
        with patch.object(sync.subprocess, 'run', return_value=SimpleNamespace(returncode=1, stdout='')):
            with self.assertRaisesRegex(RuntimeError, 'delivery failed'):
                sync.notice({'thread_id':'thread'}, 'GAM', 'body', attention=True, signature='fixture')

    def test_notice_readback_rejects_embeds_or_wrong_text(self):
        import finance_gam_revenue_sync as sync
        import io
        payload = sync.notice_payloads('GAM', 'body', attention=True, signature='fixture')[0]
        message = {'id':'123', 'channel_id':'thread', 'author':{'id':'1496296175014252634'}, 'content':payload['content'], 'embeds':[]}
        with patch.dict(sync.os.environ, {'DISCORD_BOT_TOKEN':'synthetic-test-token'}):
            with patch('urllib.request.urlopen', return_value=io.BytesIO(json.dumps(message).encode())):
                self.assertTrue(sync.verify_notice('123', payload, 'thread')['readback'])
            for changed in [{**message, 'embeds':[{'title':'legacy'}]}, {**message, 'content':'wrong'}]:
                with patch('urllib.request.urlopen', return_value=io.BytesIO(json.dumps(changed).encode())):
                    with self.assertRaises(RuntimeError): sync.verify_notice('123', payload, 'thread')

    def test_healthy_mailbox_result_clears_stale_failure_flags(self):
        self.assertEqual(
            healthy_state_fields(),
            {
                "failure_streak": 0,
                "blocked_after_five": False,
                "intervention_required": False,
                "last_failure": None,
            },
        )

    def test_mailbox_sender_allowlist_accepts_direct_google_and_forwarder(self):
        contract = {
            "mailbox": {
                "expected_senders": [
                    "admanager-noreply@google.com",
                    "contato@marketingdigitalad.com",
                ]
            }
        }
        self.assertTrue(sender_allowed("admanager-noreply@google.com", contract))
        self.assertTrue(sender_allowed("CONTATO@MARKETINGDIGITALAD.COM", contract))
        self.assertFalse(sender_allowed("unknown@example.com", contract))
        self.assertTrue(
            sender_allowed(
                "contato@marketingdigitalad.com",
                {"mailbox": {"expected_sender": "contato@marketingdigitalad.com"}},
            )
        )

    def test_intake_and_finalize_slots_and_spend_gate(self):
        contract = {"poll_minutes": [3, 13, 22, 28], "finalize_minutes": [22, 31, 41]}
        self.assertTrue(scheduled_slot(dt.datetime(2026, 9, 12, 8, 3), contract, intake=True, finalize=False))
        self.assertFalse(scheduled_slot(dt.datetime(2026, 9, 12, 9, 3), contract, intake=True, finalize=False))
        self.assertTrue(scheduled_slot(dt.datetime(2026, 9, 12, 9, 22), contract, intake=False, finalize=True))
        self.assertFalse(scheduled_slot(dt.datetime(2026, 9, 12, 8, 22), contract, intake=False, finalize=True))
        with self.assertRaises(ValueError):
            scheduled_slot(dt.datetime(2026, 9, 12, 8, 3), contract, intake=True, finalize=True)
        self.assertTrue(spend_ready({"last_status": "ok", "last_until": "2026-09-11"}, "2026-09-11"))
        self.assertFalse(spend_ready({"last_status": "ok", "last_until": "2026-09-10"}, "2026-09-11"))
        self.assertFalse(spend_ready({"last_status": "failed", "last_until": "2026-09-11"}, "2026-09-11"))
        sms = {"last_success_date": "2026-10-01", "days": {"2026-10-01": {"source_bundle_sha256": "a" * 64, "audit_id": 9}}}
        self.assertTrue(sms_ready(sms, "2026-10-01"))
        self.assertFalse(sms_ready(sms, "2026-10-02"))
        self.assertFalse(sms_ready({"last_success_date": "2026-10-01", "days": {"2026-10-01": {}}}, "2026-10-01"))

    def test_completed_daily_cycle_suppresses_later_scheduled_slots_and_same_day_alert(self):
        complete = {"last_applied_date": "2026-09-15"}
        self.assertTrue(should_skip_scheduled_run(complete, "2026-09-15", scheduled_intake=True, finalize=False))
        self.assertTrue(should_skip_scheduled_run(complete, "2026-09-15", scheduled_intake=False, finalize=True))
        self.assertFalse(should_skip_scheduled_run(complete, "2026-09-15", scheduled_intake=False, finalize=False))
        self.assertFalse(should_skip_scheduled_run({"last_applied_date": "2026-09-14"}, "2026-09-15", scheduled_intake=True, finalize=False))
        self.assertFalse(missing_pair_is_overdue("2026-09-16", "2026-09-15"))
        self.assertTrue(missing_pair_is_overdue("2026-09-15", "2026-09-15"))
        self.assertTrue(missing_pair_is_overdue("2026-09-14", "2026-09-15"))

    def make_book(self, root, key, rows):
        cfg = REPORTS[key]
        path = pathlib.Path(root) / cfg["attachment"]
        book = Workbook()
        props = book.active
        assert props is not None
        props.title = "Properties" if key == "usd" else "Propriedades"
        labels = (
            [("Report name", cfg["report_name"]), ("Report currency", cfg["currency"]), ("Publisher network", cfg["network"]), ("Time zone", "America/Sao_Paulo"), ("Date range", "Sep 10, 2026")]
            if key == "usd"
            else [("Nome do relatório", cfg["report_name"]), ("Moeda do relatório", cfg["currency"]), ("Rede do publisher", cfg["network"]), ("Fuso horário", "America/Sao_Paulo"), ("Período", "set. 10, 2026")]
        )
        for row in labels:
            props.append(row)
        data = book.create_sheet(cfg["report_name"])
        data.append(["Date" if key == "usd" else "Data", "Placement" if key == "usd" else "Posição", "utm_medium (utm_medium)", "utm_campaign (utm_campaign)", "utm_content (utm_content)", "Ad Exchange revenue" if key == "usd" else "Receita do Ad Exchange"])
        for row in rows:
            data.append(row)
        book.save(path)
        return path

    def pair(self, root, usd_rows, cad_rows, rules=None):
        paths = {"usd": self.make_book(root, "usd", usd_rows), "cad": self.make_book(root, "cad", cad_rows)}
        rules_path = pathlib.Path(root) / "rules.json"
        rules_path.write_text(json.dumps(rules or load_rules()))
        return build_plan(paths, rules_path=rules_path)

    def replan(self, root, prior, rules):
        # Reuse exact XLSX bytes: rewriting a workbook changes ZIP timestamps,
        # and thus source hashes/IDs even when every cell is identical.
        rules_path = pathlib.Path(root) / "rules.json"
        rules_path.write_text(json.dumps(rules))
        return build_plan({k:pathlib.Path(v) for k,v in prior['source_files'].items()}, rules_path=rules_path)

    def test_known_rows_reconcile_and_preserve_strategy(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-10", "pl_digital-trust_creditoparaveiculo_br", "g003-s", "c1", "x", 10]],
                [["2026-09-10", "pl_digital-trust_eggbev_us", "g006-d", "c2", "x", 20]],
            )
            self.assertEqual(plan["blockers"], [])
            self.assertEqual(plan["source_totals"], {"CAD": "20", "USD": "10"})
            self.assertEqual({entry["source_manager_tag"] for entry in plan["entries"]}, {"g003-s", "g006-d"})
            self.assertTrue(plan["summary"]["currency_totals_reconciled"])

    def test_missing_medium_uses_site_owner_and_observed_operation(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-10", "pl_digital-trust_creditoparaveiculo_br", "g002-s", "c1", "x", 1]],
                [
                    ["2026-09-10", "pl_digital-trust_eggbev_us", "g001-s", "c2", "x", 2],
                    ["2026-09-10", "pl_digital-trust_eggbev_us", "-", "c3", "x", 3],
                ],
            )
            self.assertEqual(plan["blockers"], [])
            eggbev = sorted(entry["source_manager_tag"] for entry in plan["entries"] if entry["site"] == "Eggbev")
            self.assertEqual(eggbev, ["g001-s", "g006-s"])

    def test_gamezone_historical_wrong_medium_is_forced_to_mgs(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-10", "pl_digital-trust_gamezonead_br", "g001-s", "c1", "x", 1]],
                [["2026-09-10", "pl_digital-trust_eggbev_us", "g006-d", "c2", "x", 2]],
            )
            self.assertEqual(plan["blockers"], [])
            game = next(entry for entry in plan["entries"] if entry["site"] == "GameZoneAd")
            self.assertEqual(game["source_manager_tag"], "g002-s")
            lineage = next(row for row in plan["lineage"] if row["site"] == "GameZoneAd")
            self.assertEqual(lineage["manager_route"], "forced_domain_exception")

    def test_boostingecon_is_always_mgs_bot_strategy(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-10", "pl_digital-trust_gamezonead_br", "g002-s", "c1", "x", 1]],
                [["2026-09-10", "pl_digital-trust_boostingecon_us", "g001-s", "c2", "x", 2]],
            )
            self.assertEqual(plan["blockers"], [])
            row = next(entry for entry in plan["entries"] if entry["site"] == "Boostingecon")
            self.assertEqual(row["source_vertical"], "us-shein-es")
            self.assertEqual(row["source_manager_tag"], "g002-d")
            lineage = next(item for item in plan["lineage"] if item["site"] == "Boostingecon")
            self.assertEqual(lineage["manager_route"], "forced_domain_exception")

    def test_openzed_missing_medium_returns_to_isliago_not_guest_manager(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-10", "pl_digital-trust_creditoparaveiculo_br", "g002-s", "c1", "x", 1]],
                [
                    ["2026-09-10", "pl_digital-trust_openzed_us", "g001-d", "c2", "x", 2],
                    ["2026-09-10", "pl_digital-trust_openzed_us", "-", "c3", "x", 3],
                ],
            )
            self.assertEqual(plan["blockers"], [])
            tags = sorted(entry["source_manager_tag"] for entry in plan["entries"] if entry["site"] == "Openzed")
            self.assertEqual(tags, ["g001-d", "g003-d"])

    def test_new_country_blocks_without_invention(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-10", "pl_digital-trust_cliquet_ca", "g002-d", "c1", "x", 1]],
                [["2026-09-10", "pl_digital-trust_eggbev_us", "g006-d", "c2", "x", 2]],
            )
            self.assertEqual(plan["blockers"][0]["type"], "new_domain_country")
            self.assertEqual(plan["blockers"][0]["country"], "ca")
            self.assertFalse(plan["summary"]["currency_totals_reconciled"])
            self.assertTrue(plan["summary"]["source_partition_reconciled"])
            self.assertTrue(plan["partial"])
            self.assertEqual(Decimal(plan["mapped_totals"]["USD"]) + Decimal(plan["blocked_totals"]["USD"]), Decimal(plan["source_totals"]["USD"]))

    def test_blocker_notice_is_compact_numbered_and_asks_only_for_missing_mapping(self):
        body = blocker_body(
            {
                "date": "2026-09-12",
                "entries": [{"id": "known"}],
                "summary": {"mapped_rows": 10, "blocked_rows": 2},
                "blockers": [
                    {
                        "type": "new_domain_country",
                        "domain": "cliquet.com",
                        "country": "br",
                        "currency": "CAD",
                        "rows": 1,
                        "revenue": "0.01683426772234963",
                        "placements": ["pl_digital-trust_cliquet_br"],
                    },
                    {
                        "type": "unknown_domain",
                        "domain": "portalrelevante",
                        "country": "us",
                        "currency": "CAD",
                        "rows": 1,
                        "revenue": "0.003935758639434707",
                        "placements": ["pl_digital-trust_portalrelevante_us"],
                        "candidate_domains": ["portalrelevante.com"],
                    },
                ],
            },
            confirmed_applied=True,
        )
        for required in (
            "1. cliquet.com / BR",
            "pl_digital-trust_cliquet_br",
            "falta somente a vertical",
            "2. portalrelevante / US",
            "pl_digital-trust_portalrelevante_us",
            "portalrelevante.com",
            "10 linhas com classificação comprovada foram aplicadas",
            "somente o complemento pendente",
            "próximos relatórios",
        ):
            self.assertIn(required, body)
        for forbidden in ("Fato:", "Diagnóstico:", "Lacuna:", "Recomendação:", "Pergunta:"):
            self.assertNotIn(forbidden, body)

    def test_20260915_permanent_domain_and_vertical_mappings(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-14", "pl_digital-trust_gamezonead_br", "g002-s", "c1", "x", 1]],
                [
                    ["2026-09-14", "pl_digital-trust_openzed_br", "-", "-", "-", 2],
                    ["2026-09-14", "pl_digital-trust_ducapes_us", "-", "-", "-", 3],
                    ["2026-09-14", "pl_digital-trust_escalatepower_us", "-", "-", "-", 4],
                    ["2026-09-14", "pl_digital-trust_wavesbee_us", "-", "-", "-", 5],
                ],
            )
            self.assertEqual(plan["blockers"], [])
            mapped = {entry["site"]: entry for entry in plan["entries"]}
            self.assertEqual((mapped["Openzed"]["source_vertical"], mapped["Openzed"]["source_manager_tag"]), ("br-car-br", "g003-d"))
            self.assertEqual((mapped["Ducapes"]["source_vertical"], mapped["Ducapes"]["source_manager_tag"]), ("us-cc-es", "g001-d"))
            self.assertEqual((mapped["Escalatepower"]["source_vertical"], mapped["Escalatepower"]["source_manager_tag"]), ("us-shein-en", "g002-d"))
            self.assertEqual((mapped["WavesBee"]["source_vertical"], mapped["WavesBee"]["source_manager_tag"]), ("us-cc-en", "g003-d"))
            self.assertEqual(plan["mapping_authority_message_id"], load_rules()["authority"].get("cephyric_us_cc_en_mgs") or load_rules()["authority"].get("newsoun_financiamentoautoadx_br_car") or load_rules()["authority"].get("autocreditadx_us_car_en") or load_rules()["authority"].get("zytiva_finanzas_es") or load_rules()["authority"].get("shein_sites_us") or load_rules()["authority"].get("growpowerhub_us_shein_en", load_rules()["authority"].get("growpowerhub_de_mgs", load_rules()["authority"].get("wavesbee_finanzas_us_split", load_rules()["authority"].get("topfeed_br_financeadx_ar", "1551947602562392085")))))
        rules = load_rules()
        self.assertEqual(rules["authority"]["openzed_br_ducapes_split_escalatepower_wavesbee"], "1549411618570633227")

    def test_20260918_xyvlov_zuout_and_zyclor_permanent_mappings(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-17", "pl_digital-trust_gamezonead_br", "g002-s", "c1", "x", 1]],
                [
                    ["2026-09-17", "pl_digital-trust_xyvlov_us", "g003-d", "c2", "x", 2],
                    ["2026-09-17", "pl_digital-trust_zuout_us", "-", "c3", "x", 3],
                    ["2026-09-17", "pl_digital-trust_zuout_us", "g002-d", "c4", "x", 4],
                    ["2026-09-17", "pl_digital-trust_zuout_us", "g006-d", "c5", "x", 5],
                    ["2026-09-17", "pl_digital-trust_zyclor_de", "-", "c6", "x", 6],
                ],
            )
            self.assertEqual(plan["blockers"], [])
            rows = {(entry["site"], entry["source_manager_tag"], entry["source_vertical"]) for entry in plan["entries"]}
            self.assertIn(("Xyvlov", "g003-d", "us-cc-en"), rows)
            self.assertIn(("Zuout", "g002-d", "us-cc-en"), rows)
            self.assertIn(("Zuout", "g006-d", "us-cc-en"), rows)
            self.assertIn(("Zyclor", "g002-d", "de-cc-de"), rows)
            self.assertEqual(plan["mapping_authority_message_id"], load_rules()["authority"].get("cephyric_us_cc_en_mgs") or load_rules()["authority"].get("newsoun_financiamentoautoadx_br_car") or load_rules()["authority"].get("autocreditadx_us_car_en") or load_rules()["authority"].get("zytiva_finanzas_es") or load_rules()["authority"].get("shein_sites_us") or load_rules()["authority"].get("growpowerhub_us_shein_en", load_rules()["authority"].get("growpowerhub_de_mgs", load_rules()["authority"].get("wavesbee_finanzas_us_split", load_rules()["authority"].get("topfeed_br_financeadx_ar", "1551947602562392085")))))
        rules = load_rules()
        self.assertEqual(rules["vertical_by_domain_country"]["finance.ducapes.com|us"], "us-cc-en")
        self.assertEqual(rules["dashboard_sites"]["finance.ducapes.com"], "Ducapes Finance")

    def test_dicasfinancas_br_missing_medium_is_mgs_and_valid_manager_wins(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(td,
                [["2026-09-21", "pl_digital-trust_gamezonead_br", "g002-s", "c1", "x", 1]],
                [["2026-09-21", "pl_digital-trust_dicasfinancas_br", "-", "-", "-", Decimal("0.018550884640459408")],
                 ["2026-09-21", "pl_digital-trust_dicasfinancas_br", "g006-s", "c2", "x", 2]])
            self.assertEqual(plan["blockers"], [])
            rows = [e for e in plan["entries"] if e["site"] == "dicasfinancas.info"]
            self.assertEqual(len(rows), 2)
            self.assertEqual({e["source_manager_tag"] for e in rows}, {"g002-s", "g006-s"})
            self.assertTrue(all(e["source_vertical"] == "br-cc-br" and e["country"] == "BR" for e in rows))
            self.assertEqual(next(e["manager"] for e in rows if e["source_manager_tag"] == "g002-s"), "SEM_COMISSAO")
            self.assertEqual(plan["mapping_authority_message_id"], load_rules()["authority"].get("cephyric_us_cc_en_mgs") or load_rules()["authority"].get("newsoun_financiamentoautoadx_br_car") or load_rules()["authority"].get("autocreditadx_us_car_en") or load_rules()["authority"].get("zytiva_finanzas_es") or load_rules()["authority"].get("shein_sites_us") or load_rules()["authority"].get("growpowerhub_us_shein_en", load_rules()["authority"].get("growpowerhub_de_mgs", load_rules()["authority"].get("wavesbee_finanzas_us_split", load_rules()["authority"].get("topfeed_br_financeadx_ar", "1551947602562392085")))))

    def test_eggbev_br_and_carcreditad_permanent_mapping(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(td,
                [["2026-09-20", "pl_digital-trust_carcreditad_us", "-", "-", "-", Decimal("0.00007200027000000001")]],
                [["2026-09-20", "pl_digital-trust_eggbev_br", "-", "-", "-", Decimal("0.4732937456451401")]])
            self.assertEqual(plan["blockers"], [])
            rows = {e["site"]: e for e in plan["entries"]}
            self.assertEqual(rows["Eggbev"]["source_vertical"], "br-car-br")
            self.assertEqual(rows["Eggbev"]["source_manager_tag"], "g006-d")
            self.assertEqual(rows["CarCreditAd"]["source_vertical"], "us-car-en")
            self.assertEqual(rows["CarCreditAd"]["source_manager_tag"], "g002-s")
            self.assertEqual(rows["CarCreditAd"]["manager"], "SEM_COMISSAO")
            self.assertEqual(plan["mapping_authority_message_id"], load_rules()["authority"].get("cephyric_us_cc_en_mgs") or load_rules()["authority"].get("newsoun_financiamentoautoadx_br_car") or load_rules()["authority"].get("autocreditadx_us_car_en") or load_rules()["authority"].get("zytiva_finanzas_es") or load_rules()["authority"].get("shein_sites_us") or load_rules()["authority"].get("growpowerhub_us_shein_en", load_rules()["authority"].get("growpowerhub_de_mgs", load_rules()["authority"].get("wavesbee_finanzas_us_split", load_rules()["authority"].get("topfeed_br_financeadx_ar", "1551947602562392085")))))
        self.assertIn("CarCreditAd", load_rules()["not_running_site_labels"])

    def test_daily_known_aliases_reuse_validated_september_mappings(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-10", "pl_digital-trust_gamezonead_br", "g002-s", "c1", "x", 1]],
                [
                    ["2026-09-10", "pl_digital-trust_cliquet_gb", "-", "-", "-", 2],
                    ["2026-09-10", "pl_digital-trust_cephyric_fr", "-", "-", "-", 3],
                    ["2026-09-10", "pl_digital-trust_topfeedfun_us", "-", "-", "-", 4],
                ],
            )
            self.assertEqual(plan["blockers"], [])
            mapped = {(entry["site"], entry["country"]): entry for entry in plan["entries"]}
            self.assertEqual(mapped[("Cliquet", "GB")]["source_vertical"], "gb-cc-en")
            self.assertEqual(mapped[("Cliquet", "GB")]["source_manager_tag"], "g002-d")
            self.assertEqual(mapped[("Cephyric", "FR")]["source_vertical"], "fr-cc-fr")
            self.assertEqual(mapped[("Cephyric", "FR")]["source_manager_tag"], "g002-d")
            self.assertEqual(mapped[("TopFeed", "US")]["source_vertical"], "us-cc-en")
            self.assertEqual(mapped[("TopFeed", "US")]["source_manager_tag"], "g004-d")

    def test_cliquet_br_is_permanent_car_mapping(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-12", "pl_digital-trust_gamezonead_br", "g002-s", "c1", "x", 1]],
                [["2026-09-12", "pl_digital-trust_cliquet_br", "-", "-", "-", Decimal("0.01683426772234963")]],
            )
            self.assertEqual(plan["blockers"], [])
            row = next(entry for entry in plan["entries"] if entry["site"] == "Cliquet")
            self.assertEqual(row["source_vertical"], "br-car-br")
            self.assertEqual(row["source_manager_tag"], "g002-d")

    def test_mavroa_us_is_permanent_shein_es_and_missing_manager_falls_back_to_mgs_direct(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-13", "pl_digital-trust_gamezonead_br", "g002-s", "c1", "x", 1]],
                [
                    ["2026-09-13", "pl_digital-trust_mavroa_us", "-", "-", "-", Decimal("0.001441427765333875")],
                    ["2026-09-13", "pl_digital-trust_mavroa_us", "g005-d", "c2", "x", Decimal("2")],
                ],
            )
            self.assertEqual(plan["blockers"], [])
            rows = sorted((entry["source_manager_tag"], entry["source_vertical"]) for entry in plan["entries"] if entry["site"] == "Mavroa")
            self.assertEqual(rows, [("g002-s", "us-shein-es"), ("g005-d", "us-shein-es")])

    def test_portal_main_and_finanzas_keep_language_split(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-12", "pl_digital-trust_portalrelevantefinanzas_us", "-", "-", "-", 1]],
                [["2026-09-12", "pl_digital-trust_portalrelevante_us", "-", "-", "-", 2]],
            )
            self.assertEqual(plan["blockers"], [])
            mapped = {entry["site"]: entry for entry in plan["entries"]}
            self.assertEqual(mapped["Portal Relevante"]["source_vertical"], "us-cc-en")
            self.assertEqual(mapped["Portal Relevante"]["source_manager_tag"], "g001-d")
            self.assertEqual(mapped["Portal Relevante Finanzas"]["source_vertical"], "us-cc-es")
            self.assertEqual(mapped["Portal Relevante Finanzas"]["source_manager_tag"], "g001-d")

    def test_shared_site_missing_medium_uses_mgs_with_observed_operation(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-10", "pl_digital-trust_creditoparaveiculo_br", "g002-s", "c1", "x", 1]],
                [
                    ["2026-09-10", "pl_digital-trust_yolokfx_us", "g003-d", "c2", "x", 2],
                    ["2026-09-10", "pl_digital-trust_yolokfx_us", "-", "-", "x", Decimal("1.25")],
                ],
            )
            self.assertEqual(plan["blockers"], [])
            yolo = next(x for x in plan["entries"] if x["site"] == "Yolokfx" and x["source_manager_tag"] == "g002-d")
            self.assertEqual(yolo["source_manager_tag"], "g002-d")
            self.assertEqual(yolo["gross"], "1.25")

    def test_noncanonical_medium_without_manager_uses_owner_and_operation(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-10", "pl_digital-trust_creditoparaveiculo_br", "gestor-x-s", "c1", "x", 1]],
                [["2026-09-10", "pl_digital-trust_eggbev_us", "g006-d", "c2", "x", 2]],
            )
            self.assertEqual(plan["blockers"], [])
            row = next(x for x in plan["lineage"] if x["site"] == "CreditoParaVeiculo")
            self.assertEqual(row["manager_tag"], "g002-s")
            self.assertEqual(row["source_medium"], "gestor-x-s")

    def test_missing_medium_with_mixed_operations_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            plan = self.pair(
                td,
                [["2026-09-10", "pl_digital-trust_creditoparaveiculo_br", "g002-s", "c1", "x", 1]],
                [
                    ["2026-09-10", "pl_digital-trust_eggbev_us", "g006-d", "c2", "x", 2],
                    ["2026-09-10", "pl_digital-trust_eggbev_us", "g006-s", "c3", "x", 3],
                    ["2026-09-10", "pl_digital-trust_eggbev_us", "-", "c4", "x", 4],
                ],
            )
            self.assertEqual(plan["blockers"][0]["type"], "ambiguous_missing_manager_operation")

    def test_run_spend_step_uses_exact_revenue_date_and_validates_state(self):
        with tempfile.TemporaryDirectory() as td:
            state_path = pathlib.Path(td) / "spend-state.json"
            state_path.write_text(json.dumps({"last_status": "waiting", "last_until": "2026-09-09"}))
            def complete(*_args, **_kwargs):
                state_path.write_text(json.dumps({"last_status": "ok", "last_until": "2026-09-10"}))
                return type("Run", (), {"returncode": 0, "stdout": json.dumps({"pass": True, "until": "2026-09-10"}) + "\n", "stderr": ""})()
            with patch("finance_gam_revenue_sync.subprocess.run", side_effect=complete) as run:
                result = run_spend_step("2026-09-10", state_path=state_path)
            self.assertTrue(result["pass"])
            self.assertEqual(result["state"]["last_until"], "2026-09-10")
            self.assertIn("--pipeline-date", run.call_args.args[0])
            self.assertIn("2026-09-10", run.call_args.args[0])

    def test_run_sms_step_uses_exact_revenue_date_and_validates_state(self):
        with tempfile.TemporaryDirectory() as td:
            state_path = pathlib.Path(td) / "sms-state.json"
            state_path.write_text(json.dumps({"version": 1, "days": {}}))
            def complete(*_args, **_kwargs):
                state_path.write_text(json.dumps({"last_success_date": "2026-10-01", "days": {"2026-10-01": {"source_bundle_sha256": "a" * 64, "audit_id": 17}}}))
                return type("Run", (), {"returncode": 0, "stdout": json.dumps({"status": "SYNC_OK"}) + "\n", "stderr": ""})()
            with patch("finance_gam_revenue_sync.subprocess.run", side_effect=complete) as run:
                result = run_sms_step("2026-10-01", state_path=state_path)
            self.assertTrue(result["pass"])
            self.assertEqual(result["state"]["last_success_date"], "2026-10-01")
            self.assertIn("--dash-only", run.call_args.args[0])
            self.assertIn("2026-10-01", run.call_args.args[0])

    def test_approved_country_override_changes_country_and_vertical_together(self):
        with tempfile.TemporaryDirectory() as td:
            rules = deepcopy(load_rules())
            rules['authority'].pop('cephyric_us_cc_en_mgs', None); rules['authority'].pop('newsoun_financiamentoautoadx_br_car', None)
            rules['authority'].pop('autocreditadx_us_car_en', None)
            rules['authority'].pop('zytiva_finanzas_es', None)
            rules['authority'].pop('shein_sites_us', None)
            rules['authority'].pop('growpowerhub_us_shein_en', None)
            rules['authority'].pop('growpowerhub_de_mgs', None)
            plan = self.pair(
                td,
                [["2026-09-10", "pl_digital-trust_gamezonead_mx", "g002-s", "c1", "x", 1]],
                [["2026-09-10", "pl_digital-trust_eggbev_us", "g006-d", "c2", "x", 2]],
                rules,
            )
            self.assertEqual(plan["blockers"], [])
            entry = next(x for x in plan["entries"] if x["site"] == "GameZoneAd")
            self.assertEqual(entry["source_vertical"], "br-game-br")
            self.assertEqual(entry["country"], "BR")
            self.assertEqual(entry["source_manager_tag"], "g002-s")


if __name__ == "__main__":
    unittest.main()
