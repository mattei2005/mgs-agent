# Diagnóstico de etiqueta Fechado e residual de pagamento USD

Pedidos Rodolfo1585163860493602846 e1585164334856802428, thread1545426987756298340. Somente diagnóstico e documentação; nenhuma alteração em status/lock de cenário, label de produção, valor ou natureza de pagamento nestes dois pedidos.

## Meses fechados

Rodolfo declarou agosto–novembro2026 encerrados financeiramente. Fonte canônica registrada em `docs/finance-owner-closed-months-2026.md`. O código de `history.mjs` gera `· Fechado` estaticamente parajaneiro–julho, enquanto `periods.mjs` gera só nome/ano paraagosto em diante. `/api/periods` une catálogos sem aprovação financeira ou state na etiqueta.

Leitura produtiva agosto–novembro: todosstate draft, comcutoffs finais dos respectivos meses; dezembrodraft até21/12. A declaração financeira do owner não foi convertida em status/bloqueio técnico. Não inferir autorização de escrita/lock a partir da pergunta; alinhar mudança do status e seu efeito de edição antes de implementar. Fechamento financeiro não é quitação automática de beneficiários.

## Isliago novembro — origem exata de <USD0.01/Parcial

Fonte: `ledger(db,'2026-11','personnel|151',owner)` e item`c817cd43-ad6f-4635-be18-7dae65393064`, criado23/12/2026 05:16:30UTC. DescriçãoPagamentoHusky, natureza adjustment/direction−1, amount1562990centavos.

- Devido nativoBRL15629.93; saldo anterior0.
- Cotação confirmada5.610924.
- DevidoUSD exato2785.624970147519374705485228, exibido2785.62.
-2785.62×5.610924=BRL15629.90211288; convertido/arredondado paraBRL15629.90.
-ResidualBRL0.03, equivalenteUSD0.005346712947813942944156791288; por isso<USD0.01/Parcial.
- Natureza foiDesconto, nãoPagamento. Mesmo saldozerado sem paymentnão é prova de quitação e pode aparecerSem valor a pagar. Não mudar automaticamente valor/natureza, ignorar3centavos por tolerância ou criar lançamento compensatório.

Se Rodolfo confirmar quitação integral e autorizarcorreção, usar o saldo nativo exato e natureza payment comCAS no registroexistente; preservar remuneração/FX/resultado de novembro. A pergunta atual não autoriza essa escrita.

Evidência detalhada no scratch da sessão `isliago-rounding-1585164334856802428.json`; números e ID necessários preservados neste relatório. Aprendizado salvo na referência de pagamentos da skillfinanceira. O pedido anterior de anulaçãoGeizian é separado e já está concluído em `reports/finance-geizian-duplicate-1585162436179136556.md`.
