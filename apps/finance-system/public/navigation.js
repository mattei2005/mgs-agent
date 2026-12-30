/* Display-currency policy, Rodolfo1575226305702797474. Stored finance stays unchanged. */
window.MGSDisplayCurrency=(()=>{
 const modern=p=>/^\d{4}-(?:0[1-9]|1[0-2])$/.test(String(p||''))&&p>='2026-11';
 const parts=v=>{if(v===null||v===undefined||String(v).trim()==='')return null;const s=String(v).trim(),m=s.match(/^([+-]?)(\d*)(?:\.(\d*))?(?:e([+-]?\d+))?$/i);if(!m||!(m[2]||m[3])||s.length>120)return null;let scale=(m[3]||'').length-Number(m[4]||0);if(Math.abs(scale)>100)return null;let n=BigInt((m[2]||'0')+(m[3]||''))*(m[1]==='-'?-1n:1n);if(scale<0){n*=10n**BigInt(-scale);scale=0;}return {n,scale};};
 const text=(n,places)=>{const sign=n<0n?'-':'',a=n<0n?-n:n,factor=10n**BigInt(places);return sign+(a/factor).toString()+(places?'.'+(a%factor).toString().padStart(places,'0'):'');};
 const rounded=(n,d,places)=>{if(d<=0n)return null;const sign=n<0n?-1n:1n,a=(n<0n?-n:n)*10n**BigInt(places),q=a/d,r=a%d;return text(sign*(q+(r*2n>=d?1n:0n)),places);};
 const round=(v,places=2)=>{const a=parts(v);return a?rounded(a.n,10n**BigInt(a.scale),places):null;};
 const divide=(v,rate,places=18)=>{const a=parts(v),b=parts(rate);return a&&b&&b.n>0n?rounded(a.n*10n**BigInt(b.scale),b.n*10n**BigInt(a.scale),places):null;};
 const multiply=(v,rate,places=18)=>{const a=parts(v),b=parts(rate);return a&&b&&b.n>0n?rounded(a.n*b.n,10n**BigInt(a.scale+b.scale),places):null;};
 const sum=(values,places=18)=>{const xs=values.map(parts);if(xs.some(x=>!x))return null;const scale=Math.max(0,...xs.map(x=>x.scale));return rounded(xs.reduce((n,x)=>n+x.n*10n**BigInt(scale-x.scale),0n),10n**BigInt(scale),places);};
 const same=(a,b)=>{const x=parts(a),y=parts(b);return x&&y?x.n*10n**BigInt(y.scale)===y.n*10n**BigInt(x.scale):a===b;};
 const input=(v,from,fx)=>v===''?'':from==='BRL'?divide(v,fx,2):String(v??'');
 const restore=(entered,original,from,fx)=>{if(from!=='BRL')return String(entered);const displayed=input(original,from,fx);if(same(entered,displayed))return String(original);const converted=multiply(entered,fx,18);if(converted===null)throw Error('Conversão indisponível. Atualize a competência antes de editar.');return converted;};
 const money=(value,currency='USD')=>{const v=round(value,2);if(v===null)return '—';const number=Number(v);if(!Number.isFinite(number)||Math.abs(number)>1e12)return '—';return new Intl.NumberFormat('pt-BR',{style:'currency',currency,minimumFractionDigits:2,maximumFractionDigits:2}).format(number===0?0:number);};
 return {modern,parts,round,divide,multiply,sum,same,input,restore,money};
})();

