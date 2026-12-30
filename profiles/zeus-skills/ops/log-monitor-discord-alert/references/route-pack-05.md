## SEÇÃO B — Monitor de Restarts de Services Systemd

### Quando usar
- Service Hermes crasha repetidamente e ninguém percebe
- Detectar padrão de instabilidade antes de virar incidente crítico

### Como funciona

Cron `*/5 * * * *` → `/root/mgs-agent/scripts/monitor-service-restarts.sh`:
1. Lê `NRestarts` de cada service via `systemctl show`
2. Calcula delta desde baseline da janela de 24h
3. Compara com thresholds e envia alerta pela API do Discord usando o bot Zeus, diretamente no canal `#alerts-infra` (`1498132022634483894`)
4. Persiste estado em `/root/mgs-agent/data/service-restart-state.json`

### Services monitorados

| Service | Descrição |
|---|---|
| `zeus-gateway` | Gateway do agente Zeus (Discord) |
| `atena-gateway` | Gateway do agente Atena (Discord) |
| `ares-gateway` | Gateway do agente Ares (Discord) |
| `mgs-autocommit` | Watcher de auto-commit git |

### Thresholds

| Nível | Delta em 24h | Ação |
|---|---|---|
| Silencioso | 0–2 | Nada |
| INFO | 3–4 | ⚠️ `[INFRA] [RESTART]` em #alerts-infra |
| WARN | 5+ | 🚨 `[INFRA] [RESTART]` + mention `<@344196393512075265>` |

Anti-spam: não reenviar mesmo nível por 12h por service.

### Pitfall — reboot completo não é restart espontâneo nem Monarx

Quando todos os gateways e serviços auxiliares aparecem com o mesmo `ExecMainStartTimestamp`, validar primeiro `uptime -s`, boot ID e journal do boot anterior. Isso normalmente indica reboot completo da VPS, não cinco falhas independentes.

Nunca atribuir a causa ao Monarx apenas porque `monarx-agent.service` também parou/subiu na mesma janela. Confirmar o horário real de `/etc/cron.d/monarx-update`; fora da terça-feira 04:20 EDT, a classificação “Monarx weekly package update” é incorreta. Diferenciar:

- reboot limpo da VPS: sequência ordenada de `reboot.target`/shutdown + novo boot;
- restart autorizado MGS: evidência em `events-audit.jsonl` e finalizer;
- crash real: `NRestarts` crescente, exit inesperado e ausência de shutdown global.

### Contenção de partida do Hermes após reboot

- Diferencie a recusa transitória por dono do host sem resposta no canal de controle de um crash do agente já conectado. Cruze o ID do boot, journal de recusas e retries, `InvocationID`/PID/start ticks ao estabilizar e `gateway_state.json` recente com Discord conectado. O delta do alerta não é a contagem bruta de tentativas no journal.
- Use o GET do alerta exato e um observador somente leitura do mesmo boot/serviço para entregar pelo supervisor existente. Não reinicie, force, tome o lock ou mude cadência para testar um serviço já recuperado. Uma nova invocação, contador crescente, Discord desconectado ou dono ativo impedem o aceite. Isso evita replay do incidente, mas não previne a disputa no próximo boot: validar essa prevenção isoladamente e separar a ativação de mudanças de topologia/systemd da recuperação do alerta.
- Se vários gateways emitirem alertas no mesmo boot, registre cada ocorrência separadamente em `mgs_zeus_boot_recovery.py` (`RECOVERIES`). Vincule o delta do embed ao alerta exato e o contador total, os códigos de saída e o PID/start ticks do writer Discord à invocação daquele perfil; não reaproveite o recibo do gateway vizinho. Preserve o supervisor em execução: o próximo tick natural reconcilia a fila e publica ou confere por GET o único aviso de recuperação.
- Um novo WARN após o anti-spam pode repetir o mesmo contador. Compare os dois ticks do monitor (`NRestarts`, `delta`, `active_enter_changed`); antes de tratar como repetição, exija o GET dos dois alertas exatos, o aviso original já entregue por GET e o mesmo boot/InvocationID/PID/start ticks com Discord saudável. Preserve as duas chaves de fila; mantenha a nova ocorrência em verificação somente leitura, sem reproduzir a partida nem repostar o aviso anterior. Não mude agenda, anti-spam ou topologia para reconciliar o lembrete. Contador, identidade, disparo ou entrega divergentes exigem diagnóstico separado.

### Marcador de manutenção após retomada autorizada

Quando `monitor-vps-health.py` reclamar `active=active expected=inactive`, não parar o serviço nem remover a contenção às cegas. Reconciliar audit → inventário → REPORT-INFRA → Git → histórico original, até identificar a autoridade e o resultado real. Se Rodolfo autorizou a retomada e ela foi validada, expirar somente a exceção antiga em `vps-health-expected-service-states.json`, preservando razão, fonte e horário originais e acrescentando supersessão explícita com mensagem do owner e REPORT-INFRA. Validar pelo loader, pela coleta real e pelo readback da resolução Discord. Isso não altera autorização nem prova fechamento de outros itens de segurança no checkpoint histórico; sem evidência inequívoca, escalar em vez de mudar o marcador.

### Schema do state file

```json
{
  "_meta": {
    "description": "Estado do monitor service-restart-watcher",
    "thresholds": {"info": 3, "warn": 5},
    "window_hours": 24,
    "anti_spam_hours": 12
  },
  "services": {
    "zeus-gateway": {
      "baseline_nrestarts": 0,
      "baseline_timestamp": "ISO8601Z",
      "window_start": "ISO8601Z",
      "last_alert_sent": null,
      "last_alert_level": null
    }
  }
}
```

### Adicionar novo service

