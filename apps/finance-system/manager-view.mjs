import {periodInfo} from './periods.mjs';
import fs from 'node:fs/promises';
const layouts=JSON.parse(await fs.readFile(new URL('./manager-layouts.json',import.meta.url),'utf8')).managers;
// Public identity is Ícaro; immutable calculation namespace remains george.
export const managerKeys=Object.freeze(Object.keys(layouts));
export const validManager=key=>typeof key==='string'&&Object.hasOwn(layouts,key);
export function managerDefinition(key){if(!validManager(key))throw Object.assign(Error('Gestor não autorizado'),{status:403});return layouts[key];}
export const managerBook=key=>managerDefinition(key).book;

const currencies=new Set(['CAD','USD','GBP','BRL','EUR']);
const normalize=value=>String(value||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]/g,'');
const aliases=new Map([
 ['openzedus','Openzed'],
 ['wantabranduscces','Wantabrand US-CC-ES + Wantabrand BR-CAR-BR'],
 ['wantabranduscceswantabrandbrcarbr','Wantabrand US-CC-ES + Wantabrand BR-CAR-BR'],
]);
const canonicalSite=value=>{const clean=String(value||'').trim().replace(/:\s*$/,'');return aliases.get(normalize(clean))||clean;};
const displaySite=value=>value==='Wantabrand US-CC-ES + Wantabrand BR-CAR-BR'?'Wantabrand':value;
const number=value=>{const n=Number(value);return Number.isFinite(n)?n:0;};
const decimal=value=>Math.abs(value)<1e-12?'0':String(value);
const countryOf=label=>{const value=String(label).split(' · ').at(-1);return /^[A-Z]{2}$/.test(value||'')?value:null;};
const metricOf=label=>{const value=String(label).toUpperCase();if(value.includes('ROI · GROSS'))return 'roi_gross';if(value.includes('ROI · NET'))return 'roi_net';if(value.includes('DESPESA DIRETA SMS'))return 'direct_expense';if(value.includes('LUCRO LIQUIDO'))return 'profit';if(value.includes('DESPESAS'))return 'expenses';if(value.startsWith('GASTOS ·')||value.includes(' · GASTOS ·'))return 'spend';if(value.includes('INVALIDO'))return 'invalid';if(value.includes('IMPOSTO'))return 'tax';if(value.includes('RECEITA NET')||value.includes(' · NET ·'))return 'net';if(value.includes('GROSS'))return 'gross';const parts=String(label).split(' · ');return currencies.has(parts.at(-2))?'origin:'+parts.at(-2):null;};
const legacyValue=(block,date,metric,country='TOTAL')=>{const row=block.rows.find(item=>item.date===date);if(!row)return 0;const index=block.columns.findIndex(label=>metricOf(label)===metric&&(country==='TOTAL'?String(label).endsWith(' · TOTAL'):countryOf(label)===country));return index<0?0:number(row.values[index]);};
const legacyCurrencies=(block,country)=>new Set(block.columns.filter(label=>countryOf(label)===country&&String(metricOf(label)||'').startsWith('origin:')).map(label=>metricOf(label).slice(7)));
const roiGross=(gross,spend)=>spend?gross/Math.abs(spend)-1:'';
const roiNet=(net,tax,spend)=>{if(!spend)return '';const cost=Math.abs(spend)+Math.abs(tax);return cost?net/cost-1:'';};

function legacyBlocks(s,definition,period){
 const book=definition.book,p=periodInfo(period),value=cell=>s.result.results[`${book}|Agosto 2026|${cell}`]?.actual??'';
 return definition.blocks.map(block=>{
  const labels=block.columns.map(c=>book==='isliago'&&block.label==='WavesBee'&&['2026-08','2026-09'].includes(period)?c.label.replace(' · GBP · ',' · CAD · '):c.label);
  const rows=[];for(let day=1;day<=p.days;day++){const row=block.row+1+day;rows.push({date:period+'-'+String(day).padStart(2,'0'),values:block.columns.map(c=>value(c.col+row))});}
  return {label:block.label,columns:labels,monthly_values:block.columns.map(c=>value(c.col+(block.row+33))),rows};
 });
}

