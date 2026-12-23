# Geizian — anulação de abatimento duplicado de setembro

Autoridade: Rodolfo `1585162436179136556` confirmou explicitamente a anulação proposta na thread1545426987756298340, após esclarecer em1585162219216314439 que a tabela correspondia à quitação integral até outubro e que não houve novo pagamento. Diagnóstico original1585161141271928912.

## Causa

Quitação contábil consolidada original `84ca409f-e4da-4c64-a1fb-7dfab3993930`, outubro2026, audit8261, incluíaR$49598.65do saldo de setembro. Nota atualaudit8358 e tabela originais continuavam corretas para essa quitação.

Novo registro `210ad34d-2a15-4ca1-a674-977cb80c602d`, referência setembro, effective_date26/10, descriçãoPagamento, direction−1, adjustmentR$49598.65, foi criado pela contaRodolfonoaudit10542 em22/12 23:56Eastern. Zerou setembro novamente e removeu o carry da quitação original, gerando crédito−R$49598.65emoutubro e nos meses seguintes. A origem foi reconciliada pelo audit; não se tratava de câmbio, recálculo de lucro ou divergência da tabela.

## Execução

- Anulado somente `210ad34d-2a15-4ca1-a674-977cb80c602d`, pelo endpoint canônico `/api/finance/ledger/:id/delete`, owner autenticado/MFA, CSRF, competência/beneficiário exatos, confirmed=true e versão/fingerprint real.
- Soft-delete auditável: linha original/valor/data/descrição preservados, somente voided_at e voided_by alterados. Audit10565 `LEDGER_ENTRY_DELETED`. Nenhuma exclusão física e nenhum pagamento/transferência ou crédito novo.
- Outubro: saldoR$0.00, statusConferido. Novembro: saldo anteriorR$0.00; devido próprio preservadoR$282611.43. Saldo subsequente de dezembro perde a compensação indevida; correção de carryR$49598.65, sem mudança do resultado do mês.
- Setembro volta a mostrar o saldo históricoR$49598.65que foi levado para outubro; isso não significa dívida após a quitação consolidada. A posição acumulada atéoutubro ézero.

## Preservação e testes

- Backup localbefore.json e remoto `/home/zeus/mgs-finance-backups/gam-email/geizian-duplicate-1585162436179136556.json`, bytes/hashes iguais.
- Ensaio PGlite isolado: confirmação ausente, competência divergente e versão vencida rejeitadas; transação rollback provada; aplicação exata; replay rejeitado sem segunda mutação; demais linhas preservadas; leitura vialedgerSummary validou setembro/outubro/novembro/dezembro.
- Produção:396cenários, todo o ledger exceto2campos do registro autorizado, quitação original, notas e tabela preservados. Nenhum dado de receita/despesa, lucro, câmbio ou remuneração alterado. API e SQL concordam.
- Browser8vistas: owner/préviaGeizian outubro desktop/mobile comsaldozero eConferido; ownernovembrocarryzero; setembrosemduplicadoativo. Zero errosJS/writes deQA. Logout temporário e cookie original401 verificados.
- Nenhum deploy/restart/permissão/credencial alterados. Qualquer reversão futura exige nova autorização e preservação do histórico; nunca restaurar banco inteiro.

Evidências: `apps/finance-system/private/geizian-duplicate-1585162436179136556/` (`backup-proof`, `stage-proof`, `authorized-payload`, `mutation-response`, `after`, `audit`, `verified`, `browser-proof`, `logout-proof`). Procedimento de prevenção salvo/conferido em `mgs-finance-dashboard/references/payments-approvals-nicolas-pilot.md`.
