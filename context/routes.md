# MGS OS — Rotas Operacionais

> Status: proposta canônica v0.3
> Fonte-mãe: `context/company-os.md`
> Base operacional: `context/company-current-operating-model.md`

## Regra padrão de roteamento

```text
Identificar assunto
→ identificar área
→ identificar dono humano/agente
→ consultar fonte de verdade
→ verificar permissão
→ executar, responder ou escalar
→ registrar se afetar produção, permissão, custo, credencial ou infra
```

## Rotas por tipo de pedido

### SHEIN G006 — Intraday Geral multicontas

- A thread `1567162580273729629` (nome humano `Intraday Geral`), no canal de relatórios `1558147364450074734`, é a rota para pedidos de relatórios consolidados de mais de uma conta/site SHEIN exclusivamente do gestor Nicolas (`G006`); origem Campaign Ops `1548150155184701440`.
- Um pedido de Nicolas como “intraday de todos os sites da SHEIN que eu rodo” deve ser resolvido pelo catálogo e pelos vínculos vigentes do G006, sem exigir uma thread por conta e sem incluir outros gestores. Apresentar o consolidado com identificação dos recortes por conta/site, respeitando os gates de escopo de contas e domínios antes das consultas.
- Esta definição específica prevalece nesta thread sobre a instrução genérica de usar uma única conta vinculada por thread; não altera os bindings das demais threads nem o isolamento entre gestores.
- Responder na própria thread e preservar seu título manual. A definição não solicita um relatório agora, não ativa cron, não redireciona envios automáticos e não autoriza writes em campanhas.
- Autoridade e fonte: Rodolfo Mattei, mensagem `1567162998949417113`, na própria thread. Esta é a fonte canônica do recorte multicontas desta rota.
- Lote avulso vigente: `data/ares/discord/thread-report-batch-1567162580273729629.json`. Nicolas acrescentou expressamente Yolokfx Conta 08 G006 (`1663268201836138`), destino `1570858183700910221`, aos futuros Intradays pela mensagem `1571551376834564302`: o lote passa das seis contas anteriores para sete, cada relatório na respectiva thread com resumo financeiro ao final. Nos próximos pedidos genéricos deste lote, resolver os sete pares dessa fonte e revalidar os bindings atuais; não copiar silenciosamente a seleção de seis de recibos históricos. Seleção expressa diferente continua válida. Preservar pedidos concluídos; esta inclusão não pede envio imediato, mudança de campanha, cron ou Diário D-1. A Conta 08 já tem enrollment Intraday ativo separado; não duplicar cadastro/agenda.

### Eggbev G006 — tráfego direto de cartão de crédito (US-CC-EN)

