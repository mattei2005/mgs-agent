---
name: yoast-wordpress
description: >
  Class-level umbrella for all Yoast SEO + Readability work on WordPress sites
  (eggbev and multi-site). Covers: score architecture (two-layer DB system,
  mu-plugin design), fixing readability violations on existing posts, and running
  the standalone Linux cron health monitor. Load this skill for any Yoast-related
  task — scoring, repairing, monitoring, or mu-plugin changes.
tags: [yoast, wordpress, seo, readability, monitoring, mu-plugin, eggbev, cron]
related_skills: [ssh-jump-runcloud]
---

# Yoast WordPress — Umbrella Skill

Three subsystems live here. Jump to the relevant section:

| Task | Section |
|------|---------|
| Understand how Yoast stores scores (DB, mu-plugin, REST) | § Score Architecture |
| Fix a red/yellow readability post | § Repair Readability |
| Build / run the site health monitor | § Health Monitor (Cron) |

Detailed reference files are in `references/`:
- `references/yoast-score-architecture.md` — full DB schema, mu-plugin history, yoastseo Node.js scorer
- `references/content-repair-readability.md` — full repair workflow with Python diagnostic
- `references/bounded-editorial-native-score-repair.md` — limited content-only repair, per-ID preservation, current-hash manifests and native score verification
- `references/native-score-shutdown-transaction.md` — genuine watcher, transaction readback, and request-local unrelated cron dispatch guard
- `references/social-image-after-featured-rest.md` — stale OG/Twitter after REST featured-media updates; native per-ID derivation, preservation and separate cache gates
- `references/term-canonical-native-derivation.md` — canonical de categoria com entradas corretas e derivação antiga; watcher nativo inspecionado, preservação e prova pública
- `references/home-page-native-derivation.md` — home-page existente com derivação antiga; limites de indexing/general, capacidade real e canal nativo certificado
- `references/site-health-monitor.md` — full cron monitor design, pitfalls, checklist

---

## § Score Architecture

Yoast stores scores in **two layers**:

| Layer | Table / Key | Read by |
|-------|-------------|---------|
| 1 — Post meta | `wp_postmeta`: `_yoast_wpseo_linkdex` (SEO), `_yoast_wpseo_content_score` (Readability) | Leitura autorizada de postmeta; REST somente se esses campos estiverem registrados/expostos |
| 2 — Indexables | `wp_yoast_indexable`: `primary_focus_keyword_score`, `readability_score` | WP Admin post-list bubbles |

**Score thresholds (Yoast standard):**
| Score | Color |
|-------|-------|
| ≥ 71  | 🟢 green |
| 41–70 | 🟡 amber |
| ≤ 40  | 🔴 red |
| NULL  | ⚪ notAnalyzed |

**Critical table name:** `wp_yoast_indexable` (SINGULAR). `wp_yoast_indexables` does not exist — never use the plural form.

**Exemplo de integração de metadados — inspecione a instalação real:**
- O MU plugin `yoast-rest-meta.php` pode registrar entradas SEO e regras de visibilidade, mas o conjunto de campos REST varia entre sites.
- Não acrescente hooks próprios de reconstrução de indexables para preencher ou mascarar notas; deixe o watcher nativo do Yoast atuar quando a rota tiver sido inspecionada e comprovada.
- Não remova nem registre campos apenas para reproduzir o schema de outro portal. Disponibilidade de Administrator não altera, por si só, quais metas foram registradas.

Os contratos e o histórico de implementação estão em `references/yoast-score-architecture.md`; confirme fonte, versão e efeitos antes de qualquer alteração técnica autorizada.

**Regra de cálculo:** hooks PHP de save/reindex constroem o indexable, mas não executam a análise linguística JavaScript. Não acrescente um `rest_after_insert_post` próprio para simular notas ou manipular o indexable; calcule com o analisador genuíno e use a rota nativa comprovada para persistir as saídas.

A análise usa a biblioteca genuína `yoastseo`; o wrapper existente abaixo é apenas uma entrada a considerar **depois** do preflight de compatibilidade, não uma garantia de suporte ao próximo portal:
```bash
bash /root/mgs-agent/skills/content-generate-rec-p1/scripts/yoast-score-post.sh eggbev <post_id>
```
Não extrapole o exemplo para outros hosts, owners ou idiomas. Use a receita de `references/yoast-score-architecture.md` para escolher cálculo, transporte e readbacks compatíveis.

