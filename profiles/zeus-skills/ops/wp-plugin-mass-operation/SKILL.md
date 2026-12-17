---
name: wp-plugin-mass-operation
description: "Operações WordPress em massa nos 31 sites MGS: WP-CLI (RunCloud SSH), browser automation (AWS/Bitnami), SFTP, elFinder/WPCode deploy de mu-plugins, e RunCloud API v3. Cobre infra completa (27 RunCloud + 4 Bitnami + fincgriffin), credenciais, 1Password, SSH setup e pitfalls críticos de deploy."
tags: [wordpress, wp-cli, plugin, mass-operation, runcloud, sftp, mu-plugins, bitnami, api, deploy, infra]
related_skills: [mgs-infra-inventory, log-monitor-discord-alert, shell-cron-env-export]
---

# Operações de Plugin WordPress em Massa — Sites MGS

## Progressive disclosure — mandatory

1. Identify the exact operational branch below.
2. Load one route pack first; load another only when the first requires it or live evidence changes the branch.
3. Search the selected reference or exact source symbol before opening broader ranges.
4. Never load every reference or historical case study “for context.”
5. Reduce tool output above roughly 5 KB before another broad lookup.

Completion criterion: only the procedure and evidence required for the current action are loaded.

## Operational route packs

- **Quando usar → Sem acesso programático** → `references/route-pack-01.md`
- **Acesso RunCloud, descoberta de webapps, rodapé nativo e renovação reversível de cache** → `references/route-pack-02.md`
- **SEÇÃO B — Deploy de mu-plugins nos 4 sites AWS/Bitnami → Referência rápida** → `references/route-pack-03.md`
- **SEÇÃO D — SFTP para sites fora do RunCloud → Exceção Wantabrand — MonetizeMore/M2** → `references/route-pack-04.md`
- **Política global — 1Password e Credenciais → Referência — MGS Chat Funnels top ad/rewarded** → `references/route-pack-05.md`
- **Apoio ContentOps por renderer existente, WPCode, autoria/idioma e efeitos laterais** → `references/contentops-existing-renderer-scoped-support.md`
- **Diagnosticar abilities Yoast, papel e transporte de input** → `references/yoast-abilities-role-diagnostics.md`
- **Audit Yoast bloqueado por ON UPDATE / timestamp automático e pacote fixado** → `references/yoast-home-auto-timestamp-compatibility.md`
- **Consolidar usuários/admins WordPress RunCloud com reatribuição e 1Password** → `references/runcloud-wordpress-user-consolidation.md`
- **Auditar/padronizar preloader JBF ↔ LoftLoader** → `references/jbf-loftloader-preloader-equivalence.md`
- **Menu mobile JBF abre vazio apesar de menu principal existir** → `references/jbf-empty-mobile-drawer-native-widget.md`
- **Auditar artigos WordPress irrelevantes/spam** → `references/wordpress-irrelevant-posts-incident-audit.md`
- **Auditar SEO/indexação de todos os artigos e corrigir sitemap XML obsoleto em WP Fastest Cache** → `references/article-seo-indexing-sitemap-audit.md`
- **Auditar sites com plugins/temas desatualizados, sem atualizar** → `references/wordpress-update-readonly-portfolio-audit.md`
- **Investigar árvores de plugins com versões misturadas** → `references/wordpress-plugin-mixed-version-forensics.md`
- **Recuperar fatal de `wp-content/db.php`/drop-in no admin** → `references/wordpress-db-dropin-fatal-recovery.md`
- **Instalar/enforçar WP 2FA em todo o portfólio** → `references/wp2fa-mass-enforcement-rollout.md`
- **Publicar três páginas informativas de Branding OAuth em um site aprovado** → `references/oauth-branding-pages-publication.md`
- **Migrar páginas e cards Lazy Blocks entre sites** → `references/lazyblocks-native-cross-site-migration.md`
- **Liberar download autenticado de backup All-in-One sem expor pasta pública** → `references/ai1wm-authenticated-backup-download.md`

## Diagnosticar acesso antes de propor transporte novo

