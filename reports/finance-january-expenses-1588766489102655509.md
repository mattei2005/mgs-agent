# Despesas Gerais de janeiro alinhadas a dezembro

## Autoridade e escopo
- Rodolfo1588766148336291931: igualar janeiro2027 a dezembro2026, incluindo cobranças e sem marcar como conferido.
- Confirmação1588766489102655509: excluir o ajuste histórico SMS Funnel de R$70; acordo apresentado: mesmos dias de cobrança no mês de janeiro.
- Thread1545426987756298340. Sem pagamento, alteração de billing externo, exclusão física ou modificação de código produtivo.

## Aplicação e prova
- Fonte workspace-2026-12, revisão1178; destino workspace-2027-01, revisão1→2.
- 30 despesas gerais não arquivadas alinhadas por ID: moeda/valor, componentes de cobrança, descrição, status A conferir e checked_on=null. Modificações incluem metadados; não significa que 30 valores monetários eram diferentes.
- 18 componentes com data transportados do mesmo dia de dezembro para janeiro; componentes zero sem data permanecem sem data. Multiplicidade de Honcho preservada.
- Ajuste histórico SMS ID79f9b7ef-7fc3-4907-a244-1a98333788a8 permanece zerado e intocado em janeiro, sem nova cobrança. O cadastro não foi apagado.
- Wire Fee US$80 está sem data também na fonte; valor copiado, data não inventada.
- Totais originais após aplicação: USD2241.25 e BRL50; 31 linhas não arquivadas, todas A conferir e sem data de conferência, incluindo a linha SMS zerada.
- 30 eventos EXPENSE_UPDATED, IDs11015–11044; transação única, bloqueio de fonte/destino, verificação de revisões, cálculo validado e readback independente após commit.
- Planejamento repetido sobre o resultado gerou zero mudanças: não reaplicar a escrita.
- Dezembro/demais cenários, ledger, história, definições não-company, fatos brutos e overrides de câmbio preservados. Efeitos calculados das despesas de janeiro são derivados normais do motor, não novas definições de remuneração.
- API autenticada /api/workspace?period=2027-01 validou os 30 alvos, as 18 datas, as 31 revisões pendentes, totais e exclusão do ajuste. Sessão técnica encerrada e replay do cookie original retornou401. Não foi alegada inspeção visual/browser.

## Evidências e rollback
- Pasta: apps/finance-system/private/january-expenses-1588766489102655509/.
- baseline.json, apply.mjs, receipt.json, api-readback.json, logout-readback.json.
- Backup remoto exato, comprimido e validado por descompressão: /home/mgsfinance/releases/pg-auth-1545934831664242748/private/january-expenses-1588766489102655509-before.json.gz.
- Snapshot contém fonte/destino e fingerprints; restauração futura exige revisão/concorrência e auditoria, sem sobrescrever edições posteriores.
- Checkpoint ZEUS-FINANCE-JAN-EXPENSES-1588766489102655509.
- Procedimento reutilizável incorporado à skill mgs-finance-dashboard, references/billing-origin-meta-id-and-brand.md, Monthly expense comparison and correction.
- Inventário/audit e REPORT-INFRA têm recibos próprios na pasta da operação; ausência de recibo não comprova entrega.
