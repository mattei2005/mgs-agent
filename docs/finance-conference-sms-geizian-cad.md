# Conferência mensal: SMS, Geizian e spread automático CAD

## Autoridade e estado

- Rodolfo `1575019978305044612`, thread `1545426987756298340`: incluir o gasto SMS Funnel na Conferência mensal e depois liberar a consulta para Geizian, preservando o acesso de Rodolfo e as demais permissões.
- Histórico: Rodolfo `1575021696442966117`, mesma thread, aprovou USD/BRL live menos 1% e USD/CAD live mais 2%. O percentual CAD foi supersedido por `1581291583683305576`: **mais 1,5%**, preservando o restante.
- Rodolfo `1581291583683305576`, mesma thread: substituir somente o spread automático USD/CAD de 2% por 1,5%. Estado da ativação: checkpoint `ZEUS-FINANCE-CAD-15-1581291583683305576`; aprovação não equivale a publicação.
- Publicado e validado: `reports/finance-conference-sms-geizian-cad-1575019978305044612.md`, release `conference-sms-1575019978305044612` committed. Continuidade: checkpoint `ZEUS-FINANCE-CONFERENCE-SMS-1575019978305044612`; evidências em `apps/finance-system/private/conference-sms-1575019978305044612/`.

## Apresentação desde novembro/2026 — supersessão delimitada

Rodolfo `1575226305702797474` aprovou retirar a apresentação em BRL fora de Despesas Gerais desde `2026-11`, preservando CAD. A decisão canônica é `docs/finance-november-display-currencies.md`; a publicação é verificada pelo checkpoint `ZEUS-FINANCE-USD-NOV-1575226305702797474`.

Isso supersede, somente nessa faixa de competências, as instruções abaixo de mostrar consumo e observações de recarga em BRL na Conferência. O consumo usa o USD calculado e salvo, tanto no agregado quanto por site; não recebe nova conversão. Recargas podem ser apresentadas como equivalentes USD de controle, explicitando a cotação da competência e conservando as moedas/valores originais em Despesas Gerais e no armazenamento. Outubro e anteriores, CAD, registros, regras de consumo e ausência de dupla dedução permanecem intactos.

## Conferência mensal

Supersede o limite de seis itens de `1551798171628212275` somente para acrescentar **Gastos SMS Funnel** como sétimo item. Preservar os quatro cartões de receita, Facebook e Google, moedas e descontos existentes.

- Mostrar consumo registrado em BRL, equivalente USD salvo, site, fonte e período coberto; não recargas/crédito pré-pago ou recibos de importação contados novamente.
- Ler os fatos calculados da competência e sua origem: `direct_monthly_cost`, `direct_daily_cost`, `sms_dashboard_reconciliation`. Variância oficial é assinada, não absoluta, e não deve ser atribuída a um gestor por inferência.
- Agosto/setembro têm o custo mensal SMS na dimensão histórica de mídia. O cartão identifica essa parcela já incluída em Gastos com mídia, sem reclassificar ou duplicar valor. Desde outubro, identificar a dimensão Despesas diretas SMS.
- Somente apresentação: nenhum lançamento, pagamento, comissão, fonte, resultado ou taxa é alterado para acrescentar o cartão. Ausência de dados permanece indisponível; consulta não confirma fechamento externo.

## Recargas no SMS expandido — Rodolfo1575031561391439952

Ao expandir **Ver por site e recargas**, exibir **Observação — recargas do mês** com data, valor original de cada recarga e total por moeda. É controle informativo: não somar ao consumo, não recalcular lucro/comissão/ledger, não calcular suposto saldo de crédito nem criar registros para preencher a tela.

