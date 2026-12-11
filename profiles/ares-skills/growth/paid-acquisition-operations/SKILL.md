---
name: paid-acquisition-operations
description: "Operações de aquisição paga/ads para MGS: estruturar operações piloto, taxonomia de criativos, Drive de assets, inventário, credenciais read-only/controlled-write, e guardrails antes de Meta/Google Ads em produção."
version: 1.3.7
author: Ares
license: internal
metadata:
  hermes:
    tags: [ads, growth, meta-ads, google-drive, creatives, taxonomy, mgs]
---

# Paid Acquisition Operations — MGS/Ares

Use esta skill quando Rodolfo pedir para estruturar, auditar ou operacionalizar campanhas pagas, criativos, Drive, inventário, tracking ou integrações Meta/Google Ads. O padrão é **processo primeiro, credencial depois, execução por último**.

## Precedência do intake e arquivo criativo

Entrada vigente: arquivos diretamente em UPLOAD MANUAL no MGS; _PROCESSAMENTO é temporário. Estoque permanente nos 30 TB, resolvido por ares_archive_storage/ares_archive_locations; não exigir driveId de Shared Drive em My Drive. Pedido geral da Kelly sem destinatário segue common/IMG ou VID/01_READY; entrega própria/gestor expresso segue Exclusivos e uso real confirmado segue Usados. Preservar RAW, mesmos IDs, bytes, reservas, elegibilidade e duplicatas. Agentes usam somente SA canônica; transporte owner isolado não é fallback de identidade. Upload não autoriza campanha ou exclusão. Receita: `creative-operations-mgs/references/flat-upload-intake.md`. Após tratamento/QA do batch de até quatro fontes, executar o mesmo complete; archive_ready e mechanical_only exigem essa continuação, não SILENT antecipado. Ler o monitor atual e continuar imediatamente os próximos blocos do mesmo request quando elegíveis, sem esperar outra janela de 15 minutos. Retomar apenas a camada faltante, preservar primeiras provas/horários e writer único; não criar outro cron, follow_archive ou tratamento duplicado. Cooldown/limite real mantém checkpoint e retomada canônica; não prometer duração fixa nem declarar concluído um saldo pendente. As referências históricas de UPLOAD_CANVAS não podem reabrir onboarding/OAuth, recriar a árvore antiga ou inserir uma espera mecânica no pedido atual.

## Pedidos naturais e modelos reutilizáveis

- **Revisão editorial Meta é informativa:** leia `data/ares/meta-ads/policies/meta-ad-review-observation-policy.json`. Execute a ação explicitamente solicitada e autorizada mesmo se algum anúncio estiver reprovado; não suspenda, pause, altere anúncios, peça revisão ou troque criativo por conta própria por causa do feedback. Em ativação de campanha existente, diferencie status configurado do pai, revisão dos anúncios e entrega efetiva. Não tente contornar recusa real da Meta, nem afrouxe QA técnico ou outros gates. Esta precedência substitui receitas anteriores que vetavam o pedido somente por reprovação editorial.

- Ao receber uma ordem de aguardar durante uma execução, interrompa as próximas mutações e registre a fronteira exata do mesmo pedido: etapas já aplicadas e relidas, etapas apenas preparadas e etapas ainda não iniciadas. Uma pausa após uma concessão de leitura não desfaz essa concessão nem autoriza terminar a inclusão no cron. Preserve os efeitos confirmados, sem rollback implícito, e responda brevemente com o que já ocorreu e o que permanece parado; retome somente após a nova instrução, reconciliando o estado antes de repetir qualquer etapa.
- Quando perguntarem se a conta já está pronta no app para futuros pedidos, resolva conta, estratégia e autoridade pela rota autenticada da thread, sem pedir que o gestor repita o que já está registrado. Confira em seguida o vínculo instalado do executor para a combinação **conta × estratégia**, e valide o acesso efetivo por GET da conta com a identidade aprovada para essa operação. Conta identificada, vínculo configurado, leitura e capacidade de gestão são provas distintas; um GET bem-sucedido não comprova escrita. Não use o vínculo de BOT/Messenger como prova ou fallback para tráfego direto, nem o inverso, mesmo quando a conta Meta é a mesma. Responda primeiro o que já está pronto; se faltar algo, peça só a decisão ou ação que de fato desbloqueia a camada pendente, sem solicitar segredos nem executar campanha de teste.
- Para habilitar somente leitura de uma conta nova, use a receita `Reparar delegação de leitura de uma conta de anúncios` em `references/meta-facebook-login-for-business-token-selection.md`. Separe permissão do ativo, acesso com o token original e inclusão na rotina: cada camada tem seu próprio readback, e a primeira não comprova as seguintes.

