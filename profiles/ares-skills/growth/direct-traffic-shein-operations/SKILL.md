---
name: direct-traffic-shein-operations
description: Use quando Ares operar tráfego direto SHEIN nos EUA.
version: 0.2.3
author: Rodolfo Mattei, Hermes Agent
license: Proprietary
platforms: [linux]
metadata:
  hermes:
    tags: [mgs, ares, shein, direct-traffic, meta-ads, campaign-ops]
    related_skills: [paid-acquisition-operations, creative-operations-mgs, creative-taxonomy-mgs, meta-campaign-engine-v3]
---

# Direct Traffic SHEIN Operations — MGS/Ares

SHEIN≠CAR; headline≠CTA; Usados≠`source_account`. Preserve IDs/relógio/selos/URL; renumere UTMs. Não reconfirme destino coberto nem omissão aceita no lote. Dispensa futura exige política ativa para conta/origem/campos.
QA antes de ativar; se parar, releia o lote. Separe criação, ativação, aptidão e entrega. Intraday avulso sem writes/cron. Resumo final, mesmo zerado: links verificados, corte/fuso, moeda e ressalvas; sem repetir cifras.

Intake: `references/request-intake.md`. Quiz: `references/quiz-version-clone-delta.md`.

QUEUED→job/predecessores. Grant→paginação admin completa. GenAI: `references/reviewed-genai-sourcing-order.md`.

Feche por configured/effective; preserve pausas. Reprovação: diagnostique read-only sem novo OK.

Status: `references/status-only-readiness-and-signatures.md`. Lease antes da agenda; se bloqueada, `references/external-block-coordination.md`. Preserve cada lote; pedido corrigido ≠ agenda. Confirme pausa antes da retomada.

Separe autorizações/recibos de pausa, criação, omissões, ensaio e revisão: aceite de um delta não libera outro. Veja `references/forcerunstatus.md`. Antes de uma conclusão tardia, releia também os IDs pausados: sucesso histórico não comprova estado atual. Audite reativações posteriores em Activities antes de repetir writes; informe perfil/aplicativo sem inferir o humano e peça decisão apenas sobre os IDs com intervenção posterior conflitante. Pausa pontual não autoriza enforcement contínuo.

Falhas/destinos: `references/read-only-batch-child-recovery.md`. Horário: `references/native-copy-time-precision.md`.

Destinos Mavroa/Yolokfx sem novo OK: `SHEIN-US-DIRECT.json#/campaign_destination_authority` (Rodolfo `1576793090860126259`); ler política vinculada antes de criar/duplicar/clonar.

## Duplicação e recuperação — precedência obrigatória

Valide `context/meta-creative-copy-policy.md`, inclusive aceite permanente de omissões: se aplicável, continue sem reconfirmação com receipt próprio. Na cópia, só `image_background_gen` OPT_IN→OPT_OUT; preserve fonte, mídia/copy/CTA, demais recursos e novas UTMs aprovadas. A política permanente prevalece sobre bindings históricos: não crie outro adapter por pedido para um delta já representado pelo core. Autorização, implementação e conclusão são provas distintas; só encerre após QA integral e readback do estado final.

Use um integrador único para código compartilhado; locks de contas não excluem edições concorrentes. Mantenha writers por conta/request, comunique patches e retome o runner normal após validar a integração.

Atraso SB: exiba n/d para `totalMinutes=0` junto de `currentFillTime=null` e `confident=false`; preserve a fonte e revalide só o modelo.

## Fechamento e complementos

Corrija o executor compartilhado, preservando padrões/decisões. Exija regressão e readback de recursos/novas UTMs na rota normal; informe pendências.

QA antigo não basta: confira issues e recursos de toda a coorte antes do aceite/ativação seletiva. Receita: `references/review-disapproved-and-selective-activation.md`.

Relatório com complemento só termina após reconciliar remotamente ambos, inclusive em conta única: conferir partes, intents, resumo e ordem pelos IDs exatos, não apenas o `COMPLETE` do adaptador. Receita em `references/canonical-report-renderer.md`, seção `Resumo complementar persistido por conta`.

ROI real em dia fechado; quantidade isolada: só número/unidade. Preserve snapshot/colunas. Ranking e auditoria de pausadas: janela inclusiva e QA campanha × dia em `references/smartbidding-product-analysis.md`.

## Pedidos concorrentes e comunicação — regra permanente

1. Resolver conta/pedido/recursos. Ordem de concluir em reply aos deltas expostos resolve a decisão desse lote após validar vínculo e autoridade; não pedir outro “sim”. Separar capacidade técnica de autorização conforme `references/campaign-runtime-recovery.md`.
2. Se a mesma conta ou uma linhagem selecionada estiver ocupada por outro pedido ativo, usar a fila durável canônica de `request_queue_policy`. Não oferecer nem solicitar prioridade como solução padrão, não transferir reservas ativas e não serializar contas/assets independentes.
3. Durante fila, cooldown e reparo rotineiro, manter o acompanhamento técnico nos registros, sem mensagens operacionais intermediárias. Não confundir retorno `QUEUED` com execução garantida: confirmar job/dependência persistidos e consumidor responsável pela retomada.
4. Retomar automaticamente o mesmo request e os mesmos IDs após a dependência terminar; preservar parâmetros, manifests, relógio/SLA, autoridade live, QA e readback. Não encerrar um pedido autorizado apenas com diagnóstico, checkpoint ou incidente registrado: uma incompatibilidade local recuperável exige correção dentro da autoridade vigente e continuação até o readback final. Separar manutenção do executor da transação de campanha e voltar somente pela rota central validada; autorização para corrigir não permite remover o guard, ampliar ativos ou contornar gates críticos.
5. Atualizar o agregador com fase/números/IDs de cada linha verificada antes da próxima. Comunicar só o fechamento curto do lote validado; interromper apenas por decisão ausente, ampliação de escopo, Critical Subset ou bloqueio externo incontornável, não por contenção ou falha recuperável.
6. Tratar correção de data/hora como complemento do request aberto, não novo lote. Usar fuso da conta e offset na data agendada: `12:12 AM` é `00h12`. Se coincidir, preservar tudo. Se divergir, autenticar a correção e separar alvos criados das linhas não executadas; preservar manifests selados, IDs e relógio, sem repetir criação terminal para mudar horário. Seguir `references/status-only-readiness-and-signatures.md`, seção de correção multifonte. Input/dry-run/QUEUED não provam agendamento: exigir QA e readback Meta de início/status de todos os alvos. Confirmar uma única vez com mês por extenso, hora24h e fuso.

Receita de fila, recuperação por slot e verificação da entrega: `references/general-campaign-fast-route.md`, seções `Fila silenciosa de pedidos concorrentes` e `Manutenção separada: slots parcialmente copiados`. Para incompatibilidade do guard, proveniência de objetos, horário nativo explicitamente aceito por review e ativação parcialmente concluída, carregar `references/campaign-runtime-recovery.md`.

## Padrão global vigente — todas as 36 contas SHEIN

Resolva o padrão de todos os sites, gestores e threads SHEIN pelo contrato vivo `SHEIN-US-DIRECT.json#/reporting/on_demand_default_layout`: combine `account_report_overrides`, `format_profiles`, `budget_used_standard`, `numeric_width_standard`, `campaign_status_blocks` e `compact_identity_standard`. Um perfil-base isolado não representa as regras efetivas de apresentação. Reconcile conta/nome/thread com o catálogo e o GET Meta atual antes da coleta; use os bindings atuais para definir o alcance de cada pedido, sem herdar exclusividade histórica de YOLO.

Colunas vigentes após a aprovação global do compacto: **R/E → Início → Nº → Produto → RPS → Bid → Gasto → B.U.% → Rev → Saldo → Health → ROI → ROI E. → ROAS**. `compact_identity_standard` define Nº15 com número literal, CC/MV/BC, CP da origem e quiz no final (ex.: `090 CC CP89 v3`); St, Quiz e Lance não têm mais colunas próprias. Status continua obrigatório nos blocos/audit. Grade-base143, Produto12 sem reticências; Gasto6, B.U.%7 e Saldo7 continuam adaptativos, com largura única nos blocos do mesmo relatório. Grades157/160 e Nº13 são compatibilidade histórica, não o padrão compacto atual. **Status no audit:** conservar ACTIVE, PAUSED, DELETED e ARCHIVED distintos; o formato compacto usa os blocos, sem reintroduzir a coluna St. **RPS:** copiar da coluna visível da dash SB por conta/campanha/data/moeda, sem API/fórmula local. **B.U.%:** gasto Meta da campanha no dia civil do relatório/daily_budget Meta da própria campanha ×100, conforme vigência de `account_budget_display_overrides` e `budget_used_standard`; não é orçamento restante. **Principal:** ROI estimado real decrescente, n/d ao final. **Histórico:** número da campanha crescente, sete datas e Média7d. Marcadores COPY continuam; avisos de origem somente no audit.

Tetos de exibição somente nas linhas principais: ROI/ROI E.999,99% sem `+`, negativos com `-`; ROAS9,99x; Rev9.999,99. Dados brutos, cores, soma, ROI consolidado, ranking e histórico não recebem teto. Rodapé curto explica a limitação visual. Nunca truncar outro número. Gasto, B.U.% e Saldo têm expansão automática já autorizada pela regra global vigente; validar perfil e resolver explicitamente excessos nas demais colunas.

Lote global exige fontes novas por conta/publisher, gate dos seis domínios, identidade/moeda/timezone Meta, RPS UI com filtros e paginação completos, 36IDs de conta/thread únicos e seis relatórios por gestor/site. Contas sem entrega conservam os cabeçalhos principal/histórico e n/d de receita/ROI, sem linhas inventadas. Distinguir zero SB explícito de linha ausente. Persistir cada fonte/modelo/recibo e confirmar cada parte por GET. Retomar somente a fonte/parte ausente após falha, com journal e nonce. Pedido de relatórios novos não autoriza excluir antigos, criar cron, mudar Meta ou republicar em outro destino. O rollout foi exercitado com 87 testes e entrega integral dos36bindings; contagens incidentais de campanhas/partes não são defaults.

### Budget Used — padrão global36 aprovado

Aplique B.U.% às36contas/threads SHEIN pelo contrato vivo `on_demand_default_layout.budget_used_standard` e `account_budget_display_overrides`, respeitando a vigência financeira. Preserve semântica histórica em `previous_rule` e compatibilidade interna de `Budget R.`; não altere outras colunas, posição de RPS, rankings, histórico, Meta, crons ou relatórios remotos por essa regra. Procedimento e testes: `references/canonical-report-renderer.md`, seção Budget Used.

### Padrão global — larguras numéricas adaptativas

Rodolfo promoveu a correção visual para **todos os relatórios das36contas SHEIN**, fonte `on_demand_default_layout.numeric_width_standard`, política `ARES-SHEIN-ALL36-NUMERIC-WIDTHS-20261019`. Manter mínimos **Gasto6, B.U.%7 e Saldo7**; a grade-base160 desta etapa foi posteriormente reduzida a143 pelo compacto global, sem retirar a adaptação dessas três colunas; essas três colunas crescem conforme o maior valor já formatado do relatório, sem cortar números, sinal ou casas decimais e sem nova confirmação. Usar uma única largura por coluna em todos os blocos do mesmo relatório. As outras colunas, caps, seleção, ROI, fontes e histórico não mudam. B.U.% continua gasto Meta diário/daily_budget Meta×100; a mudança visual não corrige nem substitui a fórmula já aprovada globalmente. A regra supersede somente o gate157 nessas três colunas e o escopo exclusivo de Gasto G002 para próximos snapshots. Replays históricos ficam intactos; para retomar snapshot preservado, usar `numeric_width_policy_id` canônico + `source_timestamps.presentation` atual, sem mudar o horário financeiro. Não republicar fora do pedido nem fazer write Meta/cron. Suíte `test_shein_report_global_numeric_widths.py` + regressão completa.

A exceção histórica de Gasto adaptativo por conta foi supersedida pelo padrão global acima; para replay antigo, consultar `references/canonical-report-renderer.md`, seção `Gasto adaptativo autorizado`.

## Compacto aprovado globalmente — G001 a G006

