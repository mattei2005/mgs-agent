# Planilhas de conferência do fechamento financeiro

## Finalidade e autoridade

Referências históricas usadas para conferir receitas e gastos e conciliar os respectivos meses na Dash financeira. Rodolfo confirmou os dois arquivos na thread `1545426987756298340`, mensagem `1572621994237628549`, e solicitou sua preservação documental para consultas futuras em `1572623601235009748`.

Este documento registra links e sua finalidade; não é cópia dos dados, nova auditoria, autorização de reimportação ou confirmação de valores atuais. As fontes permanecem somente leitura, salvo autorização específica. Não confundir com a planilha geral financeira `16umGPmLukDGQtCEBh2inYLnE9xcqWbHa3gJCM9HG9ak`.

## Agosto de 2026

- Link exato fornecido: https://docs.google.com/spreadsheets/d/1HoF7ihPzb0_oQIR5cZ0bsWd2b-_5jsHcKBalFi9HG7g/edit?gid=565588781
- Spreadsheet ID: `1HoF7ihPzb0_oQIR5cZ0bsWd2b-_5jsHcKBalFi9HG7g`.
- Aba inicial do link: `rede 1 SB`, gid `565588781`.
- Finalidade: planilha de conferência de receitas e gastos de agosto/2026 utilizada na conciliação da Dash; o escopo histórico incluiu as demais abas do arquivo, não apenas a aba inicial.
- Evidências: `reports/finance-adops-reconciliation-1551042463060197386.md`, `reports/finance-august-continuity-1551287899746598946.md` e `reports/finance-publish-1551358728870035530.md`.

## Setembro de 2026

- Link exato fornecido: https://docs.google.com/spreadsheets/d/1ARyzDDEpVhlED6ndmHs1RC3pUlsJNQ20yTyZ6wSJVtA/edit?gid=869925501
- Spreadsheet ID: `1ARyzDDEpVhlED6ndmHs1RC3pUlsJNQ20yTyZ6wSJVtA`.
- Aba inicial do link: `rede 2 SB`, gid `869925501`.
- Finalidade: planilha de conferência de receitas e gastos de setembro/2026 utilizada na conciliação da Dash; o escopo histórico incluiu as demais abas do arquivo, não apenas a aba inicial.
- O link histórico com gid `565588781` abre a aba `rede 1 SB` deste mesmo arquivo; não representa outra planilha.
- Evidências: `reports/finance-september-source-audit-1562562282838429729.md`, `reports/finance-september-dash-reconciliation-1562564679400951829.md` e `reports/finance-september-rede2-complete-1562603291936821379.md`.

## Outubro de 2026

- Link exato fornecido: https://docs.google.com/spreadsheets/d/11u9cPHNj2KmpMxOkLNn9Pl8MQS7ALkNQXkjijlTQWNk/edit?gid=565588781
- Spreadsheet ID: `11u9cPHNj2KmpMxOkLNn9Pl8MQS7ALkNQXkjijlTQWNk`.
- Aba inicial: `rede 1 SB`, gid `565588781`; título validado: `Ad Manager Report Rede1 e Rede2 (Oct 1, 2026 - Oct 31, 2026)`.
- Autoridade: Rodolfo1575041627167391744. Ordem: gastosFB/Google →M2 →Rede2 →Rede1. AV sem movimento confirmado explicitamente para outubro.
- Contrato/estado: `docs/finance-october-closing.md`; checkpoint `ZEUS-FINANCE-OCTOBER-CLOSING-1575041627167391744`. Referência somente leitura; decisões de agosto/setembro não se estendem automaticamente a este mês.

## Novembro de 2026

