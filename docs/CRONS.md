# Crons MGS — Control Plane

Gerado em: `2026-12-24T08:32:01-05:00`
Fonte: `root crontab + script/log stat, read-only`
Total MGS ativo no root crontab: **62**

## Resumo executivo

```text
Frequência               | Script                                     | Owner             | Risco                                                                                                                                                                        | Flock | Último log
------------------------ | ------------------------------------------ | ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
*/5 * * * *              | sync-souls.sh                              | Zeus/Infra        | baixo                                                                                                                                                                        | sim   | 2026-12-24T08:30:06-05:00 synced ares skills/ops/log-monitor-discord-alert
11,26,41,56 * * * *      | monitor-auto-push.sh                       | Zeus/Infra        | baixo                                                                                                                                                                        | sim   | [2026-12-24T08:26:12-05:00] monitor-auto-push: Concluído. consecutive_failures=0 last_ok=4dbf7c16ef
23 10 * * *              | monitor-yoast-health-eggbev.sh             | Atena/Conteúdo    | baixo                                                                                                                                                                        | sim   | [2026-12-23T10:23:08-05:00] monitor-yoast-health-eggbev: === Concluído (silencioso). SEO: 🟢227/🟡39/🔴0 / Read: 🟢222/🟡40/🔴41 ===
7,22,37,52 * * * *       | check-pending-reports.sh                   | Zeus/Infra        | baixo                                                                                                                                                                        | sim   | [2026-12-24 08:22:01] check-pending-reports.sh concluído
1-56/5 * * * *           | monitor-service-restarts.sh                | Zeus/Infra        | baixo                                                                                                                                                                        | sim   | 2026-12-24T08:31:03-05:00 [monitor-service-restarts] OK
54 11 * * *              | monitor-gpt55-oauth-cost.sh                | Zeus/Infra        | baixo                                                                                                                                                                        | sim   | Monitor GPT-5.6 OAuth enviado: calls=5391 sessions=285 input=34807991 output=2932070 actual_usd=0.00 hypothetical_usd=305.23 config_ok=True billing_ok=True message_id=1585339720723075294
3-58/5 * * * *           | monitor-tool-loops.sh                      | Zeus/Infra        | baixo                                                                                                                                                                        | sim   | Loop detector: 0 alertas enviados
0 5 * * *                | infra-discovery.sh                         | Zeus/Infra        | médio: sobrescreve infra-inventory.json                                                                                                                                      | sim   | [05:00:52] === infra-discovery.sh DONE ===
37 8,14,20 * * *         | monitor-hermes-updates.sh                  | Zeus/Infra        | baixo                                                                                                                                                                        | sim   | [2026-12-24T01:37:05.666060+00:00] OK official_release_announced release=v1.1.0 new_main=49 message_id=1585471344676569223 readback=true
*/15 * * * *             | track-article-cost.sh                      | Atena/Conteúdo    | baixo/médio: escreve SQLite local                                                                                                                                            | sim   | [2026-12-24T08:30:09-0500] Nothing to process. Exit.
0 * * * *                | cleanup-zombie-sessions.sh                 | Zeus/Infra        | médio: fecha sessões Hermes inativas                                                                                                                                         | sim   | [2026-12-24T08:00:01-0500] OK total closed zombie sessions: 0 (grace=180min)
44 20 * * 2,5            | housekeeping-bak-cleanup.sh                | Zeus/Infra        | alto: deleta backups antigos, preservando último por família                                                                                                                 | sim   | [2026-12-22T20:44:51-05:00] housekeeping: === END (no-op) ===
0 8 * * *                | pendencia-render-md.sh                     | Zeus/Ops          | baixo: re-renderiza docs/PENDENCIAS.md                                                                                                                                       | sim   | Tamanho: 19114 bytes
0 * * * *                | chat-log.sh                                | Zeus/Ops          | baixo: re-renderiza índice                                                                                                                                                   | sim   | 2 sessões indexadas
32 8 * * *               | cron-control-plane.py                      | Zeus/Ops          | baixo: re-renderiza docs/CRONS.md                                                                                                                                            | sim   | OK wrote /root/mgs-agent/docs/CRONS.md jobs=62 generated_at=2026-12-23T08:32:03-05:00
*/15 * * * *             | monitor-cron-stale-logs.sh                 | Zeus/Infra        | baixo: read-only + alerta Discord                                                                                                                                            | sim   | [2026-12-24T13:30:03Z] cron-stale check: jobs=81 problems=4 resolved=0 alerts_sent=0 pending=0 delivery_errors=0
*/5 * * * *              | hermes-news-explainer.py                   | Zeus/Infra        | baixo/médio: consulta Discord e pode postar explicação automática                                                                                                            | sim   | 2026-12-24T13:30:04.420498Z done posted=0 skipped=0 candidates=0 last_seen_id=1585472174758690991
7 8,14,20 * * *          | monitor-webshare-status.sh                 | Zeus/Infra        | baixo: consulta status público + alerta Discord se anomalia                                                                                                                  | sim   | [2026-12-24T08:07:03-05:00] monitor-webshare-status: OK completed mode=normal
41 3 * * *               | mgs-safety-backup.sh                       | Zeus/Infra        | alto: cria snapshot e remove automaticamente safety backups além do mais recente                                                                                             | sim   | [2026-12-24T03:48:59-05:00] mgs-safety-backup: END OK archive=/root/mgs-agent/backups/safety/mgs-safety-20261224-034102.tar.gz size=2710.77MB manifest=/root/mgs-agent/backups/safety/mgs-safety-20261224-034102.manifest.tx
* * * * *                | monitor_honcho_billing_watch.py            | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"action": "none", "events": 0, "reason": "stable", "status": "ok"}
54 2,8,14,20 * * *       | monitor-honcho-health.sh                   | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | [2026-12-23T08:54:20-05:00] monitor-honcho-health: DONE status=ok failures=0
16 9 * * *               | monitor-discord-thread-archive-warnings.py | Zeus/Infra        | baixo: consulta Discord + keepalive automático antes de auto-archive                                                                                                         | sim   | monitor-discord-thread-archive-warnings: OK candidates=35 pending_alerts=35 bumped=35 deleted=35 failed_bumps=0 failed_cleanups=0 errors=0
*/15 * * * *             | discord-archive-stale-agent-threads.py     | Zeus/Infra        | não classificado                                                                                                                                                             | não   | {"summary": {"mode": "apply", "profiles": ["zeus", "atena", "ares"], "checked": 138, "stale": 0, "archived": 0, "skipped_recent": 138, "errors": 0}}
*/5 * * * *              | monitor-vps-health.py                      | Zeus/Infra        | baixo: read-only + alerta Discord em anomalia da VPS                                                                                                                         | sim   | [2026-12-24T08:30:18-0500] monitor-vps-health: DONE status=alert issues=1 resolved=0
30 7,15 * * *            | dtr-sb-page-health-sync.sh                 | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | (sem log útil ainda)
2-57/5 * * * *           | alerts-infra-failed-alert-resolver.py      | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"ok": true, "status": "supervisor_tick_complete", "observed": 88, "inventory_targets": 107, "open": 60}
20 6 * * *               | dtr-sb-daily-match-audit.sh                | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | [2026-12-24T06:53:48-05:00] dtr-sb-daily-match-audit: END rc=0
39 * * * *               | monitor-op-rate-limit.py                   | Zeus/Infra        | baixo: consulta read-only + alerta Discord por transição                                                                                                                     | sim   | OK level=normal transition_sent=false token:write=0.00% token:read=0.15% account:read_write=0.28%
19,49 * * * *            | monitor-drive-auth-unified.py              | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | drive_auth status=ok primary=service_account sa=root_access_ok guard=legacy_runtime_clean guard_hits=0 sa_checked=0 dry_run=0
0 8 * * *                | sync-sb-sms-revenue-daily.sh               | Zeus/Revenue Tech | médio/alto: lê SB autenticada e escreve receita diária no WordPress com transação/readback                                                                                   | sim   | {"status": "SYNC_OK", "target_date": "2026-12-23", "groups": 19, "source_rows": 19, "revenue_cents": 81162, "net_revenue_cents": 73046, "investment_cents": 0, "readback": {"status": "DAILY_REVENUE_IMPORT_OK", "target_dat
8 9 * * *                | sync-smsfunnel-cost-daily.sh               | Zeus/Revenue Tech | médio/alto: lê analytics autenticada do SMS Funnel e escreve custo diário real no WordPress com transação/readback                                                           | sim   | {"status": "SYNC_OK", "from": "2026-12-22", "to": "2026-12-22", "days": 1, "results": [{"target_date": "2026-12-22", "records": 36, "sms_sent": 6739, "cost_cents": 53912, "unit_cost_cents": 8, "stage_1_sent": 6739, "stag
* * * * *                | monitor_hermes_pending_writes.py           | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"action":"none","reason":"healthy","summary":"total=0 / >=24h=0 / mais antiga=0.0h / dead-letter=0 / memória>=90%=0","discord":"not_sent","compaction_proposals":[],"dry_run":false}
* * * * *                | finalize-hermes-structural-write.py        | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"scanned": 4013, "processed": 0, "status_counts": {"already_quarantined": 1556, "already_closed": 2457}, "log_rotated": false}
5 8 * * *                | dtr-sb-restricted-summary.py               | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"ok": true, "mode": "posted", "channel_id": "1522442220903337984", "publishers": 54, "active_users": 73, "blocks": 1, "block_lengths": [269], "post_statuses": [{"status": 200, "message_id": "1585644535319629845", "readb
14,29,44,59 * * * *      | sb-restricted-transition-monitor.py        | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | "readback_ok": true
0 8,14,20 * * *          | refresh-sb-restricted-history-sheet.py     | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"coverage_start": "2026-07-15T14:38:01-04:00", "history_rows": 1347, "mode": "apply", "ok": true, "sheet_update": {"history_index": 2, "readback_ok": true, "rows_historico_restricoes": 1347, "tab": "Histórico Restrições
24 0,1,7-23 * * *        | monitor-sms-funnel-balance.py              | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | OK level=normal basis=wallet available_micros=16337360000 sms_capacity=204217 notification=none message_id=none
3-58/5 13,14 * * 5       | monitor-sms-funnel-balance.py              | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | OK level=normal basis=wallet available_micros=16337360000 sms_capacity=204217 notification=none message_id=none
4,14,24,34,44,54 * * * * | monitor-hermes-memory-capacity.py          | Zeus/Infra        | médio: reescreve USER/MEMORY somente após gates fail-closed e backup protegido                                                                                               | sim   | {"success":true,"dry_run":false,"profiles":["ares","atena","zeus"],"stores_checked":6,"threshold_count":0,"compacted_count":0,"failure_count":0,"delivery_failures":0,"outbox_pending":0}
* * * * *                | hermes-news-explainer-watchdog.py          | Zeus/Infra        | baixo/médio: consulta Discord a cada minuto e só posta ao recuperar explicação órfã                                                                                          | sim   | 2026-12-24T13:31:02.569315Z watchdog done dry_run=0 healthy=50 waiting=0 orphan=0 recovered=0 fallback=0 failed=0 busy=0 reconciled=0 sla_seconds=600
47 4 * * *               | hermes-context-cost-audit.py               | Zeus/Infra        | baixo: leitura local + escrita atômica de estado agregado sem conteúdo das conversas                                                                                         | sim   | 2026-12-24T09:47:01.289314+00:00 status=ok profiles=3 errors=0 max_context_percent=99.61 state=/root/mgs-agent/data/hermes-context-cost-audit-state.json
0 8 * * *                | sb-broadcast-template-repair.sh            | Zeus/Infra        | não classificado                                                                                                                                                             | não   | {"status": "ok", "checked": 0, "reason": "nothing_due"}
*/15 * * * *             | sb-broadcast-template-repair.sh            | Zeus/Infra        | não classificado                                                                                                                                                             | não   | {"status": "ok", "checked": 0, "reason": "nothing_due"}
21 * * * *               | sb-broadcast-template-repair.sh            | Zeus/Infra        | não classificado                                                                                                                                                             | não   | {"status": "ok", "checked": 0, "reason": "nothing_due"}
17 8 * * *               | sync-sb-messenger-revenue-sheet.py         | Zeus/Revenue Tech | médio: lê SB autenticada e substitui a coluna C da planilha com backup, canário, rollback e readback                                                                         | sim   | {"status":"SYNC_OK","started_at_et":"2026-12-24T08:17:01-05:00","completed_at_et":"2026-12-24T08:17:07-05:00","period_start":"2026-12-18","period_end":"2026-12-24","days":7,"includes_current_day":true,"current_day_partia
12,27,42,57 * * * *      | monitor-sb-messenger-token-invalid.py      | Zeus/Revenue Tech | baixo/médio: lê SB autenticada ao vivo; estado local só faz cursor/dedupe, sem replay; envia apenas notificações novas/reabertas                                             | sim   | {"ok": true, "mode": "noop", "last_seen_id": 829070, "alerts_seen": 934, "new_alerts": 0, "refreshed_incidents": 0, "daily": {"date": "2026-12-24", "rollover": false, "active": 0, "resolved": 0, "daily_sent": 0, "would_s
5 0 * * *                | monitor-sb-messenger-token-invalid.py      | Zeus/Revenue Tech | médio: exclusão limitada de mensagens Discord anteriores ao dia anterior, com readback                                                                                       | sim   | {"ok": true, "mode": "retention-apply", "cutoff": "2026-12-23T00:00:00-05:00", "scanned": 1, "eligible": 1, "would_delete": 0, "deleted": 1, "already_missing": 0, "remaining": 0, "message_ids": ["1584906441591103570"]}
4 23 * * *               | finance-month-rollover.py                  | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"pass": true, "status": "not_last_day", "writes": 0}
34 * * * *               | finance-readonly-health.py                 | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"status": "ok", "passed": 25, "expected": 25, "financial_writes": 0, "notice_sent": false}
4 0-23/2 * * *           | monitor-runcloud.py                        | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"mode": "apply", "events": 0, "sent": [], "summary": {"servers": [{"server": "MatteiInc01", "source": "ssh", "disk_pct": 16.77, "expected_services": 3, "services_running": true}, {"server": "MatteiInc02", "source": "ssh
47 7 * * *               | shein-daily-cron.py                        | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | (sem log útil ainda)
32 9 * * *               | shein-intraday-cron.py                     | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"status": "COMPLETE_GET_VERIFIED", "date": "2026-12-23", "slot": "23:31", "accounts": 31, "campaigns": 317, "published_parts": 135, "completed_at": "2026-12-23T23:47:42.737650-05:00", "meta_writes": 0, "deletions": 0}
11 14 * * *              | shein-intraday-cron.py                     | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"status": "COMPLETE_GET_VERIFIED", "date": "2026-12-23", "slot": "23:31", "accounts": 31, "campaigns": 317, "published_parts": 135, "completed_at": "2026-12-23T23:47:42.737650-05:00", "meta_writes": 0, "deletions": 0}
2 16 * * *               | shein-intraday-cron.py                     | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"status": "COMPLETE_GET_VERIFIED", "date": "2026-12-23", "slot": "23:31", "accounts": 31, "campaigns": 317, "published_parts": 135, "completed_at": "2026-12-23T23:47:42.737650-05:00", "meta_writes": 0, "deletions": 0}
2 20 * * *               | shein-intraday-cron.py                     | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"status": "COMPLETE_GET_VERIFIED", "date": "2026-12-23", "slot": "23:31", "accounts": 31, "campaigns": 317, "published_parts": 135, "completed_at": "2026-12-23T23:47:42.737650-05:00", "meta_writes": 0, "deletions": 0}
31 23 * * *              | shein-intraday-cron.py                     | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"status": "COMPLETE_GET_VERIFIED", "date": "2026-12-23", "slot": "23:31", "accounts": 31, "campaigns": 317, "published_parts": 135, "completed_at": "2026-12-23T23:47:42.737650-05:00", "meta_writes": 0, "deletions": 0}
59 21 * * *              | shein-campaign-creation-cron.py            | Ares/Campaign Ops | baixo: Meta GET scoped + snapshot local; uma publicação diária no Discord com outbox, nonce e GET exato                                                                      | não   | CREATION_SHEET_REFRESH_FAILED_DAILY_REPORT_PRESERVED
13 0 * * *               | campaign-creation-sheet-cron.py            | Ares/Campaign Ops | baixo/médio: Meta GET em12contas autorizadas e escrita somente no Sheet existente via SA canônica; lock único, baseline histórico, ledger e GET integral; sem Meta/ACL write | não   | CREATION_SHEET_FAILED_RESUMABLE
52 0-5,7-23 * * *        | monitor-portfolio-country.py'              | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"status": "completed_noop", "external_requests": 0}
2 6 * * *                | monitor-portfolio-country.py'              | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"status": "completed_noop", "external_requests": 0}
2 7 * * 1                | shein-campaign-creation-weekly-cron.py     | Zeus/Infra        | não classificado                                                                                                                                                             | não   | WEEKLY_CREATION_FAILED_RESUMABLE
* * * * *                | monitor-mattei-uptime.py                   | Zeus/Infra        | não classificado                                                                                                                                                             | sim   | {"monitor": "mattei-uptime", "error": "APIError", "status": "failed"}
```