Rodolfo validou a última prévia e autorizou o formato para todas as36contas/threads G001–G006. Fonte única: `on_demand_default_layout.compact_identity_standard`, política `ARES-SHEIN-ALL36-COMPACT-IDENTITY-20261019`. Usar o renderer normal; para snapshot financeiro novo, aplicar automaticamente após a vigência. Em substituição de relatórios já emitidos por pedido expresso, preservar gasto/receitas/ROI/histórico e adicionar `compact_identity_policy_id` mais `source_timestamps.presentation` real, sem reaplicar flags de prévia. O cabeçalho deixa de dizer prévia; manter legenda organizada, blocos por status, CP e quiz no Nº. Preservar todos os snapshots/versões anteriores para replay. Aprovação de modelo não autoriza deletes genéricos: substituir somente os IDs dos lotes atuais vinculados ao pedido, arquivar/GET conteúdo, publicar/GET e remover os anteriores/GET404. Teste `test_shein_report_global_compact_identity.py`.

**B.U.% = gasto do corte / `daily_budget` vigente, não inicial/restante.** Antes de renderizar, reconcilie o orçamento dos mesmos IDs; atualize apenas essa referência e `source_timestamps.budget`, sem renovar artificialmente o timestamp de Bid. No cabeçalho, separe os horários financeiro e orçamentário. Na legenda de todo relatório compacto, explique a fórmula, o efeito de aumento/redução do budget para o mesmo gasto e a possível flexibilidade diária Meta; razão acima de100% não prova sua causa. Consulte Activities antes de atribuí-la; leitura não autoriza write. Teste: `test_shein_report_current_budget_reference.py`.

## Histórico das prévias — Lance abreviado junto do Nº

Os recortes e estados pendentes abaixo são históricos; a aprovação global acima é a regra vigente. Preservá-los somente para reconstruir as prévias e seus recibos.

Quando `on_demand_default_layout.number_bid_preview` estiver `authorized_preview_pending_visual_approval`, aplicar somente ao modelo opt-in da conta/thread exatas mediante `number_bid_preview_policy_id`. Número literal + CC/MV/BC (MX para misto) + marcador COPY literal substituem a célula Nº; retirar só a coluna principal Lance e manter Bid numérica. Usar o mesmo rótulo de identidade no histórico, preservando IDs, métricas, ranking, blocos, datas e cortes. Na segunda prévia autorizada, `copy_display_format=CP{literal_source_number}` mostra `090 CC CP89`, conserva o número literal da origem (inclusive zeros) e usa Nº12, com grade-base150. Preservar `COPY Cnn` no nome bruto/audit e nunca renomear Meta por esse ajuste visual. `previous_rule` mantém a prévia Nº16/grade154 para replay; a regra CP também continua opt-in somente em YOLO G001 até validação global. Na terceira prévia autorizada, `include_quiz_in_number=true` acrescenta a versão de quiz real ao final (`090 CC CP89 v3`), remove somente a coluna Quiz além da Lance já incorporada, usa Nº15/grade-base146 e aplica `legend_layout=structured_v1`. A legenda é organizada por títulos e bullets (identidade/status, métricas, fontes/leitura), sem perder fórmulas, unidades, ressalvas, cortes e limites visuais; paginar por seções completas para não separar o título do conteúdo. Na quarta prévia autorizada, `hide_status_column=true` remove somente a coluna visual St, normaliza a junção entre Nº e Produto e mantém status bruto, timestamp e classificação dos blocos como evidência obrigatória. A grade-base passa a143; substituir no cabeçalho/legenda a sigla St pela identificação dos blocos, sem misturar ativas, pausadas ou estados terminais. Remover a coluna não autoriza dispensar a coleta de status nem inferi-lo por gasto. Preservar replay de todas as versões anteriores; testar com `test_shein_report_no_status_preview.py`. Manter as versões anteriores em `previous_rule`, com replay exato, e não promover automaticamente ao padrão global. Render/validate normais verificam a prévia; não editar o Markdown. O padrão global continua sem essa mudança até validação expressa posterior de Rodolfo. Pedido de teste com exclusão substitui somente o lote anterior indicado, pelos IDs do journal: arquivar/GET conteúdo exato, validar e publicar a nova versão, GET de todas as partes, então DELETE exclusivo dos IDs autorizados e GET404. Preservar demais relatórios. O pedido condicional de rollout futuro fica em checkpoint, não autoriza exclusões/envios antecipados. Regressão `test_shein_report_number_bid_preview.py`.

## Separação vigente — campanhas ativas e pausadas

Nos próximos relatórios SHEIN, separar **Campanhas ativas** primeiro e **Campanhas pausadas** em outro bloco, no principal e no histórico. Fonte única: `SHEIN-US-DIRECT.json#/reporting/on_demand_default_layout/campaign_status_blocks`. A ordenação vigente passa a valer **dentro de cada bloco**: principal por ROI estimado decrescente e histórico por número crescente. Usar o status configurado Meta bruto, não gasto, effective_status nem o código visual A (também usado para ARCHIVED). Conservar arquivadas/deletadas e indisponíveis em blocos próprios quando já fizerem parte da seleção, sem incluí-las entre ativas/pausadas nem ampliar o recorte. Preservar colunas, métricas, totais, grade, COPY e sete datas; blocos ativas/pausadas vazios mantêm cabeçalhos e contagem zero sem inventar linhas. Vigência prospectiva pelo corte financeiro canônico; não republicar relatórios antigos por essa regra. Renderer/gate devem ser usados normalmente; regressão `test_shein_report_status_blocks.py` cobre todos os36bindings, conservação de células/totais, dois rankings, estados terminais, ausência de prova e paginação.

## Replay de layouts supersedidos

Para reproduzir um relatório antigo, resolver a versão e a vigência em `SHEIN-US-DIRECT.json#/reporting/on_demand_default_layout` e em seus registros `previous_rule`; procedimento em `references/canonical-report-renderer.md`. O layout histórico de quinze colunas com Quiz/Lance próprios e B.R. monetário não é default ativo. Não reinterpretar snapshots antigos pelas regras atuais nem herdar seu corte financeiro num pedido novo. Novos relatórios usam o compacto vigente descrito acima; não implicam alteração/exclusão de relatórios anteriores, cron ou write Meta.

## Replay do antigo padrão exclusivo YOLO

A antiga restrição de layout às seis YOLO foi supersedida pelo compacto global. Para replay, resolva perfil, vigência e overrides históricos no contrato e siga `references/canonical-report-renderer.md`; não aplique o perfil histórico aos novos snapshots. Preserve estados brutos distintos no audit, fontes UI exigidas e evidência separada de validação de layout versus publicação.

## Diário D-1 recorrente autorizado — subconjunto de 24 threads

Rodolfo autorizou nesta Diretoria o envio diário às08h America/New_York, começando20/10/2026, excluindo todas as threads Boostingecon/Growpowerhub. Fonte única: `data/ares/meta-ads/policies/shein-daily-report.json`, apontada por `SHEIN-US-DIRECT.json#/reporting/daily_report_policy`. São24threads existentes,4por gestor; não criar Diário novo nem liberar cron/otimização nas12excluídas. A preparação determinística começa07:47 após auditoria global, mas nenhum POST de relatório pode ocorrer antes08h. Carregar `references/daily-d1-reports.md` para manutenção/retomada; o pedido on-demand comum continua sem autorização implícita de recorrência.

## Quando usar

Carregue esta skill quando o pedido vier de um canal `shein-g001`…`shein-g006` ou mencionar simultaneamente SHEIN, Meta e tráfego direto nos EUA.

Não use `direct-traffic-cbo-operations` como fonte única da operação SHEIN. Essa skill mantém mecanismos genéricos e regras específicas de outras operações, inclusive Creditoparaveiculo; nenhum valor ou lifecycle veicular é herdado.

## Fontes obrigatórias

1. Contrato vivo da operação: `data/ares/meta-ads/operations/SHEIN-US-DIRECT.json`.
2. Conta Meta: runtime/API real e registro account-scoped criado após o primeiro readback.
3. Criativos: `data/ares/creative-ops/inventory/assets.jsonl` + resolvedor `ares_archive_storage` e stock permanente nos 30 TB. O Shared Drive MGS é entrada/staging, não acervo definitivo. Para mídia nova em UPLOAD MANUAL, usar o binding flat vivo e `creative-operations-mgs/references/flat-upload-intake.md`; upload não autoriza campanha e a pasta histórica por nicho/gestor não é entrada. Pedido geral de Kelly, com país/vertical/língua e lote definido mas sem gestor destinatário/exclusividade, segue common: `SHEIN_US_ES` para espanhol ou `SHEIN_US_EN` para inglês, tratados em `IMG/01_READY` ou `VID/01_READY`. Remetente/manager de origem interno não implica `KELLY - Exclusivos`; respeitar pedidos exclusivos explícitos, reservas e duplicatas anteriores.
4. Autoridade: `data/authorized-users.json` e `context/permissions-matrix.md`.
5. Criação/clone/lote: skill `meta-campaign-engine-v3` e seu executor central.
6. Contrato v3 da operação: `data/ares/meta-ads/operations/SHEIN-US-DIRECT-v3.json`.
7. Adapter/runner determinístico: `ares_campaign_v3.shein` + `scripts/ares-shein-campaigns.py`.
8. Catálogo de lookup dos seis gestores: `data/ares/meta-ads/operations/SHEIN-US-DIRECT-accounts.json`; nome completo → ID Meta → gestor/canal, sem expansão de autoridade.
9. Pipeline comum para todos os gestores/contas SHEIN: `ares-shein-campaigns.py campaign` + compiler `ares_campaign_v3.shein_general`, mesmo Engine v3. Carregar `references/general-campaign-fast-route.md`. `SHEIN-US-DIRECT-profiles.json` informa parâmetros e pré-requisitos materiais, não privilégio de solicitante.

O Engine v3 contém apenas mecânica universal de campanha. SHEIN materializa naming, UTMs, prova social, payload Graph v26, fontes, criativos e pós-processamento no adapter/runner próprio; relatórios e estratégia não entram no executor. Não criar v4 nem um campaign writer paralelo para separar nichos.

Conclusão: contrato, gestor/canal e conta alvo estão reconciliados antes de interpretar valores históricos como vigentes.

## Identidade da operação

Resolver sites, idiomas, gestores, canais e authority sempre no contrato vivo. O desenho vigente permite ao mesmo gestor operar simultaneamente os sites EN e ES, mas mantém contas e perfis anunciantes isolados por canal/gestor.

Regras:

- site EN exige campanha/copy/criativo compatível com EN;
- site ES exige campanha/copy/criativo compatível com ES;
- uma conta ou perfil de outro gestor nunca é fallback;
- canal preparado não prova que uma conta já foi onboardada;
- Pages SHEIN autorizadas podem estar atribuídas no Business Manager; isso não substitui GET ao vivo da Page, tarefas e identidade antes do write;
- toda conta recebe alias curto somente depois de GET Meta de nome, moeda, timezone, acesso e saúde.
- Nas confirmações e bloqueios, separar sempre **conta alvo** pelo nome completo/alias verificado de **campanha-fonte** pelo número e ID. Uma pergunta sobre o número da conta exige conferir o binding e responder essa distinção; não reinterpretar o número da campanha como troca de conta nem reiniciar o pedido.
- Para Escalatepower, carregar `SHEIN-US-DIRECT.json#/escalatepower_asset_onboarding`: a autorização de Rodolfo e os bindings conta → Page → gestor estão persistidos. Não pedir nova autorização só porque um catálogo antigo não mostrava o ativo; reconciliar as fontes apontadas e validar acesso vivo. Esse vínculo aprovado não impõe exclusividade global nem substitui a Page da fonte exata em uma duplicação.
- Separar prontidão de acesso de especificação da campanha: `ASSETS_ACCESS_READY_CAMPAIGN_SPEC_REQUIRED` confirma conta/Page/pixel e não é falta de autorização. Conta vazia continua exigindo os parâmetros materiais do pedido e a rota central compatível; não inventar campanha-fonte, tracking, referência de outro gestor ou serving validado. Relatar uma limitação do runner como limitação técnica, nunca como nova aprovação de cadastro.
- Em onboarding, reler o timezone atual e reconciliar catálogo, profile e registro do Engine somente nas contas exatas. Preservar o snapshot antigo e adicionar evidência scoped; não apresentar atualização parcial como novo inventário global. Validar os seis lookups pelo runner e fazer readback das tarefas e do acesso de Page com a identidade corporativa original após qualquer delegação.

Conclusão: nenhum write depende de conta, perfil ou idioma inferido por semelhança.

## Rollout e superfícies autorizadas

