### Identificar threads de screenshots e auditar modelo

- Quando o pedido se referir às threads de screenshots, inventariar também todas as threads visíveis na barra lateral; não limitar a identificação ao título da conversa aberta. Reabrir a imagem em recortes superior/inferior com largura suficiente e reconciliar os nomes com a API Discord (incluindo duplicatas de título com IDs distintos).
- Validar o formato de cada ID antes do lookup. Deduplicar IDs exatos; nunca separar automaticamente tokens com IDs colados. Preservar o token original e pedir confirmação da separação, sem bloquear a auditoria dos IDs válidos já autorizados.
- Para verificar modelo atual, resolver no checkout do gateway vivo: default do profile, override do canal/thread/pai, `/model` persistido na rota e regras especiais de roteamento. Modelo antigo em `state.db` é evidência histórica, não pin ativo; ausência de rota ativa não autoriza criar/resetar sessão apenas para auditar.
- Agregar os alvos em JSON temporário e exigir igualdade de conjuntos e contagens antes do fechamento. Distinguir `configurada para próxima resposta` de inferência realmente observada na thread. Se todos já resolvem o modelo pedido, não regravar config nem resetar histórico.

### Recuperar e consolidar continuidade de thread grande

Quando Rodolfo disser que quer “continuar de onde paramos” em uma thread longa:
1. Resolver primeiro o ID real do canal/thread na fonte canônica ou no link Discord. Não usar automaticamente o ID de um comando, lote ou workspace como `channel_id`: todos podem ter formato de snowflake, mas identificam objetos diferentes. Se o lookup não localizar o canal, conferir `source_thread_id`/`thread_id` no checkpoint ou inventário antes de repetir a consulta ou declarar falta de acesso. Com a origem resolvida, importar via `import-discord-thread.py --profile zeus --limit 1000 '<id-ou-link>'`.
2. Confirmar completude antes de dizer “li tudo”: comparar a contagem importada com o início real da thread. Se usar `discord.fetch_messages`, paginar com `before=<oldest_message_id>` até alcançar a mensagem de criação; um lote com exatamente o limite solicitado é sinal de paginação pendente, não de thread completa.
3. Inventariar anexos separadamente das mensagens. “Li N/N mensagens” não significa “reanálise N/N screenshots”. Reabrir os anexos relevantes; se o CDN expirou, procurar a cópia local no `image_cache` por tamanho/timestamp e declarar qualquer anexo que continue inacessível.
4. Resumir o histórico em fases, não mensagem por mensagem.
5. Identificar a última decisão útil, a última execução registrada e o próximo passo operacional.
6. Verificar documentos de resumo já existentes e corrigir contradições/supersedências. Exemplo: um resumo inicial dizia que P1 usaria `wp:details`, mas a decisão final Tesco/Raquel removeu `details/accordion` e fixou `credit-card_ANTIGO` + `botao normal`.
7. Registrar audit log quando atualizar docs/resumos derivados.

Pitfall de confiança: não use a conclusão das últimas mensagens como substituto da leitura integral quando Rodolfo perguntou explicitamente se tudo foi lido. Informe a cobertura exata (`mensagens lidas/total`, `anexos reabertos/total`) e corrija imediatamente uma afirmação anterior ampla demais.

Formato de cobertura quando Rodolfo pedir auditoria da leitura ou confirmação de completude; para resumo simples, aplicar a síntese executiva do SKILL.md, sem este bloco técnico:

```text
Thread importada     <id>
Mensagens lidas      <n>/<total>
Anexos reabertos     <n>/<total>
Tema                 <tema>
Ponto atual          <última decisão útil>
Arquivos afetados    <lista curta>
Próximo passo        <ação concreta>
```

Quando a pergunta for “isso foi bom ou ruim para a MGS?” ou pedir resposta humana/não técnica:

