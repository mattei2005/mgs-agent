# Fonte financeira SHEIN — investimento SB já ajustado

## Quando usar

Use para gerar, corrigir ou validar relatórios financeiros SHEIN, tanto agendados quanto avulsos, e para investigar diferenças entre o relatório e a dashboard Smart Bidding. Consulte a regra e sua vigência em `SHEIN-US-DIRECT.json#/reporting/on_demand_default_layout/financial_source_standard`; autoridade, IDs e estado do rollout pertencem ao contrato/audit, não a esta receita.

## Contagem pontual de ativas com ROI negativo

1. Autentique pedido e origem. Resolva o universo autorizado no catálogo de contas da operação, não no índice de threads ou no cron. Aplique `mgs-ares-asset-scope.py check-account <ID> --json` a cada conta e `mgs-domain-scope.py check --agent ares <host> --json` a cada host dos publishers. Confirme identidade, moeda e fuso por `graph_batch_get` com a identidade corporativa da operação; derive a data civil atual por conta, agrupando apenas datas e moedas coincidentes.
2. Após o preflight, pagine `act_<id>/campaigns` (`id,account_id,status,effective_status`) e `act_<id>/insights` no nível campanha para o dia (`campaign_id,account_id,spend,impressions,date_start,date_stop`). Em paralelo, use `ares-smartbidding-common.api_request` para `POST /report/performance_per_campaigns` (consulta read-only) com datas, moeda e lista dos publishers exatos. Persista os retornos sanitizados e seus horários. Confira sucesso por conta e por resposta de batch, siga cada cursor e reconcilie individualmente fontes ou publishers materiais ausentes antes de concluir cobertura. Filtre `DATE` pela data civil pedida mesmo em consultas de um único dia: a API pode trazer também a data adjacente. Não use o retorno SB para determinar a cobertura Meta.
3. Parta dos IDs Meta `status=ACTIVE` e preserve `effective_status`. No total de campanhas rodando, exija `effective_status=ACTIVE` e Insights com gasto ou impressões positivos no dia. Cruze conta, ID de campanha, data e publisher/domínio esperados. Use `scoped_evidence`, `sum_metric` e `roi` de `shein_financial_source.py`: some `NET_REVENUE` e `INVESTIMENT` por campanha antes de dividir e classifique pelo sinal exato, antes de arredondar. Use gasto Meta só para confirmar entrega, não como denominador. Uma linha SB sem entrega Meta não prova veiculação no dia; mantenha-a no total de habilitadas quando houver ROI válido.
4. Valide contas previstas versus lidas, IDs únicos e a partição **negativo / não negativo / n/d** nos grupos com e sem entrega confirmada. A soma dos negativos dos dois grupos deve fechar com o total de habilitadas com ROI negativo. Se faltarem dados financeiros entre as que entregaram, diga quantas ficaram sem ROI determinado; não as inclua como negativas nem não negativas. Informe data parcial, fuso, cortes Meta/SB e atraso SB confirmado, quando material. Entregue a contagem na origem, sem coleta DOM/RPS, histórico, renderer integral ou publicação nas threads das contas quando não solicitados.

## Procedimento de relatório financeiro integral

### 1. Resolver escopo, janela e semântica

- Resolva a origem no binding canônico e valide conta, domínio e autoridade. Para um pedido avulso em thread de conta, mantenha essa conta; não escolha uma amostra de outro gestor ou do lote de QA.
- Faça GET Meta de identidade/moeda/fuso antes das fontes financeiras e derive a data civil live. Registre separadamente a data financeira selecionada na SB e os horários reais de coleta; igualdade do texto `DATE` não demonstra igualdade de intervalos horários.
- Resolva a vigência da política pelo snapshot financeiro. Preserve replays anteriores; não reinterprete relatórios antigos pela regra nova nem apresente dados de QA como uma atualização recém-coletada.
- Confira o estado do produtor recorrente sem modificá-lo. Um avulso autorizado pode ser entregue com a recorrência suspensa; corrigir o código ou publicar essa amostra não reativa a agenda.

### 2. Coletar fontes homogêneas