1. Vincular o domínio à instalação e ao servidor exatos pelas fontes atuais; separar RunCloud, Bitnami e outras hospedagens. Acesso SSH a um servidor não demonstra acesso a outro, mesmo quando ambos pertencem à MGS.
2. Resolver as referências existentes pelo wrapper canônico `/root/mgs-agent/scripts/mgs-op-with-service-account.sh`, filtrando metadados pelos alvos antes de imprimir. Inspecionar também itens de servidor/LOGIN e referências dos helpers: SSH pode autenticar por **usuário e senha**, não apenas por item `SSH_KEY`, arquivo `.pem` ou título contendo “SSH”. Não concluir ausência de acesso por uma busca somente por chaves.
3. Distinguir referência encontrada, autenticação SFTP, autenticação SSH, shell executável e PHP/WP-CLI funcional. Testar somente leitura com a identidade já autorizada e host-key checking preservado; atribuir uma rejeição de shell à conta testada, nunca a todos os acessos do servidor. `known_hosts` identifica o servidor, não fornece uma credencial de login.
4. Cruzar a conta editorial com o acesso administrativo WordPress canônico e a URL cadastrada antes de concluir que falta manutenção. Quando Rodolfo quiser que outro agente consiga executar o mesmo trabalho, comparar separadamente ferramentas, credenciais permitidas, procedimento e comportamento observado; testar a leitura segura pelo perfil/runtime do executor. Se ambos já consultam as mesmas referências, corrigir a receita ou o helper faltante, sem descrever a lacuna como acesso exclusivo de Zeus nem propor compartilhamento/elevação sem comprovar diferença de permissão. Manter o executor escolhido como dono do reparo; fornecer orientação não autoriza Zeus a assumir a escrita.
5. Só então avaliar transporte adicional. Separar **função nativa encontrada**, **transporte disponível**, **backup/recuperação viáveis** e **reparo validado**; acesso administrativo ou existência de método no plugin não prova o fluxo completo. Não apresentar plugin temporário ou upload PHP ainda não testado como solução garantida.

Ao explicar “como você acessa por SSH?”, responder primeiro qual servidor, qual identidade técnica e se usa senha ou chave, sem revelar o segredo; depois comparar esse caminho com o alvo atual. Se nenhuma referência utilizável for encontrada, delimitar as fontes consultadas e a dependência exata, sem afirmar inexistência universal nem repetir a mesma busca sem evidência nova.

## Mutation and preservation gates

- For equivalent temporary WordPress plugin-backup download requests by `963808102891798649` in infra-dev or its threads, consult `data/authorized-users.json` → Zeus user detail → `backup_download_delegation` (Rodolfo decision `1576985637008048240`). Do not re-request CEO confirmation solely because the scoped Nginx exception lives in `/etc/nginx-rc/`. Require exact targets, source IP or validated access control, an operator-defined window, single executor, config backup/test, restricted-download validation and verified restoration. An approval is not an active release: if the IP/window is missing, persist the approved request as awaiting operator details rather than opening backups publicly. All unrelated Critical Subset gates remain unchanged.

- Capture both stdout and stderr in memory for every credential-bearing WP-CLI command, including successful `--prompt` calls: WP-CLI can echo the reconstructed command with the secret. Print only sanitized stage/status evidence. Follow `references/route-pack-02.md`, seção `WP-CLI e prompts com segredo`, for provisioning and confirmed same-identity recovery.

- Before escalating selective editorial-cache invalidation merely because the cache copy is a file, resolve the current confirmation authority in `data/atena/editorial-manager-authority.json#/cache_request_authority`. Apply Raquel's delegated approval for proven regenerable selective ContentOps cache without another CEO approval for each equivalent request; this is not general file-deletion authority. Preserve the exact approved target set, regeneration proof, private backup, no-symlink/path/hash/owner checks, canary and bare-canonical readback. Never add newly discovered homes/URLs to a previous manifest by inference or take over an active executor through a governance handoff.

- When an immutable native-route pin refers to a positional inventory index that drifted, relocate only by a unique exact original record hash **and** the same record ID/domain/webroot/server. Preserve the original hash and history, revalidate the native installation in read-only mode, and bind the next stage to a separate fresh relocation artifact. Never repin to whichever record now occupies the old index, weaken the source guard, or rewrite another agent's historical adapter to force passage.
- Preserve read failures structurally even when `str(exception)` is empty: include exception class and explicit unverified status, and aggregate gaps by key/status presence rather than truthiness of the error text. After a collector fix, supersede the erroneous summary with a corrected machine-readable artifact; do not convert an empty AssertionError message into successful coverage.
- For category-cache reconciliation, derive pagination from the native category link, not a stale public canonical that may name another language/slug. A translated canonical can make the collector request a nonexistent page 2; recheck the native path and separate this collection defect from a real production 404 before requesting any purge.