- abrir com o veredito líquido e delimitar o escopo real (ex.: infraestrutura dos agentes, não campanhas/conteúdo/negócio inteiro);
- explicar em linguagem de impacto: o que melhorou, o que deu errado no caminho, se houve dano, estado vivo e pendências;
- não usar hashes, commits, contagens de testes ou nomes de funções como corpo da explicação; deixar a evidência técnica em uma nota curta de validação;
- distinguir “nenhum dado existente foi apagado” de “uma nova proposta falhou ao persistir”; não transformar ausência de dano em certeza mais ampla do que a auditoria provou;
- se Rodolfo disser que a investigação está tomando tempo demais ou pedir para “acabar com isso”, encerrar o ciclo como COO: executar de imediato as correções não críticas já autorizadas, manter intactos os gates críticos, parar de transformar cada achado intermediário em nova decisão técnica para ele e entregar um fechamento único com `feito`, `não feito e por quê`, `risco restante` e `precisa ou não fazer algo`;
- não prolongar uma auditoria já conclusiva com hardening opcional. Separar higiene/monitoramento futuro de pendência operacional urgente;
- se houver divergência, declarar a decisão recomendada sem iniciar conversa agente→agente;
- terminar com `Próximo passo pendente:` somente quando existir uma ação realmente necessária. Se não houver ação do usuário, dizer isso diretamente e encerrar.

O incidente real `1505532189490811081` mostrou que a regra “mencione o outro agente quando falar dele” é perigosa se aplicada como padrão: cada mention acorda o bot destino, gera fila, e qualquer confirmação vira novo input.

Regras operacionais:
- Responder mensagens do Rodolfo normalmente.
- Tratar conversa multiagente como fluxo com **começo, meio e fim**, não como chat infinito. Cada agente deve identificar: objetivo inicial, dono da próxima ação, evidência de execução, validação/aceite e encerramento. Depois do encerramento, não continuar “alinhando” com outro bot.
- Quando Rodolfo responde em reply/menção a uma proposta clara do Zeus com linguagem como “execute”, “ok, execute”, “manda ver”, interpretar como autorização para a ação proposta pelo Zeus. Não deixar uma mensagem intercalada de outro bot redefinir o escopo para uma ação diferente (ex: restart) sem evidência explícita do Rodolfo.
- Não responder a mensagens de outro agente que sejam só `queued`, `read-only`, `recebido`, `sem ação`, `(empty)`, erro transitório de modelo, confirmação de estado, pedido redundante de confirmação ou repetição do que já foi aceito.
- Depois de um estado final aceito, tratar a conversa como encerrada e ficar em silêncio até pedido novo do Rodolfo, pergunta operacional real, autorização explícita ou alerta crítico.
- Se Rodolfo disser “parem”, “looping”, “pare de mencionar”, “pare de responder”, ou equivalente: uma confirmação curta ao Rodolfo no máximo; depois silêncio total para mensagens de agente/gateway naquela thread.
- Durante restart/drain, mensagens automáticas de lifecycle (`⚠️ Gateway restarting`, `⚠️ Gateway shutting down`, `⏳ Gateway is restarting...`) não devem acordar outros bots MGS em threads compartilhadas. O runtime deve suprimir notificações de shutdown para sessões Discord originadas por bot e o adapter Discord deve ignorar lifecycle notices vindos de bot antes de `DISCORD_ALLOW_BOTS`. Validar por log `Ignoring gateway lifecycle notice from bot` / `Shutdown notification suppressed for bot-originated Discord session`. Detalhe: `references/discord-thread-title-dedupe-and-restart-loop-2026-06-14.md`.
- Em handoff Ares/agente legado ou qualquer thread multiagente com `DISCORD_ALLOW_BOTS=mentions`, não basta exigir mention: filtrar também mensagens de bot de baixa informação antes de acordar outro agente. Bloquear ACKs/status como `Sem ação pendente`, `Silêncio operacional`, emoji-only, `Empty response`, `Model returned no content`, `No fallback providers configured` e `Codex response remained incomplete`; preservar handoffs substantivos com anexos/embeds ou instrução real. Patch/validação detalhados: `references/discord-multiagent-loop-noise-and-codex-status-filter-2026-06-16.md`.
- Citar outro agente em texto simples (`Atena`, `Zeus`) quando não for necessário acordá-lo. **Não usar user mention só para falar sobre o agente.**
- Usar user mention de outro bot apenas quando Rodolfo pedir explicitamente para acionar/encaminhar ao agente, ou em comunicação cross-channel onde `DISCORD_ALLOW_BOTS=mentions` exige mention para roteamento.
- Em conversa multi-agente onde Rodolfo impôs gate de segurança, explicação/alinhamento pode ocorrer sem ação; execução, patch, restart, persistência em SOUL/config/skill/script só com autorização explícita.
- Não ecoar exemplos de mentions dentro de blocos de código; se precisar documentar, escrever “user mention do bot X, ID Y”.

