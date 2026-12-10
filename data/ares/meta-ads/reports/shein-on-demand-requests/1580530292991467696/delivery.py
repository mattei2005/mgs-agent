from candidates import *
def v(vv):return fin.number(vv)
def exactlen(s):return len(s.encode('utf-16-le'))//2

def texts():
 r=runner(True); a=read('candidate-audit'); s=a['stats']; rr=a['rows']; m=read('model'); l=r.layout
 n=len(rr); dates=s['dates']; assert n==s['matches']; assert s['cutoff']==m['source_timestamps']['financial']; assert s['paused']==len(read('paused-final'))
 zone=ZoneInfo(m['account']['timezone_name']);cut=datetime.fromisoformat(s['cutoff']).astimezone(zone).strftime('%H:%M %Z'); st=datetime.fromisoformat(s['status_cutoff']).astimezone(zone).strftime('%H:%M %Z')
 assert set(x['id'] for x in rr)<={x['id'] for x in read('paused-final')}; assert len({x['number'] for x in rr})==n
 for x in rr:
  t=x['pause_at'][:10] if x['pause_at'] else None
  dr=[y for y in x['all_days'][:-1] if t is not None and y['day']<t and v(y['roi_e']) is not None]
  x['before_n']=sum(v(y['roi_e'])>25 for y in dr)
  x['before_sp']=sum((v(y['inv']) for y in dr),Decimal(0))
  x['before_roi']=fin.roi(sum((v(y['est']) for y in dr),Decimal(0)),x['before_sp'])
  x['pause_day']=t
  x['day_roi']=next((v(y['roi_e']) for y in x['all_days'][:-1] if y['day']==t),None)
  x['strong']=x['before_n']>=2 and x['before_roi'] is not None and x['before_roi']>25
  x['priority']=x['strong'] and x['day_roi'] is not None and x['day_roi']<0
 rr=sorted(rr,key=lambda x:(not x['priority'],not x['strong'],not bool(x['before_n']),-x['before_n'],-x['before_sp'],-x['above'],x['number']))
 before=[x for x in rr if x['before_n']]; strong=[x for x in rr if x['strong']]; priority=[x for x in rr if x['priority']]; negative=[x for x in before if x['day_roi'] is not None and x['day_roi']<0]; exc=[x for x in rr if not x['before_n']]; pausec=Counter(x['pause_day'] for x in rr)
 assert all(x['all_days'][-1]['roi_e'] is None for x in rr)
 title=f'**📈 Intraday focado — Yolokfx Conta 08 · G006**\n**{n} de {s["paused"]} campanhas pausadas** passaram de **25% de ROI E.** em pelo menos um dia fechado de **{daylabel(dates[0])} a {daylabel(dates[-2])}**. Hoje, {daylabel(dates[-1])}, ficou fora do filtro. Financeiro SB às **{cut}**; status Meta às **{st}**.\n\n'
 title+=f'**Antes da pausa:** {len(before)} já tinham passado de 25% em pelo menos um dia; dessas, **{len(negative)}** fecharam o dia da pausa com ROI E. negativo. {len(strong)} tiveram pelo menos dois dias acima de 25% e ROI E. acumulado pré-pausa acima de 25%. **{len(priority)}** dessas também fecharam negativas no dia da pausa — eu começaria por elas.\n\n'
 title+='**Primeiras para revisar** · ROI E. acumulado pré-pausa → dia da pausa\n'
 for x in sorted(priority,key=lambda x:(-x['before_n'],-x['before_sp'],x['number']))[:4]:
  title+=f'• **{x["number"]} — {x["product"].title()}**: {pct(x["before_roi"])} sobre {money(x["before_sp"])} → **{pct(x["day_roi"])}** em {daylabel(x["pause_day"])}.\n'
 title+=f'\nMaior volume entre as consistentes: **{max(strong,key=lambda x:x["before_sp"])["number"]}** — '
 top=max(strong,key=lambda x:x['before_sp']); title+=f'{money(top["before_sp"])} a **{pct(top["before_roi"])}** antes da pausa; {pct(top["day_roi"])} no dia. A campanha **{", ".join(x["number"] for x in exc)}** só passou de 25% no próprio dia da pausa. O total desse dia não mostra o ROI no minuto do desligamento.'
 legend='`!` = foco (consistente antes e negativo no dia); `+` = consistente antes; `†` = sem dia >25% anterior à pausa. `Pré` = ROI E. acumulado dos dias válidos estritamente anteriores à pausa; `Gasto` = investimento SB nesses dias (USD). `n/d` = sem base de cálculo. Hoje: n/d para todas as candidatas no corte. A pausa é o último desligamento confirmado na Meta; datas no fuso da conta.'
 header=f' F {"Nº":<8} {"Produto":<17}'+''.join(f'{daylabel(dt):>9}' for dt in dates[:-1])+f' {"Pausa":>5} {"Pré":>9} {"Gasto":>9}'
 lines=[]
 for x in rr:
  marker='!' if x['priority'] else '+' if x['strong'] else '†' if not x['before_n'] else ' '
  hist=''.join(f'{pct(v(y["roi_e"])):>9}' for y in x['all_days'][:-1]); pd=daylabel(x['pause_day']) if x['pause_day'] else 'n/d'
  ln=f' {marker} {x["number"]:<8} {x["product"][:17]:<17}'+hist+f' {pd:>5} {pct(x["before_roi"]):>9} {money(x["before_sp"]).removeprefix("US$ ") if x["before_roi"] is not None else "n/d":>9}'
  assert '```' not in ln and '\n' not in ln and len(ln)==len(header)
  lines.append(ln)
 assert len(lines)==len(set(lines))==n
 paging=[lines[i:i+15] for i in range(0,len(lines),15)]
 out=[title]; listed=[]
 for i, rows in enumerate(paging,1):
  cap=(f'**ROI E. por dia — as {n} campanhas**\n`!` = prioridade de revisão.\n' if i==1 else '**ROI E. por dia — continuação**\n')+f'**{i}/{len(paging)}**\n'
  part=cap+'```text\n'+header+'\n'+'\n'.join(rows)+'\n```'
  assert exactlen(part)<=2000
  listed.extend(part.split('```text\n',1)[1].removesuffix('\n```').splitlines()[1:]);out.append(part)
 assert listed==lines
 cand_summary=f'**Como ler o recorte:** ROI E. = (receita estimada SB − investimento ajustado SB) ÷ investimento ajustado SB. O corte usa o valor sem arredondar. **{s["recurring"]}** bateram o corte em dois ou mais dias fechados; **{s["single_day"]}** em um só. **{s["coverage"]["no_prior_valid_roi_e"]}** das pausadas não tiveram ROI E. calculável na janela; não são casos de ROI zero. O Intraday abaixo usa **ROI real** no histórico padrão, diferente da tabela acima.'
 out.append(cand_summary+'\n\n'+legend)
 standard=read('report.parts');report=(P/'report.md').read_text(); assert '\n\n'.join(standard)==report and l.validate_report(m,report,THREAD)==read('receipt')
 sp=d.sumfield(m['rows'],'spend',l); net=d.sumfield(m['rows'],'net_revenue',l); est=d.sumfield(m['rows'],'estimated_revenue',l); real=l.roi(net,sp); projected=l.roi(est,sp); bal=None if sp is None or net is None else net-sp
 summary=f'**Resumo financeiro — Conta 08 | 10/12 até {cut} · USD**\n{len(m["rows"])} campanhas no Intraday de hoje; todas ativas no corte Meta.\n• Gasto: **{money(sp)}**\n• Receita líquida: **{money(net)}**\n• Saldo: **{money(bal)}**\n• ROI real: **{pct(real)}**\n• ROI estimado: **{pct(projected)}**\n\nBase: Smart Bidding, dia parcial. **Nenhuma campanha foi alterada.**'
 all_text=out+standard+[summary];assert len({hashlib.sha256(y.encode()).hexdigest() for y in all_text})==len(all_text) and all(0<exactlen(x)<=2000 for x in all_text)
 d.save(P/'delivery-content.json',all_text);d.save(P/'publication-qa.json',{'account_id':AID,'thread_id':THREAD,'request_id':MID,'literal_candidate_count':n,'pre_pause_hits':len(before),'negative_on_pause':len(negative),'consistent_pre_pause':len(strong),'priorities':[x['number'] for x in priority],'parts':len(all_text),'part_hashes':[hashlib.sha256(y.encode()).hexdigest() for y in all_text],'candidate_status_counts':dict(pausec),'source_timestamps':m['source_timestamps'],'meta_writes':0})
 q=request();q['next_step']='review staged exact content then deliver in original thread';d.save(R/'request.json',q)
 print(title); print('\nResumo e páginas:');print(json.dumps([(i+1,exactlen(x),x.splitlines()[0]) for i,x in enumerate(all_text)],ensure_ascii=False));print(summary)