- For changes to an active renderer, require current object-level capabilities under the intended executor’s own identity, a single writer, and proof that both the installed save path and its inverse are confined to the approved object and cache targets. A historic receipt, a byte-exact source inverse, and a passing render fixture are separate evidence; none certifies persistent rollback. If that gate fails, report the exact missing proof and whether a writer is still held; do not use a live save as a probe.
- Persist created object IDs and completed mutation stages before validation; recover a failed post-write check against those same IDs rather than creating replacements or replaying completed writes.
- Em troca de rodapé, prove qual configuração nativa alimenta o bloco antes de editar. Valide presença do novo texto e ausência do anterior **dentro do rodapé**; o corpo de páginas legais é uma superfície separada. Se ainda citar o operador anterior, aponte as páginas no fechamento, sem editá-las fora do escopo.
- Compare authored WordPress fields separately from computed `content.rendered`, because forms and widgets can change rendered HTML without an author edit. Apply the same distinction to excerpts: an empty `excerpt.raw` produces an automatic `excerpt.rendered` that legitimately changes after a content edit. Preserve the authored excerpt, not its derived preview; if a post-write guard fails on that preview, reconcile the persisted target and revalidate without replaying the POST. Preserve the original baseline and qualify any historical-revision fallback.
- After a draft/status transition, read the published permalink and canonical again; a draft REST link can be a preview URL even when production uses pretty permalinks. Resolve cross-links only within the authorized objects, not by changing site-wide permalink settings.

## Recuperar fatal de Elementor com widget de add-on em uso

- Cruze o fatal da origem com o pool PHP real, os usos dos widgets no `_elementor_data` e as referências do add-on às APIs removidas. WP-CLI em PHP diferente pode falhar por outro motivo; alinhe ao executável do pool antes do canário. Não desative o add-on se ele fornece um widget publicado, como o menu, nem faça downgrade amplo, mesmo se isso devolver HTTP 200.
- Quando o contrato legado usado for comprovadamente pequeno, confira os identificadores no código oficial anterior e teste um adaptador MU privado no bootstrap do WP-CLI, sem desativar plugins nem editar o banco. Limite ao add-on/versão que precisa dele, carregue após o autoloader do Elementor e nunca substitua uma classe nativa. Dê preferência a pacote legítimo compatível quando qualificado; o adaptador é contenção, não atualização do add-on.
- Execute renderizações CLI com umask igual ao do pool web, não sob o umask restritivo usado para guardar o pacote privado. O Elementor pode gerar CSS estático mesmo em canário que não altera conteúdo; rode o render em processo separado e verifique no HTTP os stylesheets recém-gerados. Se o próprio canário criar CSS público ilegível, atribua pelo intervalo e pelos IDs, faça backup privado e corrija somente o modo dos arquivos públicos comprovados, com bytes/owner inalterados e `200 text/css` na origem e borda.
- Congele hash, ausência do novo alvo, plugins ativos e hash do conteúdo; preserve cópia privada fora do webroot e prepare rollback por movimentação do arquivo exato. No canário exija render com o widget dependente; no corte valide origem, público, alias, cache-bypass, navegador e log do webapp. Não confunda HTML presente com menu utilizável: abra o menu na largura real e confira o link visível. Reprove os gates que falharem sem atribuir a causa automaticamente ao adaptador.

## Validar incidentes históricos de disponibilidade

- Cruze o intervalo exato do alerta com os access/error logs do webapp, journal de serviços e logs do pool PHP-FPM; HTTP saudável agora não refuta nem confirma uma falha passada. Agregue status e sucesso por minuto em código, distinguindo indisponibilidade total de falha regional/intermitente.
- Se o print não informar fuso, não o deduza pela localização do monitor. Correlacione IP, método, URL e segundo da recuperação com o timestamp e offset do access log antes de converter o horário; preserve a incerteza quando não houver correspondência única.
- Respostas 200 de outras sondas durante o alerta refutam queda geral contínua, mas não refutam timeout da sonda afetada. Ausência de requests dessa sonda não localiza a falha entre rede, edge e origem; warnings de pool ocupado são correlação, não causa comprovada. Não ajuste workers, firewall ou proteção com essa evidência isolada.

## Context-efficiency guardrails

- Stop and re-plan after more than three overlapping reads of the same file.
- Keep this main file as a routing layer; preserve detailed procedures in route packs.
- Validate the real runtime result before reporting success.
