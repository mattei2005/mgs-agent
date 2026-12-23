# Ajuste único de tarifa SMS e conferência de pessoal

Autoridades de Rodolfo, thread1545426987756298340:
- `1585153111952199814`: verificar reconhecimento dosR$70; se ausente lançar em dezembro, pois novembro já foi fechado; linha em Despesas Gerais.
- `1585153694050287646`: novembro2026, marcar todos da imagem de pessoal como Conferido e data22/12. A imagem identifica10ativos, não Despesas Gerais ou os2inativos ocultos.

## Auditoria anterior ao lançamento

- Histórico ativo de junho resolvido por `historyDocument`/master-history-source: `AFQ94` contém consumo SMS deR$3499.36, correspondente à base0.08; `L120` é pagamento/recarga não rateada, `O120`R$4500. Não são a diferença de tarifa.
- O únicoR$70 encontrado nas células históricas de junho era `O132`, rótulo `conta simples`: tarifa bancária distinta, não SMS.
- Ausência de linha/ajuste específico de tarifaSMS nas competências ativas agosto–dezembro e nos audits consultados. Nenhuma despesa salva com amount70 nessas competências. O custo adicional dos dois pacotes antigos não havia sido reconhecido como esse ajuste.
- Compras reais já verificadas no fornecedor:17/06, duas de500créditos porR$75cada; diferença totalR$70 em relação à base de consumo0.08. Fonte histórica sanitizada preservada em auditoria precedente.

## Dezembro — execução

- Nova linha em **Despesas Gerais**: `SMS Funnel — ajuste histórico de tarifa (junho/2026)`.
- ID `79f9b7ef-7fc3-4907-a244-1a98333788a8`, débitoBRL70, Conferido, reconhecimento/conferência22/12/2026. A data de reconhecimento em dezembro não altera a data das compras antigas.
- Componente único `sms-tariff-jun2026-1585153111952199814`; sem nova recarga, mensagem ou pagamento. API autenticada com CSRF/revision guard; revisão840→841, audit10533.
- Ensaio real e readback: demais additions/overrides preservados; consumoSMS direto, receita, mídia e impostos preservados. O próximo mês recebe somente templatezerado da linha datada, sem repetir o custo.
- Aplica-se a regra já existente de Despesas Gerais: custo empresarial bruto aumentaR$70; remuneração automática corrente diminuiR$1.81 no total; lucro final diminuiR$68.19 nesse snapshot. Joe−R$0.32, Nicolas−R$0.53, Isliago−R$0.54, Kellygestor−R$0.42. Não houve lançamento individual arbitrário ou alteração da quantidade/custo diretoSMS atribuído a gestores.

## Novembro — conferência sem mudança financeira

-10ativos da imagem ficaram Conferido em22/12/2026.5já estavam corretos; só5pendentes foram alterados: Nicolas, Kellygestor, Samuel, Raquel e Kellycriativos.
-Revisão1992→1997; audits10534–10538. Gustavo/Rafael inativos preservados.
-Caixa, folha, fatos, resultado realizado, FX e demais definições financeiras iguais ao backup. Não houve pagamento/quitacao no ledger.
-**Decisão de fechamento de negócio:** Rodolfo declarou novembro2026 já fechado. Preservar seus valores; este pedido autoriza somente conferência administrativa. Isso não afirma execução do lock técnico do cenário (nenhum lock de competência foi solicitado ou aplicado).

## Validação e evidências

- Backups exatos dos cenários antes da escrita, ensaio somente em memória com engine canônico; teste de configuração do próximo mês sem custo repetido.
-394outroscenários, histórico imutável e ledger preservados por hashes antes/depois. Nenhum deploy/restart/código produtivo alterado.
-API e SQL conferidos; browser desktop1440/mobile390 passou em Despesas Gerais dezembro e Pessoal novembro,10/10confirmados, sem overflow/erroJS e zero POST durante o QA. Sessão temporária revogada e cookie original401.
-Primeira preparação falhou antes de qualquer escrita por assinatura incorreta do helper de admissão; corrigido para `lease(root, exclusive=False, timeout=...)`. Primeiro ensaio tratou ausência de contador de erros como erro; alinhado ao contrato do engine (`counts.error || 0`), mantendo testes de preservação exata. Recuperações completas sem mudanças produtivas de código.

Evidência: `apps/finance-system/private/sms-tariff-cost-1585153111952199814/`, incluindo history-check, before/after, stage-proof, applied-verified, audits, economic-effect, browser e logout. Fonte reversível: payload/valor original e revisão; não restaurar banco inteiro sobre operações posteriores.

Procedimento reutilizável salvo e conferido em `mgs-finance-dashboard/references/prepaid-direct-cost-reclassification.md`.