/* Shared shell. Approved manager access uses isolated server-side namespaces. */
window.MGSExistingPeriod=(periods,requested,current)=>{const ids=periods.map(p=>p.id).sort();if(!ids.length)throw Error('Nenhuma competência disponível');if(ids.includes(requested))return requested;if(!current){const p=Object.fromEntries(new Intl.DateTimeFormat('en-US',{timeZone:'America/New_York',year:'numeric',month:'2-digit'}).formatToParts(new Date()).filter(x=>x.type!=='literal').map(x=>[x.type,x.value]));current=p.year+'-'+p.month;}return ids.includes(current)?current:ids.filter(x=>x<=current).at(-1)||ids[0];};
window.MGSNavigation={period(){const explicit=new URLSearchParams(location.search).get('period')||sessionStorage.getItem('financePeriod');if(explicit)return explicit;const parts=Object.fromEntries(new Intl.DateTimeFormat('en-US',{timeZone:'America/New_York',year:'numeric',month:'2-digit'}).formatToParts(new Date()).filter(x=>x.type!=='literal').map(x=>[x.type,x.value])),current=parts.year+'-'+parts.month;return current<'2026-08'?'2026-08':current>'2027-12'?'2027-12':current;},setPeriod(period){sessionStorage.setItem('financePeriod',period);const u=new URL(location.href);u.searchParams.set('period',period);history.replaceState(null,'',u);document.querySelectorAll('.sidebar a[href]').forEach(a=>{const x=new URL(a.href,location.origin);if(x.origin===location.origin){x.searchParams.set('period',period);a.href=x;}});},mount(role,selected,operations=false,user={}){
 window.MGSPreview.mount(user);
 window.MGSNotices?.mount(user);
 const esc=v=>String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const main=[['overview','Dashboard'],['movement','Relatório Diário'],['annual','Caixa Sintético']],admin=[['sites','Cadastro de Domínios'],['accounts','Contas de Anúncio'],['company','Despesas Gerais'],['personnel','Despesas Funcionários'],['rates','Câmbio e Inválidos'],['payments','Pagamentos',true],['activity','Histórico de Atividades',true],['approvals','Aprovações',true],['users','Usuários',true]],partnerViews=['company','personnel','rates','payments'];
 if(role==='owner'&&user.username==='rodolfo'||role==='partner'&&user.username==='geizian')main.push(['review','Conferência mensal']);
 const item=([key,label,op])=>`<a class="nav-item ${key===selected?'selected':''}" href="${key==='review'?'/review.html':op?'/operations':'/'}?view=${key}" ${key!=='review'&&!op&&!operations?'data-main-view="'+key+'"':''}>${esc(label)}${key==='approvals'?'<span id="approvalCount"></span>':''}</a>`;
 const sidebar=document.querySelector('.sidebar');if(!sidebar)return;
 document.body.classList.add('finance-shell');document.body.classList.toggle('manager-fullscreen',selected==='manager');
 sidebar.innerHTML='<a class="brand" href="/"><img class="official-logo" src="/mgs-logo.png?v=1546703031033405501" alt="MGS Digital Corp"></a><nav id="nav" aria-label="Navegação principal">'+(role==='manager'?'<a class="nav-item" href="/operations?view=manager">Dashboard</a>'+item(['managerAnnual','Resultado Anual',true])+item(['payments','Pagamentos',true]):main.map(item).join('')+((role==='owner'||role==='partner')?'<button id="managerToggle" aria-expanded="false" aria-controls="managerNav">☰ Gestores <span>▾</span></button><div id="managerNav" hidden><a class="nav-item" href="/operations?view=manager&manager=nicolas" target="_blank" rel="noopener noreferrer">Nicolas · G006 ↗</a><a class="nav-item" href="/operations?view=manager&manager=joe" target="_blank" rel="noopener noreferrer">Joe · G004 ↗</a><a class="nav-item" href="/operations?view=manager&manager=isliago" target="_blank" rel="noopener noreferrer">Isliago · G003 ↗</a><a class="nav-item" href="/operations?view=manager&manager=kelly" target="_blank" rel="noopener noreferrer">Kelly · G005 ↗</a><a class="nav-item" href="/operations?view=manager&manager=icaro" target="_blank" rel="noopener noreferrer">Ícaro · G001 ↗</a><a class="nav-item" href="/operations?view=manager&manager=ihaby" target="_blank" rel="noopener noreferrer">Ihaby · G007 ↗</a></div>':'')+'<div class="nav-bottom">'+admin.filter(x=>role==='owner'||partnerViews.includes(x[0])).map(item).join('')+'</div>')+'</nav><div class="shell-footer">MGS · Financeiro protegido</div><div class="sidebar-account"></div>';

 const close=document.createElement('button');close.id='sidebarClose';close.type='button';close.setAttribute('aria-label','Fechar menu');close.textContent='×';sidebar.prepend(close);close.onclick=()=>document.querySelector('#sidebarToggle')?.click();const shade=document.querySelector('#sidebarShade')||document.createElement('button');shade.id='sidebarShade';shade.type='button';shade.setAttribute('aria-label','Fechar menu lateral');if(!shade.isConnected)document.body.appendChild(shade);shade.onclick=close.onclick;
 document.querySelector('#managerToggle')?.addEventListener('click',e=>{const b=e.currentTarget,d=document.querySelector('#managerNav');d.hidden=!d.hidden;b.setAttribute('aria-expanded',String(!d.hidden));});
 document.querySelectorAll('[data-main-view]').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();navigate(a.dataset.mainView);window.MGSNavigation.select(a.dataset.mainView);if(innerWidth<=700&&!document.body.classList.contains('sidebar-collapsed'))document.querySelector('#sidebarToggle')?.click();}));
 const top=sidebar.querySelector('.sidebar-account');let menu=document.querySelector('#accountMenu');
 if(top&&!menu){menu=document.createElement('details');menu.id='accountMenu';menu.className='account-menu';menu.innerHTML='<summary><span class="account-avatar" aria-hidden="true">'+esc((user.display_name||user.username||'U').slice(0,1).toUpperCase())+'</span><span data-account-name>'+esc(user.display_name||user.username||'Minha conta')+'</span> ▾</summary><div class="account-dropdown"><a href="/operations?view=profile">Meu perfil</a><button id="forgetDevice" type="button">Sair e esquecer este dispositivo</button></div>';top.appendChild(menu);const dropdown=menu.querySelector('.account-dropdown'),logout=document.querySelector('#logout');if(logout)dropdown.insertBefore(logout,document.querySelector('#forgetDevice'));const leave=async forget=>{const buttons=[logout,document.querySelector('#forgetDevice')].filter(Boolean);buttons.forEach(b=>b.disabled=true);try{const r=await fetch('/api/auth/logout',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':user.csrf},body:JSON.stringify({forget_device:forget})});if(!r.ok)throw Error('Saída não confirmada');location.replace('/login');}catch(e){buttons.forEach(b=>b.disabled=false);const message=document.querySelector('#message');if(message)message.textContent=e.message;}};if(logout)logout.onclick=()=>leave(false);document.querySelector('#forgetDevice').onclick=()=>leave(true);document.addEventListener('click',e=>{if(!menu.contains(e.target))menu.open=false;});document.addEventListener('keydown',e=>{if(e.key==='Escape')menu.open=false;});}
 const toggle=document.querySelector('#sidebarToggle');const update=()=>{const collapsed=document.body.classList.contains('sidebar-collapsed');if(toggle){toggle.textContent=collapsed?'☰ Mostrar menu':'☰ Ocultar menu';toggle.setAttribute('aria-expanded',String(!collapsed));}sidebar.inert=collapsed;};
 if(selected==='manager'||(innerWidth<=700&&!sessionStorage.getItem('financeMenu')))document.body.classList.add('sidebar-collapsed');else document.body.classList.toggle('sidebar-collapsed',sessionStorage.getItem('financeMenu')==='hidden');
 if(toggle)toggle.onclick=()=>{document.body.classList.toggle('sidebar-collapsed');sessionStorage.setItem('financeMenu',document.body.classList.contains('sidebar-collapsed')?'hidden':'shown');update();};update();this.setPeriod(this.period());
 },select(view){document.querySelectorAll('.nav-item').forEach(a=>a.classList.toggle('selected',new URL(a.href,location.origin).searchParams.get('view')===view));}};

/* Automatic freshness: never refresh an open editor or an in-flight operation. */
/* Rodolfo1569167402279764110: a read receipt belongs to the account, not the browser. */
window.MGSNotices=(()=>{
 let user=null,started=false,loading=false,done=false,attempts=0,dialog=null;
 const get=async()=>{const r=await fetch('/api/auth/notices',{cache:'no-store',signal:AbortSignal.timeout(15000)});if(!r.ok)throw Error('Não foi possível consultar o comunicado');return r.json();};
 function render(n,readOnly){
  if(dialog?.isConnected)return;dialog=document.createElement('dialog');dialog.id='managerNotice';dialog.setAttribute('aria-labelledby','managerNoticeTitle');dialog.setAttribute('aria-describedby','managerNoticeBody');
  const title=document.createElement('h2');title.id='managerNoticeTitle';title.textContent=n.title;
  const body=document.createElement('div');body.id='managerNoticeBody';for(const text of n.paragraphs){const p=document.createElement('p');p.textContent=text;body.appendChild(p);}
  const error=document.createElement('p');error.id='managerNoticeError';error.setAttribute('role','alert');
  const button=document.createElement('button');button.id='managerNoticeAck';button.type='button';button.textContent=n.button;button.disabled=readOnly;
  if(readOnly){error.textContent='Visualização somente leitura. A ciência só pode ser registrada pelo gestor. Pressione Esc para fechar esta prévia.';dialog.addEventListener('cancel',()=>{done=true;});}
  else dialog.addEventListener('cancel',e=>e.preventDefault());
  button.onclick=async()=>{button.disabled=true;dialog.setAttribute('aria-busy','true');error.textContent='';try{
   const r=await fetch('/api/auth/notices/'+encodeURIComponent(n.id)+'/ack',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':user.csrf},body:'{}',signal:AbortSignal.timeout(15000)});if(!r.ok)throw Error('Sua confirmação não foi salva. Clique em Entendido para tentar novamente.');const saved=await r.json();if(saved.id!==n.id||saved.acknowledged!==true)throw Error('Confirmação não validada. Tente novamente.');
   const check=await get();if(check.notices.some(x=>x.id===n.id))throw Error('Confirmação ainda pendente. Tente novamente.');done=true;dialog.close();dialog.remove();
  }catch(e){error.textContent=e.name==='TimeoutError'?'Não foi possível confirmar o recebimento. Clique em Entendido para verificar novamente.':e.message;button.disabled=false;}finally{dialog.removeAttribute('aria-busy');}};
  dialog.append(title,body,error,button);document.body.appendChild(dialog);dialog.showModal();if(!readOnly)button.focus();
 }
 async function check(){if(!user||loading||done||dialog?.open)return;loading=true;attempts++;try{const data=await get();if(!Array.isArray(data.notices))throw Error('Resposta inválida');if(data.notices.length)render(data.notices[0],!!data.read_only);else done=true;}catch{if(attempts<3)setTimeout(check,5000);}finally{loading=false;}}
 function mount(me){if(started||me.role!=='manager')return;started=true;user=me;check();window.addEventListener('focus',()=>{if(!done&&attempts<6)check();});}
 return {mount};
})();
/* Owner-only preview: carry the effective identity across this tab, never cookies. */
window.MGSPreview=(()=>{
 const username=new URLSearchParams(location.search).get('__preview'),nativeFetch=window.fetch.bind(window);let me=null;
 if(username===null)return {mount(){}};
 for(const key of ['pushState','replaceState']){const original=history[key].bind(history);history[key]=(state,title,url)=>{if(url!==undefined&&url!==null){const next=new URL(url,location.href);if(next.origin===location.origin){next.searchParams.set('__preview',username);url=next.href;}}return original(state,title,url);};}
 const endPath='/api/auth/preview/end',message='Visualização somente leitura. Volte à sua conta para alterar dados.';
 window.fetch=(input,init={})=>{
  const raw=input instanceof Request?input.url:String(input),url=new URL(raw,location.href),method=String(init.method||(input instanceof Request?input.method:'GET')).toUpperCase();
  if(url.origin!==location.origin)return Promise.reject(Error('Requisição externa indisponível na visualização'));
  if(!['GET','HEAD'].includes(method)&&!(url.pathname===endPath&&method==='POST'))return Promise.reject(Error(message));
  const headers=new Headers(init.headers||(input instanceof Request?input.headers:undefined));headers.set('X-MGS-Preview-User',username);
  return nativeFetch(input,{...init,headers});
 };
 const link=a=>{if(!a.hasAttribute('href'))return;const u=new URL(a.href,location.href);if(u.origin!==location.origin)return;if(u.searchParams.get('__preview')!==username){u.searchParams.set('__preview',username);a.href=u.href;}};
 const update=()=>{document.querySelectorAll('a[href]').forEach(link);document.querySelectorAll('#logout,#logoutMobile,#forgetDevice,button[type=submit],input[type=submit]').forEach(b=>{b.disabled=true;b.title=message;});};
 document.addEventListener('submit',e=>{e.preventDefault();e.stopImmediatePropagation();const s=document.querySelector('#message,#error');if(s)s.textContent=message;},true);
 document.addEventListener('click',e=>{const a=e.target.closest('a[href]');if(a)link(a);},true);
 new MutationObserver(update).observe(document.documentElement,{subtree:true,childList:true});
 function mount(user){
  if(!user.preview||user.preview.actor!=='rodolfo'||user.preview.username!==username){document.body.inert=true;throw Error('Identidade de visualização não confirmada');}
  me=user;document.body.classList.add('preview-mode');let b=document.querySelector('#previewBanner');if(b)return;
  b=document.createElement('section');b.id='previewBanner';b.setAttribute('aria-label','Visualização de usuário');const text=document.createElement('span');text.textContent='Visualizando como '+(user.display_name||username)+' · Somente leitura';const exit=document.createElement('button');exit.type='button';exit.id='previewExit';exit.textContent='Voltar à minha conta';b.append(text,exit);document.body.prepend(b);
  exit.onclick=async()=>{exit.disabled=true;try{const r=await fetch(endPath,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':me.csrf},body:'{}'});if(!r.ok)throw Error('Não foi possível encerrar a visualização');const d=await r.json();location.assign(d.url);}catch(e){text.textContent=e.message;exit.disabled=false;}};update();
 }
 return {mount};
})();

window.MGSUpdates=(()=>{
 const key='finance-update-resume-v1',nativeFetch=window.fetch.bind(window),dirtyForms=new Set();
 let adapter=null,current=window.MGSUpdateBoot,pending=null,polling=false,applying=false,requests=0,lastInput=0,ready=false,lastFailure=0;
 const valid=x=>x&&/^[a-f0-9]{64}$/.test(x.version)&&/^[a-f0-9]{64}$/.test(x.data);
 window.fetch=async(...args)=>{requests++;try{return await nativeFetch(...args);}finally{requests--;}};
 const changed=e=>{lastInput=Date.now();const f=e.target.closest?.('form');if(f&&!f.closest('dialog'))dirtyForms.add(f);};
 document.addEventListener('input',changed,true);document.addEventListener('change',changed,true);
 document.addEventListener('pointerdown',()=>lastInput=Date.now(),true);document.addEventListener('keydown',()=>lastInput=Date.now(),true);
 const blocked=()=>{for(const f of dirtyForms)if(!f.isConnected)dirtyForms.delete(f);return !ready||requests>0||dirtyForms.size>0||!!document.querySelector('dialog[open], [aria-busy="true"], #content[inert], #historyRefresh:disabled, #refresh:disabled, #period:disabled')||adapter?.busy?.()||Date.now()-lastInput<1500;};
 function notice(text=''){let b=document.querySelector('#updateNotice');if(!b){b=document.createElement('div');b.id='updateNotice';b.className='update-notice';b.setAttribute('role','status');b.setAttribute('aria-live','polite');document.body.appendChild(b);}b.hidden=!text;b.textContent=text;}
 const detailKey=e=>e.id||[e.dataset.managerBlock||'',e.dataset.group||'',e.closest('[data-item]')?.dataset.item||'',e.querySelector(':scope > summary')?.textContent.trim()||''].join('|');
 function capture(){return {href:location.pathname+location.search,user:adapter.user,ui:adapter.capture(),x:scrollX,y:scrollY,details:[...document.querySelectorAll('#content details')].map(e=>[detailKey(e),e.open]),scrolls:[...document.querySelectorAll('#content .scroll,#content .table,#content .history-table,#content .quote-strip-scroll')].map(e=>[e.scrollLeft,e.scrollTop])};}
 async function restore(s){await adapter.restore(s.ui||{});for(const e of document.querySelectorAll('#content details')){const x=s.details?.find(x=>x[0]===detailKey(e));if(x)e.open=x[1];}await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));[...document.querySelectorAll('#content .scroll,#content .table,#content .history-table,#content .quote-strip-scroll')].forEach((e,i)=>{const p=s.scrolls?.[i];if(p){e.scrollLeft=p[0];e.scrollTop=p[1];}});window.scrollTo(s.x||0,s.y||0);}
 async function apply(){if(!pending||applying||document.hidden)return;if(blocked()){notice('Atualização disponível. Será aplicada ao concluir sua edição ou operação.');return;}if(Date.now()-lastFailure<30000)return;
  const target=pending,saved=capture();applying=true;const regions=[...document.querySelectorAll('main,.sidebar')],was=regions.map(e=>e.inert);regions.forEach(e=>e.inert=true);
  try{if(target.version!==current.version){try{sessionStorage.setItem(key,JSON.stringify({...saved,at:Date.now()}));}catch{throw Error('Não foi possível preservar sua tela.');}notice('Atualizando o sistema e restaurando sua tela…');location.reload();return;}
   await adapter.refresh();await restore(saved);current=target;if(pending===target)pending=null;lastFailure=0;notice('');window.dispatchEvent(new CustomEvent('mgs:updated',{detail:{kind:'data'}}));
  }catch{lastFailure=Date.now();notice('Não foi possível atualizar agora. Nova tentativa automática em instantes.');}
  finally{regions.forEach((e,i)=>e.inert=was[i]);applying=false;}
 }
 async function check(){if(!ready||polling||applying||document.hidden)return;polling=true;try{const response=await nativeFetch('/api/auth/update-state',{cache:'no-store',signal:AbortSignal.timeout(15000)});if(response.status===401){location.replace('/login');return;}if(!response.ok)throw Error('freshness');const next=await response.json();if(!valid(next))throw Error('freshness');if(!valid(current))current=next;else if(next.version!==current.version||next.data!==current.data)pending=next;else pending=null;}catch{/* Transport failure must not clear a known pending update or reload the page. */}finally{polling=false;}await apply();}
 async function start(a){if(ready)return;adapter=a;let saved;try{saved=JSON.parse(sessionStorage.getItem(key)||'null');sessionStorage.removeItem(key);}catch{}if(saved&&saved.user===a.user&&saved.href===location.pathname+location.search&&Date.now()-saved.at<300000){await restore(saved);window.dispatchEvent(new CustomEvent('mgs:updated',{detail:{kind:'structure'}}));}ready=true;setInterval(check,30000);setInterval(()=>{if(pending)apply();},2000);document.addEventListener('visibilitychange',()=>{if(!document.hidden)check();});window.addEventListener('focus',check);await check();}
 return {start,check,get applying(){return applying;},get pending(){return !!pending;}};
})();
