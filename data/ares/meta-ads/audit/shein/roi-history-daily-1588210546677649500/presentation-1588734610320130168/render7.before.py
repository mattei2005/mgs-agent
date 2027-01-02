from collect7 import ROOT, DAYS, REQ, THREAD, c, F, load, save, exists, D
from collections import Counter, defaultdict
from datetime import datetime
from decimal import ROUND_HALF_UP
from hashlib import sha256
import re

Z=D(0)

def br(v,n):
 if v is None:return 'n/d'
 q=v.quantize(D(1).scaleb(-n),rounding=ROUND_HALF_UP); q=abs(q) if q==0 else q
 return f'{q:,.{n}f}'.replace(',','~').replace('.',',').replace('~','.')

def pct(v): return 'n/d' if v is None else br(v,1)+'%'
def units(s):return len(s.encode('utf-16-le'))//2

def get_pct(rows, delivered):
  spend=F.sum_metric(rows,'INVESTIMENT'); revenue=F.sum_metric(rows,'NET_REVENUE')
  return spend,revenue,F.roi(revenue,spend),('n/d' if rows or delivered else '—')

def alias(ac):
 n=ac['name'].split('-'); assert n[-1]==ac['manager_code'] and n[-2].isdigit();return n[0]+' '+n[-2]