## Pontos de atenção

- Alto risco: `housekeeping-bak-cleanup.sh`, `mgs-safety-backup.sh`
- Médio risco: `infra-discovery.sh`, `cleanup-zombie-sessions.sh`, `sync-sb-sms-revenue-daily.sh`, `sync-smsfunnel-cost-daily.sh`, `monitor-hermes-memory-capacity.py`, `sync-sb-messenger-revenue-sheet.py`, `monitor-sb-messenger-token-invalid.py`
- Crons sem `flock`: `discord-archive-stale-agent-threads.py`, `sb-broadcast-template-repair.sh`, `sb-broadcast-template-repair.sh`, `sb-broadcast-template-repair.sh`, `shein-campaign-creation-cron.py`, `campaign-creation-sheet-cron.py`, `shein-campaign-creation-weekly-cron.py`

## Crons externos / sistema

### `/etc/cron.d/monarx-update`
- **Frequência:** `20 4 * * 2`
- **Usuário:** `root`
- **Owner:** Host/security infra
- **Risco:** médio: apt update/install externo pode acionar needrestart/systemd
- **Função:** Atualiza Monarx security scanner/protect; janela conhecida terça 04:20 EDT.
- **Comando:** `apt-get update -qq && apt-get install -y -qq monarx-agent monarx-protect monarx-protect-autodetect > /dev/null 2>&1`
- **Guardrail:** /etc/needrestart/conf.d/mgs-hermes-gateways.conf exclui Zeus/Atena/Ares de auto-restart por needrestart.

