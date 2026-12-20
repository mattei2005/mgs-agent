"""Explicit TEST-only cases for policy authorized by 1546380179654451281."""
import unittest
from decimal import Decimal as D
from expenses import apply_payroll_policy

class PayrollPolicyTests(unittest.TestCase):
 def rows(self):
  return [dict(id='personnel|148',category='personnel',manager='joe',mode='COMMISSION_FLOOR',usd=D('-1'),brl=D('-5')),dict(id='personnel|159',category='personnel',manager=None,mode='BRL',usd=D('-600'),brl=D('-3000'))]
 def calculate(self,profit,activity='ATIVO'):
  rows=self.rows();changes=[dict(kind='expense',id='personnel|148',payroll_rule='monthly-v1',activity=activity)]
  return apply_payroll_policy(rows,changes,[dict(manager='joe',row=12,profit=D(profit)/5)],D(5))[0]
 def test_threshold_inclusive_and_floor(self):
  for profit,expected in [('0','3000'),('-100','3000'),('42857.15','3000.00'),('60000','4200'),('99999.99','7000.00'),('100000','10000'),('100000.01','10000.00'),('120000','12000')]:
   with self.subTest(profit=profit):self.assertEqual(self.calculate(profit)['brl'],-D(expected))
 def test_inactive_zero(self):self.assertEqual(self.calculate('120000','INATIVO')['usd'],0)
 def test_fixed_and_manager_separate(self):
  rows=self.rows();changes=[dict(kind='expense',id=x['id'],payroll_rule='monthly-v1',activity='ATIVO') for x in rows]
  out=apply_payroll_policy(rows,changes,[dict(manager='joe',row=12,profit=0)],D(5))
  self.assertEqual([x['brl'] for x in out],[-D(3000),-D(3000)])
 def test_baseline_no_policy_unchanged(self):
  rows=self.rows();self.assertEqual(apply_payroll_policy(rows,[],[],D(5)),rows)
 def test_inactive_fixed_and_archived(self):
  for field in ['activity','archived']:
   rows=self.rows();changes=[dict(kind='expense',id='personnel|159',payroll_rule='monthly-v1',activity='INATIVO' if field=='activity' else 'ATIVO')]
   if field=='archived':rows[1]['archived']=True
   self.assertEqual(apply_payroll_policy(rows,changes,[],D(5))[1]['brl'],0)
 def test_active_manager_missing_mapping_fails_closed(self):
  with self.assertRaises(ValueError):apply_payroll_policy(self.rows(),[dict(kind='expense',id='personnel|148',payroll_rule='monthly-v1',activity='ATIVO')],[],D(5))


 def exception(self):return dict(id='joe-october-10pct-1575202919324844063',authority='1575202919324844063',period='2026-10',manager='joe',rate='0.10')
 def exceptional(self,profit,period='2026-10',activity='ATIVO'):
  rows=self.rows();changes=[dict(kind='expense',id='personnel|148',payroll_rule='monthly-v1',activity=activity,commission_exception=self.exception())]
  return apply_payroll_policy(rows,changes,[dict(manager='joe',row=12,profit=D(profit)/5)],D(5),period=period)[0]
 def test_exception_joe_october_company_cost_once(self):
  r=self.exceptional('98787.11');self.assertEqual(r['brl'],D('-9878.71'));self.assertEqual(r['commission_exception']['normal_brl'],D('6915.10'));self.assertEqual(r['commission_exception']['complement_brl'],D('2963.61'));self.assertEqual(r['commission_base_brl'],D('98787.11'));self.assertEqual(r['commission_rate'],D('.10'))
 def test_exception_preserves_floor_high_band_and_inactive(self):
  self.assertEqual(self.exceptional('1000')['brl'],D('-3000'));self.assertEqual(self.exceptional('1000')['commission_exception']['complement_brl'],0)
  self.assertEqual(self.exceptional('120000')['brl'],D('-12000'));self.assertEqual(self.exceptional('120000')['commission_exception']['complement_brl'],0)
  self.assertEqual(self.exceptional('98787.11',activity='INATIVO')['brl'],0)
 def test_exception_rejects_wrong_month_identity_rate_or_authority(self):
  for period in [None,'2026-09','2026-11','2027-10']:
   with self.subTest(period=period),self.assertRaises(ValueError):self.exceptional('98787.11',period)
  for field,bad in [('authority','other'),('manager','kelly'),('period','2026-11'),('rate','0.11'),('id','other')]:
   ex=self.exception();ex[field]=bad
   with self.subTest(field=field),self.assertRaises(ValueError):apply_payroll_policy(self.rows(),[dict(kind='expense',id='personnel|148',payroll_rule='monthly-v1',commission_exception=ex)],[dict(manager='joe',row=12,profit=100)],D(5),period='2026-10')
  rows=self.rows();rows[0]['manager']='kelly'
  with self.assertRaises(ValueError):apply_payroll_policy(rows,[dict(kind='expense',id='personnel|148',payroll_rule='monthly-v1',commission_exception=self.exception())],[dict(manager='kelly',row=12,profit=100)],D(5),period='2026-10')
 def test_exception_rejects_duplicate_and_keeps_inputs_immutable(self):
  from copy import deepcopy
  rows=self.rows();changes=[dict(kind='expense',id='personnel|148',payroll_rule='monthly-v1',commission_exception=self.exception())];original=deepcopy((rows,changes));args=(rows,changes,[dict(manager='joe',row=12,profit=D('98787.11')/5)],D(5));a=apply_payroll_policy(*args,period='2026-10');b=apply_payroll_policy(*args,period='2026-10');self.assertEqual(a,b);self.assertEqual((rows,changes),original)
  with self.assertRaises(ValueError):apply_payroll_policy(rows,changes+changes,[],D(5),period='2026-10')

 def test_usd17000_inclusive_from_november_only(self):
  from decimal import ROUND_HALF_UP
  for period in ['2026-10','2026-11','2026-12','2027-01']:
   for fx in map(D,['4','5.7519','7']):
    for profit in map(D,['-100','0','100','16999.99','17000','17000.01','25000']):
     with self.subTest(period=period,fx=fx,profit=profit):
      rate=D('.10') if (profit>=17000 if period>='2026-11' else profit*fx>=100000) else D('.07')
      expected=-max(D(3000),profit*fx*rate).quantize(D('.01'),rounding=ROUND_HALF_UP)
      rows=self.rows();cfg=[dict(kind='expense',id='personnel|148',payroll_rule='monthly-v1',activity='ATIVO')]
      out=apply_payroll_policy(rows,cfg,[dict(manager='joe',row=12,profit=profit)],fx,period=period)[0]
      self.assertEqual(out['brl'],expected);self.assertEqual(out['commission_rate'],rate)
      self.assertEqual(out['commission_base_brl'],profit*fx)
 def test_usd17000_activity_archive_and_fixed_roles_preserved(self):
  for field in ['activity','archived']:
   rows=self.rows();cfg=[dict(kind='expense',id=x['id'],payroll_rule='monthly-v1',activity='INATIVO' if field=='activity' else 'ATIVO')for x in rows]
   if field=='archived':
    for x in rows:x['archived']=True
   out=apply_payroll_policy(rows,cfg,[dict(manager='joe',row=12,profit=D('17000'))],D('5.7519'),period='2026-11')
   self.assertTrue(all(x['usd']==0 for x in out))