## § Imagem social após troca de mídia

Após alterar `featured_media`, confira nesta ordem o attachment/primeira imagem interna, a derivação social nativa (`yoast_head_json`/indexable) e o HTML canônico com OG e imagem resolvida do schema. Faça essa verificação no primeiro artigo real de cada instalação antes de expandir a troca, pois o save REST pode deixar a derivação apontando à thumbnail anterior. Corrija somente pela rota nativa inspecionada e autorizada, sem regravar texto ou fabricar mudança de score para provocar hooks. Derivação interna correta não encerra pendência no HTML público nem autoriza purge. A receita e os gates estão em `references/social-image-after-featured-rest.md`.

## Preflight de análise e persistência

Consulte `references/exact-production-bundle-readonly-analysis.md` para escolher entre o save do editor nativo com collector estável e a análise local do bundle instalado. A receita separa números de postmeta, classificação do indexable, cálculo offline e limites de comprovação; falta de rota score-only não descarta uma interface nativa já autorizada. Use o cálculo local isoladamente quando o pedido for somente análise ou não houver rota permitida de persistência. Nenhum desses caminhos autoriza criar transporte.

1. Resolva os IDs autorizados, instalação, owner, prefixo, versão Yoast, schema REST e transporte real antes de executar o scorer. Defina a preservação a partir do briefing: manter `date/date_gmt` de publicação não exige congelar `modified/modified_gmt`, e concluir Yoast não impõe automaticamente um transporte que escreva somente duas metas. Não descarte a interface nativa existente apenas porque um save pode avançar a modificação técnica; investigue seus efeitos com um canário e valide os campos protegidos antes de expandir. Isso não comprova de antemão que o save persista as notas nem autoriza novo transporte. Não derive webroot do `site_key` nem reutilize um wrapper que fixa outro host/idioma. Diferencie parametrização de adaptador local já autorizada de alteração do scorer compartilhado, acesso, plugin ou runtime; estas últimas seguem o escalonamento próprio.
2. Confirme o idioma de **cada post**: com Polylang, leia `pll_get_post_language($id,'slug')` e `'locale'`; sem locale nativo por post, confronte site_key autorizado, marcadores institucionais de idioma/mercado e hash da revisão independente. Preserve e registre global/user locale mesmo quando diferirem do conteúdo; uma convenção linguística como `es_ES` não muda o mercado financeiro do artigo.
3. Selecione o Researcher genuíno correspondente, expanda o SEO title pelo WordPress e meça `titleWidth` com o helper original no DOM isolado. Use rendered final e permalink real, registrando input/hash e estado esperado. Igualdade de versão npm não prova paridade com o editor.
4. Após autorização de produção, escolha a menor rota nativa existente que satisfaça o briefing e use um artigo real como canário por combinação de instalação, idioma e transporte. No editor, aguarde o collector genuíno carregar o corpo e estabilizar antes do Save/Guardar; uma nota inicial não-zero pode corresponder a texto vazio. Na rota de atualização direta das duas metas, inspecione o watcher e comprove reconstrução no shutdown. Não adote SQL UPDATE de indexable nem invente hooks ou alterações de conteúdo para forçar cor.
5. Valide a prova específica da rota antes de expandir. Na rota direta, exija as duas metas únicas e o indexable único com os valores calculados exatos. No editor nativo, aceite números de postmeta relidos no HTML inicial PHP antes de JS, após conferir o presenter instalado, mais classificação persistida corroborada pela linha administrativa do ID exato; não alegue número ou unicidade do indexable sem leitura correspondente. Em ambas, confira preservação editorial e contexto. Separe cálculo local, análise do editor, persistência numérica e classificação: ausência de uma prova SQL mais profunda não anula a persistência nativa realmente demonstrada nem justifica rotular tudo como “Não verificado”. Não transforme ausência de sessão em espera indefinida ou em pedido para o revisor salvar a leva inteira.