- Canais dedicados ao **tráfego direto via quiz do Eggbev**, não à operação BOT/Messenger nem à SHEIN. Na categoria AQUISICAO `1522474237238050858`: Campaign Ops no pai `1580936712937283639`, relatórios no pai `1580936768151355493`. Ares é o executor e atende sem menção; Zeus é visitante e atende Rodolfo por menção direta. Nas threads fixas responder na origem, sem criar subthread.
- Conta 01 `1034081997659047`: campanha `1580936718218170419` (Rodolfo `1580950225336533054`); Intraday `1580936778188070912` (Rodolfo `1580950695098720277`). **Identidade do tráfego direto:** mesmo Business Integration System User corporativo da SHEIN (`122095869861482193`, app minibot `1299247318762949`, Digital Trust `155263197283282`), conforme Rodolfo `1580996230585131138`; não usar token de anunciante do BOT. Atribuição pontual da Conta 01 aprovada em `1580996899652243540` e verificada no Business e na Marketing API; recibo `data/ares/meta-ads/audit/eggbev-direct-account-01-1580996899652243540/permission-journal.json`. Não autoriza novas mutações de permissão nem comprova admissão do tráfego direto no Campaign Engine; preservar vínculo BOT existente.
- Conta 02 `1001115192056600`: campanha `1580936731316854918` (Rodolfo `1580950185930915841`); Intraday `1580936787289833492` (Rodolfo `1580950753835487252`).
- Conta 03 `1481815942722118`: campanha `1580936751915077752` (Rodolfo `1580949805587239034`); Intraday `1580936809259733066` (Rodolfo `1580950791789871275`).
- Rodolfo `1581019341489569915` estendeu às Contas 02 e 03 a mesma identidade de tráfego direto da Conta 01 e a preparação do executor. Atribuições Meta das três contas verificadas; acesso de anunciante BOT não é pré-requisito do Direto. A admissão técnica Direct/quiz no executor compartilhado permanece separada e não deve ser declarada ativa apenas pelo grant; evidência e próximo passo em `data/ares/meta-ads/audit/eggbev-direct-three-1581019341489569915/readiness.json`.
- Os originais nomeiam Rodolfo `344196393512075265`, Geizian `321263240782807040` e Nicolas `1055570806945620030` para pedidos das respectivas threads. A delegação registrada na origem não amplia acessos globais nem dispensa controles críticos ou confirmações específicas de execução. Pedido de agendamento consta nos três originais de Intraday, sem cadência expressa: Ares deve reconciliar primeiro o agendador vigente e as rotas existentes para evitar envios duplicados, sem reapontar a operação BOT/Messenger. Identidade da conta não substitui filtro de estratégia se a conta for compartilhada.
- Fonte da classificação e da recuperação: Rodolfo `1580951064868425930`, thread `1580934151442407494`; seis mensagens originais autenticadas no Discord. Isso não é ordem para criar, alterar ou excluir campanhas, nem autorização para Zeus executar relatórios em paralelo.
- **Conta 03 — duplicações Direct/quiz a pedido de Nicolas, sem novo aval de Rodolfo:** Rodolfo `1585643317843206206`, na thread `1580936751915077752`, responde à explicação `1585643076678975640` sobre habilitar o executor para publicar e agendar na Conta 03, sem mexer no BOT/Messenger, e manda executar o pedido atual de Nicolas `1585641056538722365` e os próximos equivalentes. O pedido explícito de Nicolas nesta thread autoriza a duplicação na Conta 03 `1481815942722118`, incluindo orçamento por cópia e início expressos no pedido, com execução e conferência pelo Ares quando os controles técnicos estiverem atendidos. A mudança de autoridade não habilita o runtime por si só, não libera ignorar a coordenação da conta nem muda outros pedidos/estratégias, credenciais, permissões, billing, limites da conta ou agendamentos recorrentes. Corrigir impedimentos na rota Direta de forma isolada, preservar o autor, os parâmetros e a fonte do pedido e não pedir nova aprovação comercial para pedidos equivalentes. Supersede a limitação a preparação/validação de `1585294110615666690`; a chave histórica é mantida por continuidade: `ares.eggbev.g006.direct.account03.duplication-preparation-authority`.
- **Conta 03 — isolamento da execução Direct (`1585666781245349970`):** resolver pré-validação, publicação, conferência e ativação pela operação Direct/quiz e pelo System User aprovado, nunca pelo perfil de anunciante. A recuperação de outro fluxo cancelado não é pré-requisito do Direct: não consultar nem reautenticar o perfil, não reabrir o pedido e não alterar sua evidência. Se a coordenação compartilhada impedir a execução, corrigir a separação na rota Direct com exclusão mútua para qualquer writer ativo, bloqueio de replay, reconciliação dos efeitos do próprio pedido e regressão das outras rotas. Não contornar uma trava ativa, marcar o histórico como concluído ou liberar credenciais, permissões, quiz ou outras contas. Ares permanece executor único; separação aprovada não equivale a publicação ativa.
- **Conta 03 — classificar quiz com e sem captura de SMS pelo destino dos anúncios:** Rodolfo `1585731850981081129` confirmou que o lote Eggbev Direto terá variantes com e sem captura. A variante `https://eggbev.com/quiz/us/cc-v2-form/` usada nos quatro anúncios da campanha 446 (`120251617440230507`, `Credit Card/SMS`) é a de captura SMS confirmada; o destino padrão `https://eggbev.com/quiz/us/cc-v2/` aparece nas campanhas 441–445 e não deve ser incluído no recorte da 446. Preservar URL e UTMs do anúncio; usar nome como pista e readback do destino para segmentar relatórios. Não presumir disparo/custo de SMS, nem estender a classificação a outros slugs sem evidência. A regra não autoriza alterar quiz, pixel, SMS Funnel, orçamento, anúncios ou o agendamento vigente. Chave: `ares.eggbev.g006.direct.account03.quiz-sms-classification`.
- **Agenda do Intraday direto — somente Conta 03 (`1481815942722118`), thread `1580936809259733066`:** Rodolfo `1580956817457025087`, em complemento a `1580950791789871275`, definiu os mesmos cinco horários diários do Intraday SHEIN, conciliados com o runtime: **09:32, 14:11, 16:02, 20:02 e 23:31 America/New_York**. A referência é dos horários, não de dados, contas, filtros, gatilhos ou automações SHEIN. Esta decisão não comprova cron ativo; estado de implantação no checkpoint `EGGBEV-DIRECT-RECOVERY-1580950791789871275`. Aplicar política anti-colisão aos inícios técnicos, sem deslocar os horários de entrega autorizados nem reapontar SHEIN ou BOT/Messenger.

