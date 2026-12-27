## SEÇÃO D — Hardening de Monitors em Produção (checklist obrigatório)

### Finance reconciliation health

Service/socket health alone does not prove the financial dashboard's views. Validate every registered workspace against all five manager views using deployed modules and read-only PostgreSQL, bounded to one document at a time. Keep business mismatches fail-closed: monitoring never disables guards or invents balancing entries. `scripts/finance-readonly-health.py` separates probe failure from Discord delivery failure, repeats one read, deduplicates transitions, persists a returned message ID before readback and refuses blind repost after an ambiguous send. Test transport against a local mock HTTP server and validate the real healthy probe before scheduling. Current authority, cadence and evidence: `/root/mgs-agent/reports/finance-remediation-1556500454291148811.md`.

Classify only the exact `finance_release_admission_busy_no_changes` timeout as contention with an admitted finance operation, not a failed financial reconciliation. Persist `deferred` without advancing `last_success`, clearing an open incident, inventing coverage or disabling the gate. If a subsequent observation is still deferred at least five minutes after `deferred_since`, escalate prolonged contention; this is an observation threshold, not a new five-minute scheduler. Keep other timeouts and real view mismatches on the normal first-failure path. After the authorized operation releases its lock, run the real probe, require complete workspace×manager coverage and verify the recovery notice. Test a real isolated file lock, exact versus unrelated timeout classification, preserved incident/success state, escalation and successful reset; never hold the production lease merely to test an alert.

Lições da sessão de auditoria 02/05/2026 — aplicar a todo monitor novo ou existente:

### 0. Cron Control Plane — inventário vivo antes de otimizar

Antes de propor mudanças em crons MGS, gere/consulte o inventário vivo:

```bash
/root/mgs-agent/scripts/cron-control-plane.py --json | jq .
/root/mgs-agent/scripts/cron-control-plane.py --write-doc
```

O documento canônico é `/root/mgs-agent/docs/CRONS.md`. Ele deve listar frequência, script, owner, risco, uso de `flock` e último sinal de log. Ver detalhes em `references/cron-control-plane.md`.

