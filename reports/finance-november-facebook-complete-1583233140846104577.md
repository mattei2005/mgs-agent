# Novembro/2026 — Facebook corrigido conforme fechamento

Autoridade: Rodolfo `1583233140846104577`, thread `1545426987756298340`, em confirmação da proposta de corrigir apenas Facebook+USD48.92 e preservar Google. A planilha fornecida é a referência do fechamento; permanece somente leitura. Esta autorização não altera receitas, outros meses ou a precisão do Google.

## Resultado confirmado

- Antes na Dash: USD `674269.24`.
- Planilha e depois na Dash: USD `674318.16`.
- Ajuste: +USD `48.92`; diferença final da referência: USD0.00.
-52registros conta/dia,32contas,6sites:29/11+USD3.12 e30/11+USD45.80.12inputs legados e40registros nativos `account_spend` receberam apenas o delta aprovado.
-50totais por conta e1500controles conta/data conciliados com a consulta oficial completa das contas selecionadas e com o fechamento mensal. Dois controles são zeros comprovados sem input materializado; seus registros de origem foram preservados e não houve criação de despesa fictícia.

## Preservação e transação

- Workspace1839→1840; `media-spend-2026-11`32→33. Atualização atômica dos valores financeiros e dos52registros correspondentes da importação. Audit10144, ação `NOVEMBER_FACEBOOK_SPEND_RECONCILED`.
- Proveniência de fechamento adicionada separadamente, preservando o `queried_at` e os metadados da captura anterior; a nova consulta não foi rotulada como inventário global exaustivo.
- Recoveries bloqueados: `recovery-fbclose-1583233140846104577` e `recovery-fbclose-1583233140846104577-spend`.
- Admissão exclusiva, locks legados, advisory lock, row locks e revision guards; `planSpend` implantado validou mapping, valores anteriores e conflito manual antes da construção do delta.
- Receitas gross/net/invalid/tax, Google, regras e cotações, cadastros/vínculos, despesas gerais, outros cenários e ledger de pagamentos preservados. Lucros/remunerações recalculados pelas regras existentes; nenhum pagamento executado.
- Google conserva BRL `65743.540155`; a diferença de exibiçãoBRL0.03 para a soma diária arredondada da planilha é conhecida e não foi ajustada, conforme a proposta aceita.
- Readback independente de todas as contas/datas e dos50totais; replay retornou `already_applied` com zero writes e mesma revisão. Fonte FB/Google relida integralmente sem alterações.
- APIs dos cinco gestores e owner-preview conferidas; quatro vistas desktop/mobile da Conferência(Rodolfo/Geizian) aprovadas, exibindo FacebookUSD674318.16. Sessão técnica encerrada e logout401 confirmado.

## Backup e ensaio

Backup protegido ignorado no Git antes da captura: `apps/finance-system/private/november-fbclose-1583233140846104577/fbclose-before.dump`; cópia remota `/home/zeus/mgs-finance-backups/fbclose-close-1583233140846104577/finance-before.dump`. SHA256 `fe49ef8b604bda963ecd840a9f68e68183f9666c916c26a01ed503b47db769f2`,291892002bytes.

Restore real em `mgs_finance_fbclose_1583233140846104577`,379cenários com fingerprints iguais. Código/configuração e Node da área isolada conferidos por hash. Ensaio, aplicação e verificação idempotente na base restaurada passaram antes da produção. A primeira tentativa de ensaio revelou configuraçãoJSON ausente na cópia; a closure foi suplementada e conferida antes de qualquer escrita produtiva. Nenhuma mudança de permissões/código em produção foi usada para contornar o teste.

Rollback deve reverter somente os52alvos e seus registros de importação a partir dos recoveries, com nova admissão e revision guard; não restaurar o banco inteiro nem sobrescrever escritas posteriores. Backups e base restaurada retidos; nenhuma exclusão.

## Continuidade

Evidências: `apps/finance-system/private/november-fbclose-1583233140846104577/`, em especial `apply-plan.json`, `backup-receipt.json`, `stage-verify.json`, `production-apply.json`, `production-verify.json`, `independent-readback.json`, `audit-readback.json`, `api-proof.json` e `browser-proof.json`.

Fonte canônica: `docs/finance-monthly-closing-reference-sheets.md`. Checkpoint `ZEUS-FINANCE-NOVEMBER-EXPENSES-1583228897514749974`: etapa de gastos concluída, sem pendência de aplicaçãoFacebook. Receitas de novembro não foram auditadas nem alteradas nesta etapa. Não criar cron de fechamento nem propagar a decisão a outras competências.