- Em execução rotineira de campanhas solicitada por Rodolfo, executar as verificações internamente e entregar o resultado final curto com readback e tempo quando solicitado. Quando ele pedir aviso ao terminar, registrar o destino no pedido e no dono da entrega já existentes e emitir uma única conclusão após verificar o lote inteiro; não criar outro cron, card ou writer apenas para avisar. Fora de pedido explícito de acompanhamento, comunicar intermediariamente apenas decisão necessária, bloqueio real ou falha relevante; preservar `tool_progress: all` e as ressalvas finais.
- Se Rodolfo pedir andamento visível ou execução em foreground, essa instrução substitui o silêncio intermediário e a condução em background para o mesmo pedido. Assumir a execução na origem: estacionar o despacho automático, coordenar a parada do dono anterior, verificar filhos/locks/efeitos e continuar com um único executor. Não apresentar comentários em cards, polling de worker ou a promessa de aviso como se fossem execução foreground. Mostrar marcos curtos de resultado real — camada conferida, camada aplicada, saldo e bloqueio — sem despejar testes, traces ou coordenação interna. Para takeover seguro, seguir `meta-campaign-engine-v3/references/architecture-and-runtime.md`.
- Ao explicar o que falta, nomear primeiro a operação exata em curso e separar preparação de mídia, conciliação, plano, publicação e pós-processamento. Informar separadamente estruturas criadas, anúncios finais confirmados e objetos técnicos pausados; upload, creative standalone e shell de campanha não equivalem a anúncio publicado. Uma prova amostral não encerra uma conferência paginada.
- Separe os pedidos por intenção e alvos antes de executar: relato de ativação manual pertence aos objetos existentes; uma ordem posterior de duplicar cria outro lote. Depois de uma criação concluída, trate pausa seguida de reativação futura como status-only dos mesmos IDs, não como nova criação nem alteração implícita de `start_time`. Resolva uma referência ambígua com uma única pergunta curta; uma resposta como “as duas”, vinculada à pergunta autenticada que nomeou as cópias, fecha o escopo sem exigir que o operador repita números, orçamento ou horário. Preserve a campanha-fonte fora da seleção. Confirme primeiro a pausa por GET e só depois prepare a reativação; no fechamento, informe brevemente números pausados, data/hora/fuso agendados e parâmetros preservados, sem anunciar a ativação futura como realizada. Não transportar automaticamente erros, rejeições, budget ou horário de um lote ao outro. Se uma lease ou reserva realmente impedir o novo pedido, comprovar a dependência e tratar somente essa camada técnica, sem reexecutar o lote manual nem declarar QA concluído por inferência.
- Aplique uma correção de orçamento somente ao lote explicitamente indicado, preservando fontes, quantidades, horário, request e relógio originais. Se o referente de “todas” estiver materialmente ambíguo entre lotes ativos e pendentes, pergunte apenas qual lote; após a delimitação, registre a supersessão e não reabra a pergunta. Em um lote ainda não criado, diferencie orçamento atualizado no pedido de orçamento aplicado e relido na Meta. Receita: `references/natural-campaign-request-contracts.md`, seção de pedidos encadeados.
- Quando o operador corrigir a interpretação e mandar concluir, reconheça a correção uma vez, atualize a especificação e avance o executor responsável. Não encerrar a rodada apenas registrando outra ordem ou atualizando cards quando houver um próximo passo seguro disponível. Se faltar uma decisão realmente nova, explicar a camada afetada, a causa comprovada e a pergunta mínima; não reabrir budget, mídia, início imediato ou aprovação comercial já válidos por atraso técnico. Preserve os gates reais e não transforme esclarecimento comercial em aprovação global de arquitetura.
- Para “deu certo?”, “o que falta?” ou “o restante está publicado e agendado?”, consultar os objetos existentes em batch read-only e responder primeiro sucesso integral ou parcial, depois quantidade publicada/habilitada, início configurado com fuso e somente as exceções restantes. Conferir anúncios e conjuntos além das campanhas: pai ACTIVE não prova todos os anúncios habilitados, e ACTIVE com início futuro não comprova entrega. Se cada campanha afetada ainda tiver outro anúncio válido, informar isso em vez de chamar a campanha inteira de rejeitada.
- Distinguir autorização de revisão, envio da revisão e aprovação pela Meta. Ao receber pedido de revisão, manter os mesmos ad IDs e o escopo pendente; não retomar criação, substituir conteúdo nem tratar tentativa de acesso como solicitação enviada. Declarar envio somente com confirmação da plataforma vinculada aos anúncios exatos. Se surgir uma barreira real de autenticação, registrar separadamente o que já está publicado/agendado e o que ainda não foi enviado; pedir apenas a autenticação necessária, sem reabrir aprovação comercial ou solicitar credenciais em chat.
- Trate horário e status escritos no pedido como parâmetros daquele pedido, não como padrões permanentes. Um valor usado em exemplo só vira default quando o contrato ativo da operação disser isso explicitamente.
- Quando a conta estiver inequivocamente resolvida, aceite `timezone da conta de anúncio`; não obrigue o gestor a repetir `America/...` no modelo. Preserve exatamente data, hora e status solicitados.
- Mantenha o pedido humano no nível da intenção: modo, fonte quando aplicável, mídia/copy a preservar ou substituir, tracking, budget, início e status. Não transforme `source_ad_id`, `creative_id` ou `effective_object_story_id` em campos que o gestor precise escolher; Ares resolve esses IDs pela rota da conta.
- No resultado técnico, reporte separadamente lineage (`source_ad_id`), identidade do pacote (`creative_id`) e post/prova social (`effective_object_story_id`). Se a conta exigir lineage para serving, explique isso uma vez sem mudar silenciosamente a intenção comercial nem autorizar reutilização de mídia no modo de criativos novos.
- Trate modelos em revisão como rascunhos: não persista, versione nem chame de final antes da confirmação explícita do operador, porque uma versão intermediária pode ser substituída na mensagem seguinte.
- Quando o operador pedir alteração somente de uma parte, preserve o restante do texto, sua ordem e compactação; devolva o modelo em cerca `text` sem expandi-lo em um formulário novo.
- Na revisão interativa de modelos que precisam ser copiados separadamente no Discord, entregue exatamente um por resposta e avance apenas quando o operador disser `próximo`; durante a coleta, confirme `1/N`, `2/N` etc. e faça a revisão cruzada somente depois do último bloco. Isso não se aplica à entrega de um inventário ou relatório consolidado já solicitado: nesse caso, entregar todos os blocos por domínio/estratégia, sem criar uma espera por `próximo`.