Resolva o escopo atual pelo contrato vivo e pelos bindings específicos da conversa. Não use o rótulo inicial `PHASE_1_CAMPAIGN_CREATION_ONLY` como veto a relatórios on-demand em threads Intraday já vinculadas canonicamente: o estado de onboarding e a autorização posterior de leitura são controles distintos.

- Execute o relatório read-only solicitado na thread cuja conta estiver confirmada pelo índice Intraday, preservando título e destino; sua existência não autoriza write Meta, cron ou otimização automática.
- Não crie Diário, Intraday/Otimização, Criativos, destinos ou recorrência por inferência; ampliar a superfície exige autorização própria.
- Não bloqueie criação autorizada por ausência de estrutura de relatório.
- Preserve rotas excluídas; um binding vigente de outra conversa não autoriza recriar as antigas.
- Verifique o inventário atual antes de criar pasta de idioma; não trate ausência registrada no onboarding como estado presente.
- EN e ES usam a mesma operação, mantendo copy e assets separados por idioma.

Conclusão: use a superfície atualmente autorizada para o pedido, sem transformar histórico de rollout em bloqueio nem em autorização adicional.

## Autoridade por canal

Por decisão vigente de Rodolfo, qualquer pessoa humana com permissão efetiva de comunicação em `shein-g001`…`shein-g006` pode solicitar e autorizar Campaign Ops no respectivo canal e nas suas threads, sobre as contas/perfis vinculados àquele canal. O gestor titular identifica a partição das contas, não o único solicitante permitido. Geizian não deve ser recusado por ser nominalmente G002 quando tem permissão no canal da conta. A regra é `SHEIN-US-DIRECT.json#/channel_authorization_policy`; validar ID real do remetente, canal pai, permissões efetivas e origem da thread, nunca display name, mera presença na thread ou flag fornecida no pedido. O runner usa `shein_channel_authority` read-only e relê a autorização antes da criação/ativação; não altera o cadastro global de usuários nem permissões Discord.

Dentro desse recorte, continuam disponíveis por pedido explícito:

- criar, duplicar e clonar campanhas;
- pedir relatórios e organizar threads;
- otimizar, pausar e reativar;
- excluir ou arquivar campanhas;
- definir ou alterar budget;
- definir schedule e ativar campanhas.

Budget, ativação e retomada autorizados pelo humano elegível do canal não exigem uma segunda aprovação de Rodolfo dentro desse escopo; budget continua exigindo valor e moeda exatos, pre-read, menor write possível e GET/readback. O alvo E2E de 144s é exclusivamente de desempenho: atraso técnico não expira a autorização original nem exige nova pergunta ao gestor. Retome o mesmo request/IDs pelo runner central com autoridade live, QA completo, pre-read/readback e parâmetros preservados. A política canônica `config.json#/shein_execution_sla` com `late_activation_allowed=true` supersede o hold por atraso. Preserve relógio original e violação de SLA; horário comercial divergente, mudança material de escopo e Critical Subset continuam com seus gates próprios.

Geizian (`321263240782807040`) tem autoridade integral de Campaign Ops nos seis canais SHEIN e nas threads deles, não somente G002. A mesma autoridade vale para review de continuação/ativação tardia explicitamente pedida na origem: usar `channel_authorization_policy.late_recovery_review` e `shein_continuation`, com permissões live forçadas. Não exigir review exclusivo de Rodolfo por um atraso técnico. Preservar SLA e relógio original, QA semântico/mídia, manifests, request/IDs, budget/lance e Critical Subset; uma aprovação de ativação não autoriza recriar objetos. Validar a mensagem humana exata por readback; revalidar o solicitante e o reviewer antes de ativar. Nos seis `discord.channel_prompts`, reconciliar instruções com o contrato vivo para que texto legado “somente gestor” não volte a bloquear autoridade registrada.

Continuam fora da delegação: billing, `account_spend_limit`, credenciais, ownership, permissões de app, pixel/CAPI estrutural, WordPress, quiz, SMS Funnel, ChatPion, contas/perfis fora da partição do canal de origem e automação recorrente sem política própria. O fato de o solicitante ter outro código de gestor não é acesso cruzado quando a conta pertence ao canal do pedido.

Conclusão: solicitante, canal, conta e ação estão dentro da mesma faixa de autoridade.

## Tokens e rate limits

Resolva a arquitetura de credencial sempre no contrato vivo `data/ares/meta-ads/operations/SHEIN-US-DIRECT.json`; não herde o desenho histórico por perfil. A decisão vigente de Rodolfo para `SHEIN-US-DIRECT` usa **Business Integration System User access token** associado ao Business Portfolio cliente, com delegação explícita de ativos; BOT/Messenger continua em User Access Tokens e não faz parte dessa migração. Tokens ficam no 1Password; contrato e registry guardam somente referência do item, alias e metadata segura. Token, App Secret e authorization code nunca entram no Discord, arquivo operacional ou log comum.

Não criar um app por gestor nem tokens adicionais para contornar throttling. Granularidade por finalidade/ativo só é definida depois do inventário e da delegação do Business Portfolio cliente. A Marketing API continua limitada pelo conjunto conta, app, Business Use Case, Access Tier, burst de mutações e frequência por objeto.

No onboarding de cada conta, registrar e monitorar `X-Ad-Account-Usage`, `X-Business-Use-Case-Usage` e, quando aplicável, `X-App-Usage`/`X-FB-Ads-Insights-Throttle`, além dos códigos/subcodes de throttling.

Para a emissão vigente, seguir `paid-acquisition-operations/references/meta-facebook-login-for-business-callback.md`: Authorization Code, `config_id`, `response_type=code`, `override_default_response_type=true`, `state` single-use, troca server-to-server, armazenamento direto no 1Password e readback de `client_business_id`, permissões e ativos. O playbook histórico `references/facebook-login-for-business-onboarding.md` permanece apenas para contexto e não pode sobrescrever o contrato vivo.

Conclusão: a identidade e os ativos são delegados explicitamente pelo Business Portfolio cliente, enquanto quota continua governada pelo conjunto conta + app + BUC + tier + objeto.

## Intake natural de campanha

Os três pedidos-padrão humanos oficiais — criar do zero, clonar com criativos novos e duplicar igual — estão em `references/standard-campaign-requests.md`. Preserve o texto aprovado; verificações internas de conta, compatibilidade site/idioma e evento da fonte continuam no preflight e não devem ser transferidas ao gestor como campos obrigatórios.

Extraia do pedido e do estado live:

```text
Campo                 Regra
--------------------  --------------------------------------------------
gestor/canal          binding exato do contrato
conta/perfil          alvo Meta exato; onboard por readback se novo
site/idioma           yolokfx/vizioid EN ou mavroa ES, conforme contrato
modo                   criar do zero / duplicar igual / clonar com delta
objetivo/evento        fixo SHEIN: OUTCOME_SALES / OFFSITE_CONVERSIONS / ADD_TO_WISHLIST; não pedir ao gestor
estrutura              CBO/ABO, adsets e ads; nunca herdar de CAR
bid                    estratégia e valor quando aplicável
budget/moeda           exatos antes do write
schedule/status        exatos; default final ACTIVE após QA completo, PAUSED somente quando expresso
copy                   Primary text, Headline, Description e CTA
criativos              imagens/vídeos reconciliados e language-matched
URL/UTM                destino e parâmetros completos
fonte de clone         campanha/conta exatas quando houver
```

Pergunte somente o campo ausente que bloqueia a ação. Em `SHEIN-US-DIRECT`, o objetivo/evento não é um campo de intake: toda criação, clonagem e duplicação usa `OUTCOME_SALES` com otimização `OFFSITE_CONVERSIONS` e evento `ADD_TO_WISHLIST` (Add to Wishlist). Nos modelos visíveis ao gestor, apresente domínio e idioma juntos em uma única linha no formato exato `Site/idioma: dominio.com - EN|ES`. Pedido vago que mudaria materialmente bid, estrutura, budget, schedule ou destino recebe entendimento curto + pergunta normal; não use formulário obrigatório.

### Pedidos mistos e ordem de execução

Separe ações sobre campanhas existentes de criação de cópias, mesmo quando vierem na mesma mensagem. Respeite a ordem expressa: conclua e valide a alteração de status antes de iniciar as duplicações. Aplique budget e schedule somente à cláusula a que pertencem; um orçamento informado para as cópias não autoriza alterar o das campanhas reativadas. Vincule os recibos das etapas à mesma mensagem, mas mantenha IDs e critérios de conclusão separados. Na retomada, reconcilie a etapa já concluída sem reenviar seu write. Receita em `references/general-campaign-fast-route.md`, seção `Pedidos com várias fontes na mesma conta`.

### Pedidos com várias campanhas-fonte

Mantenha o mapa explícito fonte → quantidade → alvos, sem aplicar a configuração da primeira fonte às demais. Quando o intake central aceitar uma fonte por execução, vincule os subpedidos determinísticos à mesma mensagem humana e consolide a conclusão do pedido inteiro; não apresente a primeira execução concluída como sucesso global. Reconheça `COMPLETE_FUTURE_ACTIVE` como fase terminal válida do runner quando as árvores finais e o QA cobrirem o subpedido; um helper que aceita somente `COMPLETE`/`COMPLETED` pode interromper um lote já verificado ou provocar retomada desnecessária. Não reexecute linhas terminais para padronizar o enum. Preserve os gates de QA/ativação e o relógio original, sem fracionar um grupo de mídia ou contornar limites. Use a receita `Pedidos com várias fontes na mesma conta` em `references/general-campaign-fast-route.md` para sequenciamento e verificação agregada.

No fechamento, gere primeiro o recibo agregado a partir de `source`, `activation_result.trees`, `media_qa` e `qa_warnings` de cada subpedido; derive desse mesmo recibo tanto o checkpoint final quanto a resposta. Preserve as ressalvas por fonte: `qa_proof` comprova QA, mas não é a origem do campo `qa_warnings`; procurar somente `qa_proof.warnings` e assumir lista vazia pode ocultar normalizações reais da Meta. Registre por fonte a estratégia/cap reais, os números-alvo e a cardinalidade de anúncios: budget igual e origem histórica comum não implicam lance ou estrutura iguais, pois cada fonte pode ter sido alterada independentemente. Só resuma um lance como comum ao lote depois de testar igualdade dos pares `(bid_strategy, bid_amount)` de todos os alvos; se houver diferenças, informe-as por fonte, sem normalizar os anúncios. Antes de encerrar, confronte checkpoint e resposta com esses grupos e corrija qualquer generalização divergente; um recibo correto não impede que um resumo escrito separadamente registre um cap incorreto.

### Correções do pedido antes do write

Consolide as mensagens autorizadas mais recentes antes de executar: mudança de quantidade substitui a quantidade anterior; retirada expressa do ajuste de Cost per result goal remove `bid_strategy` e `bid_usd` do JSON de intenção, em vez de reenviar o valor inicialmente citado. Preserve budget, fonte e início que não foram alterados. Herdar o lance significa ler e conservar a estratégia e o cap reais da fonte, não presumir que coincidem com o primeiro valor informado; confira fonte × cada cópia no readback e informe o valor efetivamente preservado no resumo. Aplique essa edição somente enquanto não houver execução/manifest selado; após possível efeito parcial, reconcilie o mesmo request/IDs antes de interpretar a correção como novos writes.

Quando uma resposta de esclarecimento completar o pedido ainda aberto, mantenha `request_id` e `source_message_id` originais para preservar idempotência e relógio E2E; altere somente os parâmetros corrigidos antes de selar. Vincule a mensagem complementar no journal/checkpoint de proveniência, sem inventar campos no JSON de `campaign --input`: o intake rejeita chaves desconhecidas, inclusive `correction_message_id`. Execute novamente `--dry-run` com a intenção consolidada e só então `--confirm-execute`; uma rejeição de schema não autoriza abrir outro request nem mudar o contrato do runner.

### Horário explícito do dia já vencido

Na política `SHEIN-US-DIRECT.json#/request_defaults/expired_explicit_start_policy`, horário explícito que já passou no próprio dia civil do timezone verificado da conta vira início imediato após QA, sem pedir nova autorização ao gestor/CEO somente por esse atraso. Usar o horário atual com o buffer técnico normal de NOW; guardar o horário solicitado literalmente e o motivo no audit/resolved_request. Data/horário futuros permanecem literais; não transferir implicitamente para o dia seguinte. PAUSED expresso continua PAUSED. Sem data nem horário, use a próxima meia-noite pelo default canônico; data anterior a hoje não entra nessa conversão automática. Se houver data explícita sem hora e aplicar esse default mudar o dia solicitado, pergunte somente o horário antes do write: não invente 00:00 vencido para converter em NOW, nem transfira silenciosamente a data para amanhã. Recebida a data/hora corrigida, consolide o mesmo pedido pela regra de correções acima.