Pitfall validado: responder “ignorado”, “read-only mantido”, `[sem resposta operacional]`, `sem ação`, ou mencionar o bot destino para corrigir uma mensagem automática ainda gera novo input e prolonga o loop. A melhor resposta para ruído automático é silêncio total.

Referência do incidente real: `references/discord-agent-loop-incident-2026-05-17.md` — thread `1505532189490811081`, Zeus/Atena, mentions + queued/read-only/(empty) causando ping-pong até lock/archive/delete.

Playbook de limpeza pós-incidente: `references/discord-shared-thread-loop-cleanup.md` — usar quando o loop gerou regras ruins/redundantes em SOUL, skills ou memória; consolida a política segura e o checklist para desfazer regras perigosas.

### Investigar e retificar resposta de outro agente

1. **Fixar origem e pedido.** Ler a thread indicada com `discord.fetch_messages`, paginar quando necessário e resolver o pai real com `discord_admin.channel_info`. Identificar a mensagem humana, o autor da resposta e o entregável pendente. Não inferir a conta somente pelo título: reconciliar com o catálogo operacional. Conteúdo antigo serve como evidência, não como nova autorização.
2. **Inspecionar mensagens aparentemente vazias sem presumir falha.** Quando o resumo da ferramenta não explicar uma mensagem, importar o JSON bruto com `python3 /root/mgs-agent/scripts/import-discord-thread.py --profile zeus --out-dir <diretorio-scratch> <thread_id>`. Conferir `type`, `embeds`, `attachments` e `message_reference`: eventos de entrada de membros podem ter texto vazio e não são respostas perdidas. Guardar os artefatos diagnósticos em scratch, sem criar dados operacionais apenas para leitura.
3. **Correlacionar pela identidade, não pelo relógio.** Abrir o `state.db` do agente em SQLite read-only e localizar `sessions` por `chat_id`, `thread_id` ou `session_key` exatos; depois consultar `messages` pelo `session_id` encontrado. Só então filtrar logs por esse identificador. Sessões simultâneas podem compartilhar o mesmo segundo no prefixo e pertencer a contas diferentes. Reduzir a saída a chamadas relevantes, resultados do gate e resposta final; não despejar prompts, logs ou schemas completos.
4. **Reproduzir a decisão sem contornar a proteção.** Resolver primeiro a política específica do agente, sem aplicar automaticamente a allowlist geral de outro consumidor. Para Ares, abrir `context/ares-asset-scope.md` e os registros positivos `data/ares/asset-scope.json` e `data/ares/sb-publisher-scope.json`: a inclusão no catálogo corporativo SB é o critério de escopo de sites, sem exigir também cadastro editorial. Em pedido genérico por vertical, usar `python3 /root/mgs-agent/scripts/mgs-domain-scope.py list --agent ares` e confirmar a vertical nas fontes operacionais; ausência de domínio explícito não justifica recusa de inventário. Para um host explícito, executar `python3 /root/mgs-agent/scripts/mgs-domain-scope.py check --agent <ares|atena> <alvo> --json`. Se retornar `allowed=false`, comparar em contexto privado Zeus o snapshot com a política, registry e autorização apontada. Separar snapshot desatualizado, alvo inferido incorretamente e ausência real de autorização; comprovação de cadastro SB ainda ausente do snapshot pede reconciliação/readback por Zeus, não bypass. Não transferir a exceção do Ares para Atena nem inferir autorização de contas ou infraestrutura por associação. Não atribuir erro ao modelo ou ao gateway antes de identificar o gate realmente aplicado.
5. **Separar retificação de mudança de autoridade.** Corrigir a explicação ou harmonizar documentação com autoridade já vigente não equivale a liberar alvo novo. Se o pedido for documental, editar a fonte canônica, o SOUL vivo e o espelho versionado autorizados, validar os trechos e a igualdade dos espelhos e registrar a decisão pelo controlador institucional; não alterar o cadastro executável sem necessidade comprovada. Se a recuperação exigir inclusão que realmente amplie a allowlist, preservar o bloqueio e pedir a confirmação exata de alvo, consumidores, estado anterior e novo escopo no canal Zeus. Não alterar skills de outro agente nem ampliar permissões para fazer o relatório passar; uma confirmação específica permite somente a mudança de escopo descrita, não outros ajustes. Não repetir domínio bloqueado nem detalhes privados na thread compartilhada; ali, explicar apenas o impedimento e o estado da entrega permitidos pela política.
6. **Recuperar no runtime do executor, quando repetir o handoff não resolve.** Se o `state.db` comprovar que o agente continua chamando o gate errado, mantenha o pedido, o executor autorizado e o histórico Discord. Reconcilie primeiro os efeitos já gravados e cancele a retomada duplicada somente depois de provar ingestão de uma entrega. Com autorização vigente, use uma sessão nativa nova do próprio executor, sem reiniciar nem editar instruções protegidas: `hermes -p <perfil> gateway tickets --serve --json`, com uma requisição `purpose=interactive`; consuma o ticket uma vez no `/api/ws` do endpoint loopback retornado, com subprotocolos `hermes-gateway-v1` e `hermes-gateway-ticket.<ticket>`. Confira o perfil do endpoint, nunca imprima nem persista o ticket. Use `session.create` e `prompt.submit` com identificadores estáveis de recuperação, tools mínimas e só a etapa autorizada; preserve os recibos de sessão/admissão. Se o terminal usar scope foreground transitório, prove a cadeia de processos até o gateway do perfil autorizado, não o rótulo de uma variável de ambiente. Admissão da sessão e recibo da operação são independentes: leia o resultado da ferramenta e faça readback do alvo antes de fechar.
7. **Entregar e comprovar a correção.** Publicar uma retificação de autoria Zeus, preferencialmente em reply ao pedido humano. Para transporte fora da resposta normal, usar o helper canônico `discord-bot-post.py --channel-id <thread_id>` com payload JSON, `allowed_mentions.parse=[]` e `replied_user=false`; depois ler a mensagem exata de volta. Corrigir a resposta não exige acionar o outro bot: mencionar somente em handoff autorizado. Informar na conversa atual o link confirmado, causa comprovada e eventual decisão pendente. Nunca chamar a tarefa operacional de concluída se apenas a explicação foi corrigida e o relatório ainda não existe.