## Fechamento de campanhas — cadastro direto de key values na SB

**Regra permanente de Rodolfo, mensagem `1573494030010941596`, thread `1573491574094962758`:** em todo pedido autorizado de criação, duplicação ou clonagem, tanto de **tráfego direto** quanto de **BOT**, Ares executa o pré-cadastro dos key values diretamente na Smart Bidding e comunica somente a confirmação dessa etapa quando ela terminar. Não gerar bloco para Iris/AdOps, não pedir ao gestor que encaminhe mensagem e não enviar solicitação à Iris como fallback rotineiro. O pedido de campanha já autorizado cobre esta etapa no mesmo escopo, sem nova aprovação por cadastro.

Esta decisão supersede a obrigação anterior de mensagem copiável e a limitação de Ares a preparar texto; preserva o domínio monetizado correto, os valores literais, os gates e a auditoria. Histórico anterior preservado no backup institucional vinculado ao registro de supersessão. Chave canônica mantida por continuidade: `ares.campaigns.completion.iris-adops-key-values` — o nome histórico da chave não reativa o fluxo Iris.

Receita obrigatória: `references/smartbidding-key-values-direct-registration.md`.

- Resolver o **domínio da operação/site monetizado no GAM** pelo binding canônico e aplicar o checker corporativo. Nunca deduzir o publisher do host do quiz, landing, encurtador ou redirecionador. A correção `1571263266141900941` sobre domínio monetizado continua válida, sem fixar o mesmo domínio para outras operações. Preservar integralmente destino Meta e UTMs, mesmo quando o host do destino for outro.
- Extrair por código os valores literais do tracking final conferido nos anúncios novos do mesmo pedido (Website URL, `url_tags` ou tracking BOT comprovado), persistindo listas ordenadas por domínio/chave/estratégia no recibo. Deduplicar na ordem da primeira ocorrência, sem inventar zeros, sequências, macros ou sufixos. Excluir valores exclusivos da fonte e objetos não concluídos; preservar tracking BOT compartilhado quando comprovadamente instalado no alvo novo.
- **Tráfego direto:** cadastrar `utm_campaign` e `utm_adgroup`. **BOT:** cadastrar `utm_campaign` com o padrão real da operação, inclusive `pg_XXXXX` quando aplicável; não criar `utm_adgroup` artificial nem converter identificação da Page em número de campanha.
- Autenticar com a identidade SB canônica e cadastrar pela feature `/inventory/key-values` ou pela API oficial usada pela mesma feature, conforme a receita. Resolver o publisher somente pelo catálogo positivo autorizado; não ampliar catálogo, conta, identidade ou permissões. Separar chamadas por publisher/chave e lotes de até 200 valores. Se a normalização SB mudaria o identificador literal, resolver a divergência antes de confirmar, sem alterar silenciosamente tracking Meta.
- Conferir resposta por chave, publisher e lista exata, registrando HTTP, valores aceitos e estado GAM sem credenciais. Fazer readback independente quando disponível; resposta do serviço não equivale a leitura visual. Não afirmar login por navegador quando foi usada API, nem declarar conferência independente indisponível como realizada. `gamInsert=ok` é confirmação de criação retornada pelo serviço; sincronização pendente permanece explicitamente pendente.
- A confirmação humana desta etapa é curta, em linha própria ao final do resumo: **“UTMs cadastradas diretamente na dash da SB.”** Informar imediatamente antes qualquer limitação real de reconferência independente, sem confundi-la com falha de cadastro. Acrescentar domínio/quantidade só se útil, sem bloco copiável, payload, IDs extensos ou detalhes técnicos rotineiros. Preservar o resumo obrigatório da campanha; “somente confirmação” refere-se à etapa de cadastro, não à supressão de resultados Meta, avisos materiais ou limitações reais.
- Falha, retorno ambíguo ou resultado parcial mantém o mesmo request resumível. Reconciliar os efeitos existentes e cadastrar somente a chave/lote ausente; nunca recriar campanhas, mudar tracking, repetir POST às cegas ou transferir o trabalho ao gestor para reparar esta etapa. Não declarar o cadastro integral concluído com saldo pendente. Se a comunicação for interrompida depois de sucesso comprovado, recuperar o recibo e reenviar só a confirmação, sem repetir o cadastro.
- Em pedido retrospectivo, usar `meta-ads-account-visualization` → `references/scoped-generic-reporting.md` para coletar com cobertura e separar janelas. Consulta/listagem read-only não vira write implícito; quando o usuário pedir cadastro, aplicar este fluxo direto sobre o recorte solicitado. Tracking instalado em campanha pausada ou anúncio pendente não equivale a aprovação ou veiculação.

