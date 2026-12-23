# SMS Funnel — correção da janela parcial e conciliação exata

Pedido: Rodolfo `1585131194373251173`, thread `1545426987756298340`, com captura mostrando saldoR$16959.36. Supersede os residuais e o consumo intradiário incorretos do relatório `finance-sms-reconcile-1584995970280853504.md`; não altera recargas ou consumo financeiro.

## Causa comprovada

A consulta `/daily-sents?startDate=today` retorna uma janela móvel de hoje−7 até hoje. A rotina da auditoria tomou indevidamente o primeiro valor como consumo de hoje. Como são oito buckets, o primeiro e o último têm o mesmo nome de dia da semana; validar somente os labels não prova a data absoluta.

- Na captura anterior, o valor7938 atribuído a22/12 era o bucket15/12, já incluído no histórico. Isso inflou a comparação e produziu a falsa diferençaR$382.96.
- Diagnóstico novo: pedido23/12 retornou `[7716,7280,6813,7579,8353,6700,6739,29]`, idêntico à janela16–23/12. Pedido22/12 retornou `[6739,29,0,0,0,0,0,0]`. O bucket correto parcial23/12 é índice1 ancorado em22/12, corroborado pelo índice7 da janela móvel.
- A função produtiva `fetch_dashboard_day` rejeita dia corrente. Logo, a falha estava no wrapper de auditoria intradiária, não na importação diária de dias fechados. Novembro e os demais dias fechados previamente conferidos permanecem válidos.

## Nova captura reconciliada

22/12/2026 22:08:48Eastern =23/12/2026 00:08:48Brasil. Leituras wallet-before/after iguais, série parcial corroborada por duas janelas de datas absolutas.

- Recargas pagas: R$280950.00,21registros únicos/20positivos +500créditos gratuitos.
- Crédito equivalente: R$280920.00 =recargas +R$40grátis −R$70de diferença das duas compras antigas aR$0.15/crédito.
-217dias completos até22/12:3299483SMS/R$263958.64.
-23/12 parcial:35SMS/R$2.80; contém envios ainda em processamento/reservados no snapshot.
-Total contado:3299518SMS/R$263961.44.
-Saldo disponível esperado/real: R$16958.56.
-Reservado: R$0.48.
-Saldo geral esperado/real: R$16959.04.
-Diferença não explicada após separar reservas: **R$0.00**.

O primeiro teste exigiu que o saldo geral fosse igual ao disponível teórico e falhouR$0.48. A fonte provou exatamenteR$0.48em reservas e disponívelR$16958.56; o teste final preserva ambas as igualdades sem tolerância: crédito equivalente−uso contado=disponível; disponível+reservado=saldo geral.

A imagem enviada mostraR$16959.36 eR$0.16reservados; a consulta posterior mostraR$16959.04. São capturas diferentes, comR$0.32de diferença no saldo geral. Não misturar o saldo da imagem com consumo de outra captura nem substituir o seu valor literal.

## Escopo e recuperação

- Somente leitura de fontes externas e cálculo independente. Nenhum lançamento, percentual, recarga, pagamento, comissão, dado de consumo ou arquivo produtivo foi alterado. Nenhum deploy/restart.
- O extrato recente já havia retornado200 em `1585093999365198047`; filtro de migração voltou a503 nesta análise. Não se afirma paginação integral do extrato nem causa de ajustes de carteira. A ponte atual fecha com fontes completas de recargas, dias fechados e parcial corretamente ancorado, preço, concessão conhecida e saldo/reservas.
- Procedimento corrigido por supersessão explícita na skill `mgs-finance-dashboard/references/prepaid-direct-cost-reclassification.md`. Testes sobre capturas reais rejeitam o bucket inicial errado, corroboram os dois cortes absolutos e verificam disponível/saldo geral sem diferença.
- Relatório anterior marcado supersedido; checkpoint da conciliação atualizado. Zeus deve informar claramente que a antiga diferença não era crédito extra comprovado: foi erro de corte da própria auditoria.

Evidências: `apps/finance-system/private/sms-reconcile-correction-1585131194373251173/`, incluindo `window-diagnostic.json`, `corrected-snapshots.json`, `corrected-result.json`, histórico fechado e recargas sanitizadas. Não anexar dados sem solicitação.
