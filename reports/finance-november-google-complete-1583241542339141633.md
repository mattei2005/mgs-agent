# Novembro/2026 — Google Ads alinhado à planilha

Autoridade: Rodolfo `1583241542339141633`, thread `1545426987756298340`. A decisão supersede expressamente a preservação anterior da precisão API como valor aplicado, somente para este fechamento de novembro. Fonte permanece somente leitura.

## Resultado

- Google na Dash: BRL `65743.57`, exatamente o total diário da planilha.
- Antes: BRL `65743.540155`; ajuste exato +BRL `0.029845`, diferença de apresentação anterior de3centavos eliminada.
-58registros conta/dia de2contas alinhados aos centavos da fonte;60controles cobrindo o mês inteiro, incluindo2zeros comprovados.
- Facebook preservado emUSD `674318.16`, já corrigido. Receitas, outros meses, cadastro/vínculos, cotações, regras, despesas gerais e ledger de pagamentos preservados.

## Execução e proteção

Revalidados fonte integral, identidade das contas, datas e destino de cada registro. Cada valor da planilha foi comprovado como o arredondamento do `cost_micros` originalmente capturado. Não foi inventado ajuste agregado no último dia.

A aplicação alterou somente os58valores financeiros e acrescentou `closing_override`/totais de fechamento ao controle de importação. `amount`, `cost_micros`, `applied_amount` automático e timestamp API originais foram preservados. O ensaio negativo com `planSpend` confirmou58conflitos manuais e zero alteração: replay automático dos micros antigos não desfaz o fechamento autorizado. Nenhuma resposta sintética foi apresentada como API real.

Backup privado, restore materializado de381cenários com fingerprints iguais, ensaio/aplicação/replay na base isolada, hashes de código/config e admissão exclusiva aprovados antes da produção. Transação com advisory/row locks, revision guard e recoveries bloqueados:

- `recovery-googleclose-1583241542339141633`.
- `recovery-googleclose-1583241542339141633-spend`.

Workspace1841→1842; documento `media-spend-2026-11`33→34. Leitura independente confirmou60controles, valores API originais, total exato e preservaçãoFacebook. Replay do migrador: `already_applied`, zero escrita, sem duplicação. API dos5gestores e4vistasdesktop/mobile aprovadas; sessão temporária encerrada comlogout401. A interface desde novembro mostra equivalenteUSD; a paridade da fonte é validada emBRL nativo.

## Evidências e continuidade

`apps/finance-system/private/november-googleclose-1583241542339141633/`: `apply-plan.json`, `backup-receipt.json`, `stage-verify.json`, `production-apply.json`, `production-verify.json`, `independent-readback.json`, `api-proof.json`, `browser-proof.json` e `logout-proof.json`.

Backup local ignorado no Git antes da captura: `googleclose-before.dump`, SHA256 `6cf1f571b3a679e7312eca06ce7441218b91739b81348febe06025be53e9fd63`. Backup remoto `/home/zeus/mgs-finance-backups/googleclose-close-1583241542339141633/finance-before.dump`. Recuperação deve limitar-se aos58alvos e metadados deste ajuste; não restaurar banco inteiro ou apagar escritas posteriores.

Regra de novembro registrada em `docs/finance-monthly-closing-reference-sheets.md`; checkpoint `ZEUS-FINANCE-NOVEMBER-GOOGLE-1583241542339141633`. Próxima etapa autorizada por`1583241630234976407`: conferência somente leitura das receitas Rede1CAD eRede2USD, sem autorização implícita de importar/corrigir suas diferenças.