function currentBlocks(s,definition,period,legacy,summaries){
 const p=periodInfo(period),book=definition.book,cutoff=s.result.domain.realized?.cutoff_date||null,elapsed=cutoff?Number(cutoff.slice(-2)):0,directValue=f=>f.direct_expense!==undefined?number(f.direct_expense):f.cost_amount!==undefined?number(f.profit):0,isDirect=f=>f.direct_expense!==undefined||f.cost_amount!==undefined;
 const facts=(s.result.domain.facts||[]).filter(f=>f.manager===book&&f.native_addition&&(f.date.startsWith(period+'-')||f.monthly_closing&&f.date===period));
 const costs=(s.result.domain.native_manager_spend||[]).filter(row=>row.manager===book&&row.date.startsWith(period+'-'));
 const additions=new Map((s.additions||[]).filter(row=>row?.id).map(row=>[row.id,row]));
 const legacyBySite=new Map(legacy.map(block=>[canonicalSite(block.label),block]));
 const ordered=legacy.map(block=>canonicalSite(block.label));
 for(const site of [...new Set([...facts.map(f=>f.site),...costs.map(row=>row.site)])].sort((a,b)=>a.localeCompare(b,'pt-BR')))if(!ordered.includes(site))ordered.push(site);
 const summaryBySite=new Map(summaries.filter(row=>row.row<12).map(row=>[canonicalSite(row.label),row]));
 return ordered.map(site=>{
  const base=legacyBySite.get(site),siteFacts=facts.filter(f=>f.site===site),siteCosts=costs.filter(row=>row.site===site),actualCountries=[...new Set(siteFacts.map(f=>f.country))].sort();
  const baseCountries=base?[...new Set(base.columns.map(countryOf).filter(Boolean))]:[];
  const remap=actualCountries.length===1&&baseCountries.length===1&&actualCountries[0]!==baseCountries[0]?new Map([[actualCountries[0],baseCountries[0]]]):new Map();
  const countriesList=[...new Set(remap.size?actualCountries:[...baseCountries,...actualCountries])].sort();
  if(!countriesList.length)countriesList.push('US');
  const rawCurrencies=new Map(countriesList.map(country=>[country,new Set()]));
  for(const country of countriesList){const legacyCountry=remap.get(country)||country;if(base)for(const currency of legacyCurrencies(base,legacyCountry))rawCurrencies.get(country).add(currency);}
  for(const fact of siteFacts){const addition=additions.get(fact.id);for(const c of fact.gross_origins?Object.keys(fact.gross_origins):addition?[addition.currency]:[])if(currencies.has(c)){if(!rawCurrencies.has(fact.country))rawCurrencies.set(fact.country,new Set());rawCurrencies.get(fact.country).add(c);}}
  if(s.result.domain.legacy_gross_origins)for(const country of countriesList){rawCurrencies.get(country).add('CAD');rawCurrencies.get(country).add('USD');}
  const days=[];
  for(let day=1;day<=p.days;day++){
   const date=period+'-'+String(day).padStart(2,'0'),complete=!!cutoff&&date<=cutoff,countryRows={};
   for(const country of countriesList){
    if(!complete){countryRows[country]={blank:true,raw:{}};continue;}
    const rows=siteFacts.filter(f=>f.date===date&&f.country===country),legacyCountry=remap.get(country)||country,raw={};
    for(const currency of rawCurrencies.get(country)||[]){const old=s.result.domain.legacy_gross_origins?s.result.domain.legacy_gross_origins.filter(r=>r.manager===book&&canonicalSite(r.site)===site&&r.country===legacyCountry&&r.date===date&&r.currency===currency).reduce((sum,r)=>sum+number(r.gross),0):base?legacyValue(base,date,'origin:'+currency,legacyCountry):0;const added=rows.reduce((sum,f)=>{const addition=additions.get(f.id);return sum+(f.gross_origins?number(f.gross_origins[currency]):addition?.currency===currency?number(addition.gross):0);},0);raw[currency]=old+added;}
    const gross=(base?legacyValue(base,date,'gross',legacyCountry):0)+rows.reduce((sum,f)=>sum+number(f.gross),0),invalid=(base?legacyValue(base,date,'invalid',legacyCountry):0)+rows.reduce((sum,f)=>sum+number(f.invalid),0),net=(base?legacyValue(base,date,'net',legacyCountry):0)+rows.reduce((sum,f)=>sum+number(f.net),0),tax=(base?legacyValue(base,date,'tax',legacyCountry):0)+rows.reduce((sum,f)=>sum+number(f.tax),0),factSpend=rows.filter(f=>!isDirect(f)).reduce((sum,f)=>sum+number(f.spend),0),directExpense=rows.reduce((sum,f)=>sum+directValue(f),0),oldSpend=base?legacyValue(base,date,'spend',legacyCountry):0,oldProfit=base?legacyValue(base,date,'profit',legacyCountry):0;
    let spend=oldSpend+factSpend,profit=oldProfit+rows.reduce((sum,f)=>sum+number(f.profit),0);
    if(countriesList.length===1){const nativeCost=siteCosts.filter(row=>row.date===date).reduce((sum,row)=>sum+number(row.profit),0);spend+=nativeCost;profit+=nativeCost;}
    countryRows[country]={raw,gross,invalid,net,tax,spend,directExpense,profit};
   }
   const expense=complete&&base?legacyValue(base,date,'expenses'):0,extraSpend=complete&&countriesList.length>1?siteCosts.filter(row=>row.date===date).reduce((sum,row)=>sum+number(row.profit),0):0;
   days.push({date,complete,countries:countryRows,expense,extraSpend});
  }
  const closing=siteFacts.filter(f=>f.monthly_closing);
  const monthlyProfit=()=>closing.reduce((sum,f)=>sum+number(f.profit),0)+days.reduce((sum,day)=>sum+(day.complete?Object.values(day.countries).reduce((subtotal,row)=>subtotal+row.profit,0)+day.expense+day.extraSpend:0),0);
  const summary=summaryBySite.get(site),sourceSummaryDelta=summary?monthlyProfit()-number(summary.profit):0;
  const legacyTotal=!!base?.columns.some(label=>String(label).endsWith(' · TOTAL')),hasTotal=countriesList.length>1||legacyTotal||days.some(day=>Math.abs(day.expense)>1e-12||Math.abs(day.extraSpend)>1e-12);
  const columns=[];
  for(const country of countriesList){for(const currency of rawCurrencies.get(country)||[])columns.push(`${displaySite(site)} · ${currency} · ${country}`);columns.push(`${displaySite(site)} · GROSS · ${country}`,`Invalido · ${country}`,`${displaySite(site)} · NET · ${country}`,`Imposto · ${country}`,`Gastos · ${country}`,`Despesa direta SMS · ${country}`,`LUCRO LIQUIDO · ${country}`,`ROI · GROSS · ${country}`,`ROI · NET · ${country}`);}
  if(hasTotal)columns.push('Receita NET · TOTAL','Imposto · TOTAL','Despesas · TOTAL','Invalido · TOTAL','Gastos · TOTAL','Despesa direta SMS · TOTAL','LUCRO LIQUIDO · TOTAL','ROI · GROSS · TOTAL','ROI · NET · TOTAL');
  const valuesFor=day=>{if(!day.complete)return columns.map(()=> '');const values=[];let total={gross:0,invalid:0,net:0,tax:0,spend:day.extraSpend,directExpense:0,profit:day.extraSpend+day.expense};for(const country of countriesList){const row=day.countries[country],grossRoi=roiGross(row.gross,row.spend),netRoi=roiNet(row.net,row.tax,row.spend);for(const currency of rawCurrencies.get(country)||[])values.push(decimal(row.raw[currency]||0));values.push(decimal(row.gross),decimal(row.invalid),decimal(row.net),decimal(row.tax),decimal(row.spend),row.directExpense?decimal(row.directExpense):'',decimal(row.profit),grossRoi===''?'':decimal(grossRoi),netRoi===''?'':decimal(netRoi));for(const key of ['gross','invalid','net','tax','spend','directExpense','profit'])total[key]+=row[key];}if(hasTotal)values.push(decimal(total.net),decimal(total.tax),decimal(day.expense),decimal(total.invalid),decimal(total.spend),total.directExpense?decimal(total.directExpense):'',decimal(total.profit),roiGross(total.gross,total.spend)===''?'':decimal(roiGross(total.gross,total.spend)),roiNet(total.net,total.tax,total.spend)===''?'':decimal(roiNet(total.net,total.tax,total.spend)));return values;};
  const rows=days.map(day=>({date:day.date,values:valuesFor(day)}));
  const monthly_values=columns.map((label,index)=>{const metric=metricOf(label);if(metric==='roi_gross'||metric==='roi_net'){const group=countryOf(label),aggregate={gross:0,net:0,tax:0,spend:0};for(const day of days.filter(day=>day.complete)){if(group){const row=day.countries[group];if(row)for(const key of Object.keys(aggregate))aggregate[key]+=row[key];}else{aggregate.spend+=day.extraSpend;for(const row of Object.values(day.countries))for(const key of Object.keys(aggregate))aggregate[key]+=row[key];}}const roi=metric==='roi_gross'?roiGross(aggregate.gross,aggregate.spend):roiNet(aggregate.net,aggregate.tax,aggregate.spend);return roi===''?'':decimal(roi);}const completed=rows.filter(row=>row.date<=cutoff).map(row=>row.values[index]).filter(value=>value!=='');return completed.length?decimal(completed.reduce((sum,value)=>sum+number(value),0)):'';});
  if(closing.length){const values=columns.map(label=>{const metric=metricOf(label),c=countryOf(label),ff=closing.filter(f=>!c||f.country===c);if(metric==='roi_gross'||metric==='roi_net'||metric==='expenses')return '';if(metric==='direct_expense')return decimal(ff.reduce((v,f)=>v+directValue(f),0));if(metric==='spend')return decimal(ff.filter(f=>!isDirect(f)).reduce((v,f)=>v+number(f.spend),0));if(metric?.startsWith('origin:'))return decimal(ff.reduce((v,f)=>v+number(f.gross_origins?.[metric.slice(7)]),0));return metric?decimal(ff.reduce((v,f)=>v+number(f[metric]),0)):'';});for(let i=0;i<columns.length;i++)if(values[i]!==''&&!String(metricOf(columns[i])).startsWith('roi_'))monthly_values[i]=decimal(number(monthly_values[i])+number(values[i]));}
  return {label:displaySite(site),site,columns,monthly_values,rows,current_period:true,monthly_closing_adjustments:closing,source_summary_delta:sourceSummaryDelta};
 });
}