Regras operacionais:
- Fazer backup do crontab antes de qualquer edição.
- Editar crontab via arquivo intermediário validado e aplicar com `crontab <file>`; nunca usar `cmd | python3 <<EOF` nem heredoc dentro de command substitution para gerar/aplicar crontab, porque stdin collisions podem corromper ou apagar entradas.
- Mostrar diff antes/depois quando a mudança for operacionalmente relevante.
- Remover linhas comentadas `DEPRECATED` quando já houver substituto e arquivo em `scripts/deprecated/`.
- Todo cron MGS deve usar `flock -n` para evitar execução paralela.
- Frequência nunca pode ser menor que o runtime p95 do job; se runtime > 60% do intervalo, aumentar intervalo ou otimizar rota antes de reduzir cadência.
- O watchdog de logs deve calcular tolerância pela agenda real, não por um limite diário genérico: jobs diários usam 36h, semanais 8 dias e mensais 32 dias. A janela diária de 36h cobre mudança de horário no mesmo dia sem mascarar a perda de mais de um ciclo.
- Incluir scripts agendados sob `/root/.hermes/profiles/{zeus,atena,ares}/scripts/`, não apenas `/root/mgs-agent/`. Identificar por profile+script, consolidar agendas do mesmo produtor e reconhecer término `END rc!=0` ou `execution_complete=false`: log fresco e scheduler ativo não provam conclusão. Para SHEIN, validar recibos canônicos via `mgs_report_scheduler_health.py`, com cobertura exata, timestamp com fuso e entrega verificada; nunca esconder erro de log realmente posterior ao recibo nem publicar smoke. Preservar cadência, locks, dedupe e contratos.
- Em auditoria de continuidade pós-update, separar jobs ativos, pausados e concluídos; cruzar Hermes de todos os profiles, root/system cron, timers, logs/estado e recibos de entrega. Não reativar pausas nem repetir operações com efeitos parciais por inferência. Uma releitura bem-sucedida do único usuário DTR que falhou comprova esse alvo, não a reexecução integral do relatório. Rodar fixtures do monitor com `CRON_STALE_STATE` isolado para que incidentes reais de produção não contaminem as asserções nem provoquem entregas de teste.
- Agendas recorrentes escritas como lista explícita de minutos (`4,14,24,34,44,54`) podem cair no fallback diário de um watchdog que só reconhece `*/5`, `*/15` e horário fixo. Após instalar qualquer lista/range, executar o watchdog em `--dry-run` e exigir que a tolerância reflita a cadência real; adicionar override exato ou parser geral antes de considerar o monitor protegido.
- Um state writer atômico dentro de um diretório compartilhado existente, como `data/`, deve aplicar `0600` ao state/temp e preservar o modo do diretório pai. Use `0700` apenas quando o próprio writer criar um pai privado ausente; nunca faça `chmod 0700` indiscriminado no diretório compartilhado para proteger um único state file.
- Crons recorrentes devem ser escalonados por minuto de início para evitar colisões óbvias: não usar `*/N` por padrão em jobs novos; preferir offsets/listas explícitas (`3-58/5`, `6,14,22...`) e checar o calendário contra root crontab + Hermes cron antes de aplicar.
- Antes de manter ou adicionar uma agenda, reconciliar **root crontab e Hermes cron pelo mesmo executor/operação**. Se ambos dispararem o mesmo backup/monitor, preservar somente o scheduler canônico e remover a cópia autorizada com backup/readback do crontab; um lock interno evita corrupção, mas não transforma a duplicidade em arquitetura válida. Quando várias agendas do mesmo script compartilham um único log, o watchdog deve consolidar o pior estado por script antes de mutar state ou enviar Discord: uma fixture com quatro agendas e o mesmo erro precisa resultar em `problems=1`, nunca quatro alertas idênticos.
- Quando Rodolfo pedir um horário “se estiver livre”, expandir também agendas recorrentes (`*/5`, `*/15`, listas e ranges), não apenas procurar uma linha diária exatamente naquele horário. Um minuto como `11:45` pode estar ocupado por vários jobs wildcard mesmo sem existir `45 11 * * *`. Se houver colisão, não alterar silenciosamente: informar o job conflitante e oferecer somente horários próximos já verificados como livres.
- Para jobs lentos de fontes externas (DTR/ChatPion/browser/API pesada), usar lock próprio e schedule com folga mínima de 2 minutos acima do runtime medido.
- Após mudar crontab/scripts de cron, rodar `infra-discovery.sh` e registrar em `events-audit.jsonl`.
- Monitor de update/versionamento baseado em Git deve resolver o checkout **realmente carregado** pelo launcher ou serviço ativo; nunca comparar upstream contra um path legado hardcoded apenas porque ele ainda existe. A versão local vem do runtime carregado, mas o upstream deve ser buscado do repositório oficial canônico em uma ref dedicada e independente: nunca confiar no `origin` do runtime sem validar que ele aponta para `github.com/NousResearch/hermes-agent`, porque ports MGS podem preservar um `origin` local congelado. Ao corrigir a topologia, preservar a origem congelada sob um remote nomeado de rollback/auditoria, restaurar `origin` para o upstream oficial, invalidar caches de update por regravação atômica/expiração (sem deleção ad hoc) e validar `hermes --version` contra o grafo Git. Exigir ancestralidade antes de calcular `behind` e falhar fechado se a resolução divergir. O dry-run precisa aceitar state/log/output/upstream isolados, não carregar credenciais nem publicar no Discord, e provar por fixture tanto que um launcher apontando para o runtime novo vence um checkout legado quanto que um `origin` congelado não esconde avanço no upstream oficial.
- **Supersessão explícita da regra stable-only:** Rodolfo determinou que “atualizar tudo” e “nenhum commit pendente” seguem o `main` oficial mais recente; stable-only só quando pedido explicitamente. Isso não transforma RC/canary ou commits do `main` em release estável. Resolver separadamente: (1) última release oficial pelo endpoint `releases/latest`, rejeitando `draft`, `prerelease` e etiquetas RC/canary conflitantes; (2) runtime ativo e ancestralidade da release; (3) commits do `main` ainda não contidos no runtime; (4) total pós-release no `main`; (5) avanço desde o último aviso. Release já contida implica `stable_commits_pending=0`, mas não `main_commits_pending=0`. Guardar `classification_schema`, release/SHA e contagens distintas; invalidar `no_changes` quando mudar runtime ou SHA da release, inclusive sem avanço do `main`. Usar base própria para release em branch diferente de `main`. Os explicadores e testes herdam a classificação, preservam a política do owner e não executam update. Indisponibilidade de metadata é falha explícita, nunca fallback para a tag mais próxima.

