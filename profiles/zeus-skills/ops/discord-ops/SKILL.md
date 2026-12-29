---
name: discord-ops
description: "Operações do ecossistema de agentes MGS (Zeus/Atena): comunicação inter-agente via Discord, diagnóstico e reinicialização de gateway, versionamento de profiles (SOUL.md, skills) via git, roles managed, e hook git post-commit com notificação via webhook. Cobre IDs de canais/bots, DISCORD_ALLOW_BOTS, TTY check, sessão stale, rate limit, Message Content Intent, symlink pitfall e ciclo cron de sync."
tags: [discord, inter-agent, messaging, webhook, hook, git, roles, infra, notification, hermes, agent, restart, versioning, soul, profile, systemd, cron]
related_skills: [log-monitor-discord-alert, wp-plugin-mass-operation, hermes-update]
---


## Progressive disclosure — mandatory

1. Identify the exact operational branch below.
2. Load one route pack first; load another only when the first requires it or live evidence changes the branch.
3. Search the selected reference or exact source symbol before opening broader ranges.
4. Never load every reference or historical case study “for context.”
5. Reduce tool output above roughly 5 KB before another broad lookup.

Completion criterion: only the procedure and evidence required for the current action are loaded.

## Finalizar uma thread a pedido

1. Validar remetente, thread e canal pai contra a autoridade vigente; tratar o pedido de finalizar a conversa como arquivamento, não exclusão, bloqueio ou mudança nos servidores.
2. Publicar uma única confirmação curta de encerramento, sem mentions, e conferir a mensagem pelo ID exato antes de arquivar.
3. Arquivar somente a thread solicitada e consultar novamente seu `thread_metadata.archived`; sucesso no envio da mensagem não comprova arquivamento.
4. Não publicar uma segunda resposta após o readback, nem pelo envio automático da resposta final do turno: uma nova mensagem pode reabrir a thread e invalidar o estado acabado de verificar. A confirmação enviada por ferramenta já é a resposta pública; não duplicá-la em um resumo final. Resolver a entrega final antes do PATCH e fazer do arquivamento com GET a última operação pública, sem adicionar `locked=true` para contornar esse problema. Se outra mensagem já tiver sido publicada depois do GET, não usar esse readback anterior como prova do estado atual; reler o alvo antes de afirmar que continua arquivado.

Receita de REST e verificação: `references/discord-threads-lifecycle.md`, seção **Encerramento explícito com histórico preservado**.

## Limpar mensagens sem alterar a thread

Em limpeza seguida de republicação, valide no Discord o pedido humano vigente e, se houver handoff, o bot remetente e a lista exata que lhe cabe. Uma nova rodada tem inventário próprio: preserve a thread, o canal pai, os avisos nativos e qualquer mensagem fora da lista autorizada. Separe os alvos por executor, sem duas identidades tentando excluir a mesma mensagem, e mantenha o autor do relatório como único publicador.

Depois do readback dos alvos, dê uma única confirmação curta na origem. Se a confirmação com menção ao executor já foi publicada e conferida, ela é a resposta pública; não repita o resumo na mesma thread. Só libere a republicação após a validação e deixe explícito que o aviso não comprova a entrega do relatório.

Quando o pedido também parar um monitor, interrompa todos os agendamentos do mesmo monitor, inclusive a continuação noturna, e verifique o fim da execução em andamento antes da limpeza. Pausar a agenda não encerra processos já iniciados. Preserve o job para retomada e confirme separadamente a parada e a exclusão. Procedimento: `references/discord-batch-message-deletion-rate-limits.md`.

## Exclusão de canais obsoletos

Resolva o ID e confirme a finalidade pelo histórico e pelos consumidores atuais antes de recomendar exclusão. Obtenha a confirmação crítica do alvo e da perda de histórico; se Rodolfo dispensar explicitamente o backup nessa confirmação, respeite a dispensa somente para esse alvo, registre-a e execute sem exportação nem nova rodada de aprovação. Não transforme a dispensa pontual em política geral sem backup. Preserve o canal sucessor e não altere permissões, rotas ou reinicie gateways sem dependência comprovada. Receita de inventário, DELETE e readback: `references/route-pack-09.md`, seção **Exclusão de canal redundante**.

## Criar canais e threads fixas