Essa normalização é do intake/preflight antes do write; jamais regenerar campanha, sobrescrever manifest selado ou trocar IDs depois de efeito parcial. Se já há objetos, reconciliar e continuar o mesmo request/IDs pela recuperação central. O estado da execução e o relógio E2E original são preservados; a regra não remove QA, quotas ou outros gates.

### Delta explícito de quiz V1/V2/V3

Para duplicação com troca de versão somente no alvo, carregar `references/quiz-version-clone-delta.md`: intake `target_quiz_version`, mesma conta/site/gestor, posts novos, naming e QA completos, sem alterar a fonte. A referência também cobre restauração de placements omitidos pela cópia nativa, sem afrouxar QA ou SLA.

### Recovery de responsabilidade do Ares

Antes de pedir autorização de reparo de delegação, consultar `SHEIN-US-DIRECT.json#/page_delegation_repair_authorizations` pela Page e conta exatas. Quando Rodolfo conceder autorização durável, persistir o recorte canônico e validar o registro; não repetir a pergunta dentro desse recorte nem ampliar a autorização para outros ativos. Separar aprovação de acesso técnico: após o operador informar que resolveu o acesso, refazer as leituras corporativa e administrativa atuais, aplicar somente as tarefas ausentes já autorizadas e validar com a identidade corporativa original. Uma falha corporativa remanescente não comprova que a correção administrativa falhou. Retomar o pedido original, não abrir nova duplicação nem substituir sua origem pela mensagem de recuperação. Usar a receita de preflight e delegação em `references/general-campaign-fast-route.md`.

Ares diagnostica e resolve falhas de pedidos já autorizados, preservando request, IDs, fonte, parâmetros, QA e readback. Não mencionar/acionar Zeus nem transferir o reparo para ele como fallback rotineiro. A delegação histórica de recovery não é obrigação de handoff nem motivo para abandonar a execução; seguir `context/routes.md#Recovery-operacional-do-Ares`. Rodolfo pode solicitar expressamente uma intervenção separada, mas erro técnico por si só não autoriza essa transferência.

Antes de retomar, recuperar o input original mesmo quando o bloqueio ocorreu antes de existir state do runner; consultar também os registros de preflight pela receita `Retomar pedido referenciado após interrupção` em `references/general-campaign-fast-route.md`. Filtrar registry/checkpoint pela thread ou request antes de trazer conteúdo ao contexto. Fazer readback e reconciliar efeitos parciais; não repetir POST não idempotente, criar writer paralelo, novas cópias ou exclusões implícitas. Restauração de acesso ao modelo ou ao serviço comprova somente acesso, nunca execução de campanha. Quando um humano autorizado pedir para concluir um pedido anterior, recuperar a especificação e a identidade originais, registrar a nova mensagem como autorização de recuperação separada e continuar pelo mesmo request; não transformar a retomada em uma nova duplicação nem importar parâmetros de outro pedido concluído na thread. Usar a receita `Retomar pedido referenciado após interrupção` em `references/general-campaign-fast-route.md`. Correção técnica autorizada é etapa de manutenção separada do hot path; retomar somente pela rota central depois da validação. Se existir bloqueio externo incontornável ou gate crítico, preservar checkpoint resumível e informar a Rodolfo causa comprovada e próxima decisão exata na thread de origem, sem menção automática ao Zeus. Critical Subset, credenciais, billing e ampliação de escopo continuam com gates próprios.

Conclusão: o manifest pode ser materializado sem inventar campos.

## Numeração visível obrigatória

Toda campanha SHEIN nova começa com **três dígitos**, preenchidos com zeros à esquerda: `001`, `007`, `099`, `100` — nunca `1`, `7` ou `99`. Gerar pelo formatter central `shein_naming.campaign_name` e validar o prefixo nos account policies antes de write, em criação do zero, duplicação e clone. Aceitar nomes legados somente como fonte; não exigir renomear a origem. Padding do prefixo não altera tracking/UTMs nem `COPY C<fonte>`. Ao atingir número fora de `001–999`, bloquear antes de write, sem truncar, reciclar ou reiniciar sequência. Pedido de corrigir campanha existente altera somente `name` no ID exato e exige GET/readback de status, budget, lance, início e filhos inalterados. Preservar manifests históricos; registrar recibo separado da correção. Fonte: `SHEIN-US-DIRECT.json#/campaign_naming_policy/visible_campaign_number`. Regressão: `test_shein_number_padding.py`.

## Marcador US_APP — somente próximos pedidos US-SHEIN

Por decisão de Rodolfo na thread `1560359535175143545`, toda campanha de próximos pedidos das contas US-SHEIN recebe o marcador literal `(US_APP)`, depois de `COPY C<FONTE>` quando houver esse marcador de origem ou imediatamente depois de `(TRACKING)` quando não houver COPY, sempre antes de `event_add_to_wishlist`:

```text
NNN - DATA - QUIZ - PRODUTO - LANCE - (TRACKING) - COPY C<FONTE> - (US_APP) - event_add_to_wishlist
NNN - DATA - QUIZ - PRODUTO - LANCE - (TRACKING) - (US_APP) - event_add_to_wishlist
```

Gerar pelo formatter central `shein_naming.campaign_name`; não inserir o marcador em produto, tracking ou UTMs e não duplicá-lo ao usar uma fonte já marcada. O padrão de criação é prospectivo e, sozinho, não autoriza renomear campanhas existentes nem modificar manifests já selados ou pedidos em recuperação. Um pedido explícito de correção retroativa autoriza somente os IDs/contas, estados e alterações de nome do recorte aprovado; não exige nova autorização apenas porque os nomes são legados. O parser aceita fontes históricas sem o marcador; a compatibilidade do validador com manifests anteriores não autoriza omitir `(US_APP)` nos próximos pedidos. Não transportar essa regra para CAR/BOT/outras operações, inclusive históricos herdados em contas hoje vinculadas à SHEIN. Fonte canônica: `SHEIN-US-DIRECT.json#/campaign_naming_policy/us_app_marker`. Regressão offline: `tests/test_shein_us_app_naming.py`.

## Auditoria de nomes e correção retroativa em lote

1. **Defina o universo antes da contagem.** Separe “campanhas nas contas atualmente SHEIN” de “campanhas da operação SHEIN”: uma conta renomeada pode conservar históricos de crédito, cartão ou BOT. Cruze os bindings com evidência da campanha quando a consulta for operation-scoped. Use nome, objetivo, evento real dos conjuntos e destino autorizado conforme necessário; nem a ausência de `event_add_to_wishlist` prova outra vertical, nem a presença desse texto comprova sozinha pertencimento à SHEIN. Classifique pertencimento confirmado, outra operação comprovada e indeterminado; não apresente todo o histórico da conta como SHEIN por causa do alias atual.
2. **Colete nomes e estados sem perder cobertura.** Após os gates, confirme a identidade live da conta e pagine `act_<account_id>/campaigns` com `id,account_id,name,status,configured_status,effective_status`. Faça a passagem padrão sem filtro de estado efetivo e outra explícita com `effective_status IN [ARCHIVED, DELETED]`; limitar a primeira a ACTIVE/PAUSED pode esconder campanhas em processamento ou com problemas. Use `graph_batch_get` do transporte comum para leituras independentes, valide cada child HTTP e siga cada cursor. Persista os lotes sem credenciais e agregue depois por campaign ID único; detecte divergências entre passagens em vez de somar duplicatas.
3. **Conte pelo critério literal solicitado.** Para marcador, teste a presença exata de `(US_APP)`, incluindo parênteses e caixa; não normalize silenciosamente. Para sigla DJ isolada, use fronteiras explícitas, por exemplo `(?<![A-Za-z0-9])DJ(?![A-Za-z0-9])`, com case-insensitive quando apropriado. Separe ACTIVE, PAUSED, ARCHIVED e DELETED pelo estado configurado; não confunda ACTIVE com entrega comprovada. Na resposta por conta, mantenha aliases inequívocos e contas com zero, destaque ativas/pausadas e discrimine histórico. Calcule tudo a partir dos mesmos arquivos persistidos e confira soma por conta, estado e universo; informe corte e fonte. Uma auditoria de nomes não exige coletar financeiro/RPS ou montar o relatório Intraday completo.
4. **Examine os formatos antes de propor um write.** Para inserir marcador antes de um evento, conte e revise separadamente: sufixo exato `- event_add_to_wishlist`, evento final sem separador, evento seguido de COPY/outro texto e evento ausente. Faça essa inspeção antes de apresentar o total como lote pronto ou pedir aprovação genérica: um `replace` de sufixo não cobre todos os formatos. Ausência de evento no nome não autoriza inventá-lo; COPY após o evento não autoriza descartá-lo ou movê-lo silenciosamente. Materialize o nome anterior/desejado por ID e teste preservação literal de todos os trechos não alvo e ausência de marcador duplicado.
5. **Respeite a sequência humana de decisão.** Se o pedido for apenas contar, entender uma imagem ou confirmar entendimento antes de aplicar, permaneça read-only. Uma aprovação de “todas” inclui os estados históricos dentro do universo aprovado; não volte a limitar a ACTIVE/PAUSED nem repita a mesma pergunta de status. Somente uma descoberta material não resolvida — outra operação comprovada ou formato que exigiria inventar/mover conteúdo — justifica uma pergunta nova e específica. Corrija explicitamente uma contagem anterior que misturou operações; não transforme o erro em autorização implícita para reclassificar nomes legados.
6. **Execute e feche por evidência.** Depois do dry-run e do recorte resolvido, use o fluxo name-only sob lease e o journal já existentes, com GET imediato antes/depois e verificação consolidada dos IDs. Compare status, orçamento, lance, horários, filhos e creative IDs; não use formatter de criação para reconstruir nomes históricos. Em formatos legados com COPY ou outro texto após o evento, inserir o marcador imediatamente antes do evento conserva esse texto: testar que o nome desejado é o original com uma única inserção, sem mover COPY para forçar um sufixo novo. Se a Meta recusar edição de um estado terminal, registre a resposta sanitizada e mantenha o pedido resumível; não restaure ou reative para contornar a recusa e não afirme impossibilidade antes da resposta real. Separe “nome confirmado na Meta” de “classificação/reprocessamento validado na SB”: conversa ou print sobre precedência de país é evidência relatada, não especificação comprovada do parser. Correção retroativa não equivale à aprovação de nova regra para criação/duplicação.
7. **Lote de nomes deve sobreviver ao limite do transporte.** Para mutações name-only independentes, o batch do transporte comum deve conter somente POSTs dos IDs congelados com `name` explícito, sem replay automático. Persistir a intenção de cada ID antes do envio, conferir HTTP/body de cada child, registrar seu consumo real de quota e reler todos os alvos do lote, inclusive após erro ou timeout externo. Em interrupção do comando, verificar primeiro se o executor ainda está ativo; depois fazer GET dos IDs `NAME_WRITE_IN_FLIGHT`. Nome já desejado é efeito reconciliado, não motivo para reenviar POST. Retomar o mesmo request e a mesma lease, preservando os alvos ainda pendentes. Para lotes que ultrapassem o limite de uma chamada foreground, usar processo determinístico acompanhado e espera controlada, sem cron agente ou mensagem técnica automática na thread. Ao concluir, comparar a cardinalidade de IDs únicos e invariantes antes/depois, e refazer a auditoria read-only para provar cobertura do recorte, sem tocar no histórico excluído.

## Sigla DJ confundida com país no Smart Bidding

Quando houver pedido autorizado para corrigir `DJ` isolado no produto do nome da campanha, unir somente à palavra seguinte: `DJ Party Light` → `DJParty Light`; `FREE DJ CONTROLLER` → `FREE DJCONTROLLER`. Preservar literalmente prefixo, data, quiz, lance, tracking, COPY e demais marcadores; não reconstruir o nome pelo formatter de novas campanhas. Congelar os IDs do recorte, validar domínio/conta/autoridade, fazer dry-run e executar somente `name` sob lease, com journal anterior ao POST e GET/readback dos nomes e invariantes de campanha/filhos. Testar que a transformação é reversível ao original e não deixa `DJ` como termo separado; comparar status, orçamento, lance, horários e IDs dos creatives antes/depois. Renomeação confirmada na Meta não comprova reprocessamento do país ou atualização histórica na SB; não alterar regras/dados da SB nem prometer prazo de sincronização sem evidência própria. Esta receita não autoriza renomeações futuras ou ampliação do lote sem pedido.

