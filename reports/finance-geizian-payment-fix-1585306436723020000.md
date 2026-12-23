# Geizian novembro/2026 — correção dos dois registros existentes

Pedido Rodolfo1585297939842990120; proposta exata1585298479360774145; confirmação crítica1585306436723020000, thread1545426987756298340.

## Resultado
- Husky `f60066f3-8c79-4ecd-abc6-84564327b5aa`: natureza adjustment → payment; R$245.083,13 preservados.
- Pagamento em real direto `0dc74030-583f-4d8b-826a-ee9308dff3a0`: adjustment → payment; R$36.978,09 → R$36.978,10.
- Saldo novembro nativo0; tela US$0,00 e Conferido. Carry dezembro passou de1centavo a0; devido e movimentos de dezembro preservados.
- Datas e descrições originais preservadas. Nenhuma linha ou nota criada, nenhuma transferência bancária. Lucro, remuneração e câmbio não alterados.

## Validação
- Backup exato local/remoto, hash igual; PGlite isolado com guards de confirmação/escopo/versão, rollback, replay rejeitado e zero novas linhas.
- Duas edições pelos endpoints existentes com owner/MFA/CSRF/CAS; recibos salvos por operação e readback após cada escrita. Audits10637 e10638.
-398cenários preservados por fingerprint; demais registros do ledger, notas e histórico idênticos. Apenas kind dos dois IDs e amount_cents do segundo foram alterados.
- Browser produtivo sem interceptação de assets: um beneficiário, dois registros × desktop/mobile = quatro verificações de linha; saldozero/Conferido, naturezaPagamento, sem overflow/erroJS/POSTfinanceiro. Nenhum teste interpretado como segundo beneficiário.
- Logout e replay401 da sessão temporária comprovados. Sem deploy, restart ou tolerância monetária.

## Evidências e rollback
`apps/finance-system/private/geizian-payment-fix-1585306436723020000/`: before.json, backup-proof.json, stage-proof.json, mutation-receipts.jsonl, final-ledger.json, dec-geizian.json, after.json, verified.json, browser-proof.json, logout-proof.json.
Backup remoto: `/home/zeus/mgs-finance-backups/gam-email/geizian-payment-fix-1585306436723020000.json`.
Reversão eventual exige nova autorização financeira e CAS dos mesmos IDs; não restaurar o banco inteiro. Procedimento reutilizado da referência de pagamentos existente, sem mudança de skill.
