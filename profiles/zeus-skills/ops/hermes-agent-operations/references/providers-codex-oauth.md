# Providers, Models, and OpenAI Codex OAuth

> Extracted from the former monolithic `SKILL.md` on 2026-07-10. Load this file only when its branch is relevant.

## 3. Providers, modelos e OpenAI Codex OAuth

Use quando Rodolfo quiser trocar provider de Zeus/Atena/Ares, usar GPT via assinatura ChatGPT, reduzir custo Anthropic/Claude, autenticar `openai-codex`, validar cron jobs após migração, ou auditar chamadas LLM pagas.

Para rollout de modelo/reasoning em múltiplos profiles, incluindo distinção principal vs. auxiliares, verificação auth por agente, smoke real 4/4, limites de `xhigh` vs. Sol Pro e proibição de chamar default fixo de “roteamento automático”, use `references/openai-codex-multi-profile-model-rollout.md`.

### Read-only model inventory and newer-model questions

1. Resolve the deployed checkout from the launcher and gateway process. Use that checkout's config loader; for a bounded standalone probe on runtimes exposing these modules, add the resolved repo to `sys.path`, import `hermes_bootstrap`, then parse with `hermes_yaml.safe_load`. Do not install a YAML package merely to inspect Hermes configuration when its native parser is available.
2. For each requested profile, read only `model.default`, `model.provider`, the model/provider leaves under `auxiliary`, delegation overrides, and relevant fallback selectors. Print an allowlisted summary, never the full configuration or auth store. Preserve explicit slugs exactly; a compression variant is not interchangeable with the principal model.
3. Answer with the principal per profile, followed immediately by any auxiliary differences. Say "configured" when only configuration was checked. To establish the model used by a particular conversation, inspect its resolved override or observed request metadata read-only; checking defaults alone does not prove every turn or cron uses them. List cron-specific pins only when the question includes scheduled executions or all workloads.
4. For newer versions, retrieve the provider's official announcement and current plan/help documentation. Separate published availability, inclusion in the user's subscription, Hermes integration support, account catalog exposure and a successful inference. An upstream Hermes catalog entry proves neither subscription entitlement nor working access; an official subscription announcement can establish plan inclusion without pretending the local integration has passed a smoke.
5. Keep the response concise for a model-status question: principal models, auxiliary exception, newer options and the exact unvalidated gate. Do not silently turn inspection into a model change, OAuth refresh, paid API fallback or gateway restart.

### Claude subscription readiness and single-profile evaluation