Ao analisar uma revisão já publicada, não use automaticamente o ID de categoria do anteprojeto como estado atual. Uma integração nativa aprovada pode ter criado o termo definitivo depois do manifesto de planejamento. Reconcilie os recibos e a projeção canônica da publicação com a leitura nativa, incluindo ID, nome, slug, idioma/locale e relações de tradução. Gere um binding novo e restrito aos IDs analisados para a expectativa do request, preservando os manifests/pins históricos e todas as categorias/tags efetivas. Não reatribua o post ao termo antigo para satisfazer o scorer nem remova o guard: sem linhagem e equivalência comprovadas, interrompa somente o alvo divergente.

Se houver resultado baixo, reporte os assessments reais e aplique o gate do briefing, não o limite de outro produto editorial. Se o post ainda estiver em `draft`, mantenha-o no mesmo ID enquanto corrige apenas os trechos responsáveis e produz nova revisão/hash/análise; não recrie o rascunho ou a mídia para recalcular. Após publicar, recalcule sobre o permalink efetivo: se as duas camadas já guardarem as notas exatas, conclua o gate de Yoast por readback somente leitura, sem gravação para comprovar um valor já presente. Use `references/canary-score-publication-readback.md` para reconciliar essa etapa sem confundi-la com o QA público.

## § Divergência entre editor, dados salvos e barra publicada

1. Distinga cor do logotipo de cor dos indicadores SEO/legibilidade; registre em qual tela e post a divergência foi observada. Verde no editor mostra análise naquele contexto, não prova persistência nem leitura correta pela barra.
2. Determine a extensão do padrão. Se afeta uma leva criada por automação e artigos anteriores do mesmo portal estão coerentes, inspecione primeiro o caminho compartilhado de criação/publicação; não diagnostique cache como explicação padrão.
3. Confira o payload e a execução: title/metadesc/focuskw são entradas, não resultados. Se não houve cálculo e readback reais, informe **score persistido não validado**. Campos numéricos ausentes no REST podem estar apenas não expostos; não conclua que estão vazios no banco.
4. Compare um post afetado com um controle anterior do mesmo portal, usando acesso autorizado e a instalação real. Separe análise carregada no editor, postmeta/indexable persistidos e indicador frontend. Se um teste humano de salvar no editor muda a barra para verde, registre a evidência e use-a para investigar o gatilho de gravação/atualização; não conclua qual hook é responsável nem que toda a leva foi corrigida.
5. Corrija somente pelo fluxo compatível e autorizado; valide o resultado salvo e a barra no mesmo ID antes de ampliar ao lote. Preserve conteúdo, mídia, taxonomia e publicação. Não reescreva artigos para mascarar ausência de análise, não force pontuações e não peça ao revisor que salve manualmente a leva inteira para contornar uma lacuna da automação.

Diagnóstico não equivale a reparo: mantenha hipótese, evidência humana, leitura técnica e correção validada separados no relatório.

---

## § Repair Readability

**When:** Post URL has 🔴/🟡 readability score. Steps:
1. Find post ID via HTML (REST `?slug=` may return `[]` on eggbev — known bug)
2. Leia o artigo completo e os assessments genuínos da revisão atual; use o diagnóstico para localizar frases longas, transições, passivas e inícios repetidos, não como ordem automática de reescrita.
3. Altere somente trechos que realmente prejudiquem fluidez, clareza ou naturalidade. Preserve passivas sem agente factual definido, cautelas jurídicas e paralelismos ou condicionais que organizem instruções; variar palavras apenas para apagar um alerta pode reduzir a precisão. Se o texto já estiver adequado, mantenha o corpo byte-idêntico, registre diff vazio e justifique os alertas residuais. Não trate laranja/vermelho como bloqueio editorial quando o briefing aceita esses resultados; recalcule e reporte a nota real mesmo sem nova edição.
4. Validate against the article's own contract and explicit brief. The 450–500-word and subtitle ≤100-character limits apply only to REC when its contract requires them; do not apply them to long-form SEO or P1.
5. Classifique a data antes do write: preserve a data de publicação e toda data editorial explicitamente fixada. Em rascunho nunca publicado, sem data fixada e com `post_date_gmt` nativo zerado, não transforme a data provisória em bloqueio nem a fixe no payload. Se a rota editorial já autorizada mantiver o GMT zerado, aceite o avanço provisório comprovado no save só de `content` e valide a data real, localizada, após o publish normal. Trate `modified/modified_gmt` como timestamps técnicos separados; nunca retroaja timestamps para satisfazer um comparador.
6. Aplique o menor payload editorial autorizado e valide por GET no mesmo ID. Em correção pontual, comprove que o inverso do diff recupera o corpo anterior e que mídia, hrefs e campos protegidos permanecem iguais.
7. Recalcule o corpo final pela rota aprovada no preflight e confirme as duas camadas persistidas; não invoque automaticamente um wrapper de outro contexto. Mesmo que o novo cálculo repita as notas anteriores, mantenha a nova prova de input/hash e não provoque writes artificiais só para gerar um evento.

