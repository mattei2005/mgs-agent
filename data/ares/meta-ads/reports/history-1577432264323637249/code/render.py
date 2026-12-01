#!/usr/bin/env python3
import json,re
from pathlib import Path
from decimal import Decimal as D,ROUND_HALF_UP
P=Path('/root/mgs-agent/data/ares/meta-ads/reports/history-1577432264323637249')
m=json.loads((P/'model.json').read_text());top=m['top50'];status=json.loads((P/'top50-final-status.json').read_text());sm={r['id']:r for r in status['data']}
assert set(sm)=={r['campaign_id'] for r in top}
assert all(sm[r['campaign_id']]['status']==r['current_status'] and sm[r['campaign_id']]['name']==r['name'] for r in top)
def fmt(v,sign=False):
 n=D(v).quantize(D('.01'),rounding=ROUND_HALF_UP);s=f'{n:+,.2f}' if sign else f'{n:,.2f}';return s.replace(',','X').replace('.',',').replace('X','.')
def money(v,sign=False):return 'US$ '+fmt(v,sign)
def pct(v):return fmt(v)+'%'
def label(product):
 x=product.replace('FREE ','').replace(' FOR FREE','').replace(' TODAY','').replace('Free ','')
 x={'FOUR WHEELERS':'FOUR WHEELERS','JESUS APPAREL':'JESUS APPAREL','CHRISTMAS DECORATIONS':'CHRISTMAS DECOR.','CLOTHES  IMG Sh3':'CLOTHES IMG Sh3'}.get(x,x)
 assert len(x)<=18,x
 return x
parts=[]
parts.append('**📊 Histórico de 90 dias — Yolokfx Conta 02 | G006**\n**02/09 a 30/11/2026 · USD · America/New_York**\n90 dias completos; 01/12 ficou fora para não misturar um dia parcial.\n\n**Critério de melhores:** maior **saldo acumulado** no período, com desempate por ROI real. Saldo = receita líquida SB menos investimento SB já ajustado; não é lucro contábil após impostos e demais custos. O ROI é calculado pelas somas, não pela média dos dias.\n\n**Cobertura:** 410 campanhas com resultados no período, incluindo pausadas e encerradas; **274 positivas e 136 negativas**. Meta diária e agregada conciliadas; todas as combinações campanha/dia com gasto Meta têm registro SB.\n\n**Top 50, em conjunto**\n• Investimento: **'+money(m['top50_totals']['spend'])+'**\n• Receita líquida: **'+money(m['top50_totals']['revenue'])+'**\n• Saldo: **'+money(m['top50_totals']['balance'],True)+'**\n• ROI real: **'+pct(m['top50_totals']['roi'])+'**\n• Geraram **'+pct(m['top50_profit_share_percent'])+' do saldo da conta** com '+pct(m['top50_spend_share_percent'])+' do investimento.\n• Status consultado agora: **43 pausadas e 7 ativas**.\n\n⏱️ **Atraso GAM/SB atual: 1h 14min**, informado pelo publisher na consulta; não é uma medida do atraso histórico. Dados financeiros coletados em 01/12, entre 16:15 e 16:16 EST.')
for start in range(0,50,10):
 headers=['#','Camp.','Produto','Gasto','Rev. líq.','Saldo','ROI','D+']
 cells=[]
 for i,r in enumerate(top[start:start+10],start+1):
  cells.append([str(i).zfill(2),r['number']+('*' if r['current_status']=='ACTIVE' else ''),label(r['product']),fmt(r['spend']),fmt(r['revenue']),fmt(r['balance'],True),pct(r['roi']),f"{r['positive_days']}/{r['valid_days']}"])
 widths=[max(len(headers[j]),max(len(c[j]) for c in cells)) for j in range(len(headers))]
 def row(cs):return ' | '.join(c.ljust(w) if i==2 else c.rjust(w) for i,(c,w) in enumerate(zip(cs,widths)))
 text=f'**Top 50 por saldo — posições {start+1}–{start+10}**\nValores em USD · * = ativa; demais pausadas.\n```text\n'+row(headers)+'\n'+'\n'.join(row(c) for c in cells)+'\n```'
 if start==0:text+='\n**D+** = dias de saldo positivo / dias com investimento SB positivo e base financeira válida. Produtos são rótulos abreviados dos nomes das campanhas, não uma auditoria visual dos criativos.'
 parts.append(text)
last='**Leitura prática do ranking**\n• **C14** liderou em saldo: '+money(top[0]['balance'],True)+', ROI '+pct(top[0]['roi'])+' e 29/30 dias positivos; está pausada.\n• Entre as pausadas, **C108, C200, C77 e C74** combinam posição alta com consistência: respectivamente **15/16, 12/12, 24/24 e 17/17 dias positivos**. São candidatas prioritárias a revisão, não uma recomendação automática de reativação.\n• **C340 e C384**, atualmente ativas, tiveram ROI acumulado de **59,71% e 59,40%**, com 27/28 e 21/21 dias positivos. Esses números não descrevem necessariamente o desempenho recente.\n• **Maior ROI da conta: C246 — LOG SPLITTER, 85,10%**, com '+money(m['largest_roi']['spend'])+' investidos, '+money(m['largest_roi']['balance'],True)+' de saldo e 10/10 dias positivos. Ficou fora do Top 50 por saldo por ter menor volume.\n\n**Evolução do período**\n'
for month,title in [('2026-09','02–30/09'),('2026-10','Outubro'),('2026-11','Novembro')]:
 x=m['monthly'][month];last+='• **'+title+':** saldo '+money(x['balance'],True)+' · ROI '+pct(x['roi'])+'.\n'
last+='\n**Resumo financeiro — conta inteira, não só o Top 50**\n• Gasto SB ajustado: **'+money(m['totals']['spend'])+'**\n• Receita líquida SB: **'+money(m['totals']['revenue'])+'**\n• Saldo: **'+money(m['totals']['balance'],True)+'**\n• ROI real: **'+pct(m['totals']['roi'])+'**\n• ROI estimado: **'+pct(m['totals']['estimated_roi'])+'**\n\n**Ressalvas:** gasto Meta independente de '+money(m['qa']['meta_account_spend'])+'; diferença de US$ 2,78 para o investimento SB, mantida sem ajuste artificial. Em 02/09, consultas pontuais das duas fontes não retornaram métricas. Dias sem base não viram ROI zero. O histórico não prova que uma pausa foi errada nem garante recuperação. **Nenhuma campanha, budget ou automação foi alterada.**'
parts.append(last)
# Respect the actual Discord limit. Split prose only at paragraph boundaries.
final=[]
for text in parts:
 if len(text.encode('utf-16-le'))//2<=2000:final.append(text);continue
 assert '```' not in text,'table exceeds limit'
 acc=''
 for para in text.split('\n\n'):
  candidate=acc+'\n\n'+para if acc else para
  if len(candidate.encode('utf-16-le'))//2>1950:
   assert acc;final.append(acc);acc=para
  else:acc=candidate
 if acc:final.append(acc)
assert all(len(p.encode('utf-16-le'))//2<=2000 for p in final)
assert len(top)==50 and len({r['campaign_id'] for r in top})==50
(P/'report.parts.json').write_text(json.dumps(final,ensure_ascii=False,indent=2));(P/'report.txt').write_text('\n\n'.join(final)+'\n')
print('PARTS',len(final),'LENGTHS',[len(p.encode('utf-16-le'))//2 for p in final])
for i,p in enumerate(final,1):print('\n=== PART',i,'===\n'+p)