## Renomeação literal agendada

Quando Rodolfo autorizar uma troca de texto no nome de campanhas existentes, preservar literalmente todo o restante do nome; não reconstruir pelo formatter de novas campanhas nem inserir outros campos por inferência. Em agendamento, resolver data/fuso, fixar a lista autorizada de contas por ID, impedir qualquer write antes do horário e refazer o inventário paginado no disparo. Separar ativas/pausadas do histórico terminal. Usar tarefa determinística `no_agent=true`, saída curta em PT-BR e readback da agenda; não publicar wrappers técnicos. Sob lease da conta, persistir nome anterior/desejado e IDs antes do write exclusivo de `name`; reler nome, status, budget, lance, início e filhos, e reconciliar a mesma camada após resposta incerta, sem replay cego. Preservar pedidos de criação e manifests existentes. Testes de literalidade, escopo, horário, drift e resposta perdida: `tests/test_shein_scheduled_name_replacement.py`.

## Correção de número/tracking em campanha existente

Quando o pedido autorizar somente nome + link e preservar o restante, editar os IDs existentes; não criar campanha, conjunto, anúncio, mídia ou alterar budget/lance/schedule/status configurado. Construir o nome pelo `shein_naming.campaign_name`, com a data de início e o quiz/bid reais. Não renomear conjuntos/anúncios sem escopo expresso.

Para conservar o mesmo post e sua prova social ao corrigir UTMs embutidas no link original, usar um pacote AdCreative standalone com `object_story_id=<effective_object_story_id original>` e `url_tags` corrigidos e anexá-lo ao **mesmo ad_id**. `url_tags` não é campo mutável do AdCreative existente: o ID do pacote técnico muda, não o asset nem o post. Os parâmetros de URL do anúncio sobrescrevem chaves duplicadas da Website URL segundo a Meta; o link histórico do post permanece original, enquanto o link efetivo do anúncio pago recebe os parâmetros corrigidos. Não afirmar que o link do post foi editado. Preservar parâmetros não alvo, Page, Instagram, `contextual_multi_ads`, tracking/conversion specs, `source_ad_id` e todas as configurações individuais de `degrees_of_freedom_spec` expostas pela fonte; não usar o normalizador mínimo de clone para descartar features em uma correção.

Não reenviar `standard_enhancements`: a Meta rejeita esse campo legado com subcode `3858504`. Remover somente essa chave descontinuada e preservar cada feature individual. No readback, exigir igualdade de **todos** os campos individuais originais; aceitar features novas materializadas pela Meta somente quando forem exatamente `OPT_OUT`, registrando a normalização. Qualquer mudança em feature original ou novo `OPT_IN` bloqueia o attach e exige reconciliação.

Validar os payloads por `execution_options=[validate_only]` no edge direto de adcreatives e fazer readback de todos os pacotes antes de anexar o primeiro. Persistir imediatamente IDs; após falha, procurar/reutilizar o pacote por ID ou nome determinístico com paginação account-scoped. O edge `/adcreatives` não aceita filtro `name EQUAL`: paginar `id,name`, filtrar localmente e reler o ID exato. Nunca repetir criação não idempotente às cegas. Comparar snapshot antes/depois de campanha, conjuntos, anúncios, posts e tags; relatar `IN_PROCESS`/revisão automática separado de `status=ACTIVE` preservado.

Fontes públicas: Meta Business Help Center `1016122818401732` (URL parameters overriding duplicate Website URL parameters), Graph API v26 AdCreative (campos mutáveis) e Ad (attach de creative_id). Verificação obrigatória: GET do mesmo post nos três anúncios, UTMs alvo sem chaves duplicadas, parents e fields não alvo iguais, normalização de features auditada. Testes de preservação devem reprovar feature original alterada, feature nova OPT_IN, mudança de post e tracking divergente.

## Estratégia de lance e delta explícito

Use os aliases exatos MAXVOL → `LOWEST_COST_WITHOUT_CAP`, COCAP → `COST_CAP`, BIDCAP → `LOWEST_COST_WITH_BID_CAP`. MAXVOL prioriza volume Add to Wishlist nesta operação, não otimização por valor/ROAS. COCAP é meta de custo médio por resultado, não CPA máximo garantido. BIDCAP é teto de lance por leilão, não teto de CPA. Orçamento, custo por resultado e lance são campos distintos.

“Duplicar a MAXVOL e trocar para COCAP com bid X” é duplicação com delta explícito: preservar mídia, copy, público e demais configurações não alteradas; aplicar estratégia e cap somente ao alvo novo; manter a fonte intacta. Sem delta no pedido atual, omitir `bid_strategy` e `bid_usd` da intenção e herdar estratégia e valor reais da API. Em pedidos sucessivos na mesma thread, distinguir uma correção do request ainda aberto de uma nova duplicação: não transportar cap, estratégia, quantidade ou budget de um request concluído, mesmo quando a fonte ou a conta se repetirem. Histórico/memória de ajuste de lance não comprova a configuração atual da fonte nem constitui delta para o novo pedido; conferir fonte × cada alvo no readback e informar o lance efetivamente herdado. Pedir somente o valor/moeda ausente que bloqueia COCAP/BIDCAP; MAXVOL não recebe valor de cap e limpa o cap herdado no alvo quando for uma mudança expressa de estratégia. O alias do nome novo vem da estratégia resolvida do alvo, nunca do rótulo da fonte. Dropdown aberto/hover não comprova seleção salva.

Na rota comum, materializar `bid_strategy` com o alias e `bid_usd` com decimal USD exato, conforme a moeda live. O compiler converte em unidades menores, marca `bid_override=true` e limita `adset_updates` exclusivamente a `bid_amount` + reset de `bid_constraints`. Esse delta SHEIN usa o mesmo Engine v3, sem writer paralelo. QA/readback e pré-ativação comparam estratégia e valor/reset; alteração de targeting ou outro campo não cabe na exceção. Implementação validada offline; serving e aceitação Meta de cada pedido exigem o readback live daquele pedido, sem canário implícito.

## Pausa e reativação de campanhas existentes por lista

Readiness parcial e CDN: `references/status-only-readiness-and-signatures.md`.

1. Classifique o pedido como alteração de status, não criação ou retomada de clone. No contexto de campanhas existentes, “desative” significa `status=PAUSED`, não exclusão ou arquivamento. Resolva thread → conta pelo binding canônico; consulte somente políticas e apontadores necessários ao pedido atual, sem imprimir checkpoints de pedidos concluídos. Não execute o intake de criação para ligar/desligar objetos existentes. Ao reutilizar helpers de snapshot, separe leitura/invariantes dos gates de ativação: pausar não exige rota de anúncio ativa nem horário de ativação, pois esses requisitos podem impedir justamente a interrupção solicitada.
2. Leia a mensagem humana exata e valide autor, origem e permissões com `shein_channel_authority.verify(request, profile, force=True)`. Releia edições e concilie complementos antes de congelar a lista. Extraia os números conforme o formato real: aceite linhas com somente o número ou linhas compactas como `123 CC CP45 v2 14.47%`; nestas, selecione apenas o número inicial, nunca CP, versão ou percentual. Pausar a lista abrange todas as linhas, inclusive ROI positivo; não aplique filtro financeiro implícito. Preserve a lista literal e sua ordem no journal, conte duplicatas e exija cobertura integral antes de resolver IDs. Uma nova mensagem durante a execução recebe identidade e journal próprios; contexto recente citado não é nova autorização.
3. Valide escopo da conta e identidade Meta: nome, moeda, timezone, saúde, tarefas e BM. Status-only não opera o site: não aplique checker de domínio à URL preservada. Resolva credencial em `config['accounts'][account_id]`, sem depender de arquivo legado. Defina a versão Graph vigente antes de importar `ares-meta-common.py` e desempacote `token, field = get_token_from_1password(token_item)`; passar a tupla ao Graph não demonstra token revogado.
4. Pagine `act_<account_id>/campaigns` e faça correspondência somente pelo número inicial completo do nome, antes do primeiro separador; nunca por substring, `COPY C...` ou UTM. Se um número não aparecer, complete a consulta account-scoped com filtro `effective_status IN [ARCHIVED, DELETED]` e paginação antes de classificá-lo como inexistente: a listagem padrão pode omitir históricos. Confirme por GET os IDs encontrados; `DELETED` não é pausa e não pode ser tratado como alvo de reativação status-only. Exija exatamente um campaign ID por número e unicidade global dos IDs selecionados. Conserve o nome real, inclusive padding; número ausente ou ambíguo interrompe a resolução antes de escrever. Uma substituição explícita corrige o mesmo request: preserve a linhagem, registre retirado → incluído e valide novamente o conjunto final.
5. Persista os IDs e o pre-read de `status`, `configured_status`, `effective_status`, `name`, `daily_budget`, `lifetime_budget`, `bid_strategy`, `start_time` e `stop_time`. Para reativar, leia também todos os conjuntos/anúncios e seus estados configurados, pais, horários, bids e `issues_info`: pai ACTIVE não comprova uma rota apta. Exija ao menos uma rota conjunto ACTIVE → anúncio ACTIVE, com início já alcançado e sem término vencido para ativação imediata; preserve os outros filhos pausados. Se não houver rota apta, resolva explicitamente o escopo necessário antes de mudar filhos. Em batch com expansões `ads.limit(...)`, confira também a paginação de cada edge interno; HTTP 200 externo e o limite declarado não comprovam cobertura completa.
6. Use `ares_campaign_v3.coordination.AccountWriterLeaseStore(config['state_root'])`, releia os IDs sob lease e revalide a autoridade antes do write. Preserve a fila canônica se houver outro writer; não sobrescreva sua lease. Registre a intenção por ID antes do POST e altere exclusivamente `status` nos objetos que ainda diferem do destino, pelo transporte comum com guards/quota. Um objeto já no destino é no-op validado, não uma nova alteração.
7. Com `graph_post_once(id, token, {'status': destino})`, salve o resultado e faça GET do mesmo ID antes de qualquer repetição, inclusive após resposta incerta. Ao final, use `graph_batch_get` em grupos de até 50 para reconciliar todos os IDs solicitados; confira cada HTTP child, cardinalidade e igualdade dos campos não alvo com o pre-read. Separe estado configurado de revisão/processamento/entrega efetivos; ACTIVE não comprova gasto. Libere a lease somente depois do fechamento verificado ou registre a pendência resumível.
8. Responda na origem com conta, quantidade confirmada, números alterados ou referência inequívoca à lista, itens que já estavam no destino e preservação comprovada de orçamento/lance/programação. Para pedidos consecutivos distintos, apresente os resultados em bullets separados e não transporte listas ou parâmetros entre eles.

Em lote autorizado pelo mesmo humano, na mesma origem e sobre contas explicitamente resolvidas, revalide a mensagem exata de forma serial imediatamente antes de abrir as lanes independentes e compartilhe essa prova recente e imutável somente nesse recorte. Reconfira o cadastro/autoridade aplicável antes do write de cada conta; nova origem, mudança de autoridade ou retomada posterior exige prova atual. Não dispare GETs redundantes das mesmas mensagens Discord em paralelo por conta/campanha: isso pode esgotar o rate limit e interromper lanes sem qualquer problema de autorização.

Após POST status-only com `success=true`, um GET imediato ainda ACTIVE pode ser leitura transitória. Persista a resposta e os readbacks, faça somente GETs bounded com espera crescente e não repita o POST bem-sucedido nem faça toggle para forçar convergência. Na retomada, reconcilie os mesmos IDs e conclua os já PAUSED sem write; mantenha a camada pendente resumível se a leitura não convergir. Feche o lote com batch GET de todos os IDs congelados, conferindo cada child, status configurado PAUSED e campos não alvo contra o pre-read individual. Regressão deve garantir payload exclusivo `status`, ausência de POST nos ramos de espera após sucesso e uma prova de origem serial por execução; valide também o readback live integral, pois testes offline não demonstram convergência da Meta.