1. **Inventory the running profile without authenticating.** Resolve the gateway PID and executable with `systemctl show <profile>-gateway.service -p MainPID`, `/proc/<pid>/exe`, and the canonical launcher, then run `--version` on that launcher. In the selected profile, inspect the primary, auxiliary and fallback selectors, plugin installation/enabled state, and `auth.json` provider/pool entry presence. Check only the presence of relevant credential keys in profile `.env` and the gateway process environment, never their values. For the CLI-backed route, check whether the official `claude` executable is reachable by that profile and whether it has its own login; if an approved login already exists, use `claude auth status` and report only login/plan status, not account identifiers. The Hermes catalog or a compatible core does not prove the plugin is installed or logged in.
2. **Identify which route would carry the request.** Compare the deployed Hermes catalog/requirements and the current [Hermes provider docs](https://hermes-agent.nousresearch.com/docs/integrations/providers) with the [Claude Code subscription plugin](https://github.com/NousResearch/hermes-official-plugins/tree/main/claude-subscription-directsdk) and [Anthropic authentication terms](https://support.claude.com/en/articles/13189465-log-in-to-your-claude-account). Distinguish Hermes' native `anthropic` API-key path, native OAuth with its own credit rules, and the experimental **Claude Code (subscription)** plugin that invokes the official CLI. Check the exact account, model and route for included usage, usage credits and overage; plan entitlements can differ even for two tools using the same login. Do not infer subscription coverage from the Claude web app or interactive Claude Code. Ask the owner for the plan only if it cannot be determined through the approved read-only route.
3. **Prove isolation and plugin loading before asking for login.** With approval for the named profile, create a private sandbox outside Git with separate Hermes state (`HERMES_HOME`), `CLAUDE_CONFIG_DIR`, and work directory. Use the official CLI executable by absolute path and pin its version and the approved catalog plugin revision. For test installation and resolution, set the sandbox `HERMES_HOME` explicitly on every invocation of the known Hermes launcher. Prefer the official catalog entry; never bypass a plugin scanner to force a direct-source install. Read back plugin enabled state, not just the install flags or banner; in the sandbox run `hermes plugins doctor <installed-plugin-id> --ci` and resolve each explicit provider/model alias with the deployed resolver. Compare production selectors and plugin presence before and after. Doctor and alias resolution prove local loading/selection only, not login, entitlement, or inference.
4. **Verify the account and cost before inference.** Check the exact isolated CLI with `claude auth status --json` through a sanitized wrapper. If logged out, stop before inference and give Rodolfo the exact private-terminal command for the official `claude auth login --claudeai` flow; never have him relay a Claude authorization code to Discord. Give that instruction only after confirming the launcher is interactive and that login/status target the same isolated store. Strip ambient API keys and backend overrides, disable inherited login adoption and paid fallback, and output only allowlisted route/login/plan states. Require account-side confirmation of the included route and disabled paid overage before a canary; fail closed on a missing or ambiguous usage response. A client-side quota stop is a backstop, not billing proof. Compare the account usage meter before/after a harmless one-turn probe and verify the effective model in the real response; Hermes' estimated token price is not a bill. Record login, billing eligibility, effective model and observed usage as separate checks.
   - With `claude-subscription-directsdk-experimental` 0.5.10, Python `fetch_usage(command=...)` takes an argv sequence, e.g. `[absolute_cli_path]`, not a string. The resolver converts its argument with `list(command)`; a path string can become `/` as argv[0], causing subprocess `PermissionError` wrapped as a misleading `no usage answer`. Verify the resolved executable and retry the zero-inference control request; do not relogin, change permissions or upgrade based on that wrapper message.
   - Record account `extra_usage.is_enabled=false` separately from route entitlement. The plugin recognizes a provider refusal `Third-party apps now draw from your extra usage`; a healthy CLI login and zero-inference usage meter do not prove that Hermes calls draw on included quota. Require current evidence for the exact Hermes route before sending a model prompt under a strict no-extra-credit mandate. Never change the caller label or enable credits to get around a billing restriction.
   - When Rodolfo opts in to Claude for one thread and the approved route is the direct official CLI, record the scope in that thread's checkpoint and run the actual analysis or final review, not just a connectivity smoke. Collect and validate evidence locally; send only anonymized aggregates, not raw inventory, payloads or credentials. In the signed-in isolated pilot, strip API keys and caller overrides; use `-p --model <exact-id> --tools '' --setting-sources '' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --disable-slash-commands --no-session-persistence --output-format stream-json --verbose` with the summary on stdin. Verify extra usage off before and after, and require a successful result, the effective assistant model, empty tools and no tool-use frames. Reconcile the model's conclusions with local evidence. Attribute the result to direct Claude Code; this does not validate the plugin's billing, enable gateway routing, or change GPT outside the opted-in thread.
5. **Validate the approved rollout shape, not a broader default change.** If asked to compare quality, run matched sanitized read-only cases with known outcomes; score source fidelity, diagnosis, missed constraints and decision clarity. Keep promotion separate from the pilot. For opt-in promotion, verify the requested model in a designated opted-in conversation and the unchanged GPT behavior in a separate non-opted-in conversation. Read back the retained defaults, auxiliaries, jobs and other profiles. An alias, a standalone pilot inference or a portal model picker does not prove per-thread Discord routing.

### Provider incident gate — before credential repair

- Before proposing reauthentication, credential copying, config edits or restarts for sudden Codex401s, check the official OpenAI incident feed (`https://status.openai.com/api/v2/incidents.json`) and correlate UTC timestamps across the affected profiles. An `invalid_api_key` message alone does not prove local credential damage; simultaneous failures with unchanged configuration can originate at the provider. Never call an outage confirmed from a screenshot alone, and never call credential corruption confirmed from the HTTP label alone.
- Check the feed's `page.updated_at` and incident timestamps before using it to explain a current failure. If an extracted copy predates the failure, fetch the official JSON directly with a bounded request and cache-control before concluding that no matching incident exists; stale retrieval is not evidence of provider health.
- During a matching acknowledged incident, preserve local credentials/configuration and wait for provider recovery instead of repeatedly authenticating or restarting. After resolution, prove recovery with one harmless exact-marker inference per operational profile using its own existing OAuth credentials, plus live gateway/Discord state. If only a particular profile still fails, investigate that profile under the credential Critical Subset; do not relogin every agent by default.
- Inspect the current auth schema before declaring credentials missing: supported Codex sessions may live in `credential_pool.openai-codex[]` with top-level `access_token` and `refresh_token`, even when `providers.openai-codex` is absent. Compare the active pool entries pairwise internally; never compare missing legacy values, print tokens or publish token fingerprints. A matching legacy provider block within one profile is compatibility state, not proof of cross-profile cloning or a deletion candidate.
- Classify historic401 markers, gateway locks/sockets, session databases and normal service logs separately from abandoned repair artifacts. Do not delete normal runtime/audit state to make an incident appear clean. Verify full live/mirror config equality, source-tree integrity, service PIDs, active auth-sync triggers and recent control-file changes before proposing cleanup. Read-only inference is credential validation, not proof that an untested Discord conversation or pending business task completed.

### Correlating multi-profile login loss

- When several profiles appear to lose access together, compare the previous access JWTs' `iat`/`exp`, recorded login/refresh times, first actual authentication failure and pool status timestamps in one timezone. Decode only in memory and report dates/durations, never tokens, identity values or fingerprints. Logins performed together can reach their expiry together without a network outage or proof of shared refresh grants.
- Separate normal access-token expiry, failure of automatic refresh, and the upstream reason a refresh grant was rejected. A successful fresh login proves current recovery, not the original reason for revocation or future refresh durability. Do not test a historical refresh token during read-only diagnosis: a successful refresh consumes/rotates production credential material.
- Confirm per-profile observed coverage: a stored expired/quarantined credential is not proof that a Discord request failed in that profile. Preserve exact provider error wording; generic `exhausted` without error metadata does not establish quota exhaustion. Check the earlier recovery checkpoint before calling the same expiry-cycle failure a new event.
- For a native-path forensic reproduction, block real sockets and auth-store writers, use synthetic credentials, and include a successful-refresh control. Independently probe own-pool-row adoption before spending a manual credential, terminal classification/metadata for `refresh_token_invalidated`, and rejection of expired/dead/exhausted fallback bearers. Compare native and staged candidate imports explicitly; passing synthetic tests or an upstream report does not prove a historical replay or the origin of provider revocation. Keep production renewal tests behind the credential confirmation gate.
- For an explicitly confirmed single-credential renewal test, take a protected out-of-Git backup and an exclusive one-attempt guard, acquire the native cross-process auth-store lock, reread the exact approved pool row and abort if its generation changed. Issue at most one real refresh POST and use native compare-and-swap pool persistence on success; capture only safe HTTP/error/request-ID metadata. Do not invoke broad fallback/quarantine that could clear a different singleton, and never restore a consumed refresh token from backup. Verify the exact persisted pair, unchanged other pool rows and profiles/configs, and a real exact-marker inference. A top-level `updated_at` change is normal store metadata, not another credential mutation. Report endpoint renewal, native writeback, model access, live gateway response and historical root cause as separate gates: a successful forced refresh proves renewability now, not future automatic scheduling or the origin of an old revocation.

### Deploying the refresh-integrity correction

- Preserve quota recovery semantics in low-level Codex fallback: reject expired access, dead grants, current cooldowns and exhausted rows without a reset; allow a valid access token after its recorded quota reset has elapsed (including millisecond timestamps). A blanket `last_status != exhausted` guard strands a healthy credential after quota recovery. Run the existing quota-probe suite alongside new regressions.
- Prove single-use refresh coordination with two real OS processes holding stale synthetic pool instances, a fake single-use endpoint, the native cross-process lock and native store persistence; require exactly one simulated refresh and both callers adopting its generation. Never use real grants for race tests.
- Keep staged package metadata identical to native packages and stage outside guarded production profile homes; a stub `hermes_cli/__init__.py` can hide release symbols and a candidate on `sys.path` under the real profile can trip the real-home I/O guard. Do not weaken that guard to make a candidate pass.
- Keep supplementary fixture changes outside the primary patch's context hunks, then require independent complete reverse-checks of both primary and supplement. A successful fallback to an older patch branch can silently skip a newly conditional regression suite; verify the intended supplement log marker and test-file presence, not only exit zero.
- If a reconciled concurrent Discord customization embeds a real profile literal, isolate only that literal in the affected test fixtures; preserve production behavior and the real-home I/O guard. Record the concurrent change's audit/inventory authority rather than labelling it anomalous.

### Provider safety rejection versus session recovery

- Treat `This request was blocked by our safety systems / Potentially unintended activity` as an explicit provider rejection, not proof of outage, quota exhaustion or a failed dashboard MFA. Do not keep retrying the same rejected request or disable security controls to get it accepted.
- Different models working in different threads do not isolate model as the cause: context and requested action also differ. Do not assert a particular safety trigger or promise that a reset/model switch resolves it without a benign, read-only inference test.
- For an authorized recovery that must preserve important work, first snapshot the profile session DB outside Git, validate SQLite and exact source messages, reconcile completed side effects, and create a source-linked continuity report. Prefer native lease-guarded atomic compression publication over an empty reset or ad-hoc transcript deletion. Preserve the original session/ancestors and actual financial decisions; summarize closed security operations as history, never as a new user authorization.
- Resolve the LIVE gateway checkout from its actual service process before importing SessionDB/SessionStore: a launcher may point to a staged runtime while `~/.hermes/hermes-agent` is stale. Use native compression-tip healing and a one-row routing writer; avoid whole-index replacement that can clobber concurrent sessions. Test the intended model against the continuity context and distinguish provider PASS from a still-unobserved incoming Discord turn.
- After a wrapper fails following publication, reconcile the existing child and original transcript before retry. The canonical conversation reader may strip a trailing newline even though stored rows are exact; validate that contract without publishing a second child.
- Keep finance MFA and provider safety separate. An exposed DB dump calls for credential/session remediation; removing user MFA does not repair a model request and weakens account protection.

### HTTP 400 genérico com trabalho parcialmente executado

- `HTTP 400: {"detail":"Bad Request"}` não identifica sozinho a causa interna nem prova credencial inválida, contexto excessivo ou sessão irrecuperável. Preserve o request dump protegido e confira os pares call/output e JSON de argumentos sem expor headers, prompts ou reasoning cifrado. Validade local não garante aceitação do provedor.
- Trate `request_dump` como diagnóstico sanitizado, não como payload executável: o redator pode substituir todo `encrypted_content`. Um replay desse dump pode produzir `invalid_encrypted_content` artificial e não explica o erro original. Prefira o adaptador nativo; se um teste de continuidade exigir reconstrução em memória, alinhe os itens à sessão original por ordem/identidade e substitua somente o campo cifrado a partir do banco read-only. Nunca envie metadados internos de proveniência, como `_issuer_kind`, que não pertencem ao wire schema. Mantenha ferramentas desabilitadas, sem writes de credencial/campanha e sem persistir o payload sensível; distinga sucesso desse teste de uma nova resposta real do gateway. Se um probe falhar por artefato do próprio diagnóstico, corrija essa causa comprovada antes de novo teste e não atribua o erro induzido à produção.
- Quando a coleta/render já estiver validada, reconcilie efeitos e retome somente o transporte faltante com o request, corte, IDs e nonces originais. Mantenha o agente de origem como executor único; em handoff autorizado, forneça o checkpoint, adaptador exato e critérios de aceite em vez de mandar repetir a descoberta. Não resetar histórico, trocar modelo/credencial ou reiniciar gateway por padrão. Uma continuação bem-sucedida comprova recuperação daquele fluxo, não correção estrutural do erro 400.
- Confirme separadamente resposta nova do gateway, conclusão do pedido e readback externo de todas as partes/complementos. Para GETs de muitas mensagens no mesmo canal Discord, serialize com espaçamento, respeite Retry-After e persista cada confirmação para não reiniciar a verificação inteira após rate limit.

### Fatos essenciais

- Endpoint Codex: `https://chatgpt.com/backend-api/codex` (não `api.openai.com`).
- Auth: OAuth device-code via assinatura ChatGPT; tokens em `auth.json`.
- Billing Hermes: `openai-codex` deve aparecer como `subscription_included`/included, sem pay-per-token.
- Modelo principal MGS atual: resolver em `model.default`/`model.provider` de cada profile e conferir os auxiliares separadamente; slugs de exemplos e playbooks históricos não são evidência do estado atual. Preservar o acesso via assinatura ChatGPT e não introduzir fallback legado sem decisão explícita.
- Roteamento MGS por dificuldade: Medium para simples, High para operação normal e `xhigh`/Extra High para crítico/long/code-heavy. Override explícito `/reasoning` sempre vence. Implementação e validação: `references/gpt56-sol-auto-reasoning-routing-mgs.md`.
- Migração de modelo/config só termina após restart seguro + smoke real de cada profile. Quando Zeus precisar reiniciar, não depender de auto-resume: preparar finalizer externo com callback verificável para a thread de origem. Em `systemd-run`, usar executável absoluto (`/root/.local/bin/hermes`), porque unidades detached não herdam o PATH interativo. Agendar só depois da resposta pré-restart e deixar o turno ativo terminar; caso contrário Zeus pode permanecer `deactivating` e gerar falso `not ready`.
- `gpt-5.6-sol-pro` só pode ser oferecido depois de smoke real. Não confiar apenas no picker/lista sintetizada: no OAuth ChatGPT MGS, uma chamada real ao slug retornou HTTP 400 “model is not supported when using Codex with a ChatGPT account”. Para trabalho crítico, usar `gpt-5.6-sol` com `xhigh` até um smoke Pro passar.
- Política operacional MGS: zero Anthropic/Claude API pay-per-token por padrão, salvo autorização explícita do Rodolfo.

### Login inicial

```bash
hermes model
# selecionar openai-codex, abrir URL, inserir device code e autorizar
```

O login no perfil raiz atualiza `~/.hermes/auth.json`; profiles Zeus/Atena/Ares/agente legado mantêm stores próprios.

### OAuth por profile — gate de identidade antes do login

**Gate de evidência antes de alterar a arquitetura:** antes de iniciar device-code, conferir o runtime atual e comparar internamente a identidade Codex `(chatgpt_account_id, sub)` e a igualdade dos pares access/refresh, sem imprimir valores, tokens ou fingerprints. O aviso `_warn_same_codex_account` é um alerta do cliente, não uma resposta do servidor que prove que todos os profiles daquela identidade compartilham a mesma família OAuth. Identidade igual não prova grant compartilhado; tokens diferentes também não demonstram independência futura das famílias. Não afirmar que um novo login certamente derruba todos nem que uma migração compartilhada é obrigatória apenas por esse comentário. Se os profiles passaram em inferências reais simultâneas após logins separados e não há novos erros, recomendar preservar o funcionamento atual, registrando a renovação futura como não validada. Investigar a sequência de revogações, tokens clonados e origem das renovações antes de propor coordenação compartilhada; qualquer migração continua exigindo escopo e confirmação crítica próprios, lock cross-process e write-through demonstrados. A cautela contra logins sucessivos permanece válida quando houver conflito concreto ou risco ainda não delimitado, mas não equivale a diagnóstico causal.

Logins independentes continuam adequados para contas OpenAI realmente distintas. Copiar permanentemente o mesmo bloco para stores independentes também não é uma solução: refresh tokens rotativos/single-use exigem um único caminho coordenado de renovação. Preservar a assinatura incluída; não mudar para API paga nem pedir novas assinaturas como fallback automático.

O fluxo abaixo é histórico e só se aplica depois de passar o gate de identidade; exigir cadeias diferentes entre profiles da mesma conta está supersedido pelo gate acima.

Fluxo:

1. Backup de cada `auth.json` fora do Git, com diretório `700`; antes do picker, registrar também hashes do `config.yaml` live e do mirror versionado.
2. Executar o login OAuth no contexto de cada profile (`hermes -p <profile> model`) e concluir o device-code.
3. Em uma conversa Discord, assim que o device flow mostrar URL e código, enviar imediatamente ao Rodolfo um link Markdown clicável (`[Abrir autorização da OpenAI](https://auth.openai.com/codex/device)`) e o código em destaque. Não depender de URL em tool progress, não enterrar o link em explicação e não responder apenas que está aguardando.
4. Validar presença de access/refresh sem imprimir valores.
5. Comparar access/refresh internamente com os demais profiles; reportar somente igualdade ou diferença, nunca valores ou fingerprints. Tokens diferentes não provam famílias independentes. Aplicar o gate de identidade acima e testar os profiles após o último login, sem exigir uma arquitetura nova apenas pelo aviso de mesma conta.
6. O model picker pode normalizar `config.yaml`, remover defaults vazios e inserir defaults novos mesmo quando a intenção era somente autenticar. Em um fluxo auth-only, quando o picker oferecer a opção, selecionar **`Skip (keep current)`** em vez de escolher novamente o modelo atual; isso reduz superfície de drift, mas não substitui o readback. Depois do login, comparar o config live com o hash/backup e o mirror. Se houve drift não autorizado e o provider/model pretendidos já eram os mesmos, restaurar exatamente o config pré-login, preservar o novo `auth.json` e provar live=mirror por hash e leitura semântica.
7. Rodar inferência real em sessão nova do profile e confirmar que o gateway permaneceu ativo; OAuth isolado não exige restart por si só.
8. Para rollout de comportamento/SOUL, validar também no `state.db` read-only que o marker distintivo aparece exatamente uma vez no `sessions.system_prompt` da nova sessão. Falha OAuth antes da criação da sessão não é prova parcial de cutover.

Copiar apenas o provider block de um profile saudável é permitido somente como recuperação emergencial e temporária após confirmação crítica. Registrar prazo de correção e substituir por sessões OAuth independentes ou por store compartilhado que tenha lock cross-process e write-through comprovados.

### Gate pós-isolamento: automações que podem desfazer a separação

Depois de autenticar profiles com cadeias OAuth independentes, auditar **antes de declarar estabilidade** toda automação que possa copiar auth entre stores: crontab, systemd timers/services, scripts de sync, jobs Hermes e finalizers. Procurar especialmente fluxos `~/.hermes/auth.json` global → `profiles/*/auth.json`.

Regras:

1. Comparar access/refresh internamente e reportar apenas booleanos de igualdade; nunca valores ou fingerprints.
2. Ler a direção e a condição temporal do sincronizador. Um dry-run que faz zero writes porque o global está mais antigo prova apenas o estado atual — se o global renovar depois, um sync baseado em `last_refresh` pode sobrescrever todas as cadeias exclusivas.
3. Não chamar OAuth independente de “durável/estável” enquanto existir cron/timer ativo capaz de reintroduzir o mesmo refresh token nos profiles.
4. Se a automação conflitar com a arquitetura atual, parar antes de compactação ou rollout adicional e pedir autorização para neutralizar somente o gatilho ativo. Preferir comentar/desabilitar a linha de cron com backup e preservar o script para rollback, em vez de apagar artefatos.
5. Validar após a correção: gatilho ausente/inativo, profiles pairwise diferentes, inferência real por profile e nenhuma alteração de credencial fora do escopo.
6. Corrigir também USER/MEMORY/SOUL que ainda descrevam modelo, curator ou sync legado, mas tratar essa reescrita como mutação separada com diff explícito quando houver promessa de revisão prévia.

Pitfall: três logins device-code independentes podem estar corretos agora e ainda assim serem revertidos silenciosamente quinze minutos ou semanas depois por um sincronizador global legado. A ausência de write no dry-run não elimina o risco futuro.

Formato esperado em cada `config.yaml`:

```yaml
model:
  default: gpt-5.6-sol
  provider: openai-codex
  base_url: 'https://chatgpt.com/backend-api/codex'
```

### Verificação sem vazar tokens

```bash
python3 - <<'EOF'
import json
for path in ['/root/.hermes/auth.json', '/root/.hermes/profiles/zeus/auth.json', '/root/.hermes/profiles/atena/auth.json']:
    print(path)
    with open(path) as f:
        d=json.load(f)
    p=d.get('providers',{}).get('openai-codex',{})
    tokens=p.get('tokens',{}) if isinstance(p,dict) else {}
    print('  active_provider:', d.get('active_provider'))
    print('  auth_mode:', p.get('auth_mode') if isinstance(p,dict) else None)
    print('  access_token_len:', len(tokens.get('access_token','')))
    print('  refresh_token_present:', bool(tokens.get('refresh_token')))
EOF

grep "provider:\|default:" /root/.hermes/profiles/zeus/config.yaml /root/.hermes/profiles/atena/config.yaml | grep -v "auto\|haiku\|edge\|local"
```

### Auditoria read-only de backups OAuth/JWT

Quando uma cópia histórica de `auth.json` aparecer em reports, snapshots ou backups, não classifique como “stale” apenas pela data, pelo nome da pasta ou porque alguns JWTs expiraram.

Auditoria sem expor valores:

1. Validar arquivo regular, symlink, owner, modo do arquivo e permissões de todos os diretórios pais (`stat` + `namei`).
2. Confirmar JSON válido e reportar somente nomes de providers/campos sensíveis; nunca valores, hashes ou trechos de token.
3. Extrair internamente apenas `access_token`, `refresh_token` e `id_token`. Decodificar `exp` de JWT somente para contagem expirado/futuro; um refresh token pode continuar sensível mesmo quando access/id JWTs expiraram.
4. Comparar por igualdade interna com os auth stores atuais. Qualquer refresh/token coincidente torna o backup **cópia sensível ativa**, não material morto.
5. Diferenciar localização física de estado Git: um arquivo pode estar dentro da árvore do repositório, porém ignorado e não rastreado. Verificar `git ls-files`, `git check-ignore`, árvore rastreada atual e histórico.
6. Para o histórico, procurar os valores sem colocá-los em argv/output. Se a varredura por cada árvore/blob for lenta, usar um único fluxo `git log --all --full-history --no-ext-diff --text -p` e comparar chunks em memória, preservando overlap de `max_token_length-1`; reportar somente bytes examinados e contagem de matches.
7. Procurar cópias exatas em diretórios seguros e validar `0700/0600`; listar apenas paths e metadados.
8. Encerrar a auditoria com quatro estados separados: exposição pública/Git, cópia local protegida, coincidência com credencial atual e lacuna de cobertura.

Auditoria read-only não autoriza apagar, mover ou rotacionar. Exclusão de backup sensível e reautenticação/rotação são operações separadas: apresentar escopo exato, autenticação que permanece, backups preservados e risco de lockout antes da confirmação crítica.

### Cron jobs e custo após migração

- Cron agent-based sem override herda provider/model resolvidos do perfil; conferir os seletores atuais, não um slug histórico. Inventariar pins por job antes de afirmar que todos os workloads usam o mesmo modelo.
- Preferir `script` + `no_agent: true` para watchdogs determinísticos.
- Antes de reativar cron antigo, auditar model/provider e evitar fallback Anthropic acidental.
- Procurar `ANTHROPIC_API_KEY`, `api.anthropic.com`, `anthropic.Anthropic`, `claude-*`, `provider: anthropic` em serviços/repos ativos.

Referências: `references/openai-codex-cron-model-pinning.md`, `references/openai-codex-anthropic-api-decommission.md`, `references/openai-codex-cost-monitoring-gpt-oauth.md`.

### Purge total Anthropic/Claude quando Rodolfo exigir GPT-5.5 para tudo

Quando Rodolfo disser “GPT-5.5 pra tudo”, “zero Anthropic”, “deleta de tudo” ou equivalente, usar o playbook `references/openai-codex-gpt55-all-profiles-purge.md`. Regra operacional: depois de confirmação crítica, limpar **root + profiles + backups/snapshots**, não só `config.yaml`. Validar `providers.anthropic=false`, `credential_pool.anthropic=false`, `active_provider=openai-codex`, auxiliares pinados em `openai-codex/gpt-5.5`, scan de `sk-ant-*` real igual a zero fora do código-fonte/testes/docs upstream, e gateways reconectados.

### Pitfalls de provider/OAuth

- `hermes model --status` não existe; verificar config/auth diretamente.
- Endpoint Codex não lista modelos via API (`/codex/models` pode retornar 400; `/backend-api/models` 403).
- Token expira; refresh normal é automático. Em falhas, aplicar primeiro o gate de incidente acima; reautenticação só quando a credencial daquele profile continuar comprovadamente inválida, com confirmação crítica. A antiga sugestão de recópia entre profiles está supersedida pela regra de cadeias OAuth independentes.
- Não manter Claude/Haiku como fallback silencioso após decisão de custo.
- Backups de `auth.json`/tokens/OAuth NUNCA devem ser criados dentro de `/root/mgs-agent` ou qualquer path versionado/auto-commitado. Se precisar de rollback, usar diretório fora do Git com permissão `700` (ex.: `/root/.hermes/secure-backups/<agent>/`) e validar `git -C /root/mgs-agent status` imediatamente; remover/shredar qualquer cópia sensível criada por engano antes de continuar.
- Quando limpar Anthropic/Claude, remover também `credential_pool.anthropic`, root `~/.hermes/auth.json`, root `~/.hermes/.env`, snapshots/backups com credenciais e espelhos versionados em `/root/mgs-agent/profiles/`; só limpar `providers.anthropic` nos profiles é insuficiente.
- Alguns serviços fora do gateway podem continuar chamando Anthropic mesmo depois de migrar Zeus/Atena/Ares.
- OpenHands “funcionando” não basta: se wrapper/trajectory usa `anthropic/claude-*` + API key 1Password, isso é uma falha de custo/governança salvo autorização explícita de Rodolfo. Diagnóstico canônico: `references/atena-openhands-provider-diagnostic.md`.
- Para OpenHands na Atena/Zeus, a política correta é **GPT-5.5/OpenAI-Codex OAuth para tudo por padrão**. Não sugerir “backend não-Anthropic aprovado” genérico, OpenRouter, Haiku ou Claude como workaround. Se OpenHands precisar de compatibilidade com Codex, forçar `openai/gpt-5.5`, usar OAuth do profile sem imprimir token e validar o modelo real no output. Playbook: `references/openhands-gpt55-codex-wrapper.md`.
- Quando um agente MGS falhar em thread Discord com `Provider authentication failed` e logs OpenAI-Codex mostrarem refresh inválido, reparar o profile antes de responder: backup fora do Git, reautenticação OAuth independente preferida, smoke `hermes -p <agent> -z ...`, resposta na thread original e readback Discord. Copiar um bloco válido de outro profile só como recuperação emergencial temporária após confirmação crítica; nunca chamar isso de correção durável por causa de `refresh_token_reused`. Playbook: `references/mgs-agent-codex-auth-repair-and-thread-reply.md` e `references/gpt56-sol-auto-reasoning-routing-mgs.md`.
