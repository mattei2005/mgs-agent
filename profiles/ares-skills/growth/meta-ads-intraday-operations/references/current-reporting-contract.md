# Contrato genérico de relatórios Meta Ads

Este arquivo define a apresentação e as evidências mínimas. Métricas, horários, thresholds e ações vêm do contrato da operação.

## SHEIN — usar o contrato específico

Carregue `direct-traffic-shein-operations` e siga `references/canonical-report-renderer.md`. Resolva o binding da thread e leia `SHEIN-US-DIRECT.json#/reporting/on_demand_default_layout`, incluindo `account_report_overrides`, o perfil aplicável e as políticas vigentes para o corte financeiro, antes da coleta e novamente antes da entrega. Não derive layout, fórmula ou quantidade de destinos de relatórios históricos: o perfil-base isolado pode conservar campos supersedidos.

Use `shein-report-layout.py render` e `validate` com o `--thread-id` do binding real, sem flags de prévia em pedidos normais. Falha de validação bloqueia a publicação. Entregue as partes validadas sem reescrever o texto ou repaginar. A referência SHEIN é a única receita para colunas, ordenação, RPS, fontes e orçamento; o padrão genérico abaixo não a substitui. Nenhuma regra visual autoriza cron, write Meta ou exclusão de relatórios.

## Cabeçalho obrigatório

```text
<Alias da conta> — <dd/mm/yyyy> — <HH:MM timezone da conta> — <tipo do relatório>
Período: <início–fim> | Moeda: <currency> | Fontes: <Meta e fontes externas aprovadas>
Modo: <read_only | dry_run | controlled_write>
```

## Conteúdo mínimo por campanha

```text
Camp | Nome operacional | Status | Início | Spend | Métrica principal | Custo/resultado | Ação | Motivo
```

- Use o alias curto da conta no título; deixe os IDs técnicos no audit. Use o identificador humano definido pela operação; não invente número ausente.
- Use a data real de início no fuso da conta. Leia o status no nível da campanha e indique divergência relevante em conjunto/anúncio separadamente.
- Use métricas e fórmulas do contrato. Quando houver receita ou ROI externo, declare atraso da fonte, moeda, revenue share e fórmula líquida aplicada.
- Em `read_only/dry_run`, apresente a ação como hipótese (`observaria`, `manteria`, `pausaria`, `reativaria`, `criaria` ou `não agiria`). Em `controlled_write`, informe a ação executada e seu readback. Sem ação ou erro, o cron pode ficar silencioso se o contrato permitir.
- Reconcilie campanhas e linhas visíveis antes de declarar totais.

## Discord

- Use bloco `text` com colunas alinhadas no desktop. Acrescente cards verticais para operações que exigirem visualização móvel, sem eliminar o consolidado.
- Trate cada tabela cercada por code fence como uma unidade visual. Quando houver multipartes, repita título e cabeçalho completo em cada parte que contenha linhas, com divisor quando previsto no layout. Não corte linhas nem code fences.
- Preserve emojis e placeholders de indisponibilidade definidos no contrato. Use a thread fixa do tipo de relatório quando registrada.
- Em lote avulso, confira no recibo reconciliado cada par conta/thread com todas as partes relidas por GET e, quando exigido, um único resumo posterior à última parte. Use os IDs dos resumos desse recibo nos links de fechamento. Derive o corte dos timestamps financeiros por conta, não do refresh de status nem da publicação. Compare os minutos nos fusos confirmados: informe um único horário se coincidirem; senão, mostre o intervalo por fuso. Nomeie as contas sem atividade, com cobertura incompleta ou atraso n/d separadamente. Se uma conta tiver atraso muito diferente das demais, identifique-a em vez de escondê-la numa faixa ampla.
- Wrapper que publica diretamente usa cron `deliver=local` e stdout vazio para evitar duplicidade. Mantenha erro visível curto e sanitizado; detalhes técnicos ficam no audit/REPORT-INFRA.

## Audit mínimo

```text
operation_id, account_id, account_alias, mode, period, timezone, currency,
source_readbacks, campaigns_considered, rows_reported, action_candidates,
writes_attempted, writes_confirmed, errors, created_at
```

Nunca salvar token, cookie, senha ou payload secreto.