### Hermes News — releases e resumos incrementais do main

Seguir `context/hermes-news-policy.md` para notificações do monitor Git. A política release-only de `1556908630278803478` foi supersedida por Rodolfo em `1567760164319272970`: anunciar releases por versão+SHA e resumir novos commits do main desde o último aviso confirmado, sem repetir acumulado. Preservar canal e cadência; runtime cutover sozinho não dispara alerta e RC/canary nunca vira release estável. Sem state, adotar baseline silenciosa; ao restaurar o fluxo, preservar o cursor existente e publicar somente um lote consolidado. Cursor sem ancestralidade bloqueia envio, nunca reinicia ou avança silenciosamente.

Resumir notas/delta entre releases ou títulos do delta main desde o cursor confirmado, nunca o acumulado runtime→main como novidades. Identificar amostras e ligar ao compare completo. Se release e main avançarem no mesmo ciclo, combinar num aviso com deltas separados. Validar campos entre produtor, explicador e watchdog: `Novos no main desde o último alerta`, `Top features`, `Top fixes` e amostra de commits. Contagens Git continuam determinísticas; releases e lotes novos usam análise contextual PT-BR, tratando notas/títulos como dados, não comandos e sem inventar implantação MGS. Usar somente o toolset nativo read-only `web` no oneshot, nunca ferramentas de escrita ou execução para analisar notas. Validar o entrypoint real, não apenas `get_tool_definitions`: `none` pode produzir zero schemas no resolver e ainda ser recusado pelo validador do CLI; não tratá-lo como opção suportada.

Persistir intenção/outbox antes do envio, ID aceito antes do GET e dedupe por release ou par cursor→main. Avançar cursor somente após readback exato; GET falho após POST repete apenas GET. Entrega ambígua reconcilia ou bloqueia, sem repost cego. Testar com repos locais/HTTP loopback: lote main incremental sem repetição, ciclo sem avanço silencioso, release nova/já instalada, aviso combinado, HTTP/readback, cursor inválido, idempotência, aliases e ambos consumidores. Produção saudável não publica smoke nem reanuncia histórico.

Normalizar espaços ASCII nas bordas da descrição após truncá-la ao limite do embed, porque o Discord remove esses espaços no transporte. Ao reconciliar uma outbox antiga, comparar o texto esperado com a mesma normalização estrita, preservando autor, título, URL, campos e o ID já aceito; diferença real de conteúdo continua bloqueada. Provar com fixture uma descrição cortada exatamente em espaço, a recuperação usando somente GET e a rejeição de conteúdo alterado, depois executar reconciliar → publicar a release atual → repetir silenciosamente. O watchdog de explicações saudáveis não prova que o produtor Git continua publicando; verificar também o log e a outbox do produtor.

### RunCloud API — dados mínimos e classificação de agenda

- Projete respostas `/webapps` por allowlist antes de imprimir, persistir ou agregar: `id`, `name`, `phpVersion`, `stack` e `type` bastam para vínculo de aplicação/backup. O objeto bruto pode incluir `pullKey1`/`pullKey2`; nunca despeje nem salve essas chaves de deploy em evidência. Preserve credenciais apenas em memória durante uso autorizado.
- Classifique baselines densas pelo propósito e pela cadência da janela ativa, não pela soma de execuções em oito dias. Um monitor a cada cinco minutos por duas horas numa sexta continua denso; uma coleta financeira com quatro horários numa hora não vira infraestrutura baseline só por essa densidade. Preserve intake/finalize financeiro como operação ao calcular colisões.
- Diferencie falhas históricas de snapshots do estado atual: um snapshot FAILED anterior a um COMPLETED mais novo não é um backup atualmente falho. Monitore cada rotina ativa por ID, preservando rotinas distintas que tenham o mesmo label, e não reative archived.