- Outubro em diante: somente `prepaid_credit` confirmado do fornecedor exato `SMS Funnel`, na competência/data selecionadas. Ignorar a antiga referência `company|121`, inclusive seu valor nominal residual30mil, porque não comprova uma recarga desse mês.
- Antes de outubro: a despesa histórica `company|121` só fornece recargas quando estiver explicitamente arquivada e reclassificada como `direct_monthly_cost`. Mostrar seus componentes de cobrança, preservando repetições, e exigir soma igual ao agregado; não listar agregado e componentes duas vezes.
- Sem detalhamento de datas, apresentar o total mensal na moeda original com **Data não informada**; data da conferência não é data de recarga. Não converter o antigo USD de agosto em um pagamento BRL inventado.
- Sem registros: **Nenhuma recarga registrada nesta competência**, não afirmação de inexistência de pagamentos no fornecedor. Permitir expandir um cartão que tenha recarga mesmo sem consumo/site.
- Manter o acesso exato Rodolfo/Geizian já autorizado. A observação acompanha os registros salvos, sem campo extra de edição.
- Publicado/validado: `reports/finance-sms-recharges-1575031561391439952.md`. Continuidade: checkpoint `ZEUS-FINANCE-SMS-RECHARGES-1575031561391439952`; evidência privada `apps/finance-system/private/sms-recharges-1575031561391439952/`.

## Consulta exata de Geizian

Supersede `1551924862854107256` apenas para os recursos necessários à Conferência simples: `/review.html`, `/review.js`, `/review.css`, `/api/monthly-conference`.

- Permitir `rodolfo` com papel `owner` ou `geizian` com papel `partner`, ambos pela autenticação e elegibilidade existentes.
- Não conceder acesso a outros owners, partners ou gestores, nem permissões Discord/Zeus. Não mudar papel, senha, MFA ou sessão de Geizian.
- `/api/monthly-review`, `/api/monthly-trace`, `/api/period-preview` e `/period-preview.js` continuam exclusivos de Rodolfo, pois a tela simples não depende deles.
- Navegação, inicialização do cliente, servidor e visualização owner-preview devem concordar. Testar sessão ausente/revogada/desativada separadamente de usuário autenticado sem autorização.

## USD/CAD automático +1,5%

`1581291583683305576` supersede somente o percentual de 2% de `1575021696442966117`, que anteriormente substituiu o CAD sem spread da política `1552011536011108493`. Independência da fonte técnica e precedência de taxas fixas permanecem.

- USD/BRL automático: `GOOGLEFINANCE("USDBRL") × 0,99`, já aplicado em B1 da planilha técnica. Não descontar novamente.
- USD/CAD automático: valor bruto `GOOGLEFINANCE("USDCAD")` de C1 multiplicado por **1,015**, uma vez no coletor `sync-quotes.py`. Validar fórmula bruta exata e registrar `raw_value`, multiplicador `1.015`, percentual `1.5` e autoridade `1581291583683305576` na proveniência.
- Manter Google read-only, mesma SA/projeto, mesmo ID e fórmulas da planilha técnica, GBP e horários. Não reativar dependência de células de fechamento.
- Aplicar apenas onde a competência utiliza cotação automática; taxas `fixed`, inclusive CAD de outubro **1,44623**, continuam com prioridade e não recebem spread. Não reabrir histórico nem reaplicar pagamentos ou lançamentos.
- Usar publicação coordenada, coleta fresca, publicação de quotes e recálculo existente, com backup/readback e comparação de lançamentos/ledger/taxas fixas. Uma nova coleta deve partir da fonte bruta; nunca multiplicar o cache ajustado novamente.

## Comparação histórica de cotação

Para responder quanto a cotação mudou, consultar `audit_events` da competência, ator e chave exatos. Evento `7579`, `workspace-2026-10`, Rodolfo, 24/11/2026 15:16:46 Eastern: H1 de `1.4268049999999999` para `1.44623`, fixed/confirmed. A chave contém Agosto por compatibilidade; a competência real é outubro.

Comparar com Decimal: variação USD/CAD = `(novo/antigo - 1) × 100`; efeito sobre a receita USD de um mesmo montante CAD = `(antigo/novo - 1) × 100`. Não confundir aumento da taxa com aumento da receita ou com variação do lucro final. A consulta não autoriza mutação financeira.