Em ativação status-only, preserve anúncios já pausados quando a campanha tiver outra rota conjunto ACTIVE → anúncio ACTIVE apta no horário solicitado; não reative todos os filhos por inferência nem bloqueie a campanha apenas por um anúncio pausado. Sem rota ativa, resolva o escopo necessário antes do write. Congele também os filhos pausados e rejeite drift dos seus estados. Na comparação de creatives de vídeo, a assinatura de `object_story_spec.video_data.image_url` gerada por `facebook.com/ads/image` pode rotacionar entre GETs sem mudança de mídia: com `creative.id` e `video_id` preservados, normalize somente a query dessa prévia. Nunca normalize Website URL, link efetivo, UTMs, vídeo ou creative ID. Teste aceitação da assinatura renovada e da pausa preservada, além de rejeição de mudança de mídia/tracking/bid/horário e ausência de rota ativa.

### Reativação com ajuste de orçamento na mesma lista

1. Trate como atualização dos IDs existentes, não duplicação. Valide valor/moeda e leia onde o orçamento está configurado: em campanhas CBO com `daily_budget` vigente, o valor informado por campanha altera esse campo. Não converta lifetime em diário nem transfira orçamento de conjuntos para campanha por inferência; esclareça somente essa diferença material quando existir.
2. Congele campanhas e hierarquias do lote resolvido; sob a coordenação da conta, releia ambos e compare identidade e configuração antes do primeiro write. Agrupe os GETs independentes com `graph_batch_get`, validando cada child e toda paginação interna. Preserve nome, lance, targeting, programação, IDs e estados configurados dos filhos.
3. Quando não houver ordem expressa diferente, confirme primeiro o orçamento solicitado em todos os alvos antes de iniciar a etapa de ativação; assim nenhuma campanha pausada é ligada com seu orçamento antigo. Faça `graph_post_once(id, token, {'daily_budget': valor_em_unidades_menores})` somente quando houver diferença, com intenção persistida e GET direto depois. Campanha que já tem o valor é no-op orçamentário, não dispensa a eventual ativação.
4. Antes da ativação, force nova prova de autoridade e releia as hierarquias para confirmar as rotas aptas e ausência de drift configurado. Releia cada campanha imediatamente antes de `{'status': 'ACTIVE'}`, exigindo o orçamento já confirmado. Persista separadamente as fases de orçamento e ativação; depois de falha, reconcilie cada campo no mesmo journal/ID e retome apenas a fase ausente, sem reaplicar campos concluídos.
5. No fechamento, faça batch GET de todas as campanhas e hierarquias; exija `status/configured_status=ACTIVE`, orçamento exato e conservação dos campos não alvo e filhos. Registre `effective_status` à parte: processamento transitório não autoriza repetir o POST nem comprova entrega. Compare listas por IDs, não por posição ou ordem do retorno; normalize apenas metadados voláteis conhecidos, nunca estados configurados, horários ou bids.
6. Gere a resposta do recibo completo: conta, quantidade, números, valor diário por campanha e soma dos `daily_budget` finais somente dos IDs solicitados. Identifique essa soma como orçamento diário do lote, não gasto nem orçamento ativo total da conta. Separe contagens de ativações, ajustes orçamentários e no-ops; não diga que todos os orçamentos foram alterados quando alguns já eram iguais.

## Criação, duplicação e clone

1. Faça GET da conta, campanha fonte e hierarquia dependente quando aplicável.
2. Classifique o modo solicitado; copiar campos para objetos novos não deve ser chamado de clone se a rota não preserva a linhagem da fonte.
3. Feche site, idioma, URL/UTM, copy, criativos, estrutura, bid, budget, status e schedule; materialize sempre `ADD_TO_WISHLIST` e rejeite fonte de clone/duplicação cujo conjunto use outro evento.
4. Reserve criativos e repita a conciliação Drive × Meta imediatamente antes do write.
5. Faça upload sob demanda da mídia nova somente depois que a conta exata do pedido estiver resolvida; para o contrato SHEIN atual, envie apenas a variante vertical em batch paralelo e obtenha IDs Meta prontos. Nunca pre-stagear globalmente nem inferir múltiplas contas.
6. Materialize o manifest e execute validate/plan pelo `meta-campaign-engine-v3`.
7. Execute apenas o pedido autorizado: novas campanhas são construídas PAUSED e, após QA de todo o pedido, o status final padrão é ACTIVE conforme request_defaults aprovado por Rodolfo. PAUSED/revisão expresso prevalece; não aplicar a regra a campanhas existentes.
8. Faça GET/readback consolidado de campanha, adsets, ads, budget, status, schedule, URL/UTM, copy e mídia. Antes de concluir um lote, conte programaticamente os campaign IDs únicos contra a quantidade pedida e confira budget/status/início e prova de mídia de cada campanha; um resumo do primeiro item não comprova o lote inteiro. Se o core concluiu PAUSED e o QA acusou mismatch, confirme primeiro a cobertura dos campos do creative e a frescura do snapshot: uma árvore compacta não comprova drift, e repetir imediatamente a mesma leitura pode reproduzir o falso mismatch. Retome QA no mesmo request somente com leitura completa ou snapshot expirado, comparando os conjuntos de campaign/adset/ad IDs antes e depois. Para o procedimento e falhas transitórias de prévia, siga `references/general-campaign-fast-route.md`, seção `Retomada de QA sem replay de criação`.
9. Em `pure_clone`, verifique o Ad setup real antes de prometer prova social: `source_definition_two_phase` preserva mídia/copy/lineage e a localização do tracking, mas gera posts novos. Declare posts novos no resumo; não descreva a cópia como post/prova social preservados. Somente quando o manifest exigir post existente preservado, compare posts fonte × alvo e leia os contadores diretamente com a identidade da própria Page, não com o token corporativo de Campaign Ops. Carregue somente a seção `Leitura de engajamento de posts usados em anúncios` de `paid-acquisition-operations/references/meta-facebook-login-for-business-token-selection.md`; resolva o Page token uma vez por Page, mantenha-o em memória e agrupe os posts únicos. Não repita a tentativa corporativa conhecida como inválida, nem classifique `code=10` sozinho como falta de scope. `shares` ausente é indisponível, nunca zero.

Falha após possível efeito parcial inicia readback-first com o mesmo request/IDs. Nunca repetir POST não idempotente às cegas.

Conclusão: todos os objetos e deltas do pedido têm IDs persistidos e estado live validado.

## Criativos SHEIN

- Original e tratado são uma única linhagem.
- Upload humano começa `RESERVADO_PELO_GESTOR` e `ares_eligible=false`.
- `01_READY` prova prontidão técnica, não ineditismo ou liberação.
- A pasta EN vigente é resolvida no contrato; a existência dela não cria automaticamente um pool ES.
- Nunca usar criativo EN em anúncio ES como se fosse espanhol.
- Antes de selecionar, cruzar Drive IDs, checksums/fingerprint, inventário e IDs Meta/histórico de uso.
- Pastas humanas `USADOS` são evidência de uso, não um novo status canônico nem fonte elegível.
- Drift Drive-only, inventory-only, status divergente ou filename duplicado fica fail-closed até reconciliação.

Ao responder “quantos criativos existem”, separar obrigatoriamente: linhagens tratadas vivas, tratados em `01_READY`, tratados em pastas `USADOS`, originais físicos em `99_LEGACY` e total físico. Original e tratado nunca são somados como dois criativos. Informar horário/fonte do snapshot. Se o operador mostrar uma contagem divergente da interface, refazer inventário API e identificar a pasta/filtro exatos; não atribuir a diferença a paginação ou limite visual quando o contador não estiver visível na evidência.

Conclusão: cada anúncio usa uma linhagem única, compatível com o idioma e comprovadamente elegível.

## Copy e produto

Na linguagem MGS, copy são os campos Meta `Primary text`, `Headline`, `Description` e `CTA`; criativos são somente imagens e vídeos.

O produto/ângulo mostrado no vídeo deve ser identificado por evidência visual da timeline, não apenas pelo filename de upload. Para inventário em lote, amostrar múltiplos frames por vídeo, revisar todo item e ampliar individualmente qualquer ambiguidade antes de consolidar a lista de produtos.

Conclusão: produto visual, idioma e claim não dependem do nome bruto.

## Relatórios e otimização

Fonte financeira vigente: `references/financial-source-sb-adjusted.md`.

### Contagens retrospectivas e complementos por gestor

Para avaliar o fechamento de campanhas pausadas, use **ROI real do dia fechado**, com `NET_REVENUE` SB e gasto Meta do mesmo dia civil; o ROI estimado que motivou a pausa não define o resultado retrospectivo. Recupere a coorte pelos IDs comprovadamente alterados naquela execução, excluindo as que já estavam pausadas, sem redescobri-la pelo status atual. Preserve essa coorte e o snapshot financeiro em perguntas sequenciais de faixas ou acréscimo de coluna. Se o usuário pedir apenas a quantidade, responda apenas a quantidade; se pedir colunas por gestor, entregue somente o consolidado solicitado em bloco alinhado com total, sem expandir para o relatório Intraday completo. Identifique o ROI como real/fechado e explicite brevemente os limites das faixas. Na coluna adicional de iniciadas, conte dentro da mesma coorte pela primeira entrega comprovada, não por criação ou reativação. Receita de recuperação, reuso do Diário e validações em `references/smartbidding-product-analysis.md`, seção `Coortes pausadas — fechamento e contagens por gestor`.

### Paralelismo do Intraday pontual

Depois de validar autor/origem, gates, identidade Meta e data civil, prepare o request e a sessão Ares isolados; execute a coleta HTTP e a captura DOM RPS como etapas independentes em paralelo quando o preflight visual não tiver bloqueio conhecido. Preserve os interpretadores próprios e a persistência de cada camada; espere ambas concluírem antes de refresh, materialização e validação. Isso reduz a defasagem entre financeiro e RPS sem misturar fontes ou repetir uma camada já concluída. Receita: `references/canonical-report-renderer.md`, seção `Reuso dos coletores do Diário para Intraday de uma conta`.

### Lotes por gestor e fusos diferentes

1. Diferencie aprovação de padrão de pedido de envio: atualizar o layout não publica relatórios; quando o usuário aprovar a amostra e pedir os demais gestores, execute a coleta e entrega das contas desses gestores, sem repetir a amostra já concluída nem pedir nova confirmação do mesmo layout.
2. Congele os bindings solicitados por conta/thread e conte a cobertura por gestor antes da coleta. Em cada identidade Meta, valide ID, nome e moeda e leia o `timezone_name` real; não exija que todas as contas tenham o fuso da primeira. Calcule a data civil e o histórico por conta, pois contas do mesmo lote podem estar em dias diferentes.
3. Persista as fontes por conta e valide as colunas usando as regras efetivas, incluindo as larguras adaptativas já autorizadas. Separe erro de fórmula B.U.% de excesso visual; não recalcule orçamento restante nem peça aprovação de largura novamente para Gasto/B.U.%/Saldo cobertos pela política.
4. Revalide status por GET em lotes limitados, com horário separado do financeiro. Valide relatório e destino; publique por gestor com journal e nonce. Em lote pedido nas threads individuais, entregue o resumo financeiro solicitado por último em cada conta, inclusive sem atividade. Reconcile todas as partes e resumos por GET; na origem, confirme com links, corte e ressalvas, sem repetir os relatórios ou alterar campanhas/agendas.

Receita de coleta, batch GET e recibos: `references/canonical-report-renderer.md`, seção `Lotes Intraday — coleta e publicação recuperáveis`.

### Gate obrigatório — renderer único e vínculo da thread

Em pedido de campanhas ativas agora, selecionar pela configuração Meta `status=ACTIVE`, guardar também `effective_status` e manter as ativas sem entrega ou sem linha SB; gasto positivo e presença no Adgroup não substituem o filtro solicitado. Construir o modelo por left join a partir dos IDs ativos, nunca indexar Insights supondo uma linha por campanha: uma campanha habilitada pode não ter métricas no dia. Confirmar ausências pela receita de `references/smartbidding-product-analysis.md` sem converter receita SB ausente em zero. Interpretar “de agora” como o dia civil em andamento no fuso Meta; não herdar seleção por entrega, data D-1, `closed_day_report` ou `partial=false` de um coletor diário reutilizado. Revalidar os IDs e estados antes da entrega quando a coleta demorar, informando o horário de status separado do financeiro. Fazer o preflight visual em duas etapas: conferir configuração/Gasto/B.U.% assim que disponíveis e, ao concluir o financeiro, conferir também Saldo com sinal, demais células e overrides pelo mesmo formatter do renderer. Consolidar excessos por conta e coluna em uma única pergunta, somente se a política vigente realmente exigir aprovação; não iniciar paginação UI custosa enquanto uma exceção já comprovada impedir a entrega. Preservar fontes e cortes para retomar somente a camada pendente. Um overflow visual não autoriza omitir campanhas, alterar métricas ou declarar o relatório entregue. Diagnóstico e retomada em `references/canonical-report-renderer.md`.

