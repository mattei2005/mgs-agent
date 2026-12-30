# Realizado por cutoff, status de sites e atualização histórica

**Supersessão de apresentação — Rodolfo1551947602562392085:** linhas diárias parciais também exibem os rateios de Despesas Gerais e Funcionários e os incluem no lucro/ROI da linha. O TOTAL REALIZADO e sua projeção continuam limitados ao corte de dados completos; dias futuros vazios ficam zerados. Não confundir os dois níveis nem usar o cutoff para esconder custos de uma linha parcial. Fonte: `reports/finance-session-rateio-dicas-1551947602562392085.md`.

## Autoridade e escopo

Autoridade: Rodolfo `1547727478011727963`, correção `1547731247793709056`, confirmação final `1547732274936553532` e instrução de encerramento `1547775936697737288`, thread `1545426987756298340`.

Esta regra vale para agosto de 2026, setembro de 2026 e as competências seguintes. Janeiro–julho permanecem meses fechados e só podem ser atualizados a partir da própria aba mensal pelo fluxo explícito descrito abaixo.

## Pagamentos

- Renderizar, imediatamente após o título, uma faixa compacta somente com `USD → BRL`, `USD/CAD` e `GBP → USD`, no padrão visual da Dashboard.
- Supersessão Rodolfo1552079131628281897: informar `Confirmado`/`Provisório` por câmbio a partir do modo/status salvos na própria competência; estados mistos permanecem individualizados. Histórico janeiro–julho continua `Fechado`. Ver `payments-monthly-indicators-and-profit-ranking.md`; não confundir confirmação de câmbio com aprovação integral do mês.
- Não mostrar inválidos em Pagamentos. Eles permanecem nos cálculos e nas áreas próprias; não apagar taxas nem valores.
- O valor devido de mês aberto usa `domain.realized.half_brl`, não o fechamento mensal que inclui obrigações futuras.
- Gestores continuam sem acesso a indicadores gerais da empresa.

## Dashboard — cards de resultado

- Correção Rodolfo `1547790708344234056`: os dois cards superiores devem mostrar 100% da empresa, nunca 50%.
- `Líquido realizado · 100%` usa `domain.realized.profit` e sua conversão BRL.
- `Estimativa do mês · 100%` usa duas vezes a projeção interna de 50%, mantendo a mesma fórmula de cutoff/despesas.
- A mudança é somente nos dois cards superiores. A linha de participação de 50% na composição e os pagamentos de Geizian continuam em 50%; não alterar sociedade, ledger ou remuneração por causa desta apresentação.

## Cutoff operacional

- Persistir uma única adição `kind=data_cutoff` por competência; não inferir pelo último valor diferente de zero.
- Agosto/2026 foi fechado em `2026-08-31`; setembro/2026 está em `2026-09-11` no readback do ciclo `1548317688051277918` e avança somente quando receita e gastos do mesmo dia passaram seus pipelines; meses futuros começam com `date=null` até a carga integral ser validada. A política inicial de 09/09 nunca pode rebaixar um cutoff diário mais novo.
- `domain.realized` inclui fatos somente até o cutoff e apropria Despesas Gerais e funcionários proporcionalmente aos dias completos.
- Dias posteriores ficam zerados na visão realizada, sem esconder nem apagar os fatos armazenados.
- A estimativa mensal projeta somente o resultado operacional acumulado até o cutoff e soma as Despesas Gerais e funcionários mensais exatamente uma vez: `operacional_acumulado / dias_completos × dias_do_mês + despesas_mensais`.
- Ranking atual usa fatos realizados e apenas a parcela apropriada das despesas do site. Mês histórico continua usando o `LUCRO:` original.

## Sites e gestores

**Participantes desde dezembro/2026 — Rodolfo1587836728855761106:** consultar `/root/mgs-agent/docs/finance-site-rateio-december-2026.md` e checkpoint `ZEUS-FINANCE-RATEIO-1587836728855761106`. A lista de nove sites vale para dezembro inteiro e próximos meses até nova instrução; supersede somente o conjunto anterior de participantes, inclusive Mavroa/Escalatepower, a partir dessa competência. Preservar novembro e anteriores, receitas/gastos, redes, cotas e regras remuneratórias. Continuidade usa o provisionamento canônico; não pré-criar futuros meses.