class IhabyCommissionOnlyTests(unittest.TestCase):
 def cfg(self):return dict(kind='expense',id='personnel|ihaby-g007',category='personnel',label='Ihaby - Gestor:',payroll_rule='monthly-v1',manager_role=True,activity='ATIVO',authorization='1584283857266675753')
 def calc(self,profit,fx='5',period='2026-12',inactive=False,archived=False):
  cfg=self.cfg();cfg['activity']='INATIVO' if inactive else 'ATIVO'
  rows=[dict(id=cfg['id'],category='personnel',manager=None,mode='EXTRA',usd=D(0),brl=D(0),archived=archived)]
  return apply_payroll_policy(rows,[cfg],[dict(manager='ihaby',row=12,profit=D(profit))],D(fx),period)[0]
 def test_boundaries_no_floor_and_fx_independence(self):
  from decimal import ROUND_HALF_UP
  for period in ['2026-12','2027-01']:
   for fx in ['4','5.7519','7']:
    for profit in ['-100','0','0.01','100','16999.99','17000','17000.01']:
     with self.subTest(period=period,fx=fx,profit=profit):
      p=D(profit);rate=D('.10') if p>=17000 else D('.07');row=self.calc(profit,fx,period)
      expected=-max(D(0),p*rate*D(fx)).quantize(D('.01'),rounding=ROUND_HALF_UP)
      self.assertEqual(row['brl'],expected);self.assertEqual(row['usd'],expected/D(fx));self.assertEqual(row['floor_brl'],0);self.assertEqual(row['commission_rate'],rate);self.assertEqual(row['manager'],'ihaby')
 def test_inactive_archived_and_invalid_scope(self):
  self.assertEqual(self.calc('17000',inactive=True)['brl'],0);self.assertEqual(self.calc('17000',archived=True)['brl'],0)
  with self.assertRaises(ValueError):self.calc('100',period='2026-11')
  for field,value in [('authorization','wrong'),('amount','3000'),('manager_role',False)]:
   cfg=self.cfg();cfg[field]=value
   with self.assertRaises(ValueError):apply_payroll_policy([dict(id=cfg['id'],category='personnel',manager=None)],[cfg],[dict(manager='ihaby',row=12,profit=100)],D(5),'2026-12')

if __name__=='__main__':unittest.main()
