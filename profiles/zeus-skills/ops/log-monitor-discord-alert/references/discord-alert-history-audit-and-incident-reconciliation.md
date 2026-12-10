# Auditoria histórica de alertas Discord e reconciliação de incidentes

Use quando Rodolfo pedir para revisar alertas ou avisos de um cron numa janela, separar o que segue aberto do que foi corrigido e apontar apenas ações reais.

## Procedimento

1. **Fixe o canal/thread e a janela.** Use a data civil no fuso operacional e converta o início para UTC. Ancore o limite superior na mensagem que disparou o pedido para não contar o progresso da própria auditoria. Registre início, fim e total varrido.
2. **Leia os objetos completos da API Discord**, incluindo `content`, `embeds`, `message_reference`, `color`, `fields` e autor. Se a listagem resumida não fornecer os campos necessários, reutilize o `api_get` de `scripts/import-discord-thread.py` com o bot do perfil e pagine com `before=<oldest_id>` até atravessar o corte ou esgotar o histórico. Remova duplicatas por ID antes de contar. Em avisos `Cronjob Response`, use o `job_id` explícito para localizar o job e confirme autor e destino; o mesmo título pode pertencer a jobs diferentes.
3. **Reduza e sanitize na origem**:
   - nunca imprima token, cookie, autorização ou segredo;
   - retenha apenas ID, timestamp, autor, título, cor, campos sanitizados e referência;
   - agrupe repetições pelo incidente/título + assinatura normalizada, removendo timestamps/hashes voláteis.
4. **Classifique texto e cor separadamente.** Para MGS, vermelho canônico é `15158332`; não misture laranja/amarelo com vermelho. Classifique avisos sem embed pelo conteúdo como abertura, atualização ou recuperação, sem atribuir uma cor inexistente.
5. **Reconcilie cada alerta em ordem cronológica**:
   - procure resolução por referência ou pelo mesmo ID de pedido, lote ou objeto; uma mensagem de recuperação pode ser texto sem reply;
   - para Hermes, confirme o job em `cron/jobs.json` e compare `scheduled_instant`, conclusão e `delivery_outcome` em `cron/executions.db` (somente leitura). `suppressed` descreve entrega, não a saúde do trabalho. Verifique a data mais antiga disponível antes de usar o ledger como prova de toda a janela;
   - confronte o tick agendado com log/recibo do produtor. Se o monitor varre em fatias, compare `jobs_scanned` com `jobs_total` e releia os IDs exatos de cada pendência fora do recorte; um `ok` rotativo não encerra o histórico;
   - quando o aviso mistura etapas, revalide cada uma pelo seu próprio aceite. No Drive, junte o manifesto/recibo por ID à resolução canônica e confira separadamente o binário no acervo, o atalho de estoque e a posição da origem. Atalho na lixeira ou `404` no ID legado não prova perda do binário; valide o destino autorizado por ID e checksum, e preserve a divergência de origem até haver decisão ou prova de resolução. Em entregas parciais, confira também se o estoque já está completo antes de propor reprocessar ou mover arquivos;
   - se houver recuperação técnica sem resolução publicada, aponte a lacuna de comunicação sem reabrir o incidente.
6. **Conte incidentes, não apenas mensagens**. Um monitor repetindo o mesmo alerta a cada ciclo é um incidente ativo com spam, não dezenas de falhas independentes.
7. **Cheque o produtor do alerta**. Resolutores que ignoram mensagens do próprio bot podem deixar alertas Zeus-authored sem tratamento automático; isso deve ser verificado explicitamente. Para anúncios seguidos de outro servidor, leia `webhook_id`, `flags`, `message_reference` e a origem do webhook follower (`type=2`, `source_channel`, `source_guild`); uma allowlist apenas de autores MGS rejeita também a fonte oficial. Reproduza a seleção dos IDs reais no explicador e no watchdog: `candidates=0`/`orphan=0` não comprovam completude quando ambos usam o mesmo filtro. Antes de ampliar a fronteira de confiança, obtenha a autorização exigida para a fonte exata; não desabilite o guard global. Na correção, teste a fonte oficial, webhook desconhecido, canal errado e produtor MGS nos dois consumidores. O contrato ativo dessa exceção vive em `context/hermes-news-policy.md`; ambos usam `trusted_hermes_news_message`, sem ampliar `trusted_message`. Para catch-up consolidado, leia a mensagem exata, confirme links/IDs de todas as fontes e registre em ambos os estados `completion_mode=consolidated_catchup` e `consolidated_source_ids`; a referência Discord aponta apenas para a última fonte, não pode servir sozinha como prova das demais.
8. **Reporte conclusão primeiro**: incidentes abertos, incidentes resolvidos, evidência atual, risco e ação proposta. Não despeje IDs/logs completos no Discord.

## Guardrail sensível e auto-push