## Detalhes por cron

### `sync-souls.sh`
- **Frequência:** `*/5 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo
- **Função:** Sincroniza SOUL.md, config.yaml e skills MGS dos profiles Hermes para versionamento no repo.
- **Comando:** `flock -n /var/lock/sync_souls.lock /root/mgs-agent/scripts/sync-souls.sh >> /root/mgs-agent/logs/sync-souls.log 2>&1`
- **Log:** `/root/mgs-agent/logs/sync-souls.log`
- **Último log:** 2026-12-24T08:30:06-05:00 (43958067 bytes)

### `monitor-auto-push.sh`
- **Frequência:** `11,26,41,56 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo
- **Função:** Monitora falhas no auto-push Git do /root/mgs-agent e alerta em #mgs-alerts.
- **Comando:** `flock -n /var/lock/monitor_auto_push.lock /root/mgs-agent/scripts/monitor-auto-push.sh >> /root/mgs-agent/logs/monitor-auto-push.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-auto-push.log`
- **Último log:** 2026-12-24T08:26:12-05:00 (6048450 bytes)

### `monitor-yoast-health-eggbev.sh`
- **Frequência:** `23 10 * * *`
- **Owner:** Atena/Conteúdo
- **Risco:** baixo
- **Função:** Monitora saúde Yoast do eggbev: SEO + Readability com baseline, semanal e alerta por degradação.
- **Comando:** `flock -n /var/lock/monitor_yoast_health_eggbev.lock /root/mgs-agent/scripts/monitor-yoast-health-eggbev.sh >> /root/mgs-agent/logs/monitor-yoast-health-eggbev.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-yoast-health-eggbev.log`
- **Último log:** 2026-12-23T10:23:08-05:00 (252549 bytes)

### `check-pending-reports.sh`
- **Frequência:** `7,22,37,52 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo
- **Função:** Detecta skills MGS sem REPORT-INFRA/inventário e cobra correção no #alerts-infra.
- **Comando:** `flock -n /var/lock/check_pending_reports.lock /root/mgs-agent/scripts/check-pending-reports.sh >> /root/mgs-agent/logs/check-pending-reports.log 2>&1`
- **Log:** `/root/mgs-agent/logs/check-pending-reports.log`
- **Último log:** 2026-12-24T08:22:07-05:00 (2364105 bytes)

### `monitor-service-restarts.sh`
- **Frequência:** `1-56/5 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo
- **Função:** Detecta restarts inesperados dos services zeus-gateway, atena-gateway, ares-gateway e mgs-autocommit.
- **Comando:** `flock -n /var/lock/monitor_service_restarts.lock /root/mgs-agent/scripts/monitor-service-restarts.sh >> /root/mgs-agent/logs/monitor-service-restarts.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-service-restarts.log`
- **Último log:** 2026-12-24T08:31:03-05:00 (30228068 bytes)