A regra pertence ao pós-processamento de aquisição conduzido por Ares; não requer callback, cron novo, envio a terceiros nem mudança do writer Meta. Nenhuma campanha histórica recebe recadastro em massa apenas pela adoção desta regra.

## Relatórios de campanhas ativas e Estimate Health

- Resolver todas as contas do recorte pelo catálogo positivo, aplicar os gates e enumerar suas campanhas na Meta com paginação completa. Reconciliar contas previstas versus consultadas antes de filtrar por Health; consultar somente contas que apareceram na SB não demonstra cobertura de todas as contas.
- Preferir coleta em lote: Graph Batch para as leituras independentes de contas/campanhas e API de relatórios SB com a lista dos publishers autorizados do recorte. Não abrir campanha por campanha nem percorrer o inventário global de sites para um relatório restrito a operações conhecidas. Recuperar individualmente somente páginas ou fontes ausentes/inválidas.
- Meta define identidade e status atual; SB fornece os dados da janela. Quando o percentual é calculado no frontend, reproduzir a regra vigente da coluna sobre as somas de cada campanha, após conferir a implementação atual. Informar `API SB com fórmula da coluna` em vez de alegar leitura visual. Usar a dash quando houver pedido inequívoco de conferência visual, dúvida de paridade ou lacuna que a API não resolva; uma pergunta sobre a coluna não exige navegação manual por si só.
- Preservar a distinção entre campanha sem linha SB, linha com denominador zero e percentual válido. Não excluir silenciosamente ativos sem base nem apresentá-los como Health comprovadamente baixo. Ao confirmar se a lista contém todas as campanhas, reconciliar também as ausências com entrega Meta na mesma janela; sem linha SB não prova ausência de gasto. Não chamar o relatório de completo enquanto houver conta não consultada ou correspondência pendente sem ressalva explícita.
- Quando o operador questionar a demora ou sugerir a API, responder primeiro se há consulta em lote e qual etapa realmente exige leitura individual; não continuar uma conferência visual desnecessária. Receita, datas, IDs, cobertura e percentuais permanecem sujeitos aos mesmos testes, independentemente do canal de coleta.
- Para uma faixa seguinte do mesmo relatório, conservar período, operações, seleção de status e snapshot validado; refiltrar os valores completos sem nova coleta, salvo pedido de atualização ou mudança material de contexto. Aplicar limites explícitos antes do arredondamento e declarar o horário da base reutilizada. Health acumulado do período não equivale a ter ficado abaixo do corte em algum dia isolado.
- Em listas filtradas por Health, entregar primeiro quantidade e período, depois as campanhas agrupadas por site, conta e gestor, com número literal, descrição identificável, origem COPY quando explícita e percentual. Preservar todas as linhas e informar operações sem correspondências na faixa; não impor o relatório financeiro completo nem anexos a um pedido somente de listagem.