- Link exato fornecido: https://docs.google.com/spreadsheets/d/1_CujU1xmZDeBbFhM-ekesEmOkGje30lbJAzHJlv1_T4/edit?gid=869925501#gid=869925501
- Spreadsheet ID: `1_CujU1xmZDeBbFhM-ekesEmOkGje30lbJAzHJlv1_T4`; gid `869925501` = `rede 2 SB`. Título confirmado: `Ad Manager Report Rede1 e Rede2 (Nov 1, 2026 - Nov 30, 2026)`.
- Rodolfo identificou o arquivo como a planilha de conferência do mês anterior em 17/12/2026 (`1583228858847596658`), portanto novembro/2026. Em `1583228897514749974`, determinou começar pelos gastos de Facebook e Google Ads.
- Acesso liberado pelo proprietário (`1583229361333731332`) e confirmado pela SA canônica com Drive/Sheets HTTP200. Supersede o bloqueio inicial Drive404/Sheets403; nenhum login pessoal ou alteração de permissão pelo agente. Abas de gastos integralmente relidas e idênticas ao término.
- Escopo inicial: gastos Facebook/Google Ads de novembro/2026. Rodolfo ampliou depois para conferência das receitasRede1/Rede2 em`1583241630234976407`, após concluirGoogle. As correções dos gastos foram autorizadas separadamente; a fonte permanece somente leitura e a correção das receitas depende de decisão própria.
- Conferência inicial: Facebook50contas, planilha/API atualUSD674318.16 versusDashUSD674269.24; diferençaUSD48.92 em52conta/dia de32contas,29/11(+3.12) e30/11(+45.80). Google2contas/58linhas: fonteBRL65743.57, Dash/APIBRL65743.540155; diferença de exibiçãoBRL0.03 explicada por soma de arredondamentos diários.
- **Correção aprovada e concluída por Rodolfo `1583233140846104577`:** Facebook naDashUSD674318.16, igual à planilha, após+USD48.92. Workspace1839→1840/import32→33,audit10144;52alvos,50totais e1500controlesconta/data conferidos. Google preservado na precisãoAPI conforme proposta aceita. Backup/restore,ensaio,transação,recoveries,replay e API/DOM passaram; fonte,receitas,outrosmeses e pagamentos inalterados. Supersede a pendência de aplicação anterior. Relatório: `reports/finance-november-facebook-complete-1583233140846104577.md`.
- Relatório e evidências: `reports/finance-november-spend-review-1583228897514749974.md`, `apps/finance-system/private/november-spend-review-1583228897514749974/`.
- **Google também alinhado por decisão posterior `1583241542339141633`:** supersede a recomendação anterior de manter a precisãoAPI aplicada. Os58valores diários foram ajustados aos centavos da planilha; totalDashBRL65743.57, sem diferença. APIoriginal/micros permanecem imutáveis e o guard nativo impede reversão automática. Workspace1841→1842/import33→34,60controles,backup/restore,ensaio,replay/API/DOM aprovados. FacebookUSD674318.16 preservado. Relatório: `reports/finance-november-google-complete-1583241542339141633.md`.
- **Rede1/Rede2 e Cliquet aplicados sob `1583247334958043238`:** Rede1CAD1235745.90 eRede2USD92166.14 naDash, iguais àplanilha. As3parcelasCliquetGB/US de02–03/11(CAD10.39701566771505015 antes emIsliago) foram destinadas aMGS/G002; somente novembro, sem regra permanente nova.1606overlays e3destinos preservam originais;2019controles completos,backup/restore/ensaio/transação/replay eAPI/DOM aprovados. Workspace1843→1844,audit10158;gastosFacebook/Google,demaisredes/regras/pagamentos/outrosmeses preservados. Supersede a pendência anterior. Report `reports/finance-november-networks-complete-1583247334958043238.md`;checkpoint `ZEUS-FINANCE-NOVEMBER-REDE1-REDE2-1583241630234976407` concluído. Não implica fechamento bancário ou auditoriaM2/AV.
- Checkpoint: `ZEUS-FINANCE-NOVEMBER-EXPENSES-1583228897514749974`.

## Recuperação futura

Consultar o mês correto, os relatórios de conciliação e as decisões posteriores antes de comparar ou propor correção. Usar exclusivamente a Service Account corporativa pelo helper `/root/mgs-agent/scripts/mgs_google_workspace_auth.py` para leituras no Google Sheets. Preservar competências, moedas e atribuições aprovadas; uma consulta não reabre automaticamente um fechamento.