Quando o auto-commit bloquear um path apenas por palavra sensível no nome:

1. identifique o path exato no log do watcher;
2. rode secret scan sem imprimir snippets/valores;
3. confirme Git (`HEAD`, `origin/main`, mudanças locais) para separar “push pendente” de “mudanças ainda não commitadas”;
4. prefira renomear o artefato seguro quando isso não exigir operação crítica; se renomear/remover path cair no Critical Subset, proponha allowlist **exato e mínimo** após scan limpo, nunca relaxe o regex global;
5. preserve o bloqueio quando houver qualquer hit ou dúvida.

## Anti-spam correto para falhas imediatas

“Alertar na primeira detecção” não significa alertar em todos os ciclos. A lógica correta é:

- primeira ocorrência nova/estado transitando para bloqueado → alerta imediato;
- bloqueio persistente → respeitar `last_alert_sent` e a janela anti-spam;
- mudança material no detalhe/target → novo alerta imediato pode ser permitido;
- recuperação confirmada → uma mensagem verde e reset do estado.

Evite branches como `if guardrail_blocked: SEND_ALERT=true` sem verificar primeira ocorrência ou anti-spam; isso transforma um único incidente em mentions a cada execução.

## Separar mudança de amostra de mudança notificável

- Quando um teste manual retorna `status:ok`, verificar separadamente o orçamento nativo de produção. `manual_probe_only` pode coexistir com `runtimeBudget.bulk.paused:true`; condicionar dedupe apenas ao status superior deixa escapar o mesmo incidente após um repin bem-sucedido.
- Um monitor por hash detecta mudanças técnicas, não decide sozinho se houve fato novo para o usuário. Manter cobertura e `status:blocked`; para espera conhecida sem bloqueadores novos, usar precheck local `script` com último JSON `wakeAgent:false`, além da regra `[SILENT]` no prompt. Preservar monitor, agenda, destino e writer originais. Nunca usar `no_agent` para entregar a saúde JSON bruta na conversa.
- Suprimir somente com snapshot local fresco, heartbeat nativo de publisher/digest/ACK válidos, quota explicitamente pausada, owner já repinado e erros antigos comprovadamente retryable. Manter permissões/integridade, retries esgotados, dados desconhecidos, nova decisão e janela estimada vencida investigáveis. Limitar a espera esperada à estimativa nativa mais uma tolerância explícita; isso não é um prazo de conclusão nem licença para ocultar um scheduler parado.
- Depois do write pelo tool canônico, ler de volta o job exato e provar que schedule/enabled/delivery/monitor/model não mudaram. Exercitar o precheck e observar um tick agendado real sem inferência/entrega, em vez de declarar anti-spam resolvido apenas porque duas amostras de stdout coincidiram.

## Ativação do fix e drenagem segura do backlog

O watcher persistente carrega regex/variáveis no startup. Editar o `.sh` no disco não altera o processo Bash já rodando:

1. valide `bash -n`, o match positivo do allowlist exato e casos negativos para outros paths `token/secret`;
2. antes de liberar o watcher, faça scan sanitizado de **todo o working tree pendente**, não só do arquivo que causou o falso positivo — o próximo flush pode commitar o backlog inteiro;
3. classifique hits sem imprimir valores: placeholders nulos, exemplos redigidos e documentação podem ser benignos, mas qualquer valor real/ambíguo mantém o bloqueio;
4. reinicie apenas o supervisor do watcher (ex.: `mgs-autocommit.service`) e valide PID/estado novo; não confunda isso com restart de gateway;
5. provoque/aguarde um flush real e confirme `HEAD == origin/main`, não apenas `Commit OK` local;
6. inspecione o commit resultante. Se o auto-commit drenou arquivos concorrentes já pendentes, reconcilie audit → inventário → REPORT-INFRA → Git antes de atribuí-los, e divulgue que o lote foi mais amplo que o fix; não descreva o commit inteiro como trabalho desta sessão;
7. execute o monitor novamente para zerar o state e comprovar uma única recuperação verde. Leia o Discord por API e confirme que o evento mais recente é a resolução, sem novo vermelho posterior.

Para testar anti-spam sem gerar mensagem de produção, uma verificação real útil é executar o monitor enquanto `last_alert_sent` ainda está dentro da janela e confirmar simultaneamente: log com `Anti-spam ... suprimindo`, timestamp de `last_alert_sent` inalterado e ausência de novo embed vermelho.

## Regressão de severidade no flush de alertas VPS