def main():
 p=load('plan'); a=p['accounts']; start=datetime.fromisoformat(p['started']); assert p['request']==REQ and p['days']==DAYS
 sel={(x['aid'],x['id']):x for x in p['cohort']}
 daily={}; whole={}; sb=defaultdict(list); day_count=Counter(); stamps=[]; files=set()
 def sourced(name):
  data=load(name); assert datetime.fromisoformat(data['at'])>=start;files.add(name);return data
 for domain,pub in p['publishers'].items():
  d=sourced('sb_'+pub['publisherId']);stamps.append(datetime.fromisoformat(d['at']));g=defaultdict(list)
  for r in d['rows']:
   aid=str(r['CUSTOMER_ID']).removeprefix('act_'); cid=str(r['CAMPAIGN_ID'])
   assert (aid,cid) in sel and a[aid]['name'].split('-')[0].lower()+'.com'==domain and r['PUBLISHER']==pub['publisherId']
   assert r['DOMAIN'].lower() in {domain,pub['name'].lower()};g[aid].append(r)
  for aid,rows in g.items():
   for r in F.scoped_evidence(rows,aid,DAYS):
    sb[aid,str(r['CAMPAIGN_ID']),r['DATE']].append(r);day_count[r['DATE']]+=1
 assert set(day_count)<=set(DAYS)
 from itertools import batched
 for aid in a:
  s=sourced('identity_'+aid)['row']; assert s['timezone_name']==c.NY.key and s['currency']=='USD' and s['name']==a[aid]['name']
  ids=sorted(i for aa,i in sel if aa==aid)
  for n,block in enumerate(batched(ids,65)):
   for mode,target in [('daily',daily),('whole',whole)]:
    for r in sourced(f'{mode}_{aid}_{n}')['rows']:
     i=str(r['campaign_id']); assert str(r['account_id'])==aid and i in block
     if mode=='daily':
      assert r['date_start']==r['date_stop'] and r['date_start'] in DAYS;key=aid,i,r['date_start']
     else:
      assert r['date_start']==DAYS[0] and r['date_stop']==DAYS[-2];key=aid,i
     assert key not in target; target[key]=(D(r['spend']),int(r['impressions']))
 details=[]; meta_deltas={}; unknown_pairs=[]; totals=Counter(); status_stamps=[]
 allowed={'ACTIVE':'A','PAUSED':'P','ARCHIVED':'Ar','DELETED':'Ex'}
 for (aid,cid),src in sel.items():
  records=[daily.get((aid,cid,d),(Z,0)) for d in DAYS];wd=whole.get((aid,cid),(Z,0));
  delta=sum(x[0] for x in records[:-1])-wd[0]; idelta=sum(x[1] for x in records[:-1])-wd[1]
  if delta or idelta:meta_deltas[cid]=[delta,idelta]
  data=[]; sp=Z; rv=Z; incomplete=False
  for d, (msp,imp) in zip(DAYS,records,strict=True):
   fin=sb.get((aid,cid,d),[]); delivered=(msp>0 or imp>0)
   spend,rev,roi,missing=get_pct(fin,delivered)
   if spend is not None:sp+=spend
   if rev is not None:rv+=rev
   if (fin and (spend is None or rev is None)) or (not fin and delivered):
    incomplete=True; unknown_pairs.append([aid,cid,d])
   data.append({'day':d,'spend':spend,'revenue':rev,'roi':roi,'display':pct(roi) if roi is not None else missing})
  assert len(data)==len(DAYS)==8 and [x['day'] for x in data]==DAYS
  if exists('meta_'+cid):
   m=sourced('meta_'+cid);status_stamps.append(datetime.fromisoformat(m['at']));m=m['row']
   assert str(m['id'])==cid and str(m['account_id'])==aid and datetime.fromisoformat(m['created_time'])==datetime.fromisoformat(src['created'])
   s=allowed.get(m['status'],'?')
   if s=='A' and m['effective_status']!='ACTIVE':s='A*'
  else:
   sourced('unavailable_'+cid);s='?' 
  r7=None if incomplete else F.roi(rv,sp)
  totals['campaigns']+=1; totals['active']+=s in ('A','A*'); totals['paused']+=s=='P';totals['other']+=s not in ('A','A*','P'); totals['roi_missing']+=r7 is None
  totals['negative']+=r7 is not None and r7<0;totals['above20']+=r7 is not None and r7>20
  totals['active_negative']+=s in ('A','A*') and r7 is not None and r7<0
  totals['active_above20']+=s in ('A','A*') and r7 is not None and r7>20
  totals['active_unknown']+=s in ('A','A*') and r7 is None
  details.append({'aid':aid,'id':cid,'created':src['created'],'number':src['number'],'status':s,'days':data,'spend':sp,'balance':None if incomplete else rv-sp,'roi':r7,'coverage':sum(x['roi'] is not None for x in data),'incomplete':incomplete})
 assert len(details)==len(sel)==totals['campaigns'] and totals['active']+totals['paused']+totals['other']==len(sel)
 qa={'request':REQ,'totals':dict(totals),'days':DAYS,'partial_day':DAYS[-1],'daily_sb_rows':dict(day_count),'unknown_pairs':unknown_pairs,'meta_reconciliation_differences':meta_deltas,'accounts':len(a),'sb_cut':[min(stamps).isoformat(),max(stamps).isoformat()],'meta_status_cut':[min(status_stamps).isoformat(),max(status_stamps).isoformat()] if status_stamps else [],'hashes':{n:sha256((ROOT/(n+'.json')).read_bytes()).hexdigest() for n in sorted(files)}}
 save('rows',details); save('qa',qa)
 cut=lambda xs:'–'.join(dict.fromkeys(datetime.fromisoformat(t).astimezone(c.NY).strftime('%H:%M') for t in xs))
 legend='A = habilitada na Meta; A* = habilitada, sem status efetivo ACTIVE; P = pausada; Ar = arquivada; Ex = excluída; ? = não confirmado. — = sem atividade reportada; n/d = ROI sem base. D = dias com ROI calculável.'
 mid=totals['active']-totals['active_negative']-totals['active_above20']-totals['active_unknown']
 assert mid>=0
 d0,d1,last=(datetime.fromisoformat(DAYS[i]).strftime('%d/%m/%Y') for i in (0,-2,-1))
 tz=datetime.fromisoformat(qa['sb_cut'][0]).astimezone(c.NY).tzname()
 sc=cut(qa['sb_cut']); mc=cut(qa['meta_status_cut']) or 'n/d'
 msg=f"**SHEIN | ROI por campanha — {last}**\n**{d0} a {d1} fechados · {last} parcial**. Mesmas **{len(sel)} campanhas de {len(a)} contas**.\n\n**{totals['active']} habilitadas na Meta**: {totals['active_negative']} com ROI 8d negativo, {mid} de 0% a +20%, {totals['active_above20']} acima de +20% e {totals['active_unknown']} sem ROI calculável. **{totals['paused']}** pausadas; **{totals['other']}** em outro status ou sem confirmação.\n\nGasto e receita líquida em USD da Smart Bidding (corte: **{sc} {tz}**). Status Meta: {mc} {tz}. O **ROI 8d** inclui hoje parcial e usa as somas de receita e gasto.\n{legend}"
 if unknown_pairs:msg+=f" Campanhas com ROI 8d n/d: {totals['roi_missing']}. Dias por campanha com dados financeiros incompletos: {len(unknown_pairs)}."
 labels=[datetime.fromisoformat(d).strftime('%d/%m')+('*' if d==DAYS[-1] else '') for d in DAYS]
 widths=[max(7,len(label),*(len(r['days'][n]['display']) for r in details)) for n,label in enumerate(labels)]
 P=lambda cells:' '.join(f'{cell:>{w}}' for cell,w in zip(cells,widths,strict=True))
 rw=max(8,*(len(pct(r['roi'])) for r in details));sw=max(9,*(len(br(r['spend'],2))+int(r['incomplete']) for r in details))
 header=f"Criação Camp. St | {P(labels)} | {'ROI 8d':>{rw}} {'Gasto 8d':>{sw}}   D"
 delay=(sourced('delay').get('body') or {}) if exists('delay') else {}
 qa['hashes']={n:sha256((ROOT/(n+'.json')).read_bytes()).hexdigest() for n in sorted(files)};save('qa',qa)
 mins=F.number(delay.get('totalMinutes')); delay_label='n/d'
 if mins is not None and mins>=0 and delay.get('currentFillTime'):
  h,m=divmod(int(mins),60); delay_label=(f'{h}h {m:02}min' if h else f'{m}min')+(' (estimado)' if not delay.get('confident') else '')
 msg=msg.replace('Gasto e receita líquida',f'**Atraso GAM/SB no momento da consulta: {delay_label}.**\nGasto e receita líquida')
 parts=[{'key':'intro','content':msg,'ids':[]}]; rendered=[]
 managers=defaultdict(list)
 for aid,ac in a.items():managers[ac['manager_code'],ac['manager_name']].append(aid)
 for (g,name), aids in sorted(managers.items()):
  gt=f'**{g} · {name} — ROI real diário e acumulado**'; current=gt; keys=[]; seq=1
  for aid in sorted(aids,key=lambda i:alias(a[i])):
   subset=sorted((r for r in details if r['aid']==aid),key=lambda r:(datetime.fromisoformat(r['created']),int(r['number']),r['id']))
   duplicate={n for n,cnt in Counter(r['number'] for r in subset).items() if cnt>1}
   camp_width=max(5,max(len(r['number']) for r in subset)); assert camp_width==5
   def row(r):
    dt=datetime.fromisoformat(r['created']).astimezone(c.NY).strftime('%d/%m')
    spend=br(r['spend'],2)+('*' if r['incomplete'] else '')
    out=f"{dt:<7} {r['number']:<5} {r['status']:>2} | {P([x['display'] for x in r['days']])} | {pct(r['roi']):>{rw}} {spend:>{sw}} {r['coverage']:>1}/8"
    assert len(out)==len(header),(len(out),len(header))
    return out
   for r in subset: row(r)
   # If campaign numbers ever collide, ensure the tables never merge those IDs.
   assert not duplicate,(aid,duplicate)
   for pos in range(0,len(subset),14):
    page=subset[pos:pos+14]; block=f"**{alias(a[aid])}**"+(f' · parte {pos//14+1}' if len(subset)>14 else '')+'\n```text\n'+header+'\n'+'\n'.join(map(row,page))+'\n```'
    if units(current+'\n\n'+block)>1950:
     assert keys;parts.append({'key':f'{g}-{seq}','content':current,'ids':keys});current=gt+' · continuação'; keys=[]; seq+=1
    current+='\n\n'+block;keys.extend(x['id'] for x in page); rendered.extend(x['id'] for x in page)
  assert keys;parts.append({'key':f'{g}-{seq}','content':current,'ids':keys})
 parts[0]['content']+=f' {labels[-1]} = dia parcial.'
 if unknown_pairs:parts[0]['content']+=' Gasto 8d com * é só o valor disponível.'
 assert all(units(x['content'])<=1950 and x['content'].count('```')%2==0 for x in parts)
 assert Counter(rendered)==Counter(r['id'] for r in details) and sum(len(x['ids']) for x in parts)==len(sel)
 save('outbox',parts);print('QA',qa['totals'],'missing pairs',len(unknown_pairs),'Meta reconciliation differences',len(meta_deltas),'parts',len(parts),'SB',qa['sb_cut'])

if __name__=='__main__': main()
