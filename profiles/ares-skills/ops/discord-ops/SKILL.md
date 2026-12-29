---
name: discord-ops
description: "Operações do ecossistema de agentes MGS (Zeus/Atena): comunicação inter-agente via Discord, diagnóstico e reinicialização de gateway, versionamento de profiles (SOUL.md, skills) via git, roles managed, e hook git post-commit com notificação via webhook. Cobre IDs de canais/bots, DISCORD_ALLOW_BOTS, TTY check, sessão stale, rate limit, Message Content Intent, symlink pitfall e ciclo cron de sync."
tags: [discord, inter-agent, messaging, webhook, hook, git, roles, infra, notification, hermes, agent, restart, versioning, soul, profile, systemd, cron]
related_skills: [log-monitor-discord-alert, wp-plugin-mass-operation, hermes-update]
---

# Discord Ops — Comunicação Inter-Agente, Roles e Webhooks

## Regras de execução e fechamento

- Para definir uma thread fixa de relatórios, autentique origem/pai e conta antes de registrar o destino canônico. Autentique o starter no canal pai quando não estiver nas mensagens internas e os complementos no endpoint da própria thread; limite a descoberta à conta/origem. Trate título, destino, agendamento e envio pontual como intenções independentes: execute as que vierem explícitas no mesmo pedido; não infira pin, coleta imediata ou agenda. Aceite o título literal do humano no starter ou em complemento autenticado. Releia o canal pelo ID antes de registrar o binding ou alterar o nome: se o humano já renomeou a thread e o GET confirma o título exato, registre o título e a mensagem de origem sem PATCH. Só altere `name` se o nome atual for o automático do bot ou se o humano pediu explicitamente para substituir o título manual; confira igualdade literal por GET. Preserve títulos manuais sem instrução de troca. Informe título, conta e estado real da agenda, sem confundir destino registrado com acesso às fontes ou envio efetivo.

- Antes de uma limpeza de mensagens, separar mensagens próprias das de outros autores e conferir as permissões efetivas na thread e no canal pai; conseguir apagar mensagens próprias não comprova `MANAGE_MESSAGES` para as demais. Preservar canais/threads e inventariar os IDs exatos antes de excluir.
- Em substituição integral de relatórios, prepare e valide a nova versão antes de remover a anterior. Separe posts removíveis do bot, o marcador de criação da thread (tipo 21) e os avisos nativos de entrada/renomeação (tipos 1/4). Se a API retornar `50021` para um aviso, confirme que ele ainda existe e registre como aviso do sistema, não como relatório pendente nem como falta de `MANAGE_MESSAGES`. Não apague a mensagem de origem no canal pai para tentar remover o marcador da thread.
- Tratar autorização de limpeza e autorização de alterar permissões como escopos distintos. Se faltar capacidade, registrar o restante e encaminhar a um administrador autorizado pela rota operacional, sem usar a credencial dele nem conceder acesso permanente como atalho. Procedimento em `references/route-pack-02.md`.
- Antes de encaminhar um bloqueio, identifique quem deve **liberar o acesso** e quem deve **executar** a partir da última instrução autenticada. Se Rodolfo mantiver o Ares como executor e atribuir a liberação ao Zeus, preserve o mesmo pedido e não repasse a execução: documentação de propriedade, autorização humana e acesso efetivo de escrita são provas diferentes. Após a liberação, confira com a própria identidade a permissão para a ação e o alvo exatos, reconcilie efeitos anteriores e só então retome o pedido, sem ampliar o acesso nem repetir a autorização já dada. Ao informar o status, nomeie a ação que falta; não apresente falta de permissão como falta de propriedade.
- Se Rodolfo corrigir o executor após um handoff, reconcilie a mensagem anterior e retire só a instrução de executar, na mesma thread: não inicie se ainda não houve mudança; se já houve, peça o estado exato sem reversão automática nem segundo executor. Confira cada handoff ou retirada por GET, incluindo a mention efetiva. Distinga aviso entregue, aceite do destinatário e resultado validado; só o último encerra a operação. Não transforme REPORT-INFRA em fila de execução.
- Ao recuperar em outra conversa um pedido bloqueado, publicar também a conclusão na thread de origem e verificar a mensagem exata por GET; concluir na Diretoria não comprova que o solicitante foi avisado. Antes de afirmar falta de capacidade ou pedir nova menção, verificar a integração operacional autorizada do próprio Ares. Reconciliar mensagens/nonce antes de reenviar e nunca reexecutar campanhas para corrigir apenas a comunicação.

## Progresso temporário e avisos de execução