- Teste o ciclo completo de persistência, não só `should_send_alert`: crítico entregue → expiração do cooldown → lembrete warning → retorno ao crítico dentro do novo cooldown. Se o flush gravar `last_alerted_severity=warning`, o mesmo incidente ganha uma falsa escalada. Preserve separadamente o pico já comunicado e a severidade atual; só reinicie o pico após recuperação confirmada. Faça a fixture controlar `now`, incluir o write/flush e verificar quantidade de POSTs, PATCHes e mentions.
- Diferencie recuperação parcial de saúde global: a resolução de um serviço enquanto `disk_root` continua aberto não pode receber título irrestrito de VPS recuperada. Mostre o item resolvido e as pendências reais.
- Classifique transições de restart com autorização recente comprovada como manutenção esperada, separadas de falha inesperada. Qualquer proposta de supressão deve manter janela limitada e alerta para estado inesperado, falha ou prazo excedido; não amplie a confiança nem esconda falhas reais.

## VPS CPU/load: separar amostra, incidente e causa

Ao auditar `monitor-vps-health.py`, não tratar o campo contextual `CPU` como motivo do alerta sem ler `Anomalias`. A implementação MGS pode medir CPU por uma janela curta no mesmo minuto de vários crons, enquanto o gatilho operacional é `load15` ou estado de serviço. Uma amostra de 0,5 s em 100% com `load15` baixo não prova saturação sustentada.

1. Leia o embed completo e classifique pelo campo `Anomalias`; conte warning→critical como escalada do mesmo incidente até a recuperação.
2. Correlacione o instante com `sar -u`, `sar -q`, memória, swap e I/O. Use os intervalos do `sar` para provar duração; não compare uma amostra instantânea com média de dez minutos como se fossem a mesma métrica.
3. Para atribuição histórica, consulte o journal dos transient scopes `hermes-worker-proc_*.scope`: descrição do comando, `Consumed ... CPU time`, `memory peak` e horários. Relacione a execução ao profile e à sessão/thread via `state.db`, sem despejar conteúdo da conversa.
4. Some CPU time dos scopes e procure processos filhos movidos para scopes próprios (Chromium, Playwright, Node); a contabilidade do worker-pai pode ser menor que o consumo real.
5. Diferencie reinício autorizado (`service=deactivating`, load baixo) de pressão de capacidade (`load15` alto, todos os serviços ativos). Reconcile o reinício pela cadeia audit → inventário → REPORT-INFRA → Git antes de classificá-lo como anomalia.
6. Registre a limitação quando process accounting contínuo não estiver habilitado: `sar` prova o host e os scopes provam executores conhecidos, mas a atribuição por PID encerrado permanece por correlação, não por amostragem direta.

## Monitores que funcionam, mas classificam errado

- Validar o significado do alerta além de exit code/HTTP 200. Para Hermes, comparar a release oficial no GitHub (`draft=false`, `prerelease=false`) com o grafo do runtime. `git describe` escolhe uma tag próxima e pode retornar RC/canary; isso não prova release estável pendente. Separar release estável, pré-release e delta do main, preservando a política do owner para atualizações até main. Agrupar mensagens pelo alvo acionável/runtime para identificar explicações repetidas apesar de um main móvel.
- Comparar rótulo/modelo esperado da telemetria com configuração atual e modelos realmente usados. `billing_mode=unknown` é lacuna de telemetria, não cobrança confirmada; divergência de modelo não prova mudança de billing. Expor no relatório a condição que mudou a cor, em vez de exigir que o owner deduza o erro a partir de um embed genérico.
- Para starts sincronizados após boot, atribuir primeiro ao reboot comprovado no audit/receipt. Encontrar `monarx-agent` iniciando no journal não prova atualização semanal do Monarx. Nunca substituir causalidade por coocorrência.

## Cobertura e perda de entrega

- Contar separadamente crons root reconhecidos pelo parser, executáveis fora do prefixo esperado, jobs Hermes ativos e timers. Log recente prova atividade, não execução completa; estado do scheduler saudável não prova sucesso de negócio ou entrega ao Discord. Não chamar uma cobertura root-only de monitoramento de todos os schedulers.
- Reproduzir indisponibilidade de transporte em fixture isolada do código real: falha sem destino utilizável, recuperação antes da entrega e retry. Verificar que ausência de POST não salva sucesso/anti-spam nem remove recuperação pendente. Substituir apenas bindings do filesystem e mockar credenciais/transporte; nunca usar uma falha real de produção como fixture.
- Inspecionar alertas em texto e embeds, cursor do resolver, erros truncados e status terminal do ledger. Alerta recuperado no produtor pode continuar como erro no resolver; não reexecutar incidente fechado apenas para limpar histórico. Na auditoria, diferenciar lacuna de explicação de falha técnica ativa e limitar propostas não autorizadas a relatório/checkpoint.

## Verificação mínima

- janela e paginação completas;
- contagem de avisos por formato/severidade e por incidente, sem somar manifestações repetidas como falhas distintas;
- relação alerta → resolução quando disponível;
- live state/log/runtime confirma aberto ou resolvido;
- secret scan seguro para bloqueios por nome;
- monitor não repete push em cada ciclo durante falha persistente;
- relatório final diferencia fato confirmado, lacuna e risco.
