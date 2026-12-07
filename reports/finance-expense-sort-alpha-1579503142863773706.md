# Despesas Gerais — padrão e desempate alfabético

## Autoridade e estado

- Rodolfo Mattei (`344196393512075265`), thread `1545426987756298340`.
- `1579503142863773706`: manter a coluna clicada como prioridade e ordenar Despesa Tipo alfabeticamente nos empates.
- `1579503238686842881`: deixar Data da cobrança como primeira ordenação padrão e Despesa Tipo como segunda.
- Ambas as mensagens e a identidade conferidas pela API do Discord.
- Publicado e validado em https://dash.mgsdigitalcorp.com. Release `expense-sort-alpha-1579503142863773706`, `committed`, cutover de 45.596 segundos.

## Comportamento entregue

1. Ao abrir a aba, recarregar ou trocar o mês: **Data da cobrança crescente → Despesa Tipo A–Z**.
2. Ao escolher outra coluna: seu valor e direção permanecem prioritários; os empates são resolvidos pelo nome da despesa de A–Z, inclusive quando a coluna principal está decrescente.
3. Clicar no próprio nome ainda permite A–Z/Z–A como ordenação principal.
4. Datas ausentes continuam no final, agora também em ordem alfabética. Múltiplas cobranças mantêm o critério da primeira data cronológica conhecida, preservando todas as datas/componentes exibidos.
5. Totais históricos continuam fixos no rodapé; filtros, editor, IDs, quadro pré-pago e valores permanecem inalterados.
6. A ordenação padrão é aplicada diretamente na função de apresentação, inclusive durante a troca de competência com `switching=true`; não depende de clique simulado que seria bloqueado pelo guard.

Este pedido supersede exclusivamente o padrão visual inicial sem ordenação descrito em `reports/finance-expense-sort-1579488095294853160.md`. A ordem original dos registros armazenados e os cálculos permanecem intactos.

## Artefatos e proteção

- Alterado somente `public/app.js`, local e remoto, mais `tests/expense-sort.test.mjs` local: três destinos. CSS, backend, API, permissões e credenciais inalterados.
- Evidências: `apps/finance-system/private/expense-sort-alpha-1579503142863773706/`.
- Preparação source-only: allowlist de 408 arquivos e hashes; fixtures históricas em suplemento limitado, sem cópia recursiva de private.
- Controlador canônico, admissão exclusiva, locks, backups exatos, journal, fences e readback. Backup de código: `private/releases/expense-sort-alpha-1579503142863773706/`.
- Dump PostgreSQL custom privado, catálogo verificado e cópia local idêntica: SHA-256 `3fd293b228f010490cc18b6f6674809f1e958ffa5992f119f953bc1873a936b8`. Sem restauração materializada nem novo banco auxiliar remoto.
- Fingerprints sob os locks: 354 cenários/revisões/resultados/overrides/additions, ledger e 40 históricos iguais antes/depois. Zero escrita financeira.
- Somente serviço financeiro reiniciado. Serviço, socket e PostgreSQL remotos confirmados ativos; nenhum gateway/configuração global alterado.

## Aceitação

- Gates completos do candidato final: Node **332/332 PASS**, Python **261 PASS**, zero skips. Durações: 510.854373 s e 837.128072 s. Dependências: zero vulnerabilidades.
- Stage real em PGlite memory://: 15 views nativas agosto–dezembro × 1440/1280/390 px; preservação dos fingerprints.
- Stage autenticado sobre APIs reais, com assets candidatos: matriz integral sem escrita financeira.
- Produção: 15 views nativas, 21 históricas janeiro–julho, **432 verificações de clique/ordenação** nos dois sentidos; padrão por cobrança/nome conferido na entrada e no reload de todas as views.
- Troca real pelo seletor de novembro para dezembro conferida nas três larguras, depois de selecionar manualmente outra coluna. O padrão é restabelecido corretamente.
- Testes focados cobrem desempate A–Z com coluna principal ascendente/descendente, nomes acentuados, datas ausentes e seleção do próprio nome.
- Busca, abertura/cancelamento do editor, preservação dos IDs/conteúdo, quadro pré-pago e totais históricos conferidos.
- 12 verificações desktop/mobile de Geizian e cinco gestores, preservando limites administrativos. Zero erro JS; browsers somente GET.
- Login/MFA/logout normais do owner em sessão temporária. Reapresentação do cookie original depois do logout retorna 401; credenciais e MFA não alterados.
- Hashes local/remoto/HTTPS coincidem com candidato; três destinos relidos no encerramento. Captura produtiva confirma Google AI Studio+ Workspace antes de Runcloud em 01/11.

## Recuperação de validação

A primeira chamada de `check` recusou `release_identity`, antes de qualquer escrita: o helper do manifesto foi executado como `../manifest.py`, fazendo `Path(__file__).parent.name` resultar em `..`. Corrigido exclusivamente o caminho absoluto do helper e o release ID interno; hashes before/after preservados. `check` e `publish` repetidos com sucesso. Nenhum gate foi relaxado, nenhum arquivo candidato mudou após os gates e nenhuma escrita parcial ocorreu nessa recusa.

## Continuidade

- Checkpoint `ZEUS-FINANCE-SORT-ALPHA-1579503142863773706`.
- Inventário `zeus-finance-sort-1579503142863773706`; audit actions `finance_expense_sort_inventory` e `finance_expense_sort_receipt`.
- Skill `mgs-finance-dashboard`, `references/current-security-performance-and-dr.md`: supersessão do padrão visual, desempate sempre ascendente, inicialização durante mudança de mês e resolução absoluta do helper. Auditoria: 41 Markdown, PASS.
- REPORT-INFRA `1579513588542869667` confirmado por GET do ID exato no canal `1498132022634483894`: content vazio, um embed, campos corretos, zero mentions. Recibo `report-infra-readback.json`; conclusão inventariada em `closure-receipt.json`. Checkpoint concluído e validação institucional PASS.
- Gates consumidos, sem executor/cron pendente. Artefatos e backups preservados; nenhuma exclusão autorizada ou executada.