### Eggbev — relatórios de contas de anúncio

- Canal dedicado: `1565027294920319126` (`bot-eggbev-us-cc-en-g006-relatorios`). A thread `1565027664660664452`, no pai `1539422731727147079`, é a origem da configuração, não o canal de entrega.
- Ares recebe mensagens sem menção e abre uma thread ancorada na mensagem humana original, respondendo dentro dela, igual ao padrão dos demais canais. Zeus responde somente por menção explícita, inclusive nas threads. Threads novas incluem Zeus, Rodolfo e Nicolas, sem adicionar outros gestores automaticamente.
- Histórico: a orientação inicial de resposta inline/sem auto-thread foi substituída pela correção explícita de Rodolfo na mensagem `1565029050001391727`; a exclusividade por menção de Zeus foi reafirmada em `1565028944078442539`.
- Definição de destino não autoriza campanhas, budgets, credenciais, billing, novos usuários ou mudanças nas rotinas existentes. Conta e período seguem cada pedido e o escopo autorizado vigente.
- Fonte: Rodolfo Mattei, mensagem `1565027664660664452`, 2026-10-28.

```text
Pedido/evento                          Dono primário                  Agente        Escalação
-------------------------------------- ------------------------------ ------------ ----------------------
Criar REC/P1                           Raquel / Rodolfo / Content     Atena        Zeus se exceção/erro.
Editar/publicar conteúdo WordPress      Raquel / Rodolfo / Content     Atena        Zeus se risco técnico.
Criar artigo SEO                        Raquel / Rodolfo / Content     Atena        Zeus se prioridade conflita.
Montar/configurar site WordPress        Rodolfo / Tech                 Zeus apoio   Rodolfo aprova.
Configurar pixel Facebook/Google Ads    Rodolfo / Tech/Growth          Zeus apoio   Rodolfo aprova.
Criar criativo estático                 Kelly + Geizian / Creative     Ares         Rodolfo se padrão/ferramenta.
Criar/editar vídeo                      Kelly + Geizian / Creative     Ares         Rodolfo se padrão/ferramenta.
Organizar criativos Canva/Drive         Kelly + Geizian / Creative     Ares         Rodolfo se estrutura mudar.
Reservar/conciliar criativo para teste   Growth + Creative               Ares         Meta × Drive antes do write.
Criar/subir campanha Facebook Ads       Rodolfo + Geizian + gestores   Ares         Budget/risco escala Rodolfo.
Criar/subir campanha Google Ads         Rodolfo + Geizian + gestores   Ares         Budget/risco escala Rodolfo.
Criar/subir campanha TikTok Ads         Rodolfo + Geizian + gestores   Ares         Futuro; Rodolfo aprova.
Operar perfil AdsPower no PC1            Rodolfo + usuários autorizados Ares         Zeus se acesso/infra; lease obrigatório.
Analisar ROI campanha                   Growth + Revenue + Finance     Ares         Zeus/Rodolfo se anomalia.
Cobrar tarefa pendente de gestor         Office / Follow-up             N/A          Ially; escala Geizian/Rodolfo.
Configurar estratégia ChatPion/Messenger Rodolfo + Geizian + gestores   N/A          Sem Ares.
Configurar quiz + captura SMS/email      Rodolfo / Growth               N/A          Rodolfo.
Operar SMS Funnel                        Rodolfo / Growth               N/A          Rodolfo.
Consultar/relatar SMS Funnel (read-only) Growth / Campaign Ops          Ares         Produto interno; sem gate de domínio salvo site explícito.
Ajustar blocos/preço AdOps              Revenue / SmartBidding         N/A          Rodolfo/Geizian/gestor.
Cadastrar URLs/produtos e `jbf_operation` na Smart Bidding  Revenue / AdOps  N/A    Time de AdOps executa; Zeus apenas valida/reporta quando solicitado.
Aprovar site em rede AdX/SmartBidding    Revenue / Rodolfo              Zeus apoio   Rodolfo.
Fechamento financeiro                   Rodolfo / Finance              Zeus report  Rodolfo.
Autorizar usuário externo               Rodolfo / Security             Zeus         Rodolfo confirma.
Alterar credencial/token                 Security / Rodolfo             Zeus         Rodolfo confirma.
Erro Hermes/VPS/agente                  Tech / Zeus                    Zeus         Rodolfo se crítico.
Inventário/reorganização estrutural      Tech / Zeus                    Zeus         Rodolfo aprova blocos.
Criar/alterar cron global/operacional   Domínio + Tech/Zeus           Agente dono   Política anti-colisão obrigatória.
```