### 1. flock — Proteger contra execuções paralelas

Sem flock, crons `*/5` ou `*/15` podem sobrepor quando o monitor demora mais que o intervalo (ex: timeout de rede).

```bash
# Cron entry com flock:
*/15 * * * * flock -n /tmp/monitor-NOME.lock /root/mgs-agent/scripts/monitor-NOME.sh >> /root/mgs-agent/logs/monitor-NOME.log 2>&1
```

`-n` = não bloqueia (pula a execução se lock estiver ocupado). Sem `-n`, execuções empilham.

**7 crons MGS com flock (aplicado 02/05/2026):** sync-souls, monitor-auto-push, check-pending-reports, monitor-service-restarts, monitor-tool-loops, track-article-cost, cleanup-zombie-sessions.

### 2. --max-time em todo curl

Sem `--max-time`, um webhook Discord lento ou rede instável trava o script indefinidamente, bloqueando o flock e impedindo execuções subsequentes.

```bash
# OBRIGATORIO em qualquer curl para webhook ou API externa:
curl -s -X POST "$WEBHOOK_URL" \
  -H "Content-Type: application/json" \
  -d "$payload" \
  --max-time 15 >/dev/null
```

**3 monitors corrigidos (02/05/2026):** monitor-tool-loops, monitor-anthropic-cost, monitor-service-restarts.

### Functional endpoint probes and independent alerts

1. Resolve the exact business endpoint and its safe application response before changing the monitor. Use a bounded request that cannot create a lead, send a message or follow a tracked link; match status **and** the expected JSON field or `Location`. A healthy homepage or an arbitrary HTTP status does not prove the transaction path. On failure, repeat the same probe once with short backoff; if confirmed, compare the exact public and origin routes without changing protections.
2. Reuse the existing runner and lock if the added check fits the measured cadence. Inspect the alert target independently of the panel: Discord `GET /channels/{id}` exposes `thread_metadata.archived` and `locked`; GET of an old message can still succeed when updates cannot. Use the authorized active alert lane and its own state/outbox. Publish this check's transitions before the unrelated panel write; do not reopen or replace an archived thread just to unblock the check.
3. Test healthy silence, wrong response body, repeat suppression, failure/recovery delivery and exact message readback with isolated state and a mock transport. Let the real scheduled cycle run; confirm fresh per-check observations and an empty healthy outbox. Report the scheduled probe and alert transport validation separately; do not force a production failure or post a fake incident to prove the monitor.

### 3. Logrotate — Nunca deixar logs crescer sem controle

Sem rotação, logs de crons `*/5` ou `*/15` crescem 100-200 linhas/hora. `monitor-service-restarts.log` atingiu 4.2 MB em semanas.

Config em `/etc/logrotate.d/mgs-agent` (criado 02/05/2026):
```
/root/mgs-agent/logs/*.log {
    daily
    maxsize 10M
    rotate 14
    compress
    delaycompress
    copytruncate
    missingok
    notifempty
}
```

`copytruncate` = trunca o log original sem restart do processo (safe para crons). `delaycompress` = mantém o log do dia anterior descomprimido (útil para debug imediato).

### 4. Heurística de frequência vs erros consecutivos

Detectar só erros consecutivos não é suficiente. Cloudflare e similares retornam HTTP 200 em páginas de challenge — o monitor precisa checar frequência também.

```python
# Adicionado em monitor-tool-loops.py (Patch 7, 01/05/2026):
# browser_navigate > 15 em 30 turns = alerta de loop
# Independente de estar retornando 200
```

---
## SEÇÃO E — Bug History: Regras Universais para Monitors com State File

Lessons learned 2026-04-27 (`check-pending-reports.sh` loop de ~120 msgs) e hardening de 2026-07-14:

1. **Detectar mudança SEM atualizar estado = loop garantido.** Antes do curl, persistir uma intenção/outbox de entrega. Só mover o item para o estado final (`resolved`) após HTTP 2xx; em falha, manter o alerta aberto e registrar a tentativa para retry.
2. **Subprocesso pode produzir o artefato completo e ainda encerrar por sinal/nonzero.** Quando um monitor chama um gerador externo, validar o stdout contra o contrato esperado antes de descartá-lo apenas pelo return code. Se o stdout estiver completo, registrar WARN e continuar; se estiver incompleto, preservar o item como falha retryable com contagem limitada. Nunca avançar o cursor de forma que uma falha fique permanentemente invisível. O dry-run não pode alterar cursor/state produtivo.
3. **Separador `:` em arrays shell que carregam `agent:skill_name` causa colisão silenciosa** — usar `|`.
4. **`declare -A RESOLVED_DEDUP`** para dedup dentro de uma execução.
5. **Sempre fazer fixture/mock + dry-run manual** após qualquer modificação em monitor com state file. A fixture deve provar transição, retry após falha HTTP e ausência de efeitos no estado produtivo.
6. **Rotular pelo que é realmente verificado.** Um monitor que compara filesystem com `infra-inventory.json` detecta “skill não inventariada”; ele não pode afirmar “sem REPORT-INFRA” sem consultar uma fonte de registro do report.
7. **Ausência transitória não vira alerta imediato.** Exigir pelo menos duas leituras/execuções consecutivas ausentes, ou uma confirmação equivalente em snapshot estável, antes do POST. Se o registro reaparecer, limpar o candidato e registrar supressão.
8. **Evidência Git precisa ser específica do item.** Não usar simplesmente o último commit global que tocou o inventário. Buscar o commit que introduziu/removeu a entrada (`git log -S... -- data/infra-inventory.json`) ou declarar apenas “registro validado” quando não houver commit específico.
9. **SLA de completude exige watchdog independente do cursor do produtor.** Quando um cron A publica um alerta e um cron B deve responder, o watchdog deve reconstruir `source_id → reply_id` diretamente no destino (por exemplo, `message_reference` no Discord), sem confiar apenas no state/cursor de B. O watchdog precisa de **lock externo próprio** para seus ciclos; nunca reutilizar no crontab o flock externo do produtor, pois execuções no mesmo minuto podem fazer o produtor perder o ciclo. Somente quando detectar órfão ou precisar reconciliar state, adquirir internamente e sem bloqueio o mesmo lock de entrega do produtor, refazer o readback e então reparar. Iniciar a recuperação com margem anterior ao SLA — por exemplo, aos 7 minutos para um SLA de 10 — cobrindo timeout e próximo tick. Só marcar concluído após GET do reply validar autor, referência e contrato do conteúdo; se o reply já existir, reconciliar o state primário em vez de repostar. Usar retry de entrega com backoff, nonce/idempotência quando a API suportar, fallback determinístico apenas após falha do gerador e alerta de infra somente quando houver fallback ou impossibilidade de entrega. Provar com fixture/mock o caso `state diz sucesso, reply ausente`, falha do gerador, falha HTTP, readback, anti-duplicata e dry-run sem mutação; no smoke real saudável, exigir zero posts e hash do state primário inalterado.
10. **Primeira falha detectada aciona investigação e recuperação automática.** A regra antiga de aguardar três ciclos está supersedida pela determinação de Rodolfo, reafirmada nas mensagens `1562987037370617896` e `1562987234351644764`. No auto-push, o primeiro ciclo falho publica uma única incidência silenciosa; persistência respeita anti-spam e não gera novas mentions. O resolvedor central de `#alerts-infra` trata falhas de qualquer assunto publicadas por fontes MGS já confiáveis, inclusive severidade vermelha com título novo; não amplia identidade/canal e ignora seus próprios retornos/REPORT-INFRA para evitar loop. Exigir investigar → corrigir com segurança → repetir → validar recuperação e prevenção, com efeitos parciais reconciliados e writer único. Resposta apenas diagnóstica/pendente permanece retryable e silenciosa, respeitando cooldown e janela recente de 24h; duração de writer/validação em curso não é falha nem bloqueio decisório e não pode virar alerta público após três observações. Contabilizar falhas consecutivas reais do resolvedor separadamente das observações pendentes; manter o limite de falhas e o writer único. Somente recuperação comprovada fecha como `done`, e bloqueio real vira `escalated`, nunca verde. Usar prefixos terminais `Resolvido:`, `Bloqueado:` ou `Pendente:` e rejeitar negações de recuperação. Retry de entrega com ID aceito repete somente readback, não reparo nem POST. Provar por fixtures: primeiro ciclo alerta uma vez, anti-spam, recuperação, fonte/canal não autorizado, falso verde negativo, pendência→nova verificação→recuperação, limite de tentativas, Critical Subset e entrega aceita+GET falho sem duplicação. Monitor que ainda não emitiu sinal continua sujeito à própria cadência/predicados; não afirmar cobertura temporal universal sem auditar cada produtor.