**Retomada parcial de reparo:** reconcilie primeiro a intenção existente com o hash do corpo lido no ID exato; intenção gravada exige readback, nunca replay cego. Se uma normalização nativa de `comment_status` tiver sido explicitamente aceita, limite a exceção ao par exato `''` → `closed`, sem restaurar vazio, abrir comentários ou mudar configuração. Para uma nova revisão editorial, crie snapshots/diffs/manifesta de hash em diretório novo; preserve o bloqueio histórico e reconcilie source JSON, payload e receipt com o corpo real antes de preparar o adaptador de análise. Ao substituir uma revisão já calculada, use novo manifesto/work-dir em vez de alterar um manifest-lock existente.

**Naturalidade antes de densidade:** não acrescente conectivos apenas para satisfazer o assessment de transições. Prefira encadeamento semântico específico, conserve os avisos reais restantes e persista o cálculo genuíno mesmo sem todos os assessments verdes. Mantenha aprovação editorial escopada separada de gate/release global e de prova visual/paridade do editor.

**Limite do diff:** edite apenas o texto dos parágrafos, títulos ou listas que o diagnóstico justificar, no markup já usado pela revisão. Preserve comentários/blocos, atributos, `<!-- wp:lazyblock/... /-->`, mídia, referências e blocos dinâmicos de autoria/data byte a byte fora dos trechos editados. Se o artigo estiver perto do mínimo, reconte o corpo após a revisão, excluindo citações ou outros elementos apenas quando o contrato os excluir; não use a contagem do Yoast como substituto da contagem editorial.

See `references/content-repair-readability.md` for full Python diagnostic code, thresholds table, and before/after rewrite examples.

Na comparação nativa de indexables, separe as notas dos timestamps técnicos `updated_at` e `object_last_modified`; confira a relação deste último com `post_modified_gmt`, sem confundi-los com alteração da data editorial. Use `references/bounded-editorial-native-score-repair.md` para a receita completa de snapshots, diffs, reconciliação de artefatos e manifesto da revisão seguinte.

---

## § Health Monitor (Cron)

**When:** Building or extending a site-wide Yoast SEO + Readability cron monitor.

**Architecture:** Standalone Linux cron (NOT Hermes internal cron). Reads `wp_yoast_indexable` via SQL through SSH ProxyJump (see `ssh-jump-runcloud` skill). Posts to Discord webhook conditionally.

**Two metrics, same thresholds:** SEO (`primary_focus_keyword_score`) and Readability (`readability_score`) are reported separately — one post can be SEO 🟢 and Readability 🔴 simultaneously.

**Alert logic (OR):** Post if EITHER metric degrades:
- ≥ 3 percentage points more reds (vs prior snapshot)
- OR ≥ 5 new ambers (absolute count)
- Monday: always post weekly summary
- First run: always post baseline

**File naming convention:**
- Script: `monitor-yoast-health-{site}.sh`
- Snapshot: `data/yoast-health-{site}-snapshots.json`
- NOT `monitor-yoast-readability-*` (v1 name, readability-only)

**Critical pitfall — `op` CLI rate-limit:** Always wrap every `op item get` call in a retry helper with 2s backoff (3 attempts). Silent empty-string return on rapid consecutive calls is the symptom — NOT a credential problem.

See `references/site-health-monitor.md` for full implementation checklist, SSH execution pattern, snapshot JSON schema, migration guide, Discord message format, and all pitfalls.