const optionalNumber=value=>value===null||value===undefined||String(value).trim()===''||!Number.isFinite(Number(value))?null:Number(value),cardDecimal=value=>decimal(Number(value.toFixed(12))),ceilCent=value=>Math.ceil((value-1e-9)*100)/100;
function managerRemunerationSummary(payroll,current,rateFx,period){
 if(!payroll||rateFx===null||rateFx<=0)return null;
 const floor=Math.abs(optionalNumber(payroll.floor_brl)??3000),lowRate=.07,highRate=.10,highThreshold=period.id>='2026-11'?17000*rateFx:100000,resultBrl=optionalNumber(current.result.brl),dueBrl=Math.abs(optionalNumber(payroll.brl)??0),dueUsd=Math.abs(optionalNumber(payroll.usd)??0),rate=optionalNumber(current.commission.rate),floorSwitch=ceilCent((floor+.005)/lowRate),remainingFloor=resultBrl===null?null:Math.max(0,floorSwitch-resultBrl),remainingHigh=resultBrl===null?null:Math.max(0,highThreshold-resultBrl);
 const exception=payroll.commission_exception;const status=payroll.activity==='INATIVO'?'inactive':floor===0?'commission_only':exception?'exception10':rate===highRate?'commission10':dueBrl>floor?'commission7':'floor';
 return {status,due:{brl:cardDecimal(dueBrl),usd:cardDecimal(dueUsd)},floor:{brl:cardDecimal(floor),usd:cardDecimal(floor/rateFx)},current_result_brl:resultBrl===null?'':cardDecimal(resultBrl),calculated_commission:current.commission,floor_switch_result_brl:cardDecimal(floorSwitch),remaining_to_floor_switch_brl:remainingFloor===null?'':cardDecimal(remainingFloor),high_threshold_brl:cardDecimal(highThreshold),remaining_to_high_threshold_brl:remainingHigh===null?'':cardDecimal(remainingHigh),payroll_rule:payroll.payroll_rule||'monthly-v1',...(period.id>='2026-11'?{high_threshold_usd:'17000',remaining_to_high_threshold_usd:cardDecimal(Math.max(0,17000-Number(current.result.usd))),threshold_currency:'USD',threshold_authority:'1576973117417586710'}:{}),...(exception?{exception}:{})};
}
export function managerCardSummary(total,fx,period,realized={},payroll=null){
 const result=optionalNumber(total?.profit),rateFx=optionalNumber(fx),rawElapsed=optionalNumber(realized.elapsed_days),cutoff=typeof realized.cutoff_date==='string'?realized.cutoff_date:null,cutoffDay=cutoff&&cutoff.startsWith(period.id+'-')?Number(cutoff.slice(-2)):0,elapsed=Math.min(period.days,Math.max(0,Math.trunc(rawElapsed??cutoffDay)));
 const amount=usd=>usd===null?{usd:'',brl:''}:{usd:cardDecimal(usd),brl:rateFx===null||rateFx<=0?'':cardDecimal(usd*rateFx)},estimated=result===null||!elapsed?null:result*period.days/elapsed,currentRate=result===null||rateFx===null||rateFx<=0?null:(period.id>='2026-11'?result>=17000:result*rateFx>=100000)?.10:.07,current={result:amount(result),commission:{rate:currentRate===null?'':cardDecimal(currentRate),...amount(currentRate===null||result===null?null:result*currentRate)}};
 const remuneration=managerRemunerationSummary(payroll,current,rateFx,period);
 return {cutoff_date:cutoff,elapsed_days:elapsed,month_days:period.days,current,estimated:{result:amount(estimated),commission7:amount(estimated===null?null:estimated*.07),commission10:amount(estimated===null?null:estimated*.10)},...(remuneration?{remuneration}:{})};
}