### Relatório canônico SHEIN rejeitado pelo transporte

- Comparar os bytes da resposta final em `state.db` com `report.md` e o `report_sha256` do recibo antes de atribuir a falha aos dados ou à API. Alterar apenas espaços ao copiar a tabela já invalida o recibo; não gerar outro recibo para legitimar a versão reescrita.
- Se o gateway registrar `Canonical SHEIN delivery receipt missing` e tentar `plain-text fallback`, conferir no Discord o conteúdo realmente publicado: a fallback pode entregar somente o começo do relatório e quebrar fences. Recuperar as `parts` do recibo validado, sem passar por inferência, formatter ou splitter secundário, preservando conta, corte, valores e ordem. Exigir reconstrução exata do relatório, limites UTF-16, fences balanceadas e contagens de linhas antes do POST; GET/readback exato de cada parte depois.
- Uma afirmação do agente de que não possui ações Discord não prova a causa. Separar três gates: permissão Discord efetiva, toolsets habilitados na plataforma correta e descoberta de schemas diferidos. Validar `hermes -p <agente> tools list --platform discord`: o CLI padrão não representa o gateway. Uma lista explícita `platform_toolsets.discord` sem `discord`/`discord_admin` realmente retira essas ações, mesmo com credencial e MANAGE_MESSAGES válidos; `messaging` legado não os substitui. Após autorização, restaurar somente os toolsets ausentes com `hermes -p <agente> tools enable discord discord_admin --platform discord`, preservando demais seleções e mirror. O writer pode atualizar metadados `known_*`; conferir o delta e preservar metadados alheios quando o escopo exigir. Validar schemas no catálogo bruto (`get_tool_definitions(..., skip_tool_search_assembly=True)`), pois Tool Search pode ocultá-los legitimamente da lista inicial; executar os handlers nativos com a identidade do agente e conferir as permissões reais. No runtime que relê config por turno, não reiniciar nem resetar a sessão para esse ajuste. Na recuperação por Zeus, usar autoria Zeus e helper canônico; não se passar pelo agente original.
- Quando Rodolfo autorizar explicitamente remover o envio quebrado, salvar os IDs/conteúdos originais, publicar e validar a substituição completa primeiro e excluir somente aqueles IDs. Manter journal retomável e não repetir partes já confirmadas. Respeitar `Retry-After` também nos GETs e espaçar leituras do mesmo canal; uma falha de verificação após POST/DELETE não significa que a mutação falhou.
- Distinguir recuperação da entrega de correção estrutural do gateway: reenviar corretamente não prova que a fallback ou o comportamento futuro do agente foi corrigido. Não editar skills de outro agente nem reiniciar gateway para concluir a camada de entrega.

