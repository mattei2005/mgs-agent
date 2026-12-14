## Cron entry

Antes de instalar uma nova entrada em crontab misto, resolver a zona em vigor naquele ponto sem exigir que todas as linhas `CRON_TZ` do arquivo sejam iguais. Preservar os outros blocos. Distinguir zona declarada do suporte real do daemon: no Ubuntu MGS com comportamento observado de timezone do host, auditar também essa interpretação. Quando uma rotina mensal usa America/New_York, manter host e gate interno alinhados e validar as oito datas atuais **e** uma janela da próxima virada/DST. A existência de `CRON_TZ` no texto não prova que o pacote o respeita. Usar `crontab -n <candidate>` para validação sintática nesta instalação antes do write e readback.

```bash
# Adicionar ao crontab root (sem modificar entradas existentes)
(crontab -l 2>/dev/null; echo "*/15 * * * * /root/mgs-agent/scripts/monitor-NOME.sh >> /root/mgs-agent/logs/monitor-NOME.log 2>&1") | crontab -
```

---
## Validação pós-criação

```bash
# 1. Permissões
chmod +x /root/mgs-agent/scripts/monitor-NOME.sh
ls -la /root/mgs-agent/scripts/monitor-NOME.sh
# Esperado: -rwxr-xr-x

# 2. Dry-run manual
bash /root/mgs-agent/scripts/monitor-NOME.sh
# Esperado: "OK: zero falhas" + sem Discord enviado

# 3. State file populado
jq . /root/mgs-agent/data/NOME-monitor.json
# Esperado: last_check com timestamp, consecutive_failures=0

# 4. Cron ativo
crontab -l | grep monitor-NOME
```
## Triage operacional de alertas já disparados

Quando Rodolfo pedir para "resolver um por um" alertas de Discord/cron/infra, não assumir que todos ainda estão ativos. Fazer triagem read-only primeiro e classificar cada alerta como **ativo**, **resolvido**, **histórico**, **state-corruption** ou **teste/layout** antes de mexer em scripts. Quando um alerta de falha original tiver feito push explícito para Rodolfo, a recuperação integral validada deve gerar exatamente um reply verde `✅ ALERTA CORRIGIDO` no mesmo canal, referenciado à mensagem original e com um único push para Rodolfo; resolução de alerta originalmente silencioso continua sem mention, e investigação ainda não resolvida nunca é apresentada como correção. Após incidente de disco cheio/ENOSPC, seguir `references/cron-enospc-recovery.md`: validar JSONs de state, reconstruir `service-restart-state.json` se zerado, rodar scripts em modo dry-run/manual seguro e limpar o estado do stale monitor com uma execução real quando `resolved=N`.

Checklist validado:

```bash
# Estado atual do monitor e últimos eventos
tail -80 /root/mgs-agent/logs/monitor-NOME.log
jq . /root/mgs-agent/data/NOME-state.json 2>/dev/null || true

# Se for script shell, validar sintaxe de todos os monitors tocados
bash -n /root/mgs-agent/scripts/monitor-NOME.sh

# Executar manualmente só quando for seguro/idempotente; usar --dry-run quando existir
/root/mgs-agent/scripts/monitor-NOME.sh --dry-run
/root/mgs-agent/scripts/monitor-NOME.sh >> /root/mgs-agent/logs/monitor-NOME.log 2>&1

# Confirmar resolução pelo log/state após a execução
tail -20 /root/mgs-agent/logs/monitor-NOME.log
```

Padrão de resposta para o CEO: para um incidente, abrir com o estado comprovado e usar bullets curtos **Problema / Causa / Recuperação**; para vários itens comparáveis, usar um único bloco monoespaçado simples. Separar claramente pendências deliberadas de problemas resolvidos. Se o erro anterior não reaparecer na execução real, reportar como "não reproduzido no estado atual" e citar a validação feita, sem inventar causa ou atribuir prevenção permanente ao retry.

### Recuperação pelo consumidor exato

1. Extraia da imagem ou embed o nome do job e confirme o bloco de execução mais recente no log canônico. Leia a entrada exata do crontab e confira processo, lock e eventual dono na fila de continuidade antes de iniciar outro executor. Reduza a descoberta ao script e suas dependências diretas; não procure primeiro em toda a árvore de backups/work.
2. Reproduza com `--dry-run`, quando disponível, usando o mesmo interpreter, Xvfb e `flock` do cron. Para o monitor SB de transições, use o padrão abaixo após conferir a entrada viva; o coletor mantém sua própria lease da sessão compartilhada:

   ```bash
   flock -n /var/lock/sb_restricted_transition_monitor.lock \
     xvfb-run -a /root/.local/share/mgs/sb-venv/bin/python \
     /root/mgs-agent/scripts/sb-restricted-transition-monitor.py --dry-run
   ```

   Se essa leitura completa passar com a sessão existente, prossiga sem novo login. Se continuar bloqueada, siga o fluxo canônico de autenticação e seus gates; não rotacione credenciais nem altere o coletor apenas para contornar a falha.