Na descoberta das fontes, seguir esta ordem: binding da thread → catálogo da conta → projeção das políticas efetivas → gate do domínio resolvido → GET da identidade Meta → coleta live. Projetar contrato, registry e checkpoint pelo ID exato da conta/thread antes de imprimir resultados; não carregar o registry completo nem listas globais de bindings das políticas. Recuperar histórico de sessão somente se faltar uma receita ou referência material: buscar a execução exata, extrair apenas os comandos pertinentes e parar a busca assim que a dependência estiver resolvida. Snapshots anteriores servem para esquema ou proveniência, nunca como financeiro atual. Essa sequência evita gastar a janela do Intraday redescobrindo fontes já documentadas. Para diagnosticar a UI do Smart Bidding, retornar somente identidade, período/moeda, cabeçalhos, paginação e linhas já filtradas do recorte solicitado; não despejar `body.inner_text()` completo nem abrir arquivos `*state*.json` como se fossem evidência financeira. Separar captura sanitizada de sessão autenticada conforme `references/canonical-report-renderer.md`, seção `Receita DOM do Adgroup e recuperação por camada`.

Antes de cada pedido e novamente antes da entrega, ler o contrato atual `SHEIN-US-DIRECT.json#/reporting/on_demand_default_layout`. Nas threads Intraday, começar pelo índice `data/ares/discord/shein-intraday-report-bindings.json` para resolver thread → conta e conferir a mesma conta no catálogo `SHEIN-US-DIRECT-accounts.json`, antes de procurar runners ou arquivos individuais. Para relatório read-only, arquivo individual de conta ausente não prova falta de acesso: seguir o binding corporativo vigente e confirmar a conta exata por GET Meta, conforme a receita de coleta integral. Histórico do Discord ou contexto de sessão antigo não substitui o contrato atual; apagar mensagens remotas não apaga automaticamente contexto interno.

Não montar o relatório padrão manualmente nem reutilizar um renderer específico antigo. Após a coleta live, materializar o modelo normalizado conforme `references/canonical-report-renderer.md`, executar `/root/.hermes/profiles/ares/scripts/shein-report-layout.py render --thread-id <ID> --input <modelo.json> --output <report.md>` e, imediatamente antes da entrega, `validate --thread-id <ID> --input <modelo.json> --report <report.md> --receipt <recibo.json>`. Entregar o texto gerado sem reescrever cabeçalhos, tabelas, cores, agrupamentos ou média. Falha de validação bloqueia publicação, não a correção local. O recibo comprova layout/modelo/contrato, não coleta live nem entrega Discord; essas evidências continuam separadas. Contas vazias conservam ambos os cabeçalhos, sem inventar linhas. O renderer é offline: nunca consulta nem escreve Meta/SB/Discord e não altera schedule/cron.

### Histórico supersedido — acréscimos inicialmente autorizados por conta

A aprovação global compacta no início desta skill substitui o escopo exclusivo descrito abaixo. As mesmas leituras Meta agora são exigidas em todas as36contas e os rótulos atuais são Bid/B.R.

Antes de renderizar, consultar também `on_demand_default_layout.account_column_overrides`. Para Yolokfx Conta 02 G006 (`1583000095650153`, thread `1558147479432601670`), Rodolfo autorizou **Bid antes de Gasto** e **Budget R. antes de Receita**. Usar os campos Meta reais e os dois horários, conforme `references/canonical-report-renderer.md#colunas-meta-por-conta--bid-e-budget-r`. Esse recorte não altera as treze colunas globais das demais contas e não autoriza write de orçamento/lance/status. Completar o modelo com as configurações live antes do gate, preservando o financeiro em pedidos de acréscimo.

### Continuidade e alterações incrementais do relatório

1. Para pedido genérico de relatório de qualquer conta de anúncio SHEIN, independentemente de domínio, canal, gestor ou solicitante autorizado, use as catorze colunas do compacto global vigente, seguidas do histórico diário de sete datas e Média 7d. Consulte os `account_report_overrides` vigentes: principal por ROI estimado decrescente e histórico por número crescente são ordenações independentes, preservando todos os IDs e rótulos COPY. Os antigos `account_sort_overrides` ficam como compatibilidade histórica, abaixo da política global vigente e de um pedido explícito autorizado. Modelos históricos de sete ou treze colunas e antigos agrupamentos específicos da conversa não substituem o contrato atual por inferência. Um pedido explícito diferente pode adaptar colunas, agrupamento e ordenação; um complemento do relatório já emitido preserva seu snapshot e recorte. Para Meta × Smart Bidding, carregue `references/smartbidding-product-analysis.md` antes de procurar runners ou snapshots; recupere a referência quando o pedido for explicitamente aquele relatório/modelo. Não remover colunas expressamente pedidas nem trocar agrupamento sem pedido.
2. Distinga atualização integral de complemento: “de agora” exige novas métricas financeiras na mesma janela; “esse mesmo relatório, adiciona uma coluna” conserva seleção, valores, totais e ordem do snapshot e consulta somente o atributo novo. Informe separadamente os horários financeiro e de configuração para não apresentar dados preservados como uma coleta financeira atualizada.
3. Aplique o drill-down expressamente pedido: ao separar campanhas de um produto, mantenha as outras colunas e a ordenação do modelo, substituindo apenas a dimensão Produto pela identificação de cada campanha. Não interprete esse drill-down como mudança permanente de todos os relatórios.
4. Acrescente `Bid` antes de `Custo` e `Orç./dia` imediatamente após `Gasto $` quando essas posições forem solicitadas. Leia configuração real por campanha e seus conjuntos; não derive bid ou orçamento de nomes, gastos ou custo por resultado. A receita das campanhas sem entrega fica separada quando esse for o recorte financeiro aprovado, e campanhas pausadas sem gasto podem ser relacionadas fora da tabela principal.
5. Separe coleta, cálculo e apresentação: persista cada fonte concluída e o consolidado validado antes de renderizar. Corrija falhas de formatação a partir desses arquivos, sem repetir consultas financeiras nem misturar snapshots. Gere cabeçalho, linhas, total e rodapé do mesmo consolidado; calcule a largura de cada coluna pelo maior valor entre cabeçalho e células já formatadas, incluindo quantidade de campanhas e sufixos. Valide IDs únicos, cobertura, ordem das colunas, conservação dos totais e tamanho de cada mensagem completa. Use `references/smartbidding-product-analysis.md` para coleta paralela recuperável, leitura de Bid/orçamento e consolidação financeira.

### Histórico supersedido — padrão anterior de treze colunas e Produto20

O padrão atual é o compacto global de catorze colunas e Produto12 no início desta skill, resolvido pelo contrato vivo. O texto desta subseção documenta somente o estado anterior; não restaure suas colunas, ordenação ou preferência de legenda em relatórios novos. Fórmulas e regras não supersedidas continuam válidas.

No Intraday avulso, fixe a data civil pelo fuso do GET Meta de cada conta, não pelo relógio do Discord ou do gestor. Se houver resumo por conta, publique-o após a última parte e releia ambos no destino antes de confirmar. Use investimento ajustado e receitas da SB conforme o contrato vigente; `Dia` conta desde a primeira entrega e `Média 7d` exclui ROI n/d, sem imputar zero.

Usar cabeçalho curto com conta/período/moeda, tabela alinhada em bloco `text` e rodapé breve. No principal e no histórico, separar todas as colunas com ` | ` (barra vertical ASCII U+007C), sem barras externas, moldura ou linhas horizontais. Rodolfo aprovou a prévia como padrão na thread `1560303769680355525`. Validar posição visual de cada separador, largura Unicode e tamanho de cada mensagem completa; preservar dados, colunas e famílias. Centralizar cabeçalhos e células de R/E, Início, Nº, Quiz e todas as colunas à direita (Gasto até Lance); somente Produto fica à esquerda. No histórico, centralizar todas as colunas, incluindo Média 7d. Usar largura visual Unicode para não deslocar as bolinhas. Fonte do alinhamento: Rodolfo, mensagem `1560315984261287949`. Separar Nº e Produto; produto é rótulo do nome, não prova visual. Limitar a célula Produto a **20 caracteres no total, contando espaços, sem acrescentar reticências ou outro sufixo**; manter uma única linha e largura visual máxima de 20. Rodolfo aprovou esse visual na thread `1560303769680355525`, supersedendo o limite anterior de 25 com `...`. Truncar apenas a apresentação, preservando o produto completo no modelo, na ordenação e na identidade das famílias; não alterar nomes Meta nem unir produtos que passem a ter o mesmo prefixo. Não incluir legenda explicativa por padrão: manter somente rodapé curto com fontes/fórmulas essenciais, corte parcial e limitações relevantes. Ordenar por Produto A–Z e, dentro de cada produto, por famílias: campanha de origem seguida imediatamente por suas cópias em bloco contíguo (ex.: 97 → 113 COPY C97). Ordenar somente as raízes das famílias por primeira entrega crescente, número e ID; entre cópias irmãs, usar os mesmos desempates. A posição abaixo da origem prevalece sobre a cronologia plana; em várias gerações, percorrer pai antes dos filhos, preservando a origem direta no rótulo COPY. Aplicar exatamente a mesma ordem ao histórico. Na paginação, prevalece a política posterior `discord_pagination`: preencher a mensagem com o máximo de linhas completas até o limite real de 2000, preservando a ordem/adjacência da família, mas permitindo que ela continue na mensagem seguinte; não antecipar uma quebra só para manter a família na mesma página. Resolver vínculos apenas pelo marcador COPY explícito, pai único do mesmo produto/conta no recorte; detectar ciclos e origem ausente/ambígua sem inventar nem omitir campanhas. Essa correção posterior de Rodolfo na mesma thread supersede a ordenação plana anterior. Na célula Nº, preservar o número e acrescentar `COPY Cxx` quando esse marcador constar no nome atual verificado da campanha; mostrar a origem direta literal, sem inferir pela UTM ou buscar a raiz recursivamente. Sem marcador, mostrar somente o número, sem afirmar inexistência de cópia histórica. São ajustes de apresentação, nunca autorização de renomear campanhas na Meta. Fontes: Rodolfo, mensagens `1560341636741861550` e `1560341816447082708`. Receita é `NET_REVENUE` SB, Saldo = Receita − gasto Meta; ROI normal e ROI estimado (`REVENUE_ESTIMATED`) permanecem distintos. Quiz e Lance exigem readback real; Lance é MAXVOL/COCAP/BIDCAP ou misto. Sem base, conservar a coluna com `n/d` e explicar, sem inventar nem omitir silenciosamente. Não acrescentar Custo/Res., orçamento ou cards por padrão, salvo pedido explícito.

Período, filtros e agrupamento seguem o pedido atual, sem herdar Health <95%, ordem da imagem ou recorte de outra consulta. Domínios e acesso continuam sujeitos aos gates existentes: independência do domínio na apresentação não amplia autorização. O padrão é on-demand, não cron, nova cadência ou automação. Fonte estrutural: `SHEIN-US-DIRECT.json#/reporting/on_demand_default_layout`; definições, procedimento e histórico: `references/smartbidding-product-analysis.md`.

### Atraso GAM/SB obrigatório no cabeçalho

Todos os relatórios de contas de anúncio SHEIN incluem **⏱️ ATRASO GAM/SB: <Hh MMmin ou Mmin>** em destaque acima da tabela, mantendo as colunas efetivas do compacto definido no início desta skill e no contrato vivo; o indicador não reintroduz colunas históricas. Rodolfo pediu o mesmo indicador do CPV na thread `1560303769680355525`; copiar somente a leitura/apresentação, nunca thresholds, cortes, escala ou automações CAR. Fonte canônica: `SHEIN-US-DIRECT.json#/reporting/on_demand_default_layout/gam_delay`.