export function managerView(s,source,period,key='nicolas',context={}){
 const definition=managerDefinition(key),book=definition.book,p=periodInfo(period);
 if(definition.effective_from&&period<definition.effective_from)throw Object.assign(Error('Gestor ainda não cadastrado nesta competência'),{status:404});
 const legacy=legacyBlocks(s,definition,period);
 const sourceSummaries=s.result.domain.managers.filter(x=>x.manager===book).map(({label,row,invalid,profit,commission7,commission10})=>({label,row,invalid,profit,commission7,commission10}));
 const mergeNative=period>='2026-09'||(period==='2026-08'&&s.id==='workspace-2026-08'&&(s.additions||[]).some(a=>a.kind==='reconciliation_policy'&&a.id==='august-adops-cpv16-1551324490271695064')&&(s.result.domain.facts||[]).some(f=>f.native_addition));
 const blocks=mergeNative?currentBlocks(s,definition,period,legacy,sourceSummaries):legacy;
 let summaries=sourceSummaries,summary_control=null;
 if(mergeNative){
  const monthly=(block,metric)=>{const total=block.columns.findIndex(label=>metricOf(label)===metric&&String(label).endsWith(' · TOTAL'));if(total>=0)return number(block.monthly_values[total]);return block.columns.reduce((sum,label,index)=>sum+(metricOf(label)===metric?number(block.monthly_values[index]):0),0);};
  const bySite=new Map(sourceSummaries.filter(row=>row.row<12).map(row=>[canonicalSite(row.label),row]));
  const sites=blocks.map(block=>{const source=bySite.get(block.site)||bySite.get(canonicalSite(block.label)),profit=monthly(block,'profit'),invalid=monthly(block,'invalid');return {label:block.label,row:source?.row||0,invalid:decimal(invalid),profit:decimal(profit),commission7:decimal(profit*.07),commission10:decimal(profit*.10)};});
  const profit=sites.reduce((sum,row)=>sum+number(row.profit),0),invalid=sites.reduce((sum,row)=>sum+number(row.invalid),0),sourceTotal=sourceSummaries.find(row=>row.row===12),projection=sourceSummaries.find(row=>row.row===14),delta=sourceTotal?profit-number(sourceTotal.profit):0;
  if(Math.abs(delta)>1e-6)throw Error('Manager current block total mismatch: '+definition.display_name);
  const total={label:sourceTotal?.label||'Total',row:12,invalid:decimal(invalid),profit:decimal(profit),commission7:decimal(profit*.07),commission10:decimal(profit*.10)};
  summaries=[...sites,total,...(projection?[projection]:[])];summary_control={source_total:sourceTotal?.profit??'',display_total:total.profit,delta:decimal(delta),sites:sites.length,pass:true};
 }
 const remuneration=s.result.domain.expenses.filter(x=>x.category==='personnel'&&x.manager===book).map(({id,label,brl,usd,status,checked_on,mode,activity,payroll_rule,floor_brl,commission_base_brl,commission_rate,commission_exception})=>({id,label:key==='icaro'?label.replace(/george/ig,'Ícaro'):label,brl,usd,status,checked_on,mode,activity,payroll_rule,floor_brl,commission_base_brl,commission_rate,...(commission_exception?{commission_exception}:{})})),fx=s.result.results['principal|Agosto 2026|F1']?.actual??'',card_summary=managerCardSummary(summaries.find(row=>row.row===12),fx,p,s.result.domain.realized,remuneration.find(row=>row.mode==='COMMISSION_FLOOR'));
 const directCosts=(s.additions||[]).filter(a=>a.kind==='direct_monthly_cost'&&a.period===period&&a.manager===book),smsExpense=(s.additions||[]).find(a=>a.kind==='expense'&&(a.target||a.id)==='company|121'&&a.reclassification==='direct_monthly_cost'),archivedSms=s.result.domain.expenses.find(e=>e.id==='company|121'),payable=remuneration.find(row=>row.mode==='COMMISSION_FLOOR'),afterBrl=Math.abs(optionalNumber(payable?.brl)??0),deltaBrl=optionalNumber(context.sms_due_delta?.[book]),beforeBrl=deltaBrl===null?null:afterBrl-deltaBrl,direct_cost_note=directCosts.length?{kind:'sms_direct_cost',period,site:directCosts.every(a=>a.site===directCosts[0].site)?directCosts[0].site:'Múltiplos sites',cost_brl:directCosts.reduce((sum,a)=>sum+Number(a.amount),0).toFixed(2),purchase_brl:smsExpense?.currency==='BRL'?String(smsExpense.amount):String(Math.abs(Number(archivedSms?.archived_brl??0)).toFixed(2)),recognized_total_brl:String(smsExpense?.recognized_brl??''),commission_before_brl:beforeBrl===null?'':cardDecimal(beforeBrl),commission_delta_brl:deltaBrl===null?'':cardDecimal(deltaBrl),commission_after_brl:cardDecimal(afterBrl),authority:String(context.sms_authority??smsExpense?.authority??directCosts[0].authority??'')}:null;
 return {manager:key,display_name:definition.display_name,pilot:false,read_only:true,source:'dash',period:p,fx,revision:s.revision,summaries,remuneration,blocks,card_summary,...(direct_cost_note?{direct_cost_note}:{}),...(summary_control?{summary_control}:{})};
}
