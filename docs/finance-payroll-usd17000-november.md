# Remuneração — faixa fixa de US$17.000 desde novembro/2026

## Autoridade e regra ativa

Rodolfo Mattei344196393512075265, thread1545426987756298340: pedido1576972965487181897; entendimento confirmado em1576973053722763307; aplicação autorizada em1576973117417586710. Mensagens originais e identidade lidas viaDiscord.

- Desde2026-11 inclusive, o resultado líquido mensal real atribuído a cada gestor é comparado emUSD: abaixo de17000 aplica7%; a partir de17000 inclusive aplica10% sobre o resultado inteiro, não apenas o excedente.
- A faixa é nominal fixa emUSD, independente doUSD/BRL e da moeda de exibição. Não converter o antigo patamarBRL100000 para decidir a faixa nova.
- Preservar piso mensalBRL3000 para gestor ativo, maior entre piso e comissão, nunca piso somado à comissão. A remuneração continua arredondada half-up a centavosBRL antes da conversão USD; esta mudança não redefine armazenamento, piso ou arredondamento.
- Inativo/arquivado permanece zero; salários fixos, KellyCriativos versus KellyGestor, fontes, rateios e pagamentos permanecem separados e inalterados.
- Agosto–outubro2026 preservam a regra anterior deBRL100000 inclusive para10%, abaixo7% com pisoBRL3000. Janeiro–julho e o histórico imutável permanecem intocados. A exceção específicaJoe/outubro autorizada em1575202919324844063 permanece válida.
- Competências futuras usam a regra pelo próprio período no cálculo; não copiar resultados ou pagamentos, nem herdar a exceção deJoe.
- A decisão supersede a manutenção irrestrita das metasBRL em1576254770933538957 somente quanto ao patamar de10% desde novembro. A decisão anterior permanece histórica e o pisoBRL é preservado. Supersede a vigência aberta do patamarBRL100000 em1546380179654451281 apenas desde2026-11, não sua validade anterior.

## Execução e aceitação

Checkpoint: `ZEUS-FINANCE-USD17K-1576973117417586710`. Pacote: `apps/finance-system/private/usd17k-1576973117417586710/`.

Publicado/aplicado e validado: release`usd17k-1576973117417586710`committed; novembro1173→1174, audit8484;588testes completos,48vistas públicas+10conferênciasPagamentos,sessionlogout401,11destinos porhash. Comosresultados atuais, a mudança não alterou valoresdevidos; todos continuavam nasmesmasfaixas. Ledger, fontes, histórico eoutrascompetências preservados. Relatório:`reports/finance-usd17k-1576973117417586710.md`; REPORT-INFRA1576985231876030617 lido de volta e checkpoint concluído.

Aceitação: fronteiras16999.99/17000/17000.01 com câmbios distintos, meses anterior/atual/futuro, zero/negativo/piso/atividade, mesma regra noengine e cartões, texto de faixa fixaUSD sem confundir piso equivalente; testes completosNode/Python, backup/hash, ensaio transacional idempotente, publicação coordenada, readback dos cinco gestores/Pagamentos, ausência de alterações de receitas/gastos/fontes/histórico/ledger e registro da política.