Receita e aceite: `references/smartbidding-roi-band-reconciliation.md`, seção `Listas pela coluna Estimate Health`.

## Relatórios de ROI — contrato de análise e apresentação

- Antes de decompor lucro por faixas, identificar a fonte do total e a unidade econômica: o consolidado `Domain` da Smart Bidding inclui receitas que podem não aparecer na aquisição por campanha. Em escopo misto, separar tráfego direto de BOT antes de interpretar rentabilidade; carregar `references/smartbidding-roi-band-reconciliation.md`.
- No tráfego direto, agregar conjuntos por campanha e calcular ROI com a receita direta; apresentar retenção SMS separadamente. No BOT, reunir investimento e receita total por Page/UTM comprovado, incluindo drip e broadcast uma única vez. Receita de base histórica não é retorno comprovado dos leads comprados naquele dia, e receita sem gasto não pertence automaticamente à faixa de maior ROI.
- No relatório misto comparável, manter três blocos numerados com títulos completos: **1. Tráfego direto — sem SMS; 2. BOT — incluindo drip e broadcast; 3. Consolidado — tudo junto**. Informar data civil, fonte, moeda, receita líquida/bruta e a unidade de classificação. Usar tabelas alinhadas em bloco `text`, com `Faixa de ROI → Investimento → Lucro → % lucro`; não depender apenas de posição, cor ou screenshot para identificar a estratégia. Em pedido restrito a campanhas de tráfego direto e faixas personalizadas, entregar primeiro as faixas solicitadas, com quantidade, investimento e lucro/prejuízo por operação e total; não impor os três blocos nem consultar retenção sem necessidade. Somar as faixas pedidas separadamente e rotular qualquer total de todas as campanhas como contexto, não como consolidado Domain.
- Explicar junto a cada tabela que `% lucro` é participação assinada no lucro da própria estratégia; no consolidado, usar o lucro total de Domain. Não confundir esse percentual com o ROI da faixa. Manter linhas sem ROI definido e diferenças não atribuídas visíveis, sem rateio artificial; explicar eventuais diferenças de arredondamento sem alterar percentuais para forçar a soma.
- Distinguir reenvio, reanálise e troca de período pelo último relatório pertinente: reenvio reproduz o formato e os valores validados sem nova coleta; reanálise de um dia fechado sem data nova consulta novamente esse mesmo dia e compara os snapshots; pedido de outro dia preserva escopo, moeda e faixas, mas exige coleta e validação novas. Não transportar contagens, resultados ou limites de validação incidentais do período anterior. Resolver datas relativas pelo relógio real e explicitar a data civil no resultado.
- Distinguir **lucro SB, na base de custos de Domain**, de lucro líquido após todos os custos operacionais. Custo de SMS zero ou ausente na SB não prova gratuidade do envio; qualquer ajuste externo deve ser separado e fundamentado. Relatório read-only não autoriza pausar campanhas, alterar estratégia nem inferir que um corte preservaria toda a retenção.

## Diagnóstico de aumento de gasto — Smart Bidding