```bash
# No script monitor-service-restarts.sh
SERVICES=("zeus-gateway" "atena-gateway" "mgs-autocommit" "novo-service")
bash /root/mgs-agent/scripts/monitor-service-restarts.sh   # cria entrada no state
```

### Mensagens Discord

Usar embed + fields, **content vazio por padrão** em `#alerts-infra` — sem mention do Rodolfo, Zeus ou qualquer pessoa salvo alerta crítico com push explicitamente necessário.

Para batch de restarts, não usar tabela monoespaçada larga: no Discord mobile quebra horrível. Usar um field por serviço:

```json
{
  "content": "",
  "embeds": [{
    "title": "Restarts de serviços detectados",
    "color": 3447003,
    "fields": [
      {"name": "Serviços afetados", "value": "4", "inline": true},
      {"name": "zeus-gateway", "value": "Start: `Thu 2026-07-02 04:24:09 EDT`\nCausa: manutenção planejada/restart detectado\nAção: investigar só se repetir", "inline": false}
    ]
  }]
}
```

### Autenticação Discord

O monitor **não consulta o 1Password**. Ele carrega `DISCORD_BOT_TOKEN` do arquivo local `/root/.hermes/profiles/zeus/.env` e publica pela API `POST /api/v10/channels/1498132022634483894/messages` como bot Zeus.

Para testes isolados, usar `MGS_DISCORD_API_URL_OVERRIDE`, `MGS_DISCORD_BOT_TOKEN_OVERRIDE`, `MGS_SERVICE_RESTART_STATE_FILE` e `MGS_SERVICE_RESTART_LOG_DIR`; nunca enviar smoke test ao canal real.

---
## SEÇÃO C — Monitor de Skills MGS sem REPORT-INFRA

### Contexto

"Opção C" do sistema defense-in-depth MGS (implementado 2026-04-27). A "Opção A" é o checklist de encerramento nos SOUL.md dos agentes. Juntos, garantem que nenhuma skill MGS seja criada sem registro no inventário.

### Arquivos do sistema

```
/root/mgs-agent/scripts/check-pending-reports.sh   — script principal
/root/mgs-agent/data/pending-reports-state.json    — state anti-spam
/root/mgs-agent/logs/check-pending-reports.log     — output do cron
crontab: `7,22,37,52 * * * *` (quatro vezes por hora, ET)
```

### Diretórios monitorados

| Agente | Diretório |
|--------|-----------|
| Zeus | `/root/.hermes/profiles/zeus/skills/ops/` |
| Atena | `/root/.hermes/profiles/atena/skills/wordpress/` |
| Atena | `/root/.hermes/profiles/atena/skills/devops/` |

**NÃO monitorados** (propositalmente): skills genéricas Hermes (apple/, creative/, mlops/ etc.).

### Schema do state file (pending-reports)

```json
{
  "alerted": {
    "zeus:skill-name": {
      "alerted_at": 1745726823,
      "skill_name": "skill-name",
      "agent": "zeus",
      "path": "/root/.hermes/profiles/zeus/skills/ops/skill-name"
    }
  },
  "resolved": {}
}
```

- Anti-spam: se `now - alerted_at < 86400s (24h)`, não reaterta
- Resolução: quando skill entra no inventário, remove de `alerted` e posta `✅ RESOLVIDO`

### Adicionar novo agente/diretório ao monitor

```bash
# Em SKILL_DIRS:
SKILL_DIRS["novo_agente"]="/root/.hermes/profiles/novo_agente/skills/ops"
# Em DIR_AGENT:
DIR_AGENT["novo_agente"]="novo_agente"
```

### Formato das mensagens Discord

**Alerta:** embed vermelho com fields `Pendências`, `Ação` e `Itens`.
`content` deve mencionar Rodolfo quando houver pendência real: `<@344196393512075265> pending report detectado`. Não mencionar o próprio Zeus; ele é o emissor.

**Resolução:** embed verde com fields `Skill`, `Agent` e `Inventário`; `content` vazio.

### Pitfalls específicos do pending-report monitor

1. **Transporte canônico:** carregar `DISCORD_BOT_TOKEN` de `/root/.hermes/profiles/zeus/.env` e publicar como bot Zeus pela API no canal `1498132022634483894`; este monitor não consulta o 1Password.
2. **Separador `|` não `:`:** `agent:skill_name` usa `:` — usar `|` como separador em arrays shell; `:` causa colisão e bugs silenciosos
3. **Persistir state somente após POST 200/201 confirmado:** a pendência deve permanecer elegível se a API falhar; a resolução remove do state antes de enviar para evitar loop de resolução.
4. **Bug histórico 2026-04-27:** parsing/estado inadequados causaram mensagens duplicadas. Sempre validar com fixture temporária e API mock após modificar transições de state.
5. **Overrides de teste:** `MGS_PENDING_REPORT_STATE_FILE`, `MGS_PENDING_REPORT_INVENTORY_FILE`, `MGS_PENDING_REPORT_*_SKILL_DIR`, `MGS_DISCORD_API_URL_OVERRIDE` e `MGS_DISCORD_BOT_TOKEN_OVERRIDE`.
6. **Resetar state:** `echo '{"alerted": {}, "resolved": {}}' > /root/mgs-agent/data/pending-reports-state.json`

### Fluxo completo esperado

```
[t=0]   Skill nova criada no filesystem mas não no inventário
[t=15m] Cron detecta → alerta Discord → state atualizado (alerted_at=now)
[t=30m] Cron → anti-spam (< 24h) → silêncio
[t=Xh]  Zeus/Atena atualiza infra-inventory.json
[t=X+15m] Cron → skill está no inventário → ✅ RESOLVIDO → remove de alerted
```

---