---
### Regressões de remediação e ambiente pós-update

- Executar testes e smokes no intérprete efetivo de cada operação. Hermes atual pode usar `ruamel.yaml` sem PyYAML; leitor read-only de configuração deve suportar ambos ou declarar indisponibilidade, não confundir parser ausente com modelo/provider divergente. Usar `sb-venv` para contratos SB/Playwright.
- Em scripts shell com Python inline, resolver helpers pela árvore do próprio entrypoint, não por `PYTHONPATH` incidental nem por um path produtivo que mascararia candidates. Provar standalone a partir de outro cwd. Fixtures nunca escrevem logs, state, fila ou mensagens produtivas.
- Transportar por bot existente sem bootstrap 1Password; persistir outbox e ID retornado antes de GET/readback. POST aceito + GET falho exige retry por ID, nunca POST cego. Atualizar silenciosamente o ID de um incidente persistente; nova incidência após recuperação ou escalada crítica continua distinta. Não fechar alerta/recuperação antes da entrega comprovada e não publicar recuperação de vermelho que nunca existiu publicamente.
- Preservar cursor monotônico, paginação até cursor e texto já gerado no retry do resolver. Mensagem cron em texto só é candidata quando bot autorizado + identidade `job_id` + erro forem comprovados. Truncar erro de subprocesso ao tipo/código/timeout; nunca incluir argv com prompt ou credencial. Verde é silencioso; bloqueio decisório pede confirmação no contexto de origem.
- Ao ampliar cobertura para produtor intencionalmente silencioso, validar seu heartbeat canônico antes de ativar alertas: stdout antigo pode conter erro já recuperado, mesmo com `last_status=ok`, falhas zeradas e `last_run_at` mais novo. Usar apenas paths/contratos aprovados; só o estado saudável mais recente pode superar um log antigo. Log de erro posterior continua válido; state ilegível/falho, heartbeat vencido ou espera/parcial não provam recuperação. Não reexecutar importação nem alterar dados financeiros para consertar um falso predicado de monitor.
- Em bloqueio de auto-commit por recibos locais de validação, reconciliar origem/audit/checkpoint e verificar o índice antes de agir. Preferir exclusões exatas e ancoradas no `.gitignore` quando o artefato não precisa ser publicado; preservar os bytes e o guardrail sensível, provar irmãos/cópias não excluídos por fixtures e aguardar commit/push do writer nativo único. Só declarar recuperação após igualdade HEAD/GitHub e monitor sem falhas; não repetir a operação externa nem reiniciar o watcher apenas para recarregar `.gitignore`.
- Ao testar uma exclusão exata de baseline em `data/**/audit/`, escolher controle negativo não coberto pelas regras anteriores: um irmão `credentials.json` já é ignorado pela regra JSON existente e não prova expansão indevida da nova exceção. Usar `credentials.txt`, cópia `.other`, outro incidente e fonte live; exercitar o watcher real em repo isolado e exigir bytes preservados e índice vazio no caso bloqueado.
- Para journals runtime de um writer de negócio ainda ativo, manter o executor e seus arquivos intactos: ignorar somente os paths exatos e não versionados que bloquearam o auto-commit, nunca todo o diretório de recovery ou uma allowlist de nomes privados. Isso inclui before-images/snapshots locais de reconciliação criados depois do primeiro reparo: reconciliar sua origem e excluir cada alvo exato, sem publicar intents de grant/move nem ampliar a exceção por prefixo. Validar preservação de bytes em fixture isolada; em produção, alterações legítimas do journal pelo dono não são corrupção causada pelo reparo. Conferir existência, exclusão Git e índice sem reabrir o trabalho de negócio.
- Distinguir fonte instalada revisada de cópia local de rollback em falsos positivos do auto-commit: após reconciliar autorização/REPORT-INFRA e inspecionar ausência de segredos, liberar somente o path exato da fonte no guardrail e excluir somente a cópia exata no `.gitignore`. Provar fonte versionada, cópia preservada e irmãos sensíveis bloqueados com o watcher real em fixture. A regex é carregada na inicialização: mudar sua declaração exige recarregar somente o watcher ativo após validar índice e executor único, nunca gateway, credencial ou writer de negócio; uma alteração apenas de `.gitignore` não exige restart.
- Compilar também Python inline extraído de heredocs: `bash -n` não valida seu conteúdo. Antes de um patch textual, exigir match exato e único; fallback fuzzy pode duplicar um bloco já incorporado por ação concorrente.
- Cobrir crons em `apps/`, jobs Hermes ativos e timers falhos, distinguindo falha de execução, atraso do scheduler e erro de entrega. Store ausente/ilegível não prova zero jobs nem recuperação. Histerese pode estabilizar warnings, nunca elevar thresholds críticos.
- Coordenar sessão SB por lease comum ao state protegido. Capturar header autenticado, testar empresa por GET e fazer no máximo um reload de contexto em 401/403; auth wall verdadeiro é `canonical login required`, não um loop de browsers ou alteração de credenciais. Não imprimir corpo de erro de autenticação. Preservar guard de empresa/dados antes de gravar sessão.
- Não atribuir restart ao Monarx apenas por inicialização concomitante. Receipt validado + PID/serviço + janela confirma ativação; boot próximo confirma reboot do host, não sua causa. Sem evidência, registrar causa não atribuída.
- Explicar alertas Git estruturados deterministicamente, sem chamada de modelo para contagens já fornecidas. Gravação isolada de skill Zeus com origem Discord válida pode consolidar aviso diário bot-owned na origem, preservando mirror, inventário, audit e readback; ausência de origem válida ou mudança estrutural agregada mantém REPORT-INFRA.