Se Rodolfo pedir para confirmar o entendimento antes de aplicar, devolva na origem a categoria, os nomes, a contagem e o que fica fora do escopo. Não faça escritas nesse turno; execute quando ele confirmar a criação daquele mesmo plano, sem pedir um terceiro OK por rotina. Preserve os títulos manuais e não acrescente threads que aparecem só no exemplo.

Use o exemplo como modelo de organização, não como autorização para copiar a audiência. Para canais privados novos, confirme a audiência do destino e não herde cargos da categoria nem altere canais existentes. Criar a estrutura não vincula contas, habilita o bot ou muda entregas automáticas. Na entrega, informe a contagem verificada, links agrupados por canal, quem tem acesso e o que não foi ativado.

Para adicionar alguém que Rodolfo já colocou nos canais pais, confirme o acesso existente, resolva as threads por ID e valide o vínculo com o pai. Execute apenas a inclusão nas threads solicitadas e confira a lista de membros de cada uma; não reaplique permissões do canal nem renomeie o destino se o nome mudou desde o inventário.

Receita de criação, retomada e validação: `references/route-pack-09.md`, seção **Estrutura fixa em lote: canais privados com threads por conta**.

## Habilitar respostas em canais compartilhados

Ao criar ou habilitar um canal compartilhado:

1. Resolver o destino e a identidade exata dos participantes; separar visibilidade Discord, autorização para comandar o agente e admissão de mensagens pelo gateway. Criar o canal não conclui as outras duas camadas.
2. Identificar o agente responsável. Ele responde sem menção no canal dedicado, inclusive quando o responsável é Zeus; Zeus exige menção quando é visitante de outro executor. Não habilitar resposta livre simultânea de dois agentes por padrão.
3. Preservar o padrão de Rodolfo: mensagem humana comum nova no canal pai abre uma thread ancorada na mensagem; continuação permanece na thread existente. Resposta sem menção não significa entrega inline. Configurar participantes automáticos por canal pai, sem adicionar o colaborador globalmente às conversas privadas.
4. Quando Rodolfo delegar Full de uma área, registrar usuário, domínio e canal/threads na fonte canônica e reconciliar allowlist de transporte, prompt/SOUL e rota. Executar pedidos não críticos dentro da delegação sem novo OK por tarefa; não converter Full de domínio em administração global nem dispensar gates críticos.
5. Validar separadamente canal criado, autoridade persistida, configuração preparada, processo ativado e comunicação observada. Não declarar atendimento ativo por sucesso de criação ou edição em disco; teste com menção não prova resposta sem menção.
6. Se Rodolfo já mandou pedidos que ficaram sem resposta, recupere os originais do Discord antes de pedir reenvio. Depois de habilitar a rota, encaminhe cada original ainda pendente ao executor único na própria thread, como handoff identificado, sem se passar pelo usuário ou duplicar execução. Verifique separadamente entrega, leitura do original, resposta e conclusão da ação pedida; encaminhar um pedido de cron não confirma agendamento.

Receita de habilitação, recuperação de originais e cobertura de teste: `references/route-pack-02.md`, seção **Canal novo de relatórios: diagnóstico e habilitação**. Visibilidade e membership por canal: `references/route-pack-09.md`.

## Correção de respostas em outra thread

Quando Rodolfo pedir para ler uma thread e corrigir a resposta de outro agente, diagnosticar o pedido e a execução exatos antes de atribuir erro ao agente. Publicar a retificação na thread indicada, sem apagar ou se passar pelo autor original, e validar o conteúdo entregue; explicar apenas na conversa atual não satisfaz o pedido. Distinguir resposta corrigida, bloqueio resolvido e entrega operacional concluída. Após confirmação, reler o alvo e a continuidade da origem antes de escrever ou acionar o executor: confirmações do mesmo pedido em duas threads correspondem a uma única recuperação, não a duas execuções. Não descrever o relatório como retomado apenas porque existe uma sessão dona ou um payload de handoff preparado; exigir envio confirmado e atividade nova do executor. Receita de leitura, correlação de sessão e investigação de recusa: `references/route-pack-03.md`, seção **Investigar e retificar resposta de outro agente**.

## Orientar outro agente sem assumir a execução

Quando Rodolfo pedir para ensinar ou explicar ao agente como corrigir, executar nesta ordem:

1. Fixar o agente como único executor e dono da investigação, reparo autorizado, QA e entrega; Zeus orienta, não assume uma escrita paralela. Atualizar o checkpoint se a escolha do executor substituir um plano anterior.
2. Validar os pré-requisitos recuperáveis em leitura e consultar o procedimento técnico relevante antes do envio. Quando o pedido for equiparar a capacidade técnica do executor, comparar ferramentas habilitadas, referências permitidas e receitas disponíveis e exercitar a operação segura pelo runtime/perfil dele; sucesso de Zeus não comprova acesso do destinatário. Se faltar uma receita, disponibilizar procedimento ou helper compartilhado testado, em vez de repetir “você tem autonomia”. Fornecer próxima ação concreta, fontes, alvos, teste de aceite e condições de parada, sem inferir concessão global de privilégios.
3. Publicar na origem solicitada e conferir o conteúdo entregue. Se Rodolfo pedir resposta antes do envio, responder primeiro se o caminho está comprovado ou ainda é uma hipótese; não prometer que instrução equivale a capacidade de executar.
4. Deixar descoberta, preparação, reparo e retomada não críticos já autorizados com o executor, sem aprovação rotineira de Zeus nem novo OK do solicitante. Para Creative Ops, conferir a exceção vigente em `context/routes.md` e na matriz antes de escalar: a publicação de um patch localizado e reversível no próprio executor do Ares não exige handoff só por tocar produção. Preserve o pedido e o writer originais. Separe recuperação delegada de concessão de acesso e de ação crítica; peça decisão só para a etapa efetivamente protegida.
5. Ao receber nova evidência, avançar da última camada comprovada. Se uma fase intermediária terminou mas o pedido original ainda tem saldo, comunicar a próxima ação concreta também ao executor na origem, não apenas explicá-la na thread privada do CEO; conferir o envio e preservar o writer. Não reiniciar o ciclo com a mesma busca, nova cobrança de autonomia ou repetição do mesmo pedido de confirmação sem mudança material. Se o pré-requisito continuar indisponível, dar uma conclusão única com fato, lacuna e decisão necessária; não apresentar outra orientação como recuperação.

Não transformar envio de instrução em implantação autorizada, nem afirmar que o método funciona ponta a ponta apenas porque o acesso administrativo passou. Distinguir instrução entregue, execução observada e resultado aceito.

## Comparar alternativas para uma operação que falhou

1. Tratar exemplos condicionais de Rodolfo como hipóteses, não como novos pedidos de produção. Resolver nas fontes a conta e a identidade da fonte; nomes repetidos exigem desambiguação antes de qualquer execução.
2. Comparar os deltas reais: mesma conta versus transferência entre contas, mesma Página versus troca de Página e mídia preservada versus substituída. Separar obstáculos eliminados, etapas compartilhadas e dependências novas; uma redação diferente só muda o diagnóstico quando muda a operação.
3. Reconhecer modalidades já executadas como operações conhecidas. Não apresentar troca de Página/criativos como novidade ou impedimento rotineiro só porque há várias etapas internas; distinguir suporte histórico da modalidade, integração da conta atual e aceite produtivo do pedido exato.
4. Localizar a etapa comum ao erro antes de estimar sucesso da alternativa. Um erro genérico do provedor não prova causa externa, e mudar a fonte não comprova recuperação. Dizer objetivamente o que a alternativa simplifica e o que somente um teste autorizado pode confirmar, sem culpar a formulação de um pedido claro.

## Acompanhar execução de outro agente

Quando Rodolfo pedir para acompanhar, observar a execução até a entrega ou um bloqueio decisório concreto, sem assumir o writer nem enviar cobranças repetidas ao agente:

1. Ler as mensagens posteriores ao último checkpoint na thread operacional e vincular a confirmação humana autenticada ao mesmo pedido. Se ela resolveu horário ou outro parâmetro, retirar essa pendência do próprio checkpoint sem sobrescrever o do executor nem pedir novo OK. ACK, indicador de atividade e resumo do agente não comprovam execução.
2. Identificar o pacote e o recibo finais. Não somar testes de candidatos substituídos nem promover fixtures, lint ou revisão local a recuperação certificada em produção.
3. Se a revisão mudar a finalidade do pacote, explicitar a diferença antes de recomendar autorização: inspeção/exportação não é reparo, e sua aprovação não libera escrita posterior.
4. Para acompanhamento curto, manter observação limitada em foreground. Só prometer continuidade após encerrar o turno quando existir um mecanismo durável configurado e verificado; não criar cron apenas para responder uma consulta pontual. Quando Rodolfo disser que ainda enviará um novo pedido, iniciar em espera pelo comando humano na origem e correlacionar seu ID ao novo request, sem executar a hipótese nem retomar o lote anterior pausado. Usar estado/cursor próprios do observador, preservando o checkpoint e o writer do executor. Distinguir agendamento confirmado de primeira observação executada; a promessa de acompanhar até o fim exige também continuidade verificável após o limite de ciclos, não apenas uma instrução de renovação no prompt.
5. Encerrar com o resultado verificado ou com o que não aconteceu, o bloqueio que permanece e a ação exata de Rodolfo — ou “nenhuma”. Ao pedir uma decisão, diga se ela libera a execução ou apenas fixa um parâmetro; se o bloqueio técnico é independente, continue o reparo autorizado sem esperar a resposta. Não repita aprovações já dadas nem apresente acompanhamento concluído como reparo concluído.

## Execução ponta a ponta sem vai e vem

Quando Rodolfo pedir que o executor resolva tudo, Zeus acompanhe e ambos avisem somente no fim, encaminhe a decisão à origem com próxima ação e critérios de aceite; não devolva outra aprovação genérica. Se a fala responder a uma proposta crítica já delimitada, vincule-a àquele ciclo exato, sem convertê-la em autorização crítica global. Preserve o executor único, investigue travamentos e oriente recuperação segura; escale somente decisão protegida realmente nova. Antes de prometer acompanhamento após o turno, configure e valide mecanismo durável, silencioso e limitado, com checkpoint, dedupe, condição de encerramento e continuidade se a janela expirar. Mensagens intermediárias ficam fora da conversa do CEO; conclusão exige resultado real, não ACK, testes locais ou instrução enviada.

## Corrigir documentação de escopo de outro agente

Quando Rodolfo corrigir uma recusa e pedir atualização da documentação, compare primeiro a regra específica do agente com o gate executável; não transforme automaticamente a correção em ampliação de permissões. Para Ares, consulte `context/ares-asset-scope.md`, o catálogo positivo SB e `mgs-domain-scope.py list --agent ares` antes de exigir cadastro institucional adicional. Uma consulta por vertical, como SHEIN, não fornece nem exige por si só um domínio explícito: comece pelo catálogo autorizado e confirme a classificação com evidência operacional.

Distinguir o alvo da operação de valores embutidos no pedido: URL fornecida apenas como campo de destino de campanha Meta não é administração do site. Para Ares, resolver a exceção vigente em `context/security-policies.md` (Política 3) e `context/ares-asset-scope.md`; não cadastrar o host nem ampliar permissões de infraestrutura para corrigir essa classificação. Se a política vigente conflitar com a correção pedida, obter a confirmação crítica antes de alterá-la.

Atualize primeiro a fonte canônica e reconcilie a regra específica com a matriz genérica que gerou o escalonamento. Registre pelo controlador institucional e use supersessão quando substituir uma regra existente. Depois alinhe o trecho conflitante do SOUL vivo e seu espelho somente com a aprovação protegida aplicável. Se o pedido de aprovação expirar, confira que a escrita não ocorreu e mantenha a etapa pendente; não repita automaticamente nem use outro caminho. Se Rodolfo pedir explicitamente o reenvio na origem autenticada, reabra a aprovação para a mesma edição, pelo mesmo mecanismo, sem refazer a fase canônica já validada. Pedir reenvio não aprova a escrita. Se a aprovação não for concedida, valide a política canônica independentemente, confirme que os dois arquivos de instruções ficaram intactos e reporte só a edição pendente. Quando uma delegação voltar a ser ignorada, compare a regra sempre carregada com a fonte sob demanda: a política pode estar correta e ser consultável sem já estar no prompt ativo. Preserve pausas editoriais e separe falta de capacidade técnica, falta de autoridade e falta de carregamento. Antes de encerrar uma correção de autoridade/comportamento:

1. **Validar a fonte e a montagem do contexto.** Conferir identidade/permissão vigente, fonte canônica e igualdade entre SOUL vivo e espelho. No resolver nativo, fixe o perfil-alvo e passe a janela efetiva do modelo configurado (por exemplo, `load_soul_md(context_length=janela, home_override=perfil)`), respeitando um teto explícito se houver. Sem a janela, um teste isolado pode cair no teto padrão e simular truncamento que não ocorre no runtime. Compare o texto carregado e confira a regra distintiva; isso comprova montagem de contexto novo, não adesão do modelo, atualização da thread aberta ou execução da tarefa recusada. Quando a validação comportamental de uma sessão nova fizer parte do pedido, use o canário local sem ferramentas de `references/cross-agent-session-policy-cutover.md`, sem interferir em threads abertas.
2. **Verificar a ativação nas conversas existentes.** Inspecionar no runtime implantado a construção do prompt, a assinatura de reutilização do agente e os pontos de invalidação; não deduzir hot reload da simples edição do arquivo. Se o prompt estiver congelado por sessão, distinguir um contexto recém-construído da sessão já aberta, que pode continuar usando os bytes anteriores.
3. **Delimitar a intervenção realmente necessária.** Não chamar reinício de gateway de obrigatório apenas porque uma sessão pode estar desatualizada. Antes de recomendar recarga localizada, comprovar que o mecanismo nativo existe, preserva histórico/ownership e efetivamente reconstrói o contexto; uma possibilidade não testada não é procedimento validado. Não executar campanhas, resetar sessões, interromper trabalho ativo ou acordar o agente apenas para provar uma atualização documental.
4. **Responder com o escopo exato de conclusão.** A perguntas como “foi tudo corrigido?” ou “precisa reiniciar?”, dizer primeiro o que está comprovado e, na mesma resposta, qual camada continua sem validação. Não abrir com um “sim” irrestrito quando só a documentação passou, nem apresentar atualização de contexto apenas recomendada como já executada. Separar documentação persistida, gate validado, contexto ativo atualizado e comportamento operacional observado.

Receita e diagnóstico de recusas: `references/route-pack-03.md`, seção **Investigar e retificar resposta de outro agente**.

## Consolidar rotas funcionais na mesma thread

Ao consolidar criação e clone, preserve os contratos separados e selecione o modo pela intenção do pedido, não apenas pelo ID da thread. Reconcile registry, consumidor, contratos, prompts, verificadores e config vivo/versionado; testes de unicidade de destinos precisam admitir compartilhamento explicitamente autorizado. Antes do fechamento, releia decisões posteriores no destino antigo: ele pode ter recebido outro propósito autorizado em paralelo. Não sobrescreva esse adendo nem trate variação de serialização YAML como drift semântico. Receita: `references/functional-route-consolidation.md`.

## Resumos executivos de threads para Rodolfo

Quando Rodolfo pedir para resumir threads ou disser que há informação demais, leia as fontes e entregue uma síntese para decisão, não outro relatório técnico:

1. Abra com uma frase dizendo o assunto comum e o impacto prático.
2. Agrupe por problema ou decisão, separando **Problema, Solução recomendada e Quem decide**; não resuma mensagem por mensagem.
3. Diferencie publicação, validação pública e conclusão. Não trate pendência de apresentação como texto errado nem some grupos sobrepostos.
4. Feche com o que já foi feito, o que continua pendente e a recomendação operacional. Use poucos números essenciais e links das fontes; deixe hashes, IDs internos, testes e caminhos fora do corpo.
5. Informe que o estado vem dos últimos registros consultados quando não houve verificação produtiva nova. Não execute nem interprete o pedido de resumo como aprovação.

O quadro de cobertura de leitura é apropriado quando ele pede auditoria ou pergunta se tudo foi lido; não o use como resposta padrão a um pedido de resumo simples. Receita de leitura e resolução da origem: `references/route-pack-03.md`.

## Delegação de decisões e comunicação na origem

Quando Rodolfo transferir a decisão a uma gestora, separe **autoridade delegada**, **aprovação do plano** e **execução validada**. Persistir a autoridade não aprova automaticamente os planos pendentes. Consulte a fonte canônica atual, não uma lista de permissões copiada para a skill. Depois, esclareça as pendências na thread operacional indicada e mencione a pessoa solicitada com allowlist explícita de usuários; não acorde outro bot apenas para anunciar a decisão. Preserve limites críticos, escopo por área e acesso privado. Fluxo de persistência, publicação e readback: `references/route-pack-03.md`, seção **Comunicar delegação e encaminhar decisões pendentes**.

## Authority corrections in ContentOps handoffs