**Alteração autorizada do conjunto:** resolver cada nome para um único ID do catálogo live; salvar backup e plano antes/depois; ensaiar o recálculo e a continuidade do mês seguinte sem criá-lo em produção. Preferir a API existente de sites com revisão/CSRF e readback por item. O endpoint pode materializar `invalid_source` já derivado da rede; validar a equivalência exata em vez de confundir isso com troca de rede. Comparar fatos por ID único, não por ordem do array, pois atualizações de sites nativos podem reordenar blocos sem mudar valores. Conferir nominal, ledger e meses preservados separadamente dos resultados legitimamente recalculados.

Executar séries de recálculos em lotes limitados pelo tempo medido do canário, mantendo recibo durável por item; não assumir que dezenas de salvamentos cabem no timeout foreground. Antes de retomar um timeout, provar ausência de executor sobrevivente e reconciliar status/auditoria do último POST: commit sem recibo retoma por leitura, nunca por repetição cega. Encerrar somente a sessão QA própria, sem revogar sessões humanas; preparar cleanup identificável antes de trabalhos longos.

- Mostrar todos os sites em uma tabela única com coluna `Rateio das Despesas Gerais`.
- Legenda visual: `Participa` entra nos resultados e participa do rateio; `Não participa` entra nos resultados, mas não participa do rateio. Os valores internos `ATIVO/INATIVO` permanecem apenas para compatibilidade técnica e não devem aparecer como rótulos nessa interface.
- Receita e gastos de sites inativos nunca são removidos dos totais gerais.
- Desde setembro/2026: Cephyric, Escalatepower, Mavroa e Boostingecon são `MGS/G002 · Não participa`; suas receitas originais CAD permanecem intactas. Boostingecon pode receber receita orgânica residual mesmo fora de operação e usa exclusivamente `g002-d` / `us-cc-en`, conforme Rodolfo `1548317688051277918`. O recálculo inicial produziu apenas sub-centavos de USD por reaplicação do câmbio CAD, auditados como bridge, sem perda de receita original.
- Em site compartilhado, exibir somente os gestores com receita realizada no período. `SEM_COMISSAO`/G002 aparece como MGS. Para Yolokfx em setembro: MGS, Ícaro, Isliago, Joe, Kelly e Nicolas.

## Atualização de mês fechado

- O botão de owner lê novamente apenas a competência selecionada nas seis planilhas aplicáveis, via Service Account canônica e sem escrita no Google Sheets.
- Publicação cria versões históricas imutáveis e move atomicamente somente os ponteiros daquele mês; `finance_history` original permanece intacta.
- Julho deve preservar a decisão canônica posterior de SB Tech Bot `629,28 CAD`, mesmo que a fórmula live da aba use I1/GBP. O refresh aplica o overlay autorizado `1547697182948458611`, registra a correção no documento e nunca reintroduz a moeda errada.
- A fila genérica aceita apenas `account_id` numérico. Refresh histórico deve transportar `account_id=YYYYMM`, `platform=history`, `period` e `actor`; a conclusão exige `captured_at`, 5/6 documentos, booleano `changed` e correção CAD em julho.
- Falha de coleta preserva a versão anterior e retorna erro; não repetir cegamente. Cache parcial de julho sem o overlay CAD é inválido e deve ser recapturado. **Complemento1555098371448905801:** se a própria fonte já usa CAD corretamente, não recalcular/aplicar overlay financeiro; validar fórmula `Q140/H1`,629,28CAD e conversão, preservar células/hash e emitir a prova `source_already_cad` exigida pela fila. Uma falha apenas no recibo após commit requer reconciliação documento-a-documento e conclusão do recibo, não reimport cego. Execução e canário: `reports/finance-sheet-sync-mar-aug-1555098371448905801.md`.

## Validação e evidência

- Testes finais: 112/112 Node e 74/74 Python.
- Produção: 24/24 competências com faixa de câmbios; owner desktop/mobile; Nicolas sem indicadores gerais; zero erros JavaScript.
- Botão real de julho: fonte já atualizada, 6 documentos, `changed=false`, correção CAD preservada; julho devido BRL 71.984,76526680421 e saldo BRL −1.090,0485236818408.
- Setembro é provisório e pode variar com câmbio/fontes. O readback do ciclo `1548317688051277918` confirmou cutoff `11/09`, receita e gastos alinhados na mesma data, Boostingecon sem rateio, despesas futuras ausentes, fórmula de estimativa preservada e proteção contra qualquer rerun da política inicial rebaixar o cutoff.
- Artefatos: `/root/mgs-agent/work/finance-current-policy-1547732274936553532/` e `/root/mgs-agent/apps/finance-system/private/current-policy-1547732274936553532/`.
- Backup remoto: `/home/zeus/mgs-finance-backups/1547732274936553532/`.