- Use `Runner.collect_account()` e a fonte SB autorizada. A seleção financeira inclui atividade no dia SB mesmo sem entrega no dia Meta; não perca gastos próximos da virada por selecionar somente campanhas com Insights positivos na data Meta.
- Cruze SB por conta, campaign ID, data, publisher e moeda; preserve a granularidade real dos adgroups e rejeite duplicatas antes de somar.
- Após a vigência, use **INVESTIMENT + NET_REVENUE + REVENUE_ESTIMATED do mesmo retorno SB** para Gasto, Saldo, ROI, ROI E., histórico de sete datas e complementos. O investimento já contém o ajuste upstream; não aplique outro deslocamento horário.
- Preserve `meta_spend` no principal e no histórico para auditoria. B.U.% operacional conserva gasto bruto Meta/daily_budget atual; ROAS continua Meta. Identifique essas fontes distintas no relatório, sem trocar silenciosamente a fórmula de B.U.% para acompanhar o Gasto financeiro.
- Persista cada fonte com seu timestamp e salve cada conta ou batch limitado ao terminar. Se a coleta HTTP falhar de forma transitória, confirme que a tentativa terminou e rode novamente o mesmo modo `collect` no diretório do pedido. `Runner.source()` reaproveita as fontes que já têm JSON e timestamp e busca as faltantes; não reinicialize o pedido nem repita uma captura RPS já completa para a mesma data. Antes do refresh, exija que `collection-progress.json` cubra exatamente os bindings do pedido e que a contagem por conta coincida com os IDs únicos em `selected.json`. Confira cada par `<fonte>.json` / `<fonte>-observed-at.json`; num pedido novo, exija timestamps válidos e não anteriores ao início do request, pois retorno zero e arquivos presentes não comprovam cobertura nem coleta nova. Na retomada, compare com o início original do mesmo request para preservar fontes válidas.
- Antes do refresh de configuração, rode o QA offline de HTTP e RPS. Para um lote compatível cujo antecedente arquivou `verify_live_sources.py`, copie somente o código após conferir o hash e execute `python3 "$D/verify_live_sources.py"` no diretório do pedido atual. Em `sb-visible-rps-capture.json`, exija data do pedido, USD, identidade Ares, captura completa e `observed_at` igual ou posterior ao início original do pedido. Reconcilie cada entrada do manifesto com `rps-page-<n>.json`: exija metadados idênticos, `matching_rows == len(rows)` por página e intervalos numerados e contíguos até o total constante da UI. Compare a concatenação ordenada das linhas das páginas com o conteúdo integral de `capture.rows`, não só com sua contagem: totais iguais não detectam linhas substituídas. Indexe sem duplicatas por `(account_id, campaign_id)` e rejeite linhas retidas de contas fora do pedido. Para cada conta, exija cobertura DOM para a interseção dos IDs selecionados com os IDs presentes no retorno SB do dia. Lacuna nessa interseção é falha de cobertura da captura; campanha com entrega Meta mas sem linha SB do dia permanece no relatório com RPS e financeiro SB `n/d`. Não force igualdade com a seleção inteira nem deixe linhas extras do DOM ampliarem o recorte.
- Valide a evidência do atraso GAM/SB antes de renderizar: `totalMinutes=0` junto de `currentFillTime=null` e `confident=false` não comprova atraso zero. Preserve o retorno bruto em `delay.json`, represente o indicador normalizado como `n/d` no modelo e acrescente a limitação; esse retorno sem preenchimento pode aparecer mesmo com HTTP de sucesso. Não deduza receita zero nem falha das demais fontes a partir dele. Preserve um zero realmente validado pela fonte e os atrasos positivos válidos.

### 3. Materializar pelo ponto comum

A camada offline é `scripts/shein_financial_source.py` do profile Ares. `Runner.materialize()` chama:

```python
layout.apply_financial_source(model, sb_rows, layout.policy())
```

Reutilize esse ponto em vez de copiar um materializador antigo. Antes de executar um adaptador anterior à troca de fonte, revise conjuntamente materialização, QA, resumo e reconciliador final:

1. Confira `spend` financeiro e histórico contra `INVESTIMENT`; confira separadamente a soma de `meta_spend` dos IDs selecionados contra Insights. Não compare o gasto financeiro SB à soma Meta: as janelas podem divergir legitimamente.
2. Agregue por métrica com cobertura completa (`sumfield(rows, 'spend', layout)` para gasto). Se Meta e SB confirmarem a seleção vazia, mostre gasto zero e mantenha receita, saldo e ROI n/d quando não houver evidência. Em seleção não vazia, preserve zeros explícitos e retenha as campanhas com atividade Meta mas sem linha SB; identifique os IDs sem evidência e deixe n/d somente os totais e indicadores que dependem desse dado. Não trate uma consulta paginada completa sem correspondência como falha de captura nem some as linhas conhecidas como se fossem o total da conta. Mantenha a limitação no resumo da conta e descreva sua causa no fechamento quando material; calcule saldo só quando gasto e receita estiverem disponíveis e valide receita líquida e estimada separadamente.
3. Derive o corte financeiro do resumo, do QA e do recibo final de `source_timestamps.financial`, não de `insights`. Confira que esse corte é igual ao timestamp SB e posterior ao início do novo request; atualizar somente o renderer deixa o complemento ou a reconciliação rotulados com a fonte antiga.
4. Descreva a seleção como recorte financeiro do dia ou união Meta/SB, não como campanhas com entrega Meta: IDs admitidos somente por atividade SB continuam válidos e não comprovam entrega Meta naquele dia.