- Quando o pedido for identificar qual site/gestor puxou um salto, comparar a média diária de uma janela-base explícita com a média dos dias completos após o salto. Excluir o dia em andamento ou separá-lo como parcial; ordenar pela contribuição absoluta em USD/dia, não pelo maior gasto atual nem pelo maior percentual de crescimento.
- Entregar primeiro o principal site e gestor/conta, depois consolidado antes × depois, ranking de sites e detalhamento dos gestores no site dominante. Mostrar a evolução diária dos maiores contribuintes quando ajudar a localizar a aceleração. Usar blocos `text` alinhados e valores arredondados, mantendo precisão integral no cálculo.
- Separar atribuição de gasto de autoria da alteração: conta vinculada a um gestor não prova quem mudou seu budget. Preservar gestores não identificados e diferenças entre print e consulta atual como limitações explícitas, sem inventar responsáveis ou causas.
- Em pedido de refazer a análise sem datas novas, recuperar a comparação anterior, manter a janela-base e atualizar o período posterior até o último dia civil completo; declarar a ampliação. Comparar novamente as datas sobrepostas, porque dados de dias fechados podem ter sido revisados e não devem ser misturados com parcelas do snapshot anterior.
- Quando o operador informar um objetivo de gasto enquanto avalia alternativas, registrar o valor, moeda, periodicidade e escopo como objetivo analítico, não como autorização para cortar campanhas ou reativar caps internos. Responder primeiro com a redução necessária em USD/dia e percentual sobre o gasto observado, distinguindo média recente de último dia completo; manter o valor concreto no checkpoint, não nesta skill.
- Não converter o ranking de aumento de gasto em ranking de cortes: crescimento rentável pode merecer preservação. Para propor redução, avaliar rentabilidade recorrente, maturidade e atraso de receita, distinguindo tráfego direto de BOT/retenção; apresentar impacto estimado sem prometer receita ou lucro preservados. Evitar corte linear por gestor como recomendação padrão.
- Seguir o ramo de decomposição de gasto e, quando aplicável, a seção de objetivo de redução em `references/smartbidding-roi-band-reconciliation.md`; os três blocos e as quatro fontes obrigatórias da análise de ROI não se aplicam automaticamente a um pedido somente de gasto.

## Arquitetura e tempo de execução

Use um único Campaign Engine para a mecânica universal de criar do zero, duplicar, clonar, quota, recovery e readback. Separe naming, UTM, Page/pixel, evento, copy, mídia, schedule e pós-processamento em adapters/runners/contratos por família ou operação; relatórios, ROI e otimização ficam fora do executor. Não crie um novo major ou fork por nicho quando um adapter retrocompatível resolve.

Antes de iniciar um pedido cronometrado ou produtivo, conclua onboarding da conta, registro do runner, estrutura Drive, reconciliação do inventário, calibração do payload e smoke offline. Setup nunca entra no hot path. Quando existir runner da operação, use-o em vez de construir manifests e recoveries manualmente.

Meça e reporte separadamente:

```text
Engine/API         primeiro write até readback terminal de cada campanha
End-to-end         autorização EXECUTAR até fechamento do gate após pós-processamento
Preparação         preflight, seleção/reserva, download, variantes e upload
Pós-processamento  readback final, Drive, inventário e gate
```

Em toda auditoria de velocidade/quota, conte separadamente **requisições HTTP externas** e **operações lógicas dentro de Graph Batch**. Batch reduz round-trips e latência, mas cada child continua contando para rate limit. `intermediate_get_calls=0` prova somente o hot path do Engine: também inventarie GETs do runner em preflight, mídia, recovery e pós-processamento, identifique leituras semanticamente sobrepostas e nunca conclua que o fluxo E2E não desperdiça GETs apenas pela métrica do Engine. Antes de declarar escala multi-conta validada, exercite a mesma modalidade e quantidade por conta, registre headers vivos por lane e compare p50/p95 sem misturar onboarding ou upload de mídia.

Para benchmark comparável, mantenha modos, fontes, quantidade de ads, budgets e estado de mídia equivalentes. Determine mídia fresca pela ausência de `account_id + asset_id + checksum` no registry, não por `01_READY`; um registry hit torna o benchmark misto e deve ser declarado. Se a copy fonte for específica e faltar mídia fresca semanticamente compatível, preserve copy×criativo e rotule o mix em vez de trocar produto para melhorar o tempo.

Nunca chame a operação de rápida usando apenas o tempo interno do Engine quando o gestor esperou por preflight, mídia ou pós-processamento. Responda perguntas de velocidade com a conclusão primeiro: meta atingida ou não, tempo anterior, tempo atual/faixa, economia absoluta e percentual; detalhe arquitetura somente se o operador pedir.