### Aplicar confirmação e recuperar a entrega sem duplicação

1. **Reler antes da mutação.** Após a confirmação, conferir o estado atual dos arquivos e as mensagens novas da thread de origem. Se o patch não encontrar o trecho ou avisar de escrita concorrente, não adaptar o patch para forçar a mudança: reconciliar a alteração e sua autorização antes de continuar. Uma mudança já aplicada pode cumprir o pedido; reaplicá-la não agrega validação.
2. **Preservar evidência anterior real.** Antes de atribuir uma mudança à própria execução, comparar o estado vivo com um snapshot comprovadamente anterior à escrita. Um backup criado depois da alteração concorrente serve para rollback daquele estado, não para provar o delta original. Vincular a confirmação adicional ao mesmo pedido no audit/checkpoint, sem criar uma segunda decisão ativa ou substituir a autorização anterior válida.
3. **Validar o escopo exato.** Para inclusão autorizada de domínio, conferir sua presença literal na fonte de ownership e na allowlist, executar `mgs-domain-scope.py validate --json` e o `check --agent <agente> <alvo> --json` para cada consumidor. Comparar conjuntos de domínios e políticas com o snapshot anterior: somente o alvo aprovado deve ser acrescentado; remoções e alterações de política devem estar ausentes. Testar o host exato, o alias www conforme a política existente e a continuidade da negação para subdomínio implícito e host alheio. Não editar credenciais, campanhas ou budgets para validar o gate. Ao testar o cadastro produtivo, comparar a quantidade retornada pelo validador com a cardinalidade da allowlist real, sem congelar um total histórico: uma inclusão autorizada não deve quebrar o teste por contagem obsoleta. Manter a prova independente do delta exato autorizado e os testes negativos; contagem dinâmica não substitui autorização.
4. **Manter um único dono da retomada.** Se a origem já conduz a mesma recuperação autorizada, registrar o vínculo com essa execução e não iniciar outro relatório ou enviar outro handoff. Distinguir payload preparado, mensagem enviada, executor ativo e entrega validada. A ausência de prova de envio continua sendo uma pendência; não convertê-la em sucesso por atribuição de ownership. Quando couber um handoff novo autorizado, usar a receita de `references/route-pack-02.md` e verificar tanto a mensagem quanto a atividade posterior do destinatário.
5. **Fechar somente a camada comprovada.** Registrar audit, checkpoint e inventário da ação efetivamente executada ou reconciliada; conferir o REPORT-INFRA correspondente sem duplicar uma publicação já confirmada. No resumo ao usuário, separar cadastro liberado, retomada confirmada e relatório entregue. Se a entrega ainda não existir, manter o checkpoint aberto com o último estágio comprovado e o próximo passo, sem exigir que o usuário repita o pedido original.

### Comunicar delegação e encaminhar decisões pendentes

