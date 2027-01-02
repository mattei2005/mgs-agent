import importlib.util
import json
import os
import pathlib
import re
import sys
import unittest
from collections import Counter
from decimal import Decimal as D
from unittest.mock import patch

here = pathlib.Path(__file__).parent
live = pathlib.Path('/root/.hermes/profiles/ares/scripts')
original = pathlib.Path('/root/mgs-agent/data/ares/meta-ads/state/shein-roi-history-daily/2027-01-01')
assert (here / 'snapshot').is_dir() and here != original.parent
os.environ['ARES_SHEIN_ROI_RUN_DIR'] = str(here / 'snapshot')
sys.path.insert(0, os.getenv('TEST_HISTORY_RENDER_DIR', str(here / 'staged')))
import render7 as r

spec = importlib.util.spec_from_file_location('runner', live / 'shein-roi-history-daily.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

def read(root, name):
    return json.loads((root / (name + '.json')).read_text())

class Presentation(unittest.TestCase):
    def test_limits_and_status(self):
        a={'1':{'manager_code':'G001'},'2':{'manager_code':'G002'},'3':{'manager_code':'G003'}}
        matrix=[('1','A','-0.01'),('1','A*','0'),('1','A','10'),('2','A','10.00001'),('2','A','20'),('2','A','20.00001'),('2','P','-10'),('2','Ar','10'),('2','Ex','10'),('2','?','10'),('2','A',None)]
        rows=[dict(aid=aid,status=status,roi=roi,incomplete=roi is None,spend='10000000',balance=str(D(roi)*100000) if roi else None) for aid,status,roi in matrix]
        got=r.active_subtotals(rows,a)
        self.assertEqual(got['general']['negative'],dict(count=1,spend=D('10000000'),revenue=D('9999000'),balance=D('-1000')))
        self.assertEqual(got['general']['low'],dict(count=2,spend=D('20000000'),revenue=D('21000000'),balance=D('1000000')))
        self.assertEqual(got['general']['upper_mid'],dict(count=2,spend=D('20000000'),revenue=D('23000001'),balance=D('3000001')))
        self.assertEqual(got['general']['mid'],dict(count=4,spend=D('40000000'),revenue=D('44000001'),balance=D('4000001')))
        self.assertIn('−$1.000,00',r.subtotal_lines(got['by_manager']['G001']))
        self.assertEqual(r.subtotal_lines(got['by_manager']['G003']).count('$0,00'),12)

    def test_snapshot_financial_reconciliation_and_discord_layout(self):
        p=read(original,'plan'); original_rows=read(original,'rows'); original_qa=read(original,'qa'); original_parts=read(original,'outbox')
        with patch.object(r,'DAYS',p['days']):
            r.main()
        rows=r.load('rows'); qa=r.load('qa'); parts=r.load('outbox'); x=qa.pop('active_roi_subtotals_usd')
        runner.validate(p,qa,rows,parts)
        self.assertEqual(rows,original_rows)
        self.assertEqual(qa,original_qa)
        self.assertEqual([id for part in parts for id in part['ids']],[id for part in original_parts for id in part['ids']])
        def table_lines(messages):
            return [line for part in messages for block in re.findall(r'```text\n([^`]+)```',part['content']) for line in block.splitlines()[1:]]
        self.assertEqual(table_lines(parts),table_lines(original_parts))
        self.assertEqual(len(parts),len({part['key'] for part in parts}))
        self.assertLessEqual(max(r.units(part['content']) for part in parts),1950)
        self.assertEqual(parts[0]['content'].count('\n• '),5)
        self.assertIn('`01/01*`: dia parcial',parts[0]['content'])
        self.assertIn('Atraso GAM/SB: 59min',parts[0]['content'])
        active=[row for row in rows if row['status'] in ('A','A*') and row['roi'] is not None]
        self.assertEqual([x['general'][k]['count'] for k in ('negative','mid')],[39,72])
        selectors={'negative':lambda v:v<0,'low':lambda v:0<=v<=10,'upper_mid':lambda v:10<v<=20,'mid':lambda v:0<=v<=20}
        for scope,bands in [('general',x['general']),*x['by_manager'].items()]:
            self.assertEqual(set(bands),set(selectors))
            for band,got in bands.items():
                matched=[row for row in active if (scope=='general' or p['accounts'][row['aid']]['manager_code']==scope) and selectors[band](D(row['roi']))]
                spend=sum((D(row['spend']) for row in matched),D(0))
                revenue=sum((D(day['revenue']) for row in matched for day in row['days'] if day['revenue'] is not None),D(0))
                self.assertEqual((got['count'],D(got['spend']),D(got['revenue']),D(got['balance'])),(len(matched),spend,revenue,revenue-spend))
            key='intro' if scope=='general' else f'{scope}-1'
            body=next(part['content'] for part in parts if part['key']==key)
            self.assertEqual(body.count('🔴'),1)
            self.assertEqual(body.count('🔷 **ROI de 0% a +10%'),1)
            self.assertNotIn('🟠',body)
            self.assertEqual(body.count('🟡'),1)
            self.assertEqual(body.count('Subtotal 0% a +20% (soma das duas faixas)'),1)
            printed=r.subtotal_lines({b:{k:int(v) if k=='count' else D(v) for k,v in d.items()} for b,d in bands.items()})
            self.assertIn(printed,body)
        self.assertEqual(Counter(part['key'].split('-')[0] for part in parts if '🔴' in part['content']),Counter(['intro',*x['by_manager']]))
        for name in ('receipt','publish-journal','ready_to_publish'):
            self.assertEqual(read(here/'snapshot',name),read(original,name))
        print(f'Replay: {len(rows)} campanhas, {len(parts)} partes, max {max(r.units(part["content"]) for part in parts)} unidades; 7 cartões reconciliados.')

if __name__=='__main__':
    unittest.main()
