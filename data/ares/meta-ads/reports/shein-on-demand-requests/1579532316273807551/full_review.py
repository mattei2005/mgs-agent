import importlib.util,json,re,hashlib
from pathlib import Path
R=Path(__file__).parent
spec=importlib.util.spec_from_file_location('current',R/'intraday.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
l=a.d.module('full_review_layout',a.H/'scripts/shein-report-layout.py')
load=a.d.load
q=a.request();checks=[]
def blocks(text,kind):
    out=[]
    for match in re.finditer(r'^\*\*'+re.escape(kind)+r'[^\n]*\n```text\n(.*?)```',text,re.M|re.S):
        lines=match[1].splitlines();out.extend([[cell.strip() for cell in line.split(' | ')] for line in lines[1:]])
    return out
def expected_status_cells(groups,ids,rows_by_id,rule):
    cells=[row for group in groups for row in group]
    assert len(cells)==len(ids)==len(set(ids))
    if rule is None:return cells
    by_id=dict(zip(ids,cells))
    ordered=[cid for block in rule['blocks'] for cid in ids if (rows_by_id[cid].get('campaign_status') or 'UNKNOWN')==block['status']]
    assert len(ordered)==len(ids) and set(ordered)==set(ids)
    return [by_id[cid] for cid in ordered]
for b in q['bindings']:
    p=R/b['account_id'];m=load(p/'model.json');parts=load(p/'report.parts.json');text=(p/'report.md').read_text()
    calls=[];original=l.status_table_parts
    def capture(title,headers,groups,*args,**kwargs):
        cells=expected_status_cells(groups,args[2],args[3],args[4])
        calls.append((title,headers,cells));return original(title,headers,groups,*args,**kwargs)
    l.status_table_parts=capture
    try:result=l.render_model(m)
    finally:l.status_table_parts=original
    assert result['text']==text and result['parts']==parts
    l.validate_report(m,text,b['thread_id']);l.validate_financial_source(m,l.policy())
    for title in ['SHEIN — principal','Histórico ROI real — 7 dias']:
        expected=next(c[2] for c in calls if c[0]==title)
        actual=blocks(text,title)
        assert actual==expected,(b['account_name'],title)
        assert len(actual)==len(m['rows'])
    assert len(result['campaign_ids'])==len(set(result['campaign_ids']))==len(m['rows'])
    assert set(result['campaign_ids'])==set(result['history_campaign_ids'])==set(load(p/'selected.json'))
    assert (p/'summary.txt').read_text()==a.summary(m,l)
    raw=load(p/'delay.json')
    if raw.get('totalMinutes')==0 and raw.get('currentFillTime') is None and raw.get('confident') is False:
        assert m['delay']['totalMinutes'] is None and 'n/d — fonte indisponível ou inválida' in text
    for row in m['rows']:
        assert [h['date'] for h in row['history']]==m['history_dates']
        assert [h['partial'] for h in row['history']]==[False]*6+[True]
        assert row['spend']==row['history'][-1]['spend'] and row['roi']==row['history'][-1]['roi']
    checks.append({'account_id':b['account_id'],'thread_id':b['thread_id'],'principal_cells':len(m['rows'])*14,'history_cells':len(m['rows'])*11,'parts':len(parts),'all_rendered_rows_and_continuations_equal':True,'summary_equal':True,'report_sha256':hashlib.sha256(text.encode()).hexdigest()})
res={'request_id':a.MID,'status':'PASS','accounts':checks,'review':'All principal and history cells, all continuations, source financial validation, exact IDs, seven dates, summary and raw delay semantics.'}
a.d.save(R/'full-content-qa.json',res)
print(json.dumps(res,ensure_ascii=False))