3. Leia os deltas do dry-run e reconcilie efeitos anteriores antes de executar `--apply` sob o mesmo lock. Preserve escopo, horários e semântica de publicação aprovados; uma recuperação técnica não autoriza suprimir transições legítimas. Capture a saída real em scratch e registre no log canônico apenas o resultado efetivamente produzido, nunca um marcador de sucesso sintético.
4. Verifique o efeito independentemente do retorno do writer. No monitor SB, carregue o módulo implantado com `PYTHONPATH=/root/mgs-agent/scripts`, obtenha `sync` por `load_module(..., DAILY_PATH).load_audit_mod().sync` e releia `Paginas Totais` com `snapshot_from_report_sheet(sync)`. Exija igualdade do conjunto de chaves com `load_state()['active']`, unicidade e igualdade por página de `fb_page_id`, `status` e `restricted_until`; contagem igual sozinha não comprova paridade. Preserve o helper Google corporativo usado pelo próprio consumidor.
5. Execute `monitor-cron-stale-logs.sh --dry-run`. Se o job recuperado estiver `OK`, execute o watchdog real sob `/var/lock/monitor_cron_stale_logs.lock` e confira state, pendências de entrega e mensagem de recuperação. Não apague manualmente o alerta para obter verde: o watchdog deve reconciliar a resolução com sua entrega verificada. Diferencie esse green técnico da conclusão funcional demonstrada no passo anterior.
6. Atualize somente os registros exatos dos dados alterados no inventário e registre os aceites na auditoria. Publique o REPORT-INFRA canônico uma única vez e confira seu ID/fields por GET. A resposta final deve dizer se houve apenas recuperação com a sessão existente ou intervenção de login, e deixar explícito quando o mecanismo da falha e a prevenção de recorrência continuam sem prova.

Para alertas Discord com muitos itens comparáveis, o próprio script deve renderizar blocos monoespaçados alinhados. Em volume alto, agregar por entidade sem esconder o estado operacional: uma linha por template, contagens separadas por cor/status e todos os IDs afetados com idade individual (`ID(dias)`). Não despejar uma linha completa por mensagem quando isso gerar dezenas de milhares de caracteres; preservar o detalhe bruto no state/live source e identificar claramente que a tabela é agregada. Dividir em blocos independentes abaixo do limite do Discord, repetindo cabeçalho e delimitadores. Validar o renderer contra o state real: totais por cor, quantidade de registros agregados, presença das três classes, tamanho dos blocos e fechamento dos delimitadores.

No fluxo fixed-30 ativo desde 2026-08-03, o canal operacional canônico é `#broadcast-templates` (ID `1522487422510694450`). O alerta diário legado de listas grandes (`sb-utility-gray-alerts`) deve permanecer pausado enquanto o executor `sb-broadcast-template-repair` estiver habilitado; não manter dois publishers concorrentes. O executor considera somente produção ativa das empresas `digital-trust` e `digital-trust-2` (`PAGES > 0`), exatamente 30 mensagens, excluindo `Teste-*` e `NAO/NÃO USAR`. Quando Rodolfo autorizar cobertura integral, remover exclusões explícitas antigas por ID/nome e validar por readback. Templates com `PAGES = 0` permanecem inativos e voltam automaticamente ao escopo se páginas forem religadas. Para templates grandes cujo ETA cruza a meia-noite, usar `allow_cross_midnight: true` com `max_pages` explícito cobrindo o maior alvo autorizado; o checker persistente faz o readback após o ETA mesmo no dia seguinte.

Formato de alertas desse fluxo:
- transporte direto pelo bot Zeus, `content` vazio, sem mentions e sem criar thread;
- um embed de início por template realmente tocado;
- um embed de resultado positivo, concluído, sem progresso ou bloqueado após o ETA;
- um único digest diário compacto;
- no digest diário com até 12 templates, **não** usar tabela monoespaçada larga dentro de um único field: o Discord estreita o embed, quebra cabeçalhos/linhas e trunca nomes. Usar resumo numérico na `description` e um field `inline: false` por template, com nome completo compacto, ícone de situação, uma linha de contagens `antes→depois` para 🟢/⚪/🔴/🟣 e uma segunda linha curta com páginas, vertical e próximo passo humano;
- mostrar template, páginas/vertical, contagens antes/depois por cor, ação, horário do Approval, ETA e próximo passo;
- não despejar IDs de todas as mensagens, copies completas, motivos repetidos nem paginação em várias mensagens;
- fingerprint por template ID + ciclo + evento + contagens para suprimir repetição;
- checker silencioso enquanto o ETA não venceu.