Um assert herdado de soma Meta pode rejeitar corretamente o novo modelo sem indicar falha da SB. Corrija o adaptador, não o Markdown nem o gate.

Exija `financial_source` com hash das linhas SB sanitizadas, corte `source_timestamps.financial` igual ao da fonte SB, IDs exatos e coerência de métricas/histórico. Rode:

```python
layout.validate_financial_source(model, layout.policy())
```

Ausência de investimento resulta em Gasto/Saldo/ROI n/d, nunca fallback Meta. Zero SB explícito continua zero; sem denominador positivo, ROI é n/d. Totais e companions exigem cobertura completa: não executar `Decimal(row['spend'])` sobre n/d nem transformar soma vazia de receitas em zero. Gasto zero é admissível para seleção vazia validada.

### 4. Validar, revisar e entregar

- Rode `test_shein_report_financial_source.py` e as regressões renderer/Intraday/D-1. No profile Ares, execute `python3 -m unittest discover -s /root/.hermes/profiles/ares/tests -p '<nome-do-arquivo>'` para cada um de `test_shein_report_financial_source.py`, `test_shein_report_layout.py`, `test_shein_report_intraday.py` e `test_shein_report_daily_d1.py`; use o runtime validado do projeto se as dependências exigirem. Cubra fonte ausente/zero, duplicatas, hash, histórico, preservação Meta/B.U./ROAS e replay anterior. Na normalização de atraso, confira separadamente zero sem evidência de preenchimento → n/d com limitação, zero validado → zero e valor positivo válido → atraso preservado; verifique que o retorno bruto permanece intacto.
- Em testes offline de um produtor suspenso, use uma fixture explícita habilitada somente em memória para o caminho positivo e um teste negativo que prove bloqueio antes de API/transporte. Não reative produção para deixar a suíte verde nem aceite uma falha por suspensão como prova de outro gate.
- Separe cardinalidade do catálogo de contas da cobertura de bindings de relatório: conta cadastrada sem enrollment não exige destino Intraday. Se uma regressão antiga exigir igualdade global, preserve a falha original e adapte somente uma cópia task-local do teste para exigir unicidade de contas/threads e inclusão dos account IDs no catálogo, mantendo todos os testes financeiros e de identidade. Se reutilizar o runner de testes do lote, confira de onde ele carrega cada suíte antes de disparar a coleta: para `run_tests.py` com suíte financeira em `scoped-tests/`, prepare também `scoped-tests/test_shein_report_financial_source.py` e suas dependências, ou use a suíte canônica vigente se ela já aplicar o critério correto. Copiar só o launcher deixa o discovery sem a suíte. Reexecute os testes para o pedido atual, exija testes coletados e aprovação por suíte, registre a adaptação no recibo e arquive código/resultado; não altere catálogo, bindings ou testes produtivos como efeito lateral do relatório.
- Faça QA live no universo autorizado e derive contagens dos pares conta/thread e campaign IDs efetivamente coletados; cardinalidades de outro lote não são critérios de aceitação.
- Renderize e valide com o renderer canônico. Revise o texto antes do POST e entregue as partes exatas com journal, nonce e GET de cada mensagem. Se já publicou pelo transporte, não repita o corpo na resposta nativa.
- Para afirmar equivalência com a dash, compare a parte financeira no mesmo recorte, moeda, configuração de revenue share e corte. Uma dash aberta depois pode ter avançado; B.U.% e ROAS de origem Meta não viram métricas SB por essa correção.

### 5. Fechar sem ampliar efeitos

Leia novamente contrato e estado dos schedulers antes de concluir. Preserve suspensões ou alterações autorizadas que outro pedido aplicou durante a execução; não restaure um crontab antigo só para recuperar o hash inicial. Separe no recibo correção instalada, QA realizado, relatório avulso efetivamente entregue e recorrência habilitada ou suspensa. Não reenviar/apagar relatórios anteriores nem ampliar destinos como efeito lateral.

Arquive somente fontes sanitizadas, modelos, relatórios e recibos por allowlist, com comparação de bytes/hashes; exclua sessões e credenciais. Ao reutilizar um adaptador, derive o diretório do arquivo permanente de `request.source_message_id` validado e exija igualdade com `final_reconciliation.request_id` antes de criar ou copiar qualquer arquivo; nunca mantenha o destino literal do pedido anterior. Arquive os recibos gerados para o pedido atual, não os do lote usado como base. Se usou o verificador offline de HTTP e RPS, inclua o código e `live-sources-qa.json` na allowlist e exija que o recibo esteja aprovado para o mesmo request e cubra exatamente suas contas antes de arquivar. Mantenha a explicação técnica no audit e encerre na origem com cobertura, corte, moeda e limitações relevantes.