def deliver():
 r=runner(True);q=request(); a=read('publication-qa'); parts=read('delivery-content'); intended=[hashlib.sha256(x.encode()).hexdigest() for x in parts]
 assert q['source_message_id']==MID and a['request_id']==MID and a['thread_id']==THREAD and a['account_id']==AID and a['part_hashes']==intended and a['parts']==len(parts)
 assert r.layout.validate_report(read('model'),(P/'report.md').read_text(),THREAD)==read('receipt')
 assert parts[-1-len(read('report.parts')):-1]==read('report.parts')
 dc=d.Discord();dc.verify(r.bindings);path=f'/channels/{THREAD}/messages'; recently=None; receipts=[]
 for i,(text,sha) in enumerate(zip(parts,intended,strict=True)):
  f=P/f'focused-delivery-intent-{i}.json';nonce=str(int(hashlib.sha256(f'{MID}:{THREAD}:{i}:{sha}'.encode()).hexdigest()[:15],16)); ip=d.load(f) if f.exists() else {'status':'PREPARED','thread_id':THREAD,'sha256':sha,'nonce':nonce}
  assert [ip['thread_id'],ip['sha256'],ip['nonce']]==[THREAD,sha,nonce]
  mid=ip.get('message_id')
  if not mid and ip['status']=='IN_FLIGHT':
   recently=dc.call('GET',path+'?limit=100'); prior=[x for x in recently if x['author']['id']==d.BOT_ID and x['content']==text]
   assert len(prior)==1,'Publication outcome unresolved; no blind replay'
   mid=prior[0]['id'];ip.update(status='POST_RETURNED',message_id=mid);d.save(f,ip)
  if not mid:
   ip.update(status='IN_FLIGHT',started_at=d.now());d.save(f,ip)
   payload={'content':text,'tts':False,'nonce':nonce,'enforce_nonce':True,'allowed_mentions':{'parse':[],'users':[],'roles':[],'replied_user':False}}
   if i==0:payload['message_reference']={'message_id':MID,'channel_id':THREAD,'fail_if_not_exists':True}
   response=dc.call('POST',path,payload);mid=response['id'];ip.update(status='POST_RETURNED',message_id=mid);d.save(f,ip)
  got=dc.call('GET',path+'/'+mid)
  assert got['id']==mid and got['author']['id']==d.BOT_ID and got['channel_id']==THREAD and got['content']==text
  if i==0: assert got['message_reference']['message_id']==MID
  ip.update(status='GET_VERIFIED',verified_at=d.now());d.save(f,ip);receipts.append(mid)
 assert len(receipts)==len(set(receipts))==len(parts) and receipts==sorted(receipts,key=int)
 d.save(P/'focused-delivery-receipt.json',{'status':'COMPLETE_GET_VERIFIED','thread_id':THREAD,'request_id':MID,'message_ids':receipts,'part_hashes':intended,'confirmed_at':d.now(),'meta_writes':0})
 q['next_step']='complete';q['messages_verified']=len(receipts);d.save(R/'request.json',q); print(json.dumps({'verified':len(receipts),'report_url':'https://discord.com/channels/1185714635991679006/'+THREAD+'/'+receipts[0]},ensure_ascii=False))

if __name__=='__main__': globals()[sys.argv[1]]()
