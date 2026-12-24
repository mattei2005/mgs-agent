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
- Para fechar um lote avulso, confronte os pares conta/thread do recibo reconciliado com os bindings do próprio pedido. Conte como entregue somente o par com todas as partes relidas por GET e, quando exigido, um único resumo posterior à última parte. Monte cada link como `[Alias da conta](<https://discord.com/channels/{guild_id}/{thread_id}/{summary_message_id}>)` a partir desse par e do ID do resumo verificado, sem prévia nem risco de associar um resumo à thread vizinha. Se não houver resumo exigido, aponte à primeira parte verificada; se faltar um resumo exigido, sinalize a pendência. Marque `sem atividade no recorte` ao lado do link somente quando as fontes exigidas tiverem cobertura confirmada e a seleção válida estiver vazia. Se a coleta foi concluída mas uma campanha admitida não tem linha financeira, identifique a campanha e a fonte no fechamento e sinalize apenas os totais dependentes como `n/d`: parcialidade financeira não é inatividade nem falha de publicação. Se a própria coleta falhou, nomeie a fonte pendente sem inferir inatividade a partir de zero linhas.
- Derive o corte dos timestamps financeiros por conta no recibo reconciliado, não do refresh de status nem da publicação. Compare os minutos nos fusos confirmados: informe um único horário se coincidirem; senão, mostre o intervalo por fuso. Para o atraso GAM/SB, agrupe os valores válidos do mesmo recibo: informe o valor comum se forem iguais, uma faixa se forem próximos, ou os patamares com os aliases das respectivas contas quando houver grupos distintos. Nomeie à parte as contas sem medição válida (`n/d`); não as inclua na faixa nem as conte como atraso zero. Isso permite localizar a defasagem relevante sem confundi-la com o horário do corte.
- Wrapper que publica diretamente usa cron `deliver=local` e stdout vazio para evitar duplicidade. Mantenha erro visível curto e sanitizado; detalhes técnicos ficam no audit/REPORT-INFRA.

## Audit mínimo

```text
operation_id, account_id, account_alias, mode, period, timezone, currency,
source_readbacks, campaigns_considered, rows_reported, action_candidates,
writes_attempted, writes_confirmed, errors, created_at
```

Nunca salvar token, cookie, senha ou payload secreto.