### `monitor-gpt55-oauth-cost.sh`
- **Frequência:** `54 11 * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo
- **Função:** Calcula uso hipotético GPT-5.5/OAuth dos agentes; OAuth não gera custo real por token.
- **Comando:** `flock -n /var/lock/monitor_gpt55_oauth_cost.lock /root/mgs-agent/scripts/monitor-gpt55-oauth-cost.sh >> /root/mgs-agent/logs/monitor-gpt55-oauth-cost.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-gpt55-oauth-cost.log`
- **Último log:** 2026-12-23T11:54:03-05:00 (31999 bytes)

### `monitor-tool-loops.sh`
- **Frequência:** `3-58/5 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo
- **Função:** Detecta loops de tool_calls nas sessões Hermes e alerta infra.
- **Comando:** `flock -n /var/lock/monitor_tool_loops.lock /root/mgs-agent/scripts/monitor-tool-loops.sh >> /root/mgs-agent/logs/monitor-tool-loops.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-tool-loops.log`
- **Último log:** 2026-12-24T08:28:01-05:00 (1853986 bytes)

### `infra-discovery.sh`
- **Frequência:** `0 5 * * *`
- **Owner:** Zeus/Infra
- **Risco:** médio: sobrescreve infra-inventory.json
- **Função:** Regenera data/infra-inventory.json a partir do estado real do sistema.
- **Comando:** `flock -n /var/lock/infra_discovery.lock /root/mgs-agent/scripts/infra-discovery.sh >> /root/mgs-agent/logs/infra-discovery.log 2>&1`
- **Log:** `/root/mgs-agent/logs/infra-discovery.log`
- **Último log:** 2026-12-24T05:00:52-05:00 (104076 bytes)

### `monitor-hermes-updates.sh`
- **Frequência:** `37 8,14,20 * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo
- **Função:** Separa release estável do main de desenvolvimento; só alerta update quando houver release oficial nova.
- **Comando:** `flock -n /var/lock/monitor_hermes_updates.lock /root/mgs-agent/scripts/monitor-hermes-updates.sh >> /root/mgs-agent/logs/monitor-hermes-updates.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-hermes-updates.log`
- **Último log:** 2026-12-23T20:37:05-05:00 (159760 bytes)

### `track-article-cost.sh`
- **Frequência:** `*/15 * * * *`
- **Owner:** Atena/Conteúdo
- **Risco:** baixo/médio: escreve SQLite local
- **Função:** Calcula custo hipotético por artigo publicado e grava data/article-tracker.db.
- **Comando:** `flock -n /var/lock/track_article_cost.lock /root/mgs-agent/scripts/track-article-cost.sh >> /root/mgs-agent/logs/track-article-cost-cron.log 2>&1`
- **Log:** `/root/mgs-agent/logs/track-article-cost-cron.log`
- **Último log:** 2026-12-24T08:30:09-05:00 (4528994 bytes)

### `cleanup-zombie-sessions.sh`
- **Frequência:** `0 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** médio: fecha sessões Hermes inativas
- **Função:** Fecha sessões Hermes zumbis/inativas usando última atividade real, com grace padrão de 180 minutos.
- **Comando:** `flock -n /var/lock/cleanup_zombie_sessions.lock /root/mgs-agent/scripts/cleanup-zombie-sessions.sh >> /root/mgs-agent/logs/cleanup-zombie-sessions.log 2>&1`
- **Log:** `/root/mgs-agent/logs/cleanup-zombie-sessions.log`
- **Último log:** 2026-12-24T08:00:04-05:00 (58528 bytes)

### `housekeeping-bak-cleanup.sh`
- **Frequência:** `44 20 * * 2,5`
- **Owner:** Zeus/Infra
- **Risco:** alto: deleta backups antigos, preservando último por família
- **Função:** Remove backups antigos (.bak/.backup/.old/.orig/~) com retenção padrão de 15 dias, preservando sempre o último por família.
- **Comando:** `flock -n /var/lock/housekeeping_bak_cleanup.lock /root/mgs-agent/scripts/housekeeping-bak-cleanup.sh >> /root/mgs-agent/logs/housekeeping-cron.log 2>&1`
- **Log:** `/root/mgs-agent/logs/housekeeping-cron.log`
- **Último log:** 2026-12-22T20:44:51-05:00 (43908 bytes)

### `pendencia-render-md.sh`
- **Frequência:** `0 8 * * *`
- **Owner:** Zeus/Ops
- **Risco:** baixo: re-renderiza docs/PENDENCIAS.md
- **Função:** Renderiza docs/PENDENCIAS.md a partir de data/pendencias.db.json.
- **Comando:** `flock -n /var/lock/pendencia_render_md.lock /root/mgs-agent/scripts/pendencia-render-md.sh >> /root/mgs-agent/logs/pendencia-render.log 2>&1`
- **Log:** `/root/mgs-agent/logs/pendencia-render.log`
- **Último log:** 2026-12-24T08:00:01-05:00 (28690 bytes)

### `chat-log.sh`
- **Frequência:** `0 * * * *`
- **Owner:** Zeus/Ops
- **Risco:** baixo: re-renderiza índice
- **Função:** Mantém índice Markdown de data/chat-logs/INDEX.md.
- **Comando:** `flock -n /var/lock/chat_log_rebuild.lock /root/mgs-agent/scripts/chat-log.sh --rebuild-index >> /root/mgs-agent/logs/chat-log-rebuild.log 2>&1`
- **Log:** `/root/mgs-agent/logs/chat-log-rebuild.log`
- **Último log:** 2026-12-24T08:00:02-05:00 (390698 bytes)

### `cron-control-plane.py`
- **Frequência:** `32 8 * * *`
- **Owner:** Zeus/Ops
- **Risco:** baixo: re-renderiza docs/CRONS.md
- **Função:** Regenera docs/CRONS.md com inventário/status dos crons MGS.
- **Comando:** `flock -n /var/lock/cron_control_plane.lock /root/mgs-agent/scripts/cron-control-plane.py --write-doc >> /root/mgs-agent/logs/cron-control-plane.log 2>&1`
- **Log:** `/root/mgs-agent/logs/cron-control-plane.log`
- **Último log:** 2026-12-23T08:32:03-05:00 (13846 bytes)

### `monitor-cron-stale-logs.sh`
- **Frequência:** `*/15 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo: read-only + alerta Discord
- **Função:** Watchdog que alerta quando logs de crons MGS deixam de atualizar dentro da tolerância esperada.
- **Comando:** `flock -n /var/lock/monitor_cron_stale_logs.lock /root/mgs-agent/scripts/monitor-cron-stale-logs.sh >> /root/mgs-agent/logs/monitor-cron-stale-logs.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-cron-stale-logs.log`
- **Último log:** 2026-12-24T08:30:11-05:00 (1767035 bytes)

### `hermes-news-explainer.py`
- **Frequência:** `*/5 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo/médio: consulta Discord e pode postar explicação automática
- **Função:** Lê anúncios no canal Hermes News e posta explicação executiva do Zeus em PT-BR, com estado anti-duplicata.
- **Comando:** `flock -n /var/lock/hermes_news_explainer.lock /root/mgs-agent/scripts/hermes-news-explainer.py >> /root/mgs-agent/logs/hermes-news-explainer.log 2>&1`
- **Log:** `/root/mgs-agent/logs/hermes-news-explainer.log`
- **Último log:** 2026-12-24T08:30:04-05:00 (8914335 bytes)

