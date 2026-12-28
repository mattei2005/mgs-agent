import ast,json
from pathlib import Path
R=Path(__file__).parent
t=ast.parse((R/'full_review.py').read_text());fn=next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='expected_status_cells');ns={};exec(compile(ast.Module(body=[fn],type_ignores=[]),'review-fixtures','exec'),ns);f=ns['expected_status_cells']
ids=['p1','a1','p2','a2'];cells=[['P1','10'],['A1','20'],['P2','30'],['A2','40']];groups=[[x] for x in cells];rows={i:{'campaign_status':'PAUSED' if i.startswith('p') else 'ACTIVE'} for i in ids};rule={'blocks':[{'status':'ACTIVE'},{'status':'PAUSED'}]};out=[]
def ok(name,condition):assert condition,name;out.append({'fixture':name,'passed':True})
ordered=f(groups,ids,rows,rule);ok('mixed_status_stable_partition',ordered==[cells[1],cells[3],cells[0],cells[2]])
ok('no_rule_preserves_original',f(groups,ids,rows,None)==cells)
ok('unchanged_status_order_not_repartitioned',f([[cells[1]],[cells[3]]],['a1','a2'],rows,rule)==[cells[1],cells[3]])
ok('wrong_order_rejected_by_exact_comparison',ordered!=cells)
mutated=[list(x) for x in ordered];mutated[0][1]='99';ok('changed_cell_rejected_by_exact_comparison',mutated!=ordered)
try:f(groups,['p1','a1','p2','a1'],rows,rule);rejected=False
except AssertionError:rejected=True
ok('duplicate_id_rejected',rejected)
try:f(groups,ids,rows,{'blocks':[{'status':'ACTIVE'}]});rejected=False
except AssertionError:rejected=True
ok('missing_status_rejected',rejected)
r={'status':'PASS','tests_run':len(out),'fixtures':out};(R/'content-review-test-results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