1. **Delimitar a decisão nova.** Ler a autoridade vigente, a fonte operacional e as mensagens recentes da origem. Interpretar a delegação à luz dos tipos de decisão que Rodolfo acabou de discutir; não ampliar para administração global nem converter autonomia em aprovação dos pacotes.
2. **Persistir antes de anunciar.** Aplicar o fluxo canônico de `context/knowledge-governance.md`: preservar o histórico, atualizar a fonte de autoridade e o recorte do usuário no registry de acesso, registrar o sucessor com `mgs-knowledge-control.py register --supersedes <registro-anterior>` e validar a unicidade ativa. Não adicionar o delegado à whitelist global do Zeus quando o pedido se restringir à operação de outro agente.
3. **Separar quem decide de quem executa.** Manter a gestora como dona das decisões da área, o agente de origem como dono da entrega e o apoio técnico com executor único. Encaminhar a confirmação crítica à autoridade exigida pela política atual; não pedir novamente ao CEO a mesma decisão não crítica que ele acabou de delegar.
4. **Publicar o esclarecimento útil.** Na thread de origem confirmada, explicar em linguagem simples a autonomia concedida, cada plano ainda pendente, a recomendação, os limites e a pergunta concreta para a gestora. Não republicar o diagnóstico inteiro nem reabrir a aprovação editorial já válida.
5. **Restringir as notificações.** Montar o payload para `discord-bot-post.py --channel-id <thread_id>` com `allowed_mentions.parse=[]`, `allowed_mentions.users=[<id-real-da-pessoa>]`, `allowed_mentions.roles=[]` e `replied_user=false`. Validar o tamanho UTF-16 antes do envio. Uma mention humana solicitada não autoriza também uma mention de bot.
6. **Verificar a entrega exata.** Fazer GET da mensagem retornada e comparar canal, autor, conteúdo e pessoa mencionada com o payload. Atualizar o checkpoint do apoio técnico para refletir a nova autoridade e o estágio real, sem sobrescrever o checkpoint de outro agente que esteja escrevendo. Concluir inventário/audit/REPORT conforme a política vigente.
7. **Encerrar na camada comprovada.** Informar a Rodolfo que a autonomia foi registrada e onde a comunicação foi entregue, com link. Dizer que os planos aguardam decisão da gestora quando aplicável; não apresentar a notificação como manutenção iniciada ou problema resolvido.

### Limpeza pós-loop de regras persistidas

Se um loop multiagente levou à criação apressada de skills/memórias/regras, tratar como correção operacional, não como aprendizado automático bruto:
- Auditar mudanças recentes em SOUL, skills e memórias dos agentes envolvidos.
- Remover regras amplas do tipo “sempre mencionar Zeus/Atena” em thread compartilhada.
- Consolidar em um único skill guarda-chuva por agente; evitar 2–3 skills estreitas sobre o mesmo incidente.
- Preservar no máximo uma referência concisa do incidente, com política final segura.
- Validar que a regra final diferencia thread compartilhada de cross-channel: em thread, texto simples por padrão; cross-channel pode exigir mention para roteamento.

### Criando/ativando novo agente Discord (Zeus/Atena/Ares)

Quando criar um novo agente Hermes no Discord, validar o token próprio no 1Password antes de escrever `.env` ou subir systemd. Ver `references/new-discord-agent-1p-flow.md`.

Checklist curto:
- O item `Discord Bot - <Agent>` deve ter campo customizado `discord_bot_token` não vazio; reportar só `len=X`, nunca o valor.
- O item `Discord Webhook - <Agent> Channel` pode ter `webhook_url` e `canal`, mas webhook **não** substitui bot token.
- Usar `set -a; source /root/mgs-agent/.env; set +a` antes de `op`, para exportar `OP_SERVICE_ACCOUNT_TOKEN`.
- Se `op://MGS Conteúdo/...` falhar por acento/espaço, resolver `vault_id`/`item_id` e usar referência por ID.
- Instalar `/etc/systemd/system/<agent>-gateway.service` exige confirmação crítica explícita; só depois validar `systemctl is-active` + logs.

### Novo agente Discord/Hermes — bootstrap de bot, token e service

Quando criar um novo agente MGS com bot/canal próprios (ex: Ares), seguir o playbook `references/new-discord-agent-bootstrap.md`. Ele cobre: scopes OAuth2 (`bot` + `applications.commands`), permissões mínimas, campo 1Password `discord_bot_token`, `.env`, service systemd pelo template Zeus/Atena, e validação separada de gateway online vs bot realmente membro do servidor/canal.

Pitfall crítico validado: `Connected as <Agent>#...` prova token/gateway, mas não prova acesso ao servidor. Se `GET /channels/<channel_id>` com o token do novo bot retorna `403 Missing Access` e `GET /guilds/<guild_id>/members/<bot_id>` com bot admin retorna `404 Unknown Member`, o bot ainda não foi convidado ao servidor ou o invite não concluiu.