### `monitor-webshare-status.sh`
- **Frequência:** `7 8,14,20 * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo: consulta status público + alerta Discord se anomalia
- **Função:** Monitora status.webshare.io e alerta infra quando detectar manutenção/incidente relevante.
- **Comando:** `flock -n /var/lock/monitor_webshare_status.lock /root/mgs-agent/scripts/monitor-webshare-status.sh >> /root/mgs-agent/logs/monitor-webshare-status.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-webshare-status.log`
- **Último log:** 2026-12-24T08:07:03-05:00 (165856 bytes)

### `mgs-safety-backup.sh`
- **Frequência:** `41 3 * * *`
- **Owner:** Zeus/Infra
- **Risco:** alto: cria snapshot e remove automaticamente safety backups além do mais recente
- **Função:** Cria snapshot operacional seguro no máximo a cada 3 dias, exclui segredos conhecidos e mantém somente o snapshot validado mais recente.
- **Comando:** `flock -n /var/lock/mgs_safety_backup.lock /root/mgs-agent/scripts/mgs-safety-backup.sh >> /root/mgs-agent/logs/mgs-safety-backup-cron.log 2>&1`
- **Log:** `/root/mgs-agent/logs/mgs-safety-backup-cron.log`
- **Último log:** 2026-12-24T03:48:59-05:00 (59035 bytes)

### `monitor_honcho_billing_watch.py`
- **Frequência:** `* * * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `sleep 17 && flock -n /var/lock/monitor_honcho_billing_watch.lock /root/mgs-agent/scripts/monitor_honcho_billing_watch.py >> /root/mgs-agent/logs/monitor-honcho-billing-watch.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-honcho-billing-watch.log`
- **Último log:** 2026-12-24T08:31:19-05:00 (9528828 bytes)

### `monitor-honcho-health.sh`
- **Frequência:** `54 2,8,14,20 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `flock -n /var/lock/monitor_honcho_health.lock /root/mgs-agent/scripts/monitor-honcho-health.sh >> /root/mgs-agent/logs/monitor-honcho-health.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-honcho-health.log`
- **Último log:** 2026-12-24T02:54:02-05:00 (712425 bytes)

### `monitor-discord-thread-archive-warnings.py`
- **Frequência:** `16 9 * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo: consulta Discord + keepalive automático antes de auto-archive
- **Função:** Monitora threads Discord ativas com auto-archive de 1 semana em Zeus/Atena/Ares e posta keepalive quando faltam até 24h para ficarem ocultas.
- **Comando:** `flock -n /var/lock/monitor_discord_thread_archive_warnings.lock /root/mgs-agent/scripts/monitor-discord-thread-archive-warnings.py >> /root/mgs-agent/logs/monitor-discord-thread-archive-warnings.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-discord-thread-archive-warnings.log`
- **Último log:** 2026-12-23T09:17:04-05:00 (21520 bytes)

### `discord-archive-stale-agent-threads.py`
- **Frequência:** `*/15 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/root/mgs-agent/scripts/discord-archive-stale-agent-threads.py --apply --grace-minutes 30 --summary-only >> /root/mgs-agent/logs/discord-archive-stale-agent-threads.log 2>&1`
- **Log:** `/root/mgs-agent/logs/discord-archive-stale-agent-threads.log`
- **Último log:** 2026-12-24T08:30:08-05:00 (2510447 bytes)

### `monitor-vps-health.py`
- **Frequência:** `*/5 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo: read-only + alerta Discord em anomalia da VPS
- **Função:** Monitora saúde bruta da VPS: disco, inodes, memória disponível, load, reboot recente, tamanho de backups e services MGS ativos.
- **Comando:** `flock -n /var/lock/monitor_vps_health.lock /root/mgs-agent/scripts/monitor-vps-health.py --channel-id 1522444367292268565 >> /root/mgs-agent/logs/monitor-vps-health.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-vps-health.log`
- **Último log:** 2026-12-24T08:30:18-05:00 (4195645 bytes)

### `dtr-sb-page-health-sync.sh`
- **Frequência:** `30 7,15 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `flock -n /var/lock/dtr_sb_page_health_sync.lock /root/mgs-agent/scripts/dtr-sb-page-health-sync.sh --apply --quiet-noop >/dev/null 2>&1`
- **Log:** `sem redirect explícito`
- **Último log:** arquivo ausente

### `alerts-infra-failed-alert-resolver.py`
- **Frequência:** `2-57/5 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `flock -n /var/lock/alerts_infra_failed_alert_resolver.lock /root/mgs-agent/scripts/alerts-infra-failed-alert-resolver.py >> /root/mgs-agent/logs/alerts-infra-failed-alert-resolver.log 2>&1`
- **Log:** `/root/mgs-agent/logs/alerts-infra-failed-alert-resolver.log`
- **Último log:** 2026-12-24T08:17:25-05:00 (14103593 bytes)

### `dtr-sb-daily-match-audit.sh`
- **Frequência:** `20 6 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `flock -n /var/lock/dtr_sb_daily_match_audit.lock /root/mgs-agent/scripts/dtr-sb-daily-match-audit.sh >> /root/mgs-agent/logs/dtr-sb-daily-match-audit-cron.log 2>&1`
- **Log:** `/root/mgs-agent/logs/dtr-sb-daily-match-audit-cron.log`
- **Último log:** 2026-12-24T06:53:48-05:00 (868837 bytes)

### `monitor-op-rate-limit.py`
- **Frequência:** `39 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo: consulta read-only + alerta Discord por transição
- **Função:** Monitora limites horário e diário do 1Password Business e alerta o canal dedicado em 50%/90%.
- **Comando:** `flock -n /var/lock/monitor_op_rate_limit.lock /root/mgs-agent/scripts/monitor-op-rate-limit.py >> /root/mgs-agent/logs/monitor-op-rate-limit.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-op-rate-limit.log`
- **Último log:** 2026-12-24T07:39:02-05:00 (391711 bytes)

### `monitor-drive-auth-unified.py`
- **Frequência:** `19,49 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `flock -n /var/lock/monitor_drive_auth_unified.lock /root/mgs-agent/scripts/monitor-drive-auth-unified.py >> /root/mgs-agent/logs/monitor-drive-auth-unified.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-drive-auth-unified.log`
- **Último log:** 2026-12-24T08:19:05-05:00 (993699 bytes)

### `sync-sb-sms-revenue-daily.sh`
- **Frequência:** `0 8 * * *`
- **Owner:** Zeus/Revenue Tech
- **Risco:** médio/alto: lê SB autenticada e escreve receita diária no WordPress com transação/readback
- **Função:** Às 08:00 ET, importa no WordPress a receita líquida SMS do dia anterior fechado na Smart Bidding, com upsert/readback e uma retentativa automática após 5 minutos para falhas transitórias.
- **Comando:** `flock -n /var/lock/sync_sb_sms_revenue_daily.lock /root/mgs-agent/scripts/sync-sb-sms-revenue-daily.sh >> /root/mgs-agent/logs/sync-sb-sms-revenue-daily.log 2>&1`
- **Log:** `/root/mgs-agent/logs/sync-sb-sms-revenue-daily.log`
- **Último log:** 2026-12-24T08:00:26-05:00 (126115 bytes)