## Política global de limites internos de budget

Enquanto `data/ares/meta-ads/policies/global-budget-limit-policy.json` estiver `INACTIVE_UNTIL_EXPLICIT_REACTIVATION`, nenhum cap, piso, envelope, pool ou teto interno de budget pode bloquear ou reduzir um pedido autorizado em qualquer conta de anúncio. O budget exato continua obrigatório e sujeito à autoridade vigente; pre-read e readback permanecem obrigatórios. Billing, `account_spend_limit`, credenciais e automatic scaling continuam separados. Valores históricos locais ficam apenas para auditoria. Só Rodolfo pode reativar a política explicitamente.

## Inventário e substituição de perfis anunciantes

- Em perguntas sobre quais perfis têm token configurado, diferencie **cadastrado no cofre**, **vinculado ao runtime** e **validado agora**; um item guardado não prova uso atual, e um binding não prova autenticação válida. Resolva primeiro as contas e suas referências exatas, sem abrir AdsPower ou iniciar emissão de tokens para responder ao inventário. Receita: `references/meta-credential-cutover-and-retirement.md`, seção de inventário.
- Quando o operador decidir abandonar perfis e informar que fornecerá um substituto, registre a decisão e a pendência no checkpoint canônico, respeite o não uso nos novos pedidos e aguarde apenas a referência segura do novo item. Não confunda esse registro com cutover concluído, suspensão de rotinas existentes, exclusão ou revogação; preserve os gates de cada ação e não use o perfil abandonado como fallback. Um perfil novo destinado a várias contas exige validação separada de cada conta e seus ativos antes de alterar vínculos.

## Guided Meta setup — standing interaction rule

When Rodolfo asks for step-by-step Meta dashboard setup:

1. Use plain operational language and give **one atomic action per turn**: exact button/value, nearest wrong option, then stop.
2. State what is already complete before the next click. Never reopen **Edit**, repeat a wizard, or request another screenshot merely to reconfirm a choice just created and visually read back.
3. Accept an unambiguous operator confirmation such as “approved” for a binary state. Ask for a screenshot only when the exact page, status, owner, permission set, or visible error materially changes the next action.
4. If the operator lands on the wrong page, correct only the navigation. Do not advance the workflow.
5. Translate protocol details into the action Rodolfo must take; after he authorizes backend work, execute it and ask only for an ownership/domain decision that cannot be safely discovered. Do not make him choose OAuth implementation details.
6. Never ask the operator to reveal an App Secret, token, cookie, authorization code, or other credential.
7. Distinguish the **Facebook Login for Business configuration** from an **authorization grant**. If the configuration already exposes the required asset types and permissions, do not send Rodolfo back into `Edit`: individual Pages, ad accounts and Pixels are selected in the OAuth authorization. Adding an asset to the client Business Portfolio alone does not expand the grant. After explicit authorization to correct asset permissions, use a validated Admin User or provisioning-only Admin System User to assign the minimum tasks to the existing app-scoped System User; do not return an executable backend task to the human or use the administrator token as a Campaign Ops fallback. When the operator reports that Page inclusion or profile assignment is done, treat earlier denials as historical and obtain fresh reads of the exact Page, Business and assigned tasks through the authorized administrative provisioning route before requesting a screenshot or repeating the UI step. A corporate denial alone does not show that the human action failed: the administrator may now see the Page while its grant to the corporate System User is still absent. Apply only the already-authorized missing tasks after pre-read and journaling, then confirm both assignment and access with the unchanged corporate identity before resuming the same campaign request. Follow `references/meta-facebook-login-for-business-token-selection.md`, section `Reparar delegação de uma Página adicionada ao portfólio`. Repeat OAuth only when administrative assignment cannot expand the grant, scopes changed or the connection was revoked.
8. In a Business Integration System User Authorization Code flow, Ares owns state generation, callback/watcher readiness, immediate code exchange, vault storage and readback. The human performs only the Meta consent screens—open the one-time link, select the approved Business Portfolio/assets and finish—and must never relay the code or token in chat.
9. In operator-facing Portuguese, introduce **Business Integration System User** as `token corporativo do System User` and avoid the unexplained acronym `BISU`. Explicitly distinguish a manual System User visible in `Business Settings → System users` from the app-scoped integration identity, which may exist only in the backend and be managed through `Integrations → Connected apps`; technical acronyms belong only after the plain-language explanation.

