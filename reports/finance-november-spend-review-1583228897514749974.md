# Novembro/2026 — conferência de gastos Facebook e Google Ads

Autoridades: Rodolfo `1583228858847596658` identificou a referência de novembro; `1583228897514749974` determinou começar pelos gastos; `1583229361333731332` confirmou o compartilhamento. Thread `1545426987756298340`.

## Fonte e escopo

Planilha `1_CujU1xmZDeBbFhM-ekesEmOkGje30lbJAzHJlv1_T4`, título `Ad Manager Report Rede1 e Rede2 (Nov 1, 2026 - Nov 30, 2026)`, gid869925501=`rede 2 SB`. Somente as abas `Gastos FB` e `Gastos Google` foram usadas nesta fase. Receitas fora do escopo.

Acesso inicial bloqueado por Drive404/Sheets403; proprietário compartilhou e os dois GETs passaram a200 usando exclusivamente a SA corporativa. Fonte somente leitura, capturada com valores literais/efetivos/formatados e relida integralmente ao término, sem diferenças. SHA256 inicial: `a15e5a506a1e02eaa91462609c223d62acf9ee67efbf620bc684ff01498a7627`.

Comparação contra o workspace real `workspace-2026-11`, cadastro de contas, import `media-spend-2026-11` e projeção `buildSimpleReview` da Dash; snapshot de revisão1839. Leitura PostgreSQL em transação repeatable-read/read-only. Não é comparação contra a planilha financeira geral.

## 1. Facebook — divergência confirmada, ajuste pendente

-50contas da fonte resolvidas univocamente ao ID canônico, sem conta positiva exclusiva da Dash e sem identidade pendente.
-Planilha: USD674318.16. Dash: USD674269.24. Diferença `fonte − Dash`: **+USD48.92**.
-Consulta oficial nova das mesmas50contas, 01–30/11: agregado mensal e soma diária iguais à planilha, por conta e no total. Não é apenas uma estimativa pelo fechamento mensal.
-32contas divergentes;52registros conta/data afetados em somente duas datas:29/11+USD3.12 e30/11+USD45.80. Não há novo registro positivo ausente nem gap de arredondamento entre agregado mensal e diários atuais do Facebook.
-A Dash contém valores menores que a fonte/consulta atual. Esse fato não prova uma falha do cálculo: o ledger e os inputs efetivamente aplicados conciliam. A causa específica da revisão posterior do provedor não foi demonstrada.
-Recomendação: corrigir somente esses52registros conta/dia e os respectivos controles de importação, aumentando o gasto Facebook emUSD48.92; preservar Google e todas as receitas/competências/regras. **Não aplicado; requer aprovação da proposta.**

## 2. Google — precisão original confere

-2contas,58registros conta/dia da fonte; consulta oficial atual concorda integralmente com o valor em micros já salvo na Dash.
-Mattei1/5172498094→GameZoneAd:30linhas; planilhaBRL60536.75, API/DashBRL60536.745764.
-Gamingadx-US-01/2780300411→GamingAdx:28linhas; planilhaBRL5206.82, API/DashBRL5206.794391.
-Total da planilhaBRL65743.57; API/DashBRL65743.540155 (exibição nativa65743.54). Diferença brutaBRL0.029845; diferença exibidaBRL0.03.
-Todas as58linhas de origem equivalem ao arredondamento em centavos do respectivo `cost_micros/1000000`. Nenhum dia positivo atual está ausente na fonte. A diferença mensal decorre da soma dos arredondamentos diários, não de gasto perdido.
-20datas foram convertidas pela planilha para serial com dia/mês invertidos. A interpretação do formato exibidoM/D/YYYY foi corroborada pela competência, pela sequência de datas e pela igualdade exata de conta/dia aos micros da consulta oficial. Fonte preservada, sem edição de datas.
-Recomendação: manter o Google sem alteração, preservando a precisão original. Desde novembro a interface mostra o equivalente emUSD por decisão vigente; a comparação de cobrança continua emBRL.

## Controles e preservação

-1210registros positivos conta/dia rastreados até input/conta/site/data sem erro.
-39contas com códigoG explícito conferidas contra o gestor real;1980controles gestor/site/dia e66controles mensais sem diferença em centavos. As duas contas Google preservam seus vínculos a sites sem inventar gestor externo.
-Nova coleta explícita das52contas selecionadas concluída em2026-12-17T21:13:02Z. É consulta das contas da referência, não novo inventário exaustivo de todos os ativos Meta/Google.
-APIs dos cinco gestores e owner-preview conferidas contra o snapshot; quatro vistas DOM da Conferência (Rodolfo/Geizian, desktop/mobile) aprovadas. A primeira verificação tinha expectativaBRL herdada deoutubro; somente o verificador foi corrigido para a políticaUSD vigente de novembro, mantendo a prova nativaBRL. Log anterior preservado; nova leitura passou.
-Sessão temporária de validação encerrada. Nenhuma escrita financeira, alteração de fonte, credencial, permissão, cron ou código produtivo.

## Evidências e retomada

`apps/finance-system/private/november-spend-review-1583228897514749974/`: `comparison-summary.json`, `provider-readback.json`, `provider-comparison-summary.json`, `facebook-daily-changes.json`, `google-day-comparison.json`, `manager-spend-summary.json`, `api-proof.json`, `browser-proof.json` e snapshots originais.

Checkpoint `ZEUS-FINANCE-NOVEMBER-EXPENSES-1583228897514749974`: conferência concluída; aguarda decisão sobre aplicaçãoFacebook+USD48.92, recomendaçãoGooglesemalteração. Nenhuma fase de receita iniciada.