### `sync-smsfunnel-cost-daily.sh`
- **Frequência:** `8 9 * * *`
- **Owner:** Zeus/Revenue Tech
- **Risco:** médio/alto: lê analytics autenticada do SMS Funnel e escreve custo diário real no WordPress com transação/readback
- **Função:** Às 08:10 ET, importa no WordPress o custo real dos SMS efetivamente enviados no dia anterior pelo SMS Funnel, somando D1/D2/D3 pela data de cada disparo.
- **Comando:** `/usr/bin/flock -n /var/lock/sync-smsfunnel-cost-daily.lock /root/mgs-agent/scripts/sync-smsfunnel-cost-daily.sh >> /root/mgs-agent/logs/sync-smsfunnel-cost-daily.log 2>&1`
- **Log:** `/root/mgs-agent/logs/sync-smsfunnel-cost-daily.log`
- **Último log:** 2026-12-23T09:08:59-05:00 (182656 bytes)

### `monitor_hermes_pending_writes.py`
- **Frequência:** `* * * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `flock -n /var/lock/monitor_hermes_pending_writes.lock /root/mgs-agent/scripts/monitor_hermes_pending_writes.py >> /root/mgs-agent/logs/monitor-hermes-pending-writes.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-hermes-pending-writes.log`
- **Último log:** 2026-12-24T08:31:02-05:00 (43509969 bytes)

### `finalize-hermes-structural-write.py`
- **Frequência:** `* * * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `flock -n /var/lock/finalize-hermes-structural-write.lock /root/mgs-agent/scripts/finalize-hermes-structural-write.py >> /root/mgs-agent/logs/hermes-structural-write-finalizer.log 2>&1`
- **Log:** `/root/mgs-agent/logs/hermes-structural-write-finalizer.log`
- **Último log:** 2026-12-24T08:30:06-05:00 (26034629 bytes)

### `dtr-sb-restricted-summary.py`
- **Frequência:** `5 8 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `flock -n /var/lock/dtr_sb_restricted_summary.lock xvfb-run -a /root/.local/share/mgs/sb-venv/bin/python /root/mgs-agent/scripts/dtr-sb-restricted-summary.py >> /root/mgs-agent/logs/dtr-sb-restricted-summary.log 2>&1`
- **Log:** `/root/mgs-agent/logs/dtr-sb-restricted-summary.log`
- **Último log:** 2026-12-24T08:05:17-05:00 (923351 bytes)

### `sb-restricted-transition-monitor.py`
- **Frequência:** `14,29,44,59 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `flock -n /var/lock/sb_restricted_transition_monitor.lock xvfb-run -a /root/.local/share/mgs/sb-venv/bin/python /root/mgs-agent/scripts/sb-restricted-transition-monitor.py --apply >> /root/mgs-agent/logs/sb-restricted-transition-monitor.log 2>&1`
- **Log:** `/root/mgs-agent/logs/sb-restricted-transition-monitor.log`
- **Último log:** 2026-12-24T08:29:20-05:00 (59834854 bytes)

### `refresh-sb-restricted-history-sheet.py`
- **Frequência:** `0 8,14,20 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `flock -n /var/lock/sb_restricted_history_sheet.lock /root/.local/share/mgs/sb-venv/bin/python /root/mgs-agent/scripts/refresh-sb-restricted-history-sheet.py --apply >> /root/mgs-agent/logs/refresh-sb-restricted-history-sheet.log 2>&1`
- **Log:** `/root/mgs-agent/logs/refresh-sb-restricted-history-sheet.log`
- **Último log:** 2026-12-24T08:00:07-05:00 (244178 bytes)

### `monitor-sms-funnel-balance.py`
- **Frequência:** `24 0,1,7-23 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `flock -n /var/lock/monitor_sms_funnel_balance.lock /root/mgs-agent/scripts/monitor-sms-funnel-balance.py >> /root/mgs-agent/logs/monitor-sms-funnel-balance.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-sms-funnel-balance.log`
- **Último log:** 2026-12-24T08:24:06-05:00 (297964 bytes)

### `monitor-sms-funnel-balance.py`
- **Frequência:** `3-58/5 13,14 * * 5`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `sleep 90 && flock -n /var/lock/monitor_sms_funnel_balance_friday.lock /root/mgs-agent/scripts/monitor-sms-funnel-balance.py --friday-report >> /root/mgs-agent/logs/monitor-sms-funnel-balance.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-sms-funnel-balance.log`
- **Último log:** 2026-12-24T08:24:06-05:00 (297964 bytes)

### `monitor-hermes-memory-capacity.py`
- **Frequência:** `4,14,24,34,44,54 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** médio: reescreve USER/MEMORY somente após gates fail-closed e backup protegido
- **Função:** Compacta USER/MEMORY automaticamente de >=90% para <=85% com backup, validação semântica, rollback/readback e alerta metadata-only em #limites-90.
- **Comando:** `flock -n /run/lock/mgs-hermes-memory-capacity.lock /root/mgs-agent/scripts/monitor-hermes-memory-capacity.py >> /root/mgs-agent/logs/monitor-hermes-memory-capacity.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-hermes-memory-capacity.log`
- **Último log:** 2026-12-24T08:24:03-05:00 (4281693 bytes)

### `hermes-news-explainer-watchdog.py`
- **Frequência:** `* * * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo/médio: consulta Discord a cada minuto e só posta ao recuperar explicação órfã
- **Função:** Confere diretamente no Discord se cada anúncio recebeu explicação; reconcilia state inconsistente e recupera órfãos com readback e fallback antes do SLA de 10 minutos.
- **Comando:** `flock -n /var/lock/hermes_news_explainer_watchdog.lock /root/mgs-agent/scripts/hermes-news-explainer-watchdog.py >> /root/mgs-agent/logs/hermes-news-explainer-watchdog.log 2>&1`
- **Log:** `/root/mgs-agent/logs/hermes-news-explainer-watchdog.log`
- **Último log:** 2026-12-24T08:31:03-05:00 (45551123 bytes)

### `hermes-context-cost-audit.py`
- **Frequência:** `47 4 * * *`
- **Owner:** Zeus/Infra
- **Risco:** baixo: leitura local + escrita atômica de estado agregado sem conteúdo das conversas
- **Função:** Audita diariamente o orçamento fixo, contexto estimado e uso/custo cumulativo recente dos profiles Zeus, Atena e Ares, sem chamada de modelo.
- **Comando:** `flock -n /var/lock/hermes_context_cost_audit.lock /root/mgs-agent/scripts/hermes-context-cost-audit.py >> /root/mgs-agent/logs/hermes-context-cost-audit.log 2>&1`
- **Log:** `/root/mgs-agent/logs/hermes-context-cost-audit.log`
- **Último log:** 2026-12-24T04:47:26-05:00 (23623 bytes)