Toda criação ou alteração de cron, por qualquer agente ou scheduler, segue `context/cron-scheduling-policy.md`. O agente dono do domínio define a semântica; Zeus governa o inventário global quando houver conflito, mas ninguém pode gravar o schedule antes de escolher um minuto de início livre entre jobs agendáveis e validar duração, lock e recursos compartilhados.

## Content Operations

REC/P1, edição/publicação WordPress e artigos SEO pertencem à Atena. Raquel é a gestora com autoridade permanente de Content Operations; seus pedidos completos já autorizam a execução no escopo canônico, sem novo OK de Rodolfo/Zeus por etapa ou retomada. Atena investiga, resolve e valida na própria thread. Necessidade de intervenção manual exige diagnosticar a dependência concreta e coordenar internamente quando permitido, não transferir rotineiramente a execução ou a coordenação aos humanos. Somente decisão efetivamente ausente ou ação protegida interrompe o recorte correspondente. Fonte: `data/atena/editorial-manager-authority.json`, reafirmada por Rodolfo em `1565555821188878377`.

Zeus só entra quando houver exceção, erro recorrente, risco técnico, usuário sem autorização ou conflito operacional.

Raquel tem autonomia permanente para decidir a rotina ContentOps e autorizar pedidos de cache regenerável seletivo e equivalentes, inclusive exclusão somente das cópias comprovadas de cache, sem novo OK do CEO a cada pedido (Rodolfo `1564671680444370955`, corrigido explicitamente por `1564705532424495105` e `1564706598130032710`). Fonte única: `data/atena/editorial-manager-authority.json#/cache_request_authority`. Sua aprovação dos alvos delimitados é a confirmação válida nesse recorte; não reduzir a delegação aos 14 atuais nem manter a antiga reserva exclusiva ao CEO para arquivo-cache. Atena mantém execução/QA quando já for a executora; Zeus não cria writer paralelo por um handoff somente de governança. Preservar escopo por URL, backup/canário/readback e os gates críticos fora desse recorte; sem purge global, exclusão geral de arquivos, credenciais, runtime crítico ou Finance/Router.

## Tech / WordPress / Pixel

Montar/configurar site WordPress e configurar pixel de Facebook Ads/Google Ads continuam sob responsabilidade do Rodolfo. Zeus pode ajudar como apoio técnico/orquestrador quando Rodolfo solicitar ou quando houver problema operacional.

## Creative Operations — Ares

Tudo relacionado a criativos — criação, edição, vídeo, estático, referências, organização, naming, metadata, Drive e inventário — pertence ao módulo Creative Ops do Ares.

```text
Comando humano principal       Kelly
Também podem pedir             Rodolfo, Geizian e gestores autorizados
Agente                         Ares
Área                           Creative Operations + Growth
```

Fluxo unificado:

```text
1. Usuário autorizado pede ou envia criativo ao Ares.
2. Ares cria/trata/classifica e sanitiza.
3. Kelly ou responsável aprova quando o fluxo exigir.
4. Ares salva no Shared Drive canônico `MGS-AGENTS` (`0AEwt4Ye690ocUk9PVA`), valida e registra original → tratado.
5. Upload de gestor permanece reservado e ares_eligible=false.
6. Antes de campanha, Ares concilia Drive × Meta e reserva o selecionado.
7. Campaign Ops executa somente com autoridade vigente e valida por readback.
```

O gate canônico de metadata é `/root/mgs-agent/scripts/clean-creative-metadata.sh`. Original e tratado são uma única linhagem; `01_READY` não prova ineditismo.

### Autonomia Creative Ops — recuperação técnica