For Raquel editorial/selective-cache requests, resolve the current `data/atena/editorial-manager-authority.json` before applying a historical CEO-only file-cache gate. The confirmation authority for proven regenerable selective cache is delegated there; do not narrow a permanent CEO correction to the example manifest or repeatedly request CEO approval for equivalent ContentOps work. Keep exact-target approval, backup/canary/readback, general file-deletion/credential/runtime/Finance/Router limits, and the current executor. A governance-only handoff does not transfer execution or authorize a parallel writer. Persist the supersession and correct Zeus-owned pending checkpoints so an obsolete hold cannot revive on resume.

## Operational route packs

- **Referências recentes → Escopo por agente/thread antes de reportar pendências** → `references/route-pack-01.md`
- **Mentions cross-agent em canal de outro agente → Challenges por IP de datacenter em fluxos Ares** → `references/route-pack-02.md`
  - Prova de consulta à regra e, separadamente, cutover de prompt com readback de `state.db` → `references/cross-agent-session-policy-cutover.md`
- **Recuperar e consolidar continuidade de thread grande → Novo agente Discord/Hermes — bootstrap de bot, token e service** → `references/route-pack-03.md`
- **Enviar arquivos grandes/anexos no Discord → Formato REPORT-INFRA (Atena/Ares → Zeus)** → `references/route-pack-04.md`
- **Excluir alertas/mensagens em lote com HTTP 429** → `references/discord-batch-message-deletion-rate-limits.md`
- **Processamento Zeus de REPORT-INFRA** → `references/route-pack-05.md`
- **Processamento Zeus de REPORT-INFRA com cron Hermes de outro profile → Alternativa Operacional** → `references/route-pack-06.md`
- **SEÇÃO C — Hook git post-commit com notificação Discord → Política MGS de tool progress no Discord** → `references/route-pack-07.md`
- **Gateway routing/restart incident reference → Channel permission overwrites and narrow delegation** → `references/route-pack-08.md`
- **Adding a user to a private Discord thread → Separar canais privados/diretoria e canais de equipe → Usuário autorizado silencioso por drift entre registry/config/.env → Diagnóstico de título ruim em auto-thread** → `references/route-pack-09.md`
- **Regra MGS: renomear thread nova uma vez; nunca renomear thread já aberta → Pitfall crítico: função segura pode estar sobrescrita por duplicata posterior** → `references/route-pack-10.md`
- **Correção preferida: título IA uma vez após a primeira resposta → Patch local `busy_input_mode` em gateway** → `references/route-pack-11.md`
- **Pitfalls (restart) → Aviso antes de thread ficar oculta por auto-archive** → `references/route-pack-12.md`
- **Threads antigas continuam abertas na sidebar de usuários adicionados → SEÇÃO E — Versionamento e Edição de Profiles (SOUL.md, config.yaml, skills)** → `references/route-pack-13.md`
- **Quando usar → Solução implantada em produção — cópia periódica via cron** → `references/route-pack-14.md`
- **Diagnóstico rápido: symlink vs arquivo real no git → Política de extensão de skills** → `references/route-pack-15.md`

## Retomar handoff sem acionar o anti-loop

Para `reply_to_reply`, confirme a causa no log do gateway e a ausência de ingestão no `state.db`. O guard avalia o estado da conversa por remetente (`chain.replied_to`), não a referência visual do reply; trocar a âncora para uma mensagem humana antiga não reseta a cadeia. Uma nova mensagem humana admitida ou a expiração do intervalo real sem novos eventos permite retomar. Consulte a configuração live, não envie durante o cooldown (a tentativa pode atualizar o relógio), preserve dono e request e verifique tanto o GET quanto a ingestão. Não desative o anti-loop.

## Verificação de mensagens e embeds

Prefira o transporte canônico para publicar e faça readback do ID exato antes de declarar entrega. Para REPORT-INFRA, uma listagem com `content` vazio não comprova nem falha nem sucesso do embed: valide `embeds`, campos esperados e ausência de mentions. Em GET direto, use a mesma identidade e os headers do transporte canônico; não conclua perda de permissão a partir de um probe com transporte diferente. Receita: `references/report-infra-delivery-verification-2026-07-02.md`.

## Context-efficiency guardrails

- Stop and re-plan after more than three overlapping reads of the same file.
- Keep this main file as a routing layer; preserve detailed procedures in route packs.
- Validate the real runtime result before reporting success.