### `sb-broadcast-template-repair.sh`
- **Frequência:** `0 8 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/root/mgs-agent/scripts/sb-broadcast-template-repair.sh dispatch >> /root/mgs-agent/logs/sb-broadcast-template-repair-cron.log 2>&1`
- **Log:** `/root/mgs-agent/logs/sb-broadcast-template-repair-cron.log`
- **Último log:** 2026-12-24T08:30:09-05:00 (3480103 bytes)

### `sb-broadcast-template-repair.sh`
- **Frequência:** `*/15 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/root/mgs-agent/scripts/sb-broadcast-template-repair.sh check >> /root/mgs-agent/logs/sb-broadcast-template-repair-cron.log 2>&1`
- **Log:** `/root/mgs-agent/logs/sb-broadcast-template-repair-cron.log`
- **Último log:** 2026-12-24T08:30:09-05:00 (3480103 bytes)

### `sb-broadcast-template-repair.sh`
- **Frequência:** `21 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/root/mgs-agent/scripts/sb-broadcast-template-repair.sh digest --scheduled >> /root/mgs-agent/logs/sb-broadcast-template-repair-cron.log 2>&1`
- **Log:** `/root/mgs-agent/logs/sb-broadcast-template-repair-cron.log`
- **Último log:** 2026-12-24T08:30:09-05:00 (3480103 bytes)

### `sync-sb-messenger-revenue-sheet.py`
- **Frequência:** `17 8 * * *`
- **Owner:** Zeus/Revenue Tech
- **Risco:** médio: lê SB autenticada e substitui a coluna C da planilha com backup, canário, rollback e readback
- **Função:** Atualiza diariamente a coluna RECEITA 7 DIAS da aba Migracao 22/06 com receita de hoje (parcial) e dos seis dias anteriores, por Segurador, usando a Service Account canônica e readback exato.
- **Comando:** `flock -n /var/lock/sync_sb_messenger_revenue_sheet.lock xvfb-run -a /root/.local/share/mgs/sb-venv/bin/python /root/mgs-agent/scripts/sync-sb-messenger-revenue-sheet.py --apply >> /root/mgs-agent/logs/sync-sb-messenger-revenue-sheet.log 2>&1`
- **Log:** `/root/mgs-agent/logs/sync-sb-messenger-revenue-sheet.log`
- **Último log:** 2026-12-24T08:17:09-05:00 (146745 bytes)

### `monitor-sb-messenger-token-invalid.py`
- **Frequência:** `12,27,42,57 * * * *`
- **Owner:** Zeus/Revenue Tech
- **Risco:** baixo/médio: lê SB autenticada ao vivo; estado local só faz cursor/dedupe, sem replay; envia apenas notificações novas/reabertas
- **Função:** Consulta a API SB ao vivo e envia somente notificações novas ou reabertas; estado local nunca origina republicação.
- **Comando:** `flock -n /var/lock/monitor_sb_messenger_token_invalid.lock xvfb-run -a /root/.local/share/mgs/sb-venv/bin/python /root/mgs-agent/scripts/monitor-sb-messenger-token-invalid.py --apply >> /root/mgs-agent/logs/monitor-sb-messenger-token-invalid.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-sb-messenger-token-invalid.log`
- **Último log:** 2026-12-24T08:27:13-05:00 (6131753 bytes)

### `monitor-sb-messenger-token-invalid.py`
- **Frequência:** `5 0 * * *`
- **Owner:** Zeus/Revenue Tech
- **Risco:** médio: exclusão limitada de mensagens Discord anteriores ao dia anterior, com readback
- **Função:** Executa retenção diária dos alertas Token Messenger inválido; preserva o dia atual, o dia anterior e mensagens não relacionadas.
- **Comando:** `flock -n /var/lock/cleanup_sb_messenger_token_messages.lock /root/.local/share/mgs/sb-venv/bin/python /root/mgs-agent/scripts/monitor-sb-messenger-token-invalid.py --cleanup-old-messages --apply >> /root/mgs-agent/logs/cleanup-sb-messenger-token-messages.log 2>&1`
- **Log:** `/root/mgs-agent/logs/cleanup-sb-messenger-token-messages.log`
- **Último log:** 2026-12-24T00:05:03-05:00 (28084 bytes)

### `finance-month-rollover.py`
- **Frequência:** `4 23 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/usr/bin/flock -n /var/lock/mgs-finance-month-rollover.cron.lock /bin/sh -c '/bin/sleep 25; /usr/bin/timeout 600s /usr/bin/python3 /root/mgs-agent/scripts/finance-month-rollover.py --scheduled >> /root/mgs-agent/logs/finance-month-rollover.log 2>&1'`
- **Log:** `/root/mgs-agent/logs/finance-month-rollover.log`
- **Último log:** 2026-12-23T23:04:27-05:00 (5104 bytes)

### `finance-readonly-health.py`
- **Frequência:** `34 * * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/usr/bin/flock -n /var/lock/mgs-finance-readonly-health.cron.lock /bin/sh -c '/bin/sleep 25; /usr/bin/timeout 240s /usr/bin/python3 -B /root/mgs-agent/scripts/finance-readonly-health.py >> /root/mgs-agent/logs/finance-readonly-health.log 2>&1'`
- **Log:** `/root/mgs-agent/logs/finance-readonly-health.log`
- **Último log:** 2026-12-24T07:34:31-05:00 (177477 bytes)

### `monitor-runcloud.py`
- **Frequência:** `4 0-23/2 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/usr/bin/flock -n /var/lock/monitor-runcloud.lock /bin/sh -c '/bin/sleep 35; /usr/bin/timeout 300s /usr/bin/python3 -B /root/mgs-agent/scripts/monitor-runcloud.py >> /root/mgs-agent/logs/monitor-runcloud.log 2>&1'`
- **Log:** `/root/mgs-agent/logs/monitor-runcloud.log`
- **Último log:** 2026-12-24T08:04:42-05:00 (2840 bytes)

### `shein-daily-cron.py`
- **Frequência:** `47 7 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/usr/bin/flock -n /var/lock/ares-shein-daily-scheduler.lock /usr/bin/timeout 2400s /usr/bin/python3 /root/.hermes/profiles/ares/scripts/shein-daily-cron.py >> /root/mgs-agent/logs/ares-shein-daily-report.log 2>&1`
- **Log:** `/root/mgs-agent/logs/ares-shein-daily-report.log`
- **Último log:** 2026-10-20T07:47:01-04:00 (0 bytes)

### `shein-intraday-cron.py`
- **Frequência:** `32 9 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/usr/bin/flock -n /var/lock/ares-shein-intraday-scheduler.lock /bin/sh -c '/bin/sleep 25; /usr/bin/timeout 2400s /usr/bin/python3 /root/.hermes/profiles/ares/scripts/shein-intraday-cron.py --slot 09:32 --scheduled' >> /root/mgs-agent/logs/ares-shein-intraday-report.log 2>&1`
- **Log:** `/root/mgs-agent/logs/ares-shein-intraday-report.log`
- **Último log:** 2026-12-23T23:47:42-05:00 (85097 bytes)