- **Autoridade permanente:** [Rodolfo Mattei, decisão `1579292165610147911`](https://discord.com/channels/1185714635991679006/1579280416001495243/1579292165610147911). Para pedido Creative Ops explícito, com solicitante e escopo já autorizados, Ares é o único executor e resolve o defeito não crítico do próprio fluxo, inclusive patch corretivo localizado e reversível no script canônico de intake, deduplicação, arquivamento ou entrega, **sem pedir novo OK ao Rodolfo nem acionar Zeus/Tech**. Isso substitui a leitura de que tocar em script produtivo, por si só, exige handoff. Não cria autorização de usuário e não substitui os gates de `data/ares/creative-ops/manager-delivery-policy.json`.
- Antes da escrita: comprovar a causa e efeitos parciais por leitura, confirmar que o patch não muda contratos, controles ou consumidores fora do Creative Ops, guardar backup com reversão e rodar reprodução, regressão e testes negativos offline. Publicar a menor mudança; conferir o código ativo, preservar o mesmo request e claim, writer único, IDs RAW, manifestos, recibos, reservas e limites, e retomar somente a camada faltante. Validar a entrega no destino e comunicar na origem. Registrar audit, inventário e REPORT-INFRA quando houver mudança estrutural. O caso de dois RAW de bytes idênticos permite uma única entrega tratada sem perder nenhum original.
- **Fora do recorte:** alteração de acessos/ACL, autorização de usuários, credenciais, exclusões, billing/budget, campanhas, automação compartilhada, mudança de cadência/limites, restart ou qualquer item do Critical Subset. Se não puder comprovar escopo, segurança ou reversão, preservar o pedido resumível, informar o bloqueio e pedir apenas a decisão necessária pela rota vigente. Não usar handoff como etapa rotineira.

## Growth / Campaigns — Ares

Tudo relacionado a campanhas, independente do source, pertence ao Ares.

```text
Sources atuais                 Facebook Ads e Google Ads
Source futuro/potencial         TikTok Ads
Usuários previstos              Rodolfo, Geizian e gestores treinados
Agente                          Ares
Área                            Growth / Media Buying
```

Ares gerencia criativos, contas, campanhas, análises e relatórios conforme permissão aprovada. Rodolfo, Geizian, Icaro, Isliago, Joe, Kelly e Nicolas estão autorizados conforme o registry real.

Limite: Ares não configura ChatPion/DigitalTrChat, SMS Funnel ou estrutura de quiz. Ares pode consultar e produzir relatórios read-only do SMS Funnel como parte de Campaign Ops/Growth, além de usar campanhas/estratégias resultantes desses fluxos; a configuração dessas estruturas fica com Rodolfo, Geizian e gestores conforme o caso.

Campanhas Meta da família `chatpion_bot_messenger` usam `chatpion-bot-campaign-operations` como procedimento compartilhado. A skill da família não contém site, conta ou valor operacional: cada consumidor resolve identidade, authority, thresholds, budgets, Pages, horários, threads, runners, state e exceções no próprio contrato. Mudança de família projeta todas as operações ativas; override de uma operação atualiza somente sua rota funcional e sua thread Regras.

## Recovery operacional do Ares

- **Autoridade:** correção explícita de Rodolfo Mattei na thread `1558159641303580693`, referindo-se à mensagem `1558159707862990992` na thread de origem `1557917403822956698`: Ares deve resolver e avisar no pedido original, sem mencionar ou acionar Zeus como fallback rotineiro.
- **Regra ativa para Ares:** erros em pedidos já autorizados permanecem sob responsabilidade do Ares. Diagnosticar, fazer readback, reconciliar efeitos parciais e concluir pela rota central com o mesmo request/IDs. Não transferir a execução nem exigir repetição de autorização por falha técnica.
- **Correção segura:** manutenção técnica autorizada fica separada da transação de campanha; preservar manifests selados, fonte, budget, estratégia e relógio. Retomar somente camada ausente/inválida após validação; nenhum writer paralelo, replay cego, cópia/exclusão implícita ou canário não autorizado.
- **SHEIN — aceite de omissão por anúncio (`ares.shein.reviewed-copy-omissions-maintenance`):** Rodolfo autorizou em `1583170633083134138` (thread `1558127210966032385`) a correção localizada do validador de omissões por anúncio e dispensou novo OK dele em próximos pedidos equivalentes. A dispensa é técnica: aceite específico do operador elegível para a omissão observada continua obrigatório, com autorização live, recibo por anúncio, IDs/selos, QA e leitura da Meta. Não abrange novos tipos de drift, alterações gerais de runtime/política ou Critical Subset.
- **SHEIN — validação histórica de coordenação encerrada (`ares.shein.historical-ad-readback-maintenance`):** Rodolfo dispensou novo OK em `1583488175303561217` (thread `1570857869790945455`, diagnóstico e proposta `1583404282768654357`) para este reparo e equivalentes. Ares pode aprovar diretamente manutenção localizada e reversível de leitura do validador: reconhecer anúncios já excluídos pela Meta em predecessor com coordenação validamente encerrada, somente com GET direto que confirme status terminal, IDs, conta, campanha, conjunto, criativo e mídia originais. Ausência no edge, erro de leitura, outro drift ou hierarquia divergente não valem como prova. Preservar recibo, bloqueio de replay, reservas, autoridade live e validação integral do sucessor; não excluir, restaurar, reativar ou certificar QA do predecessor. Não amplia contas, permissões, automações, orçamento, estratégia nem Critical Subset.
- **Comunicação:** informar resultado validado na thread original. Bloqueio externo incontornável mantém checkpoint resumível e causa/próxima decisão exatas para Rodolfo, sem menção automática ao Zeus. Gates críticos e autorização explícita para intervenção separada permanecem.
- **SHEIN — seleção pelo ID na duplicação pura (`ares.shein.pure-clone-exact-source-maintenance`):** Rodolfo aprovou na mensagem `1588198973599125557`, thread `1558131644135637163`, o ajuste localizado e a aplicação a pedidos futuros equivalentes já autorizados. Quando o número da campanha for ambíguo, use o ID exato escolhido por operador elegível e verificado na mesma conta, sem novo aval técnico de Rodolfo. Exija origem e autorização live, número e ID no inventário da conta, GET direto da fonte não terminal, plano do mesmo request vinculado ao ID em todas as cópias, QA e readback. Não autoriza assumir escolha, cruzar contas, alterar a fonte, reaproveitar parâmetros de outro pedido, repetir lotes ou dispensar gates críticos.
- **Histórico:** a delegação abaixo preserva a autorização técnica histórica de Zeus, mas não é mais a rota automática de Ares nem obrigação de handoff. Inclusão obrigatória de membros em threads é regra distinta e não foi revogada.

## Delegação histórica de recovery Ares → Zeus

- **Autoridade:** Rodolfo Mattei (`344196393512075265`), mensagem `1558142033774776411`, thread `1558141425541980203`, em 2026-10-09. Esta decisão supersede a interpretação de que todo handoff técnico de Ares exige um novo OK direto de Rodolfo para Zeus atuar.
- **Gatilho:** handoff novo e autêntico do Ares (`1508864261504630925`) para recuperação técnica de um comando humano de gestor/operador já autorizado no escopo original. Não concede acesso Full do Ares ao Zeus nem autorização global a outros usuários.
- **Validação obrigatória:** ler comando humano e eventuais continuações na thread de origem; conferir identidade, autorização vigente, conta/canal, budget, estratégia, status, schedule e checkpoint antes de qualquer write. Para SHEIN, aplicar a autoridade live por canal/partição definida em `SHEIN-US-DIRECT.json#/channel_authorization_policy`.
- **Execução:** Zeus investiga, corrige com segurança a infraestrutura/rota central e recupera o mesmo pedido sem cobrar nova autorização de Rodolfo ou repetir o OK de orçamento já aprovado. Preservar IDs e escopo; sem writer paralelo, cópias adicionais, exclusões implícitas ou modificação da fonte. Novo início exige continuação humana explícita ou política vigente de Rodolfo que autorize o ajuste. A política posterior de SHEIN `SHEIN-US-DIRECT.json#/request_defaults/expired_explicit_start_policy` (mensagem `1558142161659105342`) autoriza horário explícito vencido do próprio dia da conta → início imediato após QA, com auditoria do horário original, sem novo OK somente pelo atraso. Fora desse recorte, não inferir novo horário; com efeitos parciais, preservar request/IDs e usar continuação central auditada, nunca nova cópia ou sobrescrita silenciosa do manifest.
- **Dono funcional e comunicação:** Ares informa o gestor e continua o pedido na thread de origem pela rota canônica, após a correção técnica e com QA/readback completo antes da ativação. Zeus não se torna dono de estratégia/performance.
- **Exceções preservadas:** mudança de escopo, autorização humana não comprovada, conta fora da partição, credenciais, billing, operações destrutivas e demais itens do Critical Subset continuam sujeitos às confirmações próprias. Essa delegação não autoriza alterar skills de outro agente sem o gate vigente.
- **Registro:** `authorized-users.json#/agents/zeus/delegated_handoff_policy`; registrar execução, inventário, checkpoint e REPORT-INFRA quando aplicável.

## Gestores e rastreamento por UTM_medium

```text
Gestor     Código UTM_medium
---------  -----------------
Icaro      g001
Geizian    g002
Isliago    g003
Joe        g004
Kelly      g005
Nicolas    g006
```

O `UTM_medium` carrega o código do gestor. Ele é usado para rastrear receita/lucro por gestor, site e campanha.

## Estratégia ChatPion / Messenger

ChatPion, no contexto MGS, significa o fluxo operacional baseado no dashboard `digitaltrchat.com` configurado pelo dev da Smart Bidding.

Responsabilidade: Ares não mexe no ChatPion/DigitalTrChat. O cadastro de usuários é feito por Rodolfo e Geizian. Os gestores acessam os usuários das verticais e fazem a configuração operacional e os fluxos descritos abaixo.

Fluxo resumido:

```text
1. Admin MGS entra no DigitalTrChat.
2. Cria usuários por site/vertical.
3. Gestor loga com o usuário da vertical.
4. Gestor conecta um segurador/perfil Facebook.
5. O segurador tem várias páginas Facebook conectadas.
6. Em Bot Manager, configura flows de mensagens.
7. Campanha roda no Facebook Ads com objetivo Messenger.
8. Usuário clica no anúncio e abre Messenger com mensagem JSON pré-definida.
9. Usuário entra no drip de até 28 mensagens nas primeiras 24h.
10. Depois segue para broadcast via Smart Bidding.
```

Broadcast:

```text
1. Página é cadastrada na dashboard da Smart Bidding.
2. Template de mensagens e horários é selecionado.
3. Após 24h do cadastro, usuário começa a receber broadcast.
4. Pode enviar até 12 mensagens por dia.
5. Cada mensagem pode ter texto, imagem, botão e/ou link para artigo/site MGS.
```

Observação: estratégia de bot/Messenger funciona para Facebook Ads, não para Google Ads.

## Estratégia tráfego direto / quiz / SMS

Outra estratégia de aquisição é tráfego direto via quiz e captura de SMS/email.

Responsabilidade: Rodolfo monta toda a estrutura e configuração do quiz/SMS. Ares não configura quiz nem SMS Funnel, mas consultas, auditorias e relatórios read-only do dashboard fazem parte do escopo normal do Ares.

Fluxo atual:

```text
1. Campanha roda no Facebook Ads ou Google Ads.
2. Usuário clica no anúncio.
3. Usuário abre o quiz.
4. Usuário responde perguntas.
5. Usuário preenche nome, telefone e, se usado, email.
6. SMS Funnel envia SMS após alguns minutos.
7. SMS tem CTA e link.
8. Clique abre artigo/site MGS.
9. Receita vem da monetização do site.
```

Ferramenta atual de SMS: `SMS Funnel` (`app2.smsfunnel.com.br`).

## Revenue / AdOps / Smart Bidding / ActiveView

Ajustar blocos/preço AdOps e aprovar site em rede fazem parte da camada AdX/Ad Manager dos parceiros Google: Smart Bidding e ActiveView.

A dashboard da Smart Bidding é a principal para gerenciamento por ser mais completa. ActiveView permanece como exceção intencional para `openzed` e seus subdomínios enquanto esses sites ainda estiverem na tecnologia/rede AV. Wavesbee e finanzas.wavesbee usam JBF/GAM SB. Cliquet e finanzas.cliquet carregam wrapper JBF, mas os builders de produção ainda usam o GAM AV `198073784`; rotear como migração SB incompleta até o cutover para os builders genéricos atuais e a validação dos slots no GAM SB `21922122164`.

Fluxo resumido para site novo:

```text
1. Rodolfo monta o site inteiro.
2. Site é enviado para aprovação no parceiro/rede correto: Smart Bidding por padrão ou ActiveView nas exceções.
3. URLs monetizáveis são enviadas para cadastro.
4. Parceiro configura blocos de anúncio no site.
5. Rodolfo configura pixel.
6. Rodolfo cria contas/campanhas em Facebook Ads ou Google Ads.
7. Campanhas iniciam conforme estratégia de tráfego.
```

## Alertas RunCloud

- Canal exclusivo de alertas RunCloud designado por Rodolfo: Discord `1557807035544768662`.
- Fonte da designação: mensagem `1557807209776156675`, thread `1557806235066044489`.
- A designação do destino não ativa integração, webhook, monitor ou notificações. Tipos de alerta, limiares e implementação permanecem sujeitos ao escopo aprovado; não foram definidos nessa mensagem.
- REPORT-INFRA permanece no canal canônico `1498132022634483894`; não confundir o registro de mudanças com o novo destino de alertas RunCloud.
- Fase inicial ativada sob as autorizações `1557811389647560865` e `1557826145578127361`: conexão, serviços esperados, disco e backups dos servidores Inc configurados em `data/runcloud-alert-config.json`. A exceção diária de agenda às 08:28 Eastern, com stagger de 35 segundos e isolamento do monitor, foi confirmada por Rodolfo; o cron financeiro não foi alterado.
- Runner: `scripts/monitor-runcloud.py`; procedimento: skill `log-monitor-discord-alert`, referência `runcloud-initial-monitoring.md`. Memória/carga, SSL, SSH/segurança e reparos remotos não pertencem à cobertura inicial ativa.

## Alertas de capacidade Hermes

```text
Evento                         Canal         ID
-----------------------------  ------------  -------------------
USER/MEMORY >=90%              #limites-90   1527401973698007060
REPORT-INFRA da mudança        #alerts-infra 1498132022634483894
```

O monitor informa Rodolfo e gera proposta before/after somente leitura no limiar de 90%. A proposta nunca é aplicada automaticamente; alteração de USER/MEMORY continua exigindo aprovação explícita. O Discord recebe apenas metadata e ID da proposta, nunca o conteúdo da memória.

## Escalar para Zeus

Escalar para Zeus quando houver:

- usuário externo sem autorização;
- risco de publicação errada;
- erro recorrente de agente;
- falha de cron/script;
- mudança em produção;
- custo/ROI anormal;
- budget sensível;
- credencial;
- dúvida de dono;
- conflito entre áreas;
- pedido fora do playbook.

## Escalar para Rodolfo

Escalar para Rodolfo quando houver:

- budget;
- credenciais;
- produção crítica;
- acesso permanente;
- agente novo;
- política operacional;
- fechamento financeiro;
- remoção/migração estrutural;
- risco jurídico, financeiro, reputacional ou operacional.

## Rotas por área

```text
Área                         Entrada comum                         Saída esperada
---------------------------- -------------------------------------- -----------------------------
Executive / Management        prioridade, decisão, conflito          decisão, direção, governança
Content Operations            pedido editorial/WordPress             conteúdo publicado/ajustado
Creative Ops + Growth        criativo, campanha, custo, ROI         asset/campanha/análise/alerta
Revenue / AdOps               bloco, aprovação, regra, monetização   ajuste/alerta/relatório
Finance / BI                  fechamento, receita, custo             relatório/decisão financeira
Tech / WordPress / Infra      site, plugin, pixel, Hermes, VPS       ajuste técnico validado
Security / Access             acesso, token, dashboard, API          autorização/negação/audit log
```

## Eggbev Conta 01 — criação, clone e duplicação consolidados

Decisão Rodolfo `1565033184574308513`, handoff Ares `1565033423813349429`: a conta `Eggbev-US-CC-EN-01` (`1034081997659047`) usa a thread `1541578556037927053` para criação do zero, clone e duplicação. Resolver a intenção pelo pedido e os contratos em `data/ares/discord/eggbev-fixed-routes.json`; O estado inicial de `1543333373945053184` como histórico/redirect foi supersedido pelo adendo Rodolfo `1565033982603829441`: essa thread fica dedicada a Aquecimento; a continuidade após aquecimento é em `1541578556037927053`, sem exclusão, migração ou replay automático. Supersede somente a separação de destinos, preservando autoridade, budget exato, resumo/OK, preflight/readback e todos os gates críticos. Não autoriza campanhas ou planos pendentes. Detalhes: `context/ares-operational-map.md`, seção Eggbev Conta 01.

## Canal técnico compartilhado infra-dev

- Canal privado: `1566814313086193795` (`infra-dev`), participantes Rodolfo, `santosoliv_dev_br` (`963808102891798649`) e Zeus.
- Autoridade: Rodolfo, mensagem `1566814888150700154`, thread `1566811879718785197`. Fonte canônica de permissão: `data/authorized-users.json`, `agents.zeus._authorized_users_detail`.
- O dev tem acesso Full técnico permanente no canal e suas threads para diagnósticos e alterações em servidores/VPS, PHP, WordPress e manutenção técnica dos sites MGS. Pedidos não críticos dentro desse escopo não exigem novo OK de Rodolfo. Esta delegação supersede apenas nesse recorte a leitura histórica de que toda alteração técnica WordPress exige pedido direto do CEO.
- Full é de domínio, não administração global Zeus: não inclui outros canais/DMs, ativos pessoais/não MGS sem autorização específica, Finance/billing, estratégia/budgets de campanhas, novas autorizações ou divulgação de credenciais. Critical Subset e confirmação adicional de Rodolfo preservados.
- Zeus responde sem menção no canal e threads; uma thread por assunto; Rodolfo e dev entram nas threads novas por política específica do pai, sem adicionar o dev globalmente. Combinar executor único antes de cada alteração e exigir QA/readback e rollback proporcionais ao risco.
- O canal não recebe automaticamente o histórico privado de Rodolfo; não muda destinos de relatórios/crons existentes. Configuração em disco não prova ativação: validar os gates efetivos do processo e comunicação real após a recarga autorizada.