Pitfall validado no host MGS: `CRON_TZ=America/Sao_Paulo` aparece no root crontab, mas o pacote Ubuntu `cron 3.0pl1` observado continuou disparando pelo timezone do host (`America/New_York`). Isso fez `10 23 * * *` executar às `00:10 SP` durante EDT e o digest selecionar o dia recém-iniciado, retornando zero. Para rotinas que precisam fechar exatamente um dia de São Paulo, não depender de `CRON_TZ`: agendar no minuto desejado de todas as horas (`10 * * * *`) e usar um gate `--scheduled` dentro do script baseado em `ZoneInfo('America/Sao_Paulo')`, que só publica na hora SP pretendida. Manter backfill manual por data explícita e incluir as contagens/resumo no fingerprint diário, para que um digest vazio prematuro não suprima o resultado real posterior. Validar com fixture de virada de dia/DST, execução scheduled fora da hora (deve fazer skip) e readback do embed corrigido.

As cores são operacionais: template 30/30 verde é intocável; vermelho entra em troca em lote no nível do template; roxo sem vermelho entra em reset sem alteração visível + novo Approval; cinza aguarda ETA. Essa regra substitui o texto antigo que dizia que roxo era somente diagnóstico e que vermelho não tinha executor ativo. A distinção de atribuição permanece: roxo agregado não identifica a Page causal.

---
## Internal wrapper log coverage

When a cron wrapper tees an internal canonical log but root redirects stdout to `/dev/null`, register that exact wrapper→log mapping in the watchdog's `CUSTOM_LOG`. Preserve explicit redirect precedence and all unrelated silent-job behavior; verify the real parser with fixtures and the live dry-run. Do not label a previous `SKIP` as healthy or claim a fresh dry-run proves a scheduled apply cycle. DTR/SB page-health uses `/root/mgs-agent/logs/dtr-sb-page-health-sync.log`.

## Native Hermes one-shot readback

For a user-requested delayed retry:

1. Read the current operation checkpoint, frozen target set, previous receipts and existing dispatcher. Preserve already-verified work, the regular schedule, writer lock and shared browser lease; the delayed retry is not a second operation or authorization to bypass a provider block.
2. Audit root/system crons, timers, every operational Hermes profile and registered application dispatchers. Identify each colliding job's purpose before allowing a dense-baseline exemption: business intake and campaign work remain operational regardless of minute density. Use bounded civil-time expansion across DST rather than an unbounded timezone-aware iterator.
3. Create one finite job that performs the missing stage, not a reminder. For a deterministic observer, test the exact wrapper with the production interpreter, use a script-only one-shot, and put the source, target occurrence, time window and stop conditions in the script: its prompt will not enforce them. Pin the execution time with an explicit zone/offset and the exact origin-thread destination. Guard repeats with an operation-specific lock and existing success/blocker receipts. Retry only transient, read-only checks with bounded backoff inside the same job; write a compact terminal receipt and emit one verified result or exact blocker, not intermediate deferrals. For an agent-driven retry, use a self-contained prompt with the checkpoint, scope, gates and destination. Probe provider clearance before resuming a blocked UI batch; a persisted provider block requires a qualified result, not a bypass.
4. Read back the scheduler's actual next-run instant and audit that exact minute against fresh inventory. Exclude only this retry's exact job ID. If a collision is discovered after creation, update the same job to the nearest compatible free slot and re-read it; do not recreate or leave both jobs enabled.
5. Keep the checkpoint pending until the scheduled execution writes a receipt for the exact target occurrence. When validating a future producer run, exercise the reader on the latest available receipt before scheduling, and label it as a preflight—not as proof of the future cycle. Confirm the verified observation time and destination in the origin thread, distinguishing that time from the producer's estimated completion.

Validate the exact job ID against its persisted schedule, enabled/state, next run, repeat, delivery and model/provider bindings; do not recreate a job after a local assertion fails. The tool's `pinned: false` can be a derived display value and the native JSON may omit `pinned`. A following-main job has null model/provider bindings; validate the documented default without requiring a missing persisted field or rewriting the scheduler just to satisfy the assertion. A post-write global calendar audit must exclude only the exact newly created job ID, preserve all other root/profile entries and distinguish unavoidable infrastructure baselines from operational collisions. For delivery-only changes, compare the immutable schedule/execution contract (including `repeat.times`), not mutable lifecycle counters such as `repeat.completed`, `last_run_at` or `next_run_at`: a normal concurrent tick can change those counters without changing the schedule. After a validation assertion fails, read back the exact job and any already-posted messages before retrying; do not duplicate successful external writes.

## Atualizar infra-inventory.json

Após criar os artefatos, atualizar manualmente 3 seções do inventário:

```json
// crons: adicionar
{
  "entry": "*/15 * * * * /root/mgs-agent/scripts/monitor-NOME.sh >> /root/mgs-agent/logs/monitor-NOME.log 2>&1",
  "description": "Monitor de ..."
}

// scripts: adicionar
{
  "path": "/root/mgs-agent/scripts/monitor-NOME.sh",
  "size_bytes": N,
  "modified_at": "TIMESTAMP",
  "description": "..."
}

// data_files: adicionar
{
  "path": "/root/mgs-agent/data/NOME-monitor.json",
  "description": "Estado do monitor. Campos: last_check, consecutive_failures, last_alert_sent, last_failure_details.",
  "modified_at": "TIMESTAMP"
}
```

---