### `shein-intraday-cron.py`
- **Frequência:** `11 14 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/usr/bin/flock -n /var/lock/ares-shein-intraday-scheduler.lock /bin/sh -c '/bin/sleep 25; /usr/bin/timeout 2400s /usr/bin/python3 /root/.hermes/profiles/ares/scripts/shein-intraday-cron.py --slot 14:11 --scheduled' >> /root/mgs-agent/logs/ares-shein-intraday-report.log 2>&1`
- **Log:** `/root/mgs-agent/logs/ares-shein-intraday-report.log`
- **Último log:** 2026-12-23T23:47:42-05:00 (85097 bytes)

### `shein-intraday-cron.py`
- **Frequência:** `2 16 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/usr/bin/flock -n /var/lock/ares-shein-intraday-scheduler.lock /bin/sh -c '/bin/sleep 25; /usr/bin/timeout 2400s /usr/bin/python3 /root/.hermes/profiles/ares/scripts/shein-intraday-cron.py --slot 16:02 --scheduled' >> /root/mgs-agent/logs/ares-shein-intraday-report.log 2>&1`
- **Log:** `/root/mgs-agent/logs/ares-shein-intraday-report.log`
- **Último log:** 2026-12-23T23:47:42-05:00 (85097 bytes)

### `shein-intraday-cron.py`
- **Frequência:** `2 20 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/usr/bin/flock -n /var/lock/ares-shein-intraday-scheduler.lock /bin/sh -c '/bin/sleep 25; /usr/bin/timeout 2400s /usr/bin/python3 /root/.hermes/profiles/ares/scripts/shein-intraday-cron.py --slot 20:02 --scheduled' >> /root/mgs-agent/logs/ares-shein-intraday-report.log 2>&1`
- **Log:** `/root/mgs-agent/logs/ares-shein-intraday-report.log`
- **Último log:** 2026-12-23T23:47:42-05:00 (85097 bytes)

### `shein-intraday-cron.py`
- **Frequência:** `31 23 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/usr/bin/flock -n /var/lock/ares-shein-intraday-scheduler.lock /bin/sh -c '/bin/sleep 25; /usr/bin/timeout 2400s /usr/bin/python3 /root/.hermes/profiles/ares/scripts/shein-intraday-cron.py --slot 23:31 --scheduled' >> /root/mgs-agent/logs/ares-shein-intraday-report.log 2>&1`
- **Log:** `/root/mgs-agent/logs/ares-shein-intraday-report.log`
- **Último log:** 2026-12-23T23:47:42-05:00 (85097 bytes)

### `shein-campaign-creation-cron.py`
- **Frequência:** `59 21 * * *`
- **Owner:** Ares/Campaign Ops
- **Risco:** baixo: Meta GET scoped + snapshot local; uma publicação diária no Discord com outbox, nonce e GET exato
- **Função:** Publica nesta Diretoria a contagem diária de campanhas novas das 36 contas SHEIN por gestor/site, criada até 18h08 Eastern; Meta read-only, sem LLM, com dedupe e GET Discord.
- **Comando:** `/bin/sh -c '/bin/sleep 25; /usr/bin/timeout 900s /usr/bin/python3 /root/.hermes/profiles/ares/scripts/shein-campaign-creation-cron.py --scheduled' >> /root/mgs-agent/logs/ares-shein-campaign-creation-daily.log 2>&1`
- **Log:** `/root/mgs-agent/logs/ares-shein-campaign-creation-daily.log`
- **Último log:** 2026-12-23T22:06:30-05:00 (18081 bytes)

### `campaign-creation-sheet-cron.py`
- **Frequência:** `13 0 * * *`
- **Owner:** Ares/Campaign Ops
- **Risco:** baixo/médio: Meta GET em12contas autorizadas e escrita somente no Sheet existente via SA canônica; lock único, baseline histórico, ledger e GET integral; sem Meta/ACL write
- **Função:** Prepara 00h13:25 e atualiza a planilha Yolo/Mavroa a partir de00h15 Eastern com D-1 fechado, detalhes e resumo mensal; preserva o envio Discord18h08.
- **Comando:** `/bin/sh -c '/bin/sleep 25; /usr/bin/timeout 900s /usr/bin/python3 /root/.hermes/profiles/ares/scripts/campaign-creation-sheet-cron.py --scheduled' >> /root/mgs-agent/logs/ares-campaign-creation-sheet.log 2>&1`
- **Log:** `/root/mgs-agent/logs/ares-campaign-creation-sheet.log`
- **Último log:** 2026-12-24T00:13:26-05:00 (3322 bytes)

### `monitor-portfolio-country.py'`
- **Frequência:** `52 0-5,7-23 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/usr/bin/flock -n /var/lock/monitor-portfolio-country.lock /bin/sh -c '/bin/sleep 25; /usr/bin/timeout 600s /usr/bin/python3 /root/mgs-agent/scripts/monitor-portfolio-country.py' >> /root/mgs-agent/logs/monitor-portfolio-country.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-portfolio-country.log`
- **Último log:** 2026-12-24T07:52:26-05:00 (49919 bytes)

### `monitor-portfolio-country.py'`
- **Frequência:** `2 6 * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/usr/bin/flock -n /var/lock/monitor-portfolio-country.lock /bin/sh -c '/bin/sleep 25; /usr/bin/timeout 600s /usr/bin/python3 /root/mgs-agent/scripts/monitor-portfolio-country.py' >> /root/mgs-agent/logs/monitor-portfolio-country.log 2>&1`
- **Log:** `/root/mgs-agent/logs/monitor-portfolio-country.log`
- **Último log:** 2026-12-24T07:52:26-05:00 (49919 bytes)

### `shein-campaign-creation-weekly-cron.py`
- **Frequência:** `2 7 * * 1`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/bin/sh -c '/bin/sleep 25; /usr/bin/timeout 900s /usr/bin/python3 /root/.hermes/profiles/ares/scripts/shein-campaign-creation-weekly-cron.py --scheduled' >> /root/mgs-agent/logs/ares-shein-campaign-creation-weekly.log 2>&1`
- **Log:** `/root/mgs-agent/logs/ares-shein-campaign-creation-weekly.log`
- **Último log:** 2026-11-30T07:02:28-05:00 (33 bytes)

### `monitor-mattei-uptime.py`
- **Frequência:** `* * * * *`
- **Owner:** Zeus/Infra
- **Risco:** não classificado
- **Função:** Sem descrição cadastrada.
- **Comando:** `/usr/bin/flock -n /root/mgs-agent/data/mattei-uptime-run.lock /bin/sh -c '/bin/sleep 47; /usr/bin/timeout 300s /usr/bin/python3 -B /root/mgs-agent/scripts/monitor-mattei-uptime.py >> /root/mgs-agent/logs/monitor-mattei-uptime.log 2>&1'`
- **Log:** `/root/mgs-agent/logs/monitor-mattei-uptime.log`
- **Último log:** 2026-12-24T08:31:55-05:00 (3050705 bytes)

## Comandos úteis

```bash
# Regenerar este documento
/root/mgs-agent/scripts/cron-control-plane.py --markdown > /root/mgs-agent/docs/CRONS.md

# Ver JSON bruto
/root/mgs-agent/scripts/cron-control-plane.py --json | jq .

# Ver root crontab atual
crontab -l
```