Consultar read-only `POST /estimated/delay` pelo helper Smart Bidding com `publisherIds` reais do domínio autorizado do relatório e moeda correspondente; usar `totalMinutes`, salvar horário da observação e escopo. O indicador é atraso dos dados GAM conforme reportado pelo SB, em nível de publisher, não atraso individual de campanha nem medição direta pela API GAM. Em múltiplos publishers, separar leituras. Sem leitura válida, negativa/não finita ou falha, mostrar `n/d` com motivo; zero somente se a fonte retornar zero válido. Em complemento, preservar o financeiro e declarar o novo horário; em relatório histórico, não chamar a leitura atual de atraso histórico. Receita/Saldo/ROI podem estar sujeitos à defasagem; não compensar valores artificialmente. Procedimento e teste live em `references/smartbidding-product-analysis.md`.

### Rota curta para Estimated Health — YOLO por gestor

Para listar campanhas YOLO abaixo de Estimated Health e completar Gasto, Custo/resultado, ROI, ROAS e Início, execute o runner account-scoped `/root/.hermes/profiles/ares/scripts/shein-health-report.py --manager g00N --account <ID exato do contrato> --output <diretório do pedido>`. Faça `--self-test` ao validar manutenção da rota. O runner valida domínio, binding do gestor, identidade Meta, data/moeda, evento web Add to Wishlist, paginação, custo da action exata e primeira entrega; coleta Meta/SB em paralelo e gera `report.json` + `report.md`. Seu renderizador legado de sete colunas não é o padrão vigente e não deve ser entregue como relatório final genérico: reutilizar a coleta e completar Receita, Saldo, ROI est., Quiz e Lance com a receita account-scoped da referência, renderizando as catorze colunas efetivas do compacto vigente e o histórico de sete datas logo abaixo, conforme o contrato atual; não restaurar as treze colunas originais do modelo histórico. É on-demand/read-only, não cron nem campaign writer. Preservar o filtro explicitamente pedido e a separação de sem-base; não converter ausência de denominador em 0%. Usar essa rota somente quando a seleção pedida for por Health: aumentar o threshold não transforma o runner em coleta completa por produto, pois campanhas sem denominador ou sem correspondência SB continuam fora da seleção.

Não redescobrir endpoints em relatórios CAR/CPV nem carregar registry completo. Reutilizar coletores e renderer existentes; quando o runner disponível for D-1, permitir somente a adaptação local e restrita de período, sessão, proveniência e semântica Intraday descrita em `references/canonical-report-renderer.md`, seção `Reuso dos coletores do Diário para Intraday de uma conta`. Essa adaptação fica no scratch exclusivo do pedido, sem editar scripts produtivos, inventar outro coletor ou remover asserts de identidade/cobertura. Para continuidade, filtrar registry/checkpoint em código pela chave/thread e carregar somente os apontadores pertinentes. Se apenas completar uma coleta anterior, reutilizar o snapshot ou declarar explicitamente a atualização integral.

Todo relatório informa:

- período e timezone da conta;
- moeda;
- fonte Meta e, quando houver ROI, fonte de receita;
- conta/alias e gestor;
- data de início da campanha nos cards e na tabela consolidada: usar a primeira data com entrega comprovada por Insights (impressões ou gasto), no fuso da conta; não substituir por `created_time`, data no nome ou schedule atual; sem evidência, mostrar início de veiculação não confirmado e identificar o schedule separadamente;
- fórmula de ROI/ROAS/custo;
- limitações e divergências.

Não somar contas com moedas ou janelas incomparáveis. Não ativar cron, corte, escala ou otimização automática porque outra operação possui essa regra. Até existir política SHEIN própria, relatórios e ações são on-demand por gestor.

Antes de culpar a campanha por queda, conferir anomalias de entrega, monetização e join de receita quando essas fontes estiverem disponíveis. Ao interpretar Est.Health de 0%, distinguir ausência de denominador de zero calculado por divergência CDP/GAM; conservar ROI real e estimado separados, sem converter o alerta de mensuração em diagnóstico causal do criativo ou autorização de corte. Aplicar a verificação dos contadores em `references/smartbidding-product-analysis.md`, seção `HEALTH separado de ROI`.

Para análises SHEIN de campanha, criativo e produto, carregar `references/smartbidding-product-analysis.md` quando envolver Pricing, HEALTH, ranking de produtos ou mudança de regime de monetização.

Para análises SHEIN de campanha, criativo e produto:

- reconciliar Meta e Smart Bidding por `CAMPAIGN_ID` + conta, comparando `spend` Meta com `INVESTIMENT` antes de calcular ROI;
- filtrar novamente o campo `DATE` retornado pelo Smart Bidding, porque janelas ISO em UTC podem incluir a data civil anterior da conta;
- calcular o ROI líquido reconciliado como `(NET_REVENUE - spend_Meta) / spend_Meta`, comparando e declarando a diferença para `INVESTIMENT` SB; usar `REVENUE_ESTIMATED` em vez de `NET_REVENUE` somente na coluna ROI estimado. Agregar numeradores e denominadores do mesmo conjunto de campanhas antes de calcular percentuais; tratar `purchase_roas.omni_purchase` da Meta como sinal complementar, não como substituto da receita líquida;
- não usar `PRODUCT` vazio nem nome de campanha como prova visual final: o rótulo do nome é provisório até revisar a mídia;
- quando `GET /<video_id>?fields=source` retornar HTTP 200 sem `source`, usar `GET /<video_id>/thumbnails`, amostrar quadros distintos do início/meio/fim e manter o produto como não validado se a variedade visual for insuficiente;
- ROI externo existe no nível de campanha/ad set quando o tracking não carrega identidade do anúncio; nesse caso, ranquear criativo por ROAS Meta e gasto, mostrando o ROI apenas como contexto da campanha, nunca como ROI direto do asset.

Conclusão: recomendação ou write usa dados do mesmo período, moeda e chave de junção.

## Discord

### Acompanhamento comum das landing pages

A rota SHEIN de criação/duplicação permanece exatamente a atual: não carregar referência de acompanhamento, não preparar fila/landing, não trocar o transporte da resposta e não adicionar wrapper/callback. Criar, validar e responder normalmente; somente um processo independente posterior pode consumir a conclusão já existente. O isolamento e o estado vigente vivem em `data/ares/meta-ads/policies/direct-traffic-landing-followup.json`; o acompanhamento usa leitor externo da entrega nativa, GET da resposta e provas já salvas, sem modificar pedidos ou consultar novamente a Meta. A integração antiga pela barreira de resposta foi supersedida por Rodolfo e retirada. Somente o processo separado usa `direct-traffic-cbo-operations/references/landing-followup.md`; nenhuma herança CAR de budget/lifecycle/evento, nenhuma disputa de lane/quota com campanhas e nenhum alerta do acompanhamento ao gestor.

### Fechamento de criação e duplicação

Após validar o lote inteiro, responda com confirmação curta de fonte + quantidade + conta e bullets de números novos, orçamento diário por campanha e total do lote, início no fuso verificado, lance efetivamente herdado/aplicado, status e quantidade real de anúncios validados. Separe a ressalva de posts novos/prova social e qualquer normalização de público comprovada; não declare cópia literalmente idêntica quando houver omissão de flags. Use as árvores finais e a prova de QA como fonte, não os números previstos pelo dry-run nem a cardinalidade do pedido anterior. Data futura com status ACTIVE significa habilitada/programada, não entrega já comprovada.

Separe conclusão operacional de cumprimento do SLA: confira `phase`, `activation_result.trees`, cobertura de `media_qa` e `original_request_e2e_ms` antes de classificar o resultado. Um readback final pode terminar após o alvo mesmo com ativação já concluída; nesse caso, confirme o estado real validado e preserve a medição de atraso, sem anunciar SLA cumprido, repetir ativação ou abrir continuação desnecessária. Somente o estado efetivo `ACTIVATION_DEFERRED` com revisão pendente segue a receita de continuação; não o deduza apenas da duração total. Não altere relógio, limite ou manifests para reconciliar essa diferença.

Distinga orçamento do lote, delta do request e orçamento ativo total da conta. Some os budgets dos IDs novos verificados para informar o lote; não calcule o delta autorizado subtraindo dois snapshots globais da conta, pois outras campanhas podem mudar entre as leituras. Quando informar o total ativo da conta, use o readback consolidado e identifique-o separadamente do lote.

- Responder na thread atual.
- Toda thread inclui Zeus e Rodolfo; a lista operation-scoped adiciona Geizian e o gestor do canal.
- Confirmar membros somente por readback real.
- Título: 3–6 palavras, assunto + contexto; não sobrescrever título manual.
- Responder no destino vigente do tipo de pedido: criação na sua origem e relatório on-demand na thread vinculada à conta. Não criar ou ativar novas rotas de relatório/otimização por inferência; preservar o histórico e os títulos manuais.
- As seis threads fixas deletadas por Rodolfo não podem ser recriadas por inferência ou recovery.

Conclusão: resposta, thread e participantes pertencem ao canal/gestor corretos, sem reabrir rotas removidas.

## Pitfalls

1. Herdar `1×1×3`, evento, bid, data ou lifecycle de Creditoparaveiculo só porque ambos são tráfego direto.
2. Tratar autorização de campanha como autorização de billing, credencial ou pixel.
3. Considerar `01_READY` ou uma pasta `USADOS` prova suficiente de elegibilidade.
4. Misturar os três sites sem registrar idioma e URL final por anúncio.
5. Reutilizar conta/perfil de outro gestor para contornar falta de acesso.
6. Criar cron/otimização recorrente a partir de um pedido pontual.
7. Reportar ROI sem fonte de receita, período, moeda ou timezone comparáveis.
8. Usar o pacote legado G005 `prepare-live/materialize` no intake normal de outros gestores ou criar um fast lane RODO/G002. Todo pedido equivalente usa `campaign --input` e o mesmo core. Resolver perfil/autoridade/conta/canal; não remontar manifest, editar scripts ou redescobrir a BM durante a transação.
9. Declarar targeting literalmente idêntico após native copy sem comparar GET fonte × alvo. A Meta pode omitir `targeting_automation.individual_setting` mesmo após update com o targeting exato. Preservar `age_range` e `user_age_unknown` expostos pela fonte, reconciliar somente o alvo e registrar qualquer normalização residual; não remover esses campos presumindo que são output-only. Post ID igual comprova preservação do post, mas não substitui contadores sociais quando `pages_read_engagement` estiver indisponível.

## Auditoria read-only de UTM duplicada

- Transcrever o `utm_adgroup` literalmente da evidência e resolver o site pelo contrato antes do gate; não inferir a campanha somente pelo número contido na UTM.
- Para busca em todas as contas SHEIN autorizadas, usar o catálogo account-scoped, confirmar identidade live e paginar anúncios com campanha, conjunto e creative (`url_tags`, `object_story_spec`, `asset_feed_spec`, `link_url`). Aplicar `url_tags` sobre os parâmetros da URL ao determinar o tracking efetivo; ocorrência somente no nome do conjunto não prova UTM no destino.
- Incluir uma passagem explicitamente filtrada por `effective_status IN [ARCHIVED, DELETED]`, com paginação completa. A listagem padrão pode omitir origens arquivadas que reutilizam a mesma UTM e produzir falso negativo; informar separadamente duplicidade histórica e campanhas atualmente aptas a entregar.
- Persistir lotes de evidência sem credenciais, agregar por UTM + campaign ID único e validar cobertura do catálogo. Fazer GET dos IDs exatos antes do resumo; múltiplos anúncios do mesmo conjunto/campanha não são múltiplas campanhas duplicadas. Não alterar tracking por um pedido de localizar.
- Testar cobertura integral das duas passagens, unicidade dos campaign IDs, precedência de `url_tags`, ocorrência da UTM em destino e igualdade de conta/nome/status no readback. Procedimento exercitado em consulta live com ambas as passagens completas e duplicidade histórica confirmada.

## Verificação

- [ ] Contrato SHEIN vivo carregado
- [ ] Canal, gestor, conta e perfil reconciliados
- [ ] Site e idioma compatíveis com copy/criativos
- [ ] Objetivo/evento fixos `OUTCOME_SALES` / `OFFSITE_CONVERSIONS` / `ADD_TO_WISHLIST`; estrutura, bid, budget e schedule resolvidos
- [ ] Authority do pedido confirmada sem ampliar escopo
- [ ] Criativos reservados e conciliados Drive × Meta
- [ ] Engine v3 validate/plan concluído para criação/clone/lote
- [ ] Write mínimo e GET/readback completos
- [ ] Período, moeda, timezone e fontes declarados em relatório
- [ ] Zero herança implícita de CAR/CPV ou de outro gestor