For the configuration wizard load `references/meta-business-login-user-token-setup.md`; for token architecture load `references/meta-facebook-login-for-business-token-selection.md`; for Authorization Code callback implementation load `references/meta-facebook-login-for-business-callback.md`.

## Progressive disclosure — mandatory

1. Identify the exact operational branch below.
2. Load one route pack first; load another only when the first requires it or live evidence changes the branch.
3. Search the selected reference or exact source symbol before opening broader ranges.
4. Never load every reference or historical case study “for context.”
5. Reduce tool output above roughly 5 KB before another broad lookup.

Completion criterion: only the procedure and evidence required for the current action are loaded.

## Operational route packs

- **Smart Bidding: listar por Estimate Health, decompor aumento de gasto por site/gestor ou reconciliar lucro por faixas de ROI** → `references/smartbidding-roi-band-reconciliation.md`; para Health, selecionar ativas na Meta e consultar SB em lote, com paridade da fórmula vigente da coluna; leitura visual somente quando necessária ou expressamente solicitada.

- **Replicar uma estratégia em vários sites/contas** → `references/strategy-family-operation-contract-and-thread-projection.md`
- **Interpretar pedidos naturais de criação por canal/operação** → `references/natural-campaign-request-contracts.md`
- **Criar/clonar campanhas Meta, lotes e alta escala** → `meta-campaign-engine-v3/SKILL.md`
- **Responder sobre capacidade da Meta Media Library e fazer staging por conta** → `references/meta-media-library-and-account-staging.md`
- **Configurar OAuth/Facebook Login for Business para tokens de anunciantes** → `references/meta-business-login-user-token-setup.md`
- **Princípios → Caminho oficial: Canva Connect API** → `references/route-pack-01.md`
- **Fallback Canva local + entrada simples UPLOAD MANUAL na raiz MGS** → `references/route-pack-02.md`; contexto explícito e mesmo claim em `creative-operations-mgs/references/flat-upload-intake.md`, sem subpastas obrigatórias de nicho/gestor.
- **Precedentes históricos de `UPLOAD_CANVAS` + Meta Ads intraday** → `references/route-pack-03.md`
- **Regras de decisão de campanha → Referências** → `references/route-pack-04.md`
- **OAuth Meta, comparar apps/permissões/tier, escolher token ou decidir cutover** → `references/meta-facebook-login-for-business-token-selection.md`
- **Migrar/aposentar credenciais Meta e reconciliar crons/caches** → `references/meta-credential-cutover-and-retirement.md`
- **Callback segura, Authorization Code, troca e validação do token** → `references/meta-facebook-login-for-business-callback.md`

Campaign Engine v3 é o único executor novo. `paid-acquisition-operations` continua dona do processo/guardrails gerais e não deve criar um runner alternativo por thread ou operação.

## Limpeza de campanhas de teste

Quando houver autorização explícita para excluir campanhas de teste e devolver assets:

1. Faça GET dos IDs exatos, filhos e Insights antes da exclusão; em caso de resposta ambígua, reconcilie antes de repetir qualquer write.
2. Confirme `configured_status=DELETED` e `effective_status=DELETED` por campanha.
3. Derive assets devolvíveis das atribuições/test history das campanhas com mídia nova; não devolva mídia apenas herdada por `pure_clone`, pois ela continua ligada à fonte.
4. Confirme ausência de uso em campanhas não deletadas. Asset com entrega real segue classificação/reteste; zero entrega pode voltar ao pool técnico.
5. Resolva o backend e o mesmo ID pelo contrato vigente: SA verifica metadados/bytes e o runner registrado executa a movimentação autorizada no stock permanente, com readback de owner/parent/trashed e recibo. driveId é exigido somente no staging Shared Drive. Neste contexto de devolução explicitamente autorizada, preserve histórico, limpe somente a atribuição corrente e restaure a reserva do gestor com `ares_eligible=false`, como na regra anterior. Não faça PATCH paralelo nem amplie a alteração para outras reservas, atribuições ou mídias.
6. Não inferir autorização para excluir a mídia da library Meta. Essa exclusão é separada e exige reconciliação de dependências.
7. Reporte contagens no escopo da operação/vertical, não o inventário global.

## Context-efficiency guardrails

- Stop and re-plan after more than three overlapping reads of the same file.
- Keep this main file as a routing layer; preserve detailed procedures in route packs.
- Validate the real runtime result before reporting success.