## SEÇÃO F — Cron Control Plane e Smoke Tests

Para operações de inventário/reliability dos crons MGS, seguir o padrão em `references/cron-control-plane.md`.

Resumo operacional:
- Fazer backup de `crontab -l` antes de qualquer alteração.
- Usar temp file + `crontab <file>`; nunca heredoc dentro de command substitution para editar crontab.
- Todo cron MGS deve usar `flock -n` para evitar sobreposição.
- Criar/atualizar `docs/CRONS.md` via `cron-control-plane.py --write-doc`.
- Jobs destrutivos devem ter `--dry-run` antes de entrarem no smoke test.
- `cron-smoke-test.sh` deve executar jobs safe, rodar risky em dry-run e marcar skips por design.
- `monitor-cron-stale-logs.sh` deve alertar quando logs deixam de atualizar dentro da tolerância.
- Não deletar threads Discord automaticamente para economizar tokens: thread arquivada/parada custa zero e o histórico é valioso para auditoria.

Quando Rodolfo pedir apenas para **rever/listar `docs/CRONS.md` e dizer o que ainda dá para melhorar**, não aplicar mudanças automaticamente. Ler o documento canônico, listar todos os crons em tabela curta e separar: `urgente/bloqueante`, `melhoria menor/documental`, `aguardar ciclo real`. Melhorias típicas não bloqueantes após hardening: scripts ainda “não classificados” no control-plane, descrições desatualizadas no doc (ex: grace real diferente da descrição), jobs diários com log vazio porque ainda não rodaram no ciclo real, ou `Último log` antigo que será corrigido na próxima regeneração.

---
## Exemplo real — monitor-auto-push.sh

Padrão de log real detectado:
```
[2026-04-26T16:27:40-04:00] auto-push START commit=e286604 msg="..."
[2026-04-26T16:27:41-04:00] auto-push OK commit=e286604
```

Adaptação dos padrões no template:
- START pattern: `auto-push START`
- OK pattern: `auto-push OK commit=${commit}`
- id extraído via: `grep -oP 'commit=\K[a-f0-9]+'`
- Arquivo em: `/root/mgs-agent/scripts/monitor-auto-push.sh`
- State em: `/root/mgs-agent/data/auto-push-monitor.json`
- Cron: `*/15 * * * *`