- Manter o acompanhamento ao vivo solicitado pelo usuário e verificar separadamente o encerramento visual: com limpeza automática habilitada, progressos temporários remanescentes após a resposta final exigem diagnóstico, não devem ser apresentados como comportamento normal nem resolvidos desligando `tool_progress`.
- Separar três provas no fechamento: resultado operacional, entrega externa e limpeza das mensagens temporárias. Cron ativo ou relatório preparado não comprova publicação; operação recuperada não comprova que os resíduos visuais foram removidos.
- Tratar notificações internas tardias como reconciliação do mesmo trabalho: comparar tentativa, horário e estado canônico mais recente antes de agir. Se a falha já estiver superada, não responder novamente ao pedido encerrado, repetir alertas ao usuário nem reexecutar o lote; comunicar somente mudança material ou bloqueio atual comprovado.
- Ao receber reclamação sobre resíduos com IDs concretos e limpeza autorizada, confirmar os alvos e remover somente os progressos temporários encerrados antes de prolongar o diagnóstico; preservar humanos, conclusões, relatórios e o progresso de qualquer execução nova. Verificar cada ausência por GET exato (`404` com código Discord `10008`) e informar separadamente retirada dos resíduos e reparo do mecanismo automático: DELETE manual não comprova correção da causa. Explicar somente as falhas comprovadas, sem atribuir causalidade por coincidência temporal. Receita em `references/route-pack-05.md`, seção de progresso residual.

## Transferência de contexto entre threads

- Para conferir se um trabalho em outra thread terminou, ler as mensagens atuais, resolver o checkpoint exato e conferir o recibo canônico antes de responder. Distinguir implementação validada, publicação e retomada da agenda; uma correção concluída não libera um produtor suspenso. Não iniciar outro writer para auditar o trabalho do primeiro.
- Para pedidos de acompanhar outra thread, distinguir consulta pontual de monitoramento contínuo: informar o que foi efetivamente lido e só afirmar acompanhamento automático quando existir um mecanismo ativo verificado. Não criar uma segunda execução da operação para manter contexto.
- Diferenciar o objeto do pedido antes de publicar: resumir a conversa preserva decisões, correções e pendências; transferir uma análise indicada por prints ou mensagens exige o relatório completo, com todas as contas, tabelas, projeções e ressalvas. Não substituir a análise solicitada por outro resumo.
- Preferir o texto original das mensagens à retranscrição dos prints; imagens identificam o relatório, mas OCR pode alterar nomes, IDs e valores. Preservar ordem e conteúdo das partes, atribuir o autor e informar a data/hora da consulta original; republicação não é nova auditoria nem validação independente dos números.
- Publicar na thread indicada, sem anexos não solicitados, sem apagar o histórico e sem acionar outros bots desnecessariamente. Confirmar somente após leitura das partes no destino e fornecer o link direto. Receita: `references/discord-thread-history-import.md`, seção de transferência.

## Progressive disclosure — mandatory

1. Identify the exact operational branch below.
2. Load one route pack first; load another only when the first requires it or live evidence changes the branch.
3. Search the selected reference or exact source symbol before opening broader ranges.
4. Never load every reference or historical case study “for context.”
5. Reduce tool output above roughly 5 KB before another broad lookup.

Completion criterion: only the procedure and evidence required for the current action are loaded.

## Operational route packs

- **SEÇÃO A — Comunicação Inter-Agente (Zeus → Atena) → Limpeza pós-loop de regras persistidas** → `references/route-pack-01.md`
- **Pedidos operacionais ao Zeus e permissões de canais → Layout de alertas automáticos via webhook** → `references/route-pack-02.md`
- **Pitfall: não quebrar blocos ```text no meio ao dividir mensagens longas → Quando usar** → `references/route-pack-03.md`
- **Cron-worker architecture / provider pinning → Reinicialização** → `references/route-pack-04.md`
- **Causa raiz difícil: Message Content Intent → Logs úteis** → `references/route-pack-05.md`
- **SEÇÃO F — Threads: Ciclo de Vida, Tokens e Leitura de Histórico → SEÇÃO G — Importar histórico de thread antiga por link/ID** → `references/route-pack-06.md`
- **SEÇÃO E — Versionamento e Edição de Profiles (SOUL.md, config.yaml, skills) → Política de extensão de skills** → `references/route-pack-07.md`

## Context-efficiency guardrails

- Stop and re-plan after more than three overlapping reads of the same file.
- Keep this main file as a routing layer; preserve detailed procedures in route packs.
- Validate the real runtime result before reporting success.
