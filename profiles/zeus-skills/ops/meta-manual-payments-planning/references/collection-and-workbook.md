# Coleta Meta e workbook de planejamento

## Identidade e parâmetros

- Resolver a credencial Meta BM-admin existente no 1Password pela operação aprovada e validar `/me`, permissões e a BM exata; não copiar tokens para esta skill ou argumentos de shell. Os itens podem mudar: nomes/IDs de credencial não são fixados como verdade nesta referência.
- Graph `v26.0` foi a versão efetivamente exercitada no caso inicial. Validar versão suportada ao retomar; não extrapolar campos/tipos sem readback.
- Meta é leitura: GETs diretos ou Graph batch transport POST com filhos exclusivamente `method=GET`. Transport POST não autoriza pagamento ou mutação Meta e não contorna quota. Em wrapper de recuperação, não aplique uma regra de verbo do transporte a todos os workers: o `refresh_workbook.py` usa POST no endpoint raiz versionado do Graph para agrupar leituras. Permita somente esse endpoint no worker exato, valide a forma do batch e todos os filhos GET com caminhos relativos e IDs dentro do contrato antes do envio; bloqueie qualquer outra mutação. Um bloqueio local ocorrido antes do envio não é falha da Meta nem motivo para repetir evidências H/D já publicadas: preserve o recibo e repita somente a reconciliação API.
- Para diagnóstico Google do alvo, usar `terminal(command="python3 /root/mgs-agent/scripts/mgs_google_workspace_auth.py --check-drive-id <SPREADSHEET_ID> --check-sheet-id <SPREADSHEET_ID>", timeout=180)`. Esse comando não publica tokens. O consumer real deve importar o mesmo helper, validar `project_id` e `client_email`, e usar `api_json` com quota project `mgs-core-prod`.

## Inventário e funding atual

Paginar `/{business_id}/owned_ad_accounts` e `/{business_id}/client_ad_accounts`; não usar apenas `/me/adaccounts` nem inventário de token operacional como total BM. Deduplicar por `account_id` e manter contagens de cada origem.

Projeção de conta exercitada:

`account_id,name,account_status,currency,timezone_name,business,funding_source_details,balance,is_prepay_account,user_tasks`

- `funding_source_details.type=1`: cartão atual; publicar somente display string validada com bandeira/final mascarado. Tipo 1 sem sufixo é cartão não identificado, não uma conta a descartar.
- Tipo 4 com display `monthly invoicing`: linha de crédito atual. Cartão default nessa linha é não aplicável; um cartão disponível para pagamento avulso não vira automaticamente default.
- Ausência de funding após exact-account GET é lacuna; não deduzir por nome/status/gasto.
- Para o fluxo PC1, seguir a seção **Inventário de cartões no PC1 — mapear antes de abrir** do SKILL.md; ela concentra a ordem obrigatória, exclusões, estados de cobertura e formato de entrega. Os campos API acima descrevem funding atual, não o conjunto de cartões adicionais cadastrados.
- Na UI PC1, o detalhe de cartão e o de monthly invoicing têm marcadores de prontidão diferentes: aceitar a seção de métodos junto ao rodapé suportado correspondente (`How ads billing works` ou `About monthly invoicing`), não exigir Currency em todas as contas. Lista Accounts pode manter linhas anteriores offscreen no AX e truncar a cauda: estabilidade da contagem não prova fim; conferir posição final em pixels, ausência de continuação e cobertura dos IDs.
- Classificar `temporarily blocked`/`going too fast` pela superfície exata: **Accounts acessível não comprova liberação dos detalhes de billing**, e algumas leituras bem-sucedidas não comprovam recuperação integral. Na tentativa adiada autorizada, fazer uma única navegação de teste ao primeiro ID pendente; se passar, retomar somente os faltantes e interromper ao primeiro novo bloqueio. Se não passar, preservar o ledger e reportar a dependência real, sem reabrir contas, trocar de perfil ou repetir a tentativa imediatamente. O intervalo pedido pelo usuário define o horário da nova tentativa, não um prazo de liberação prometido pela Meta.
- `balance` usa unidades mínimas; converter com Decimal segundo moeda. USD/BRL têm duas casas no escopo exercitado. Não generalizar divisor 100 a uma nova moeda sem verificar o expoente.
- Guardar IDs de funding só quando indispensáveis a reconciliação interna da linha; não expor IDs de fontes de pagamento/transações na planilha/Discord.
- Para identificar a empresa responsável pela linha, paginar `/{business_id}/extendedcredits` e unir `id` da linha ao `funding_source_details.id` da conta. Exigir `legal_entity_name` e `liable_biz_name` concordantes (diferença apenas de caixa é aceitável) ou confirmação explícita na linha da UI (`Allocated from`). `owner_business_name` e `send_bill_to_biz_name` podem ser Digital Trust mesmo quando a responsável é Growth Network INC; não usar esses campos para atribuição. Publicar somente o nome comprovado em nota na célula B da conta, sem alterar o texto canônico `Linha de crédito`, preservando os consumidores e as notas anteriores. Conferir o readback por ID nas abas autorizadas; crédito novo/desconhecido fica não identificado, sem inferência por nome da conta.
- Em censo manual das duas abas, diferenciar ausência no workbook de adição nova à BM: reconciliar os owned/client atuais por ID com um censo histórico completo e com as duas abas visíveis. Um delta de planilha pode conter contas já existentes e inativas/reserva sem vínculo operacional novo. Aplicar somente as inclusões/movimentos autorizados e o recorte explícito de saldo; não reativar o arquivo nem habilitar descoberta recorrente por causa de uma conferência pontual.
- No Graph v26, não usar root `ids` para várias contas: essa rota retornou depreciação; usar GET por ID ou batch GET-only.

## Insights mensal e média diária

Rota: `/act_{account_id}/insights`, `level=account`, campos `account_id,account_currency,spend,date_start,date_stop`, `time_range` explícito e `limit` limitado. Ler uma vez com `time_increment=1` e outra com `time_increment=all_days`; esgotar paginação.

- `spend` já está na unidade principal da moeda.
- Exigir ID/moeda corretos, datas dentro da janela e soma diária versus agregado dentro de uma unidade mínima.
- Mês inclui dia atual apenas como parcial, no fuso Meta da conta.
- Média: obter data local via timezone Meta, janela de hoje−3 até hoje−1, soma/3. Datas sem linha de Insights contam como zero, não reduzem denominador.
- Publicar média em centavos e validar soma das médias exibidas nos subtotais. Não confundir isso com projeção de pagamentos ou limite livre.
- Antes dos lotes, resolver o dia final no timezone de cada conta. Para alias IANA válido ausente do Python, seguir entradas `L`/`Link` em `/usr/share/zoneinfo/tzdata.zi` até uma zona instalada, com detecção de ciclo; preservar a string Meta original e não substituir pelo fuso do operador nem alterar TZ do host.
- Ao conferir dia parcial, coletar diário e agregado novos no mesmo lote GET-only. Se a soma divergir de um agregado anterior, preservar o primeiro recibo e repetir somente esse par com espera limitada: gasto intradiário pode ter mudado entre as leituras. Não atribuir a diferença a erro contábil nem refazer toda a varredura; manter lacuna explícita se a conciliação não fechar.

## Cobertura de gasto fora da aba

1. Resolver workbook e `gid` pelo contrato e ler a aba live pela SA canônica, incluindo headers, notas e links. Extrair IDs das notas `ID da conta:` e conferir com `asset_id` dos links; não comparar por nome, linha ou apenas pelo contrato, pois nomes podem se repetir e a aba pode ter mudado.
2. Resolver a competência pelo header mensal e contrato. Na pergunta contextual sobre gasto fora dessa aba, consultar essa competência até hoje no fuso de cada conta e explicitar hoje parcial; não ampliar para lifetime ou outro mês. Limitar esta auditoria a inventário e Insights, sem coletar cartões, invoices ou UI desnecessariamente.
3. Paginar owned/client com a credencial BM-admin existente e unir por ID, incluindo contas fechadas que podem ter gasto no período. Calcular em código `fora = IDs_BM - IDs_aba`; registrar separadamente IDs da aba ausentes do inventário, sem descartá-los para fazer a contagem bater.
4. Consultar somente os IDs de fora por `/act_{id}/insights` com `level=account`, `time_increment=all_days`, `time_range` explícito e campos `account_id,account_name,account_currency,date_start,date_stop,spend`. Usar lotes limitados via `graph_batch_get`, com filhos exclusivamente GET; validar HTTP/body, identidade, moeda e paginação de cada filho.
5. Persistir cada lote sanitizado e retomar somente IDs pendentes. Vincular a retomada à mesma BM, conjunto de IDs, competência e datas locais, para não misturar escopos ou dias. Resolver aliases antes das chamadas e aplicar a conciliação diário/agregado descrita acima às contas positivas.
6. Reler os IDs da aba ao fechar. Exigir `fora = consultados_sem_erro ∪ pendentes`, sem sobreposição; separar positivo, zero confirmado e falha de consulta. Falha nunca conta como zero. Somar somente moedas iguais e reconciliar quantidade anunciada com a lista integral das faltantes.
7. Entregar veredito e total omitido por moeda primeiro, depois nomes literais e gastos em ordem decrescente, competência, horário/fuso, cobertura e dia parcial. Declarar ausência de writes; recomendar inclusão separadamente, sem alterar a aba ou ampliar sua recorrência como efeito implícito da auditoria.

## Inclusão autorizada de contas

- Um pedido explícito com IDs novos ou com a lista de faltantes da auditoria autoriza somente aquele delta, não todas as contas sem gasto nem discovery automático futuro. Confirmar cada ID por GET exato, comparando nome literal, BM, moeda e funding, e deduplicar contra notas e links da aba live antes de inserir. Preservar as linhas existentes por ID e preencher funding, invoices, média, balance e gasto somente com fontes verificadas.
- Atualizar `account_ids`, `pay_now_account_ids`, histórico de escopo e fonte humana no mesmo contrato; atualizar o prompt do mesmo job para consumir o conjunto canônico sem restaurar a contagem antiga. Manter cadência, identidade e writer únicos. Superseder apenas a fixação anterior do escopo; conservar os recibos históricos.
- Novas células D sem prova de instrumento ficam vazias e qualificadas. Se H de uma nova conta de linha ainda não tiver prova própria da UI, mantê-la vazia com marcador `PENDENTE_H_NOVA_CONTA:` e autoridade exata. Registrar somente esses IDs em `pending_new_account_fields.H_account_ids` e `account_scope_history`; o validador admite apenas essa interseção autorizada e sinaliza total H parcial. Nunca substituir H pelo balance API nem tratar vazio como zero. Campo antigo sem fonte continua bloqueado; após comprovação, publicar pelo fluxo normal e remover a pendência resolvida.
- Ao usar `updateCells`, não incluir `textFormatRuns` numa máscara ampla sem fornecer os runs pretendidos: essa limpeza pode apagar `userEnteredFormat.textFormat.link` do nome. Preservar ou restaurar o link por write estreito de `userEnteredFormat.textFormat.link` e validar todos os IDs/URLs. Uma falha após o batch exige ler as linhas por ID e reparar somente a camada faltante, sem repetir a inclusão.
- `setBasicFilter` com `sortSpecs` pode reordenar automaticamente o intervalo na própria requisição. Comparar todas as células/notas/formatos por ID exclusivamente dentro da faixa do grupo, com headers, subtotais, fórmulas, limites e demais abas estritos; não atribuir essa ordenação ao usuário ou a anomalia. Preservar o primeiro readback divergente. Validar aliases de cores em `backgroundColorStyle` e precisão float32 apenas quando equivalentes à cor solicitada.

### Inclusão pontual sem reescrever a base

1. Congelar contrato, job e workbook completo antes do write. Coletar apenas a conta nova: funding, balance, Insights mensal e três dias completos, com pares diário/agregado; paginar o índice de invoices necessário ao join. Guardar valores e horários num plano imutável. Não abrir PC1 apenas para cadastrar a linha quando os campos independentes já têm fonte API.
2. Resolver o grupo pelo funding e a posição pelo nome/ID no layout live. Para uma linha, preferir um batch com `insertDimension` na faixa correta, `updateCells` somente na nova linha e atualização estreita dos títulos de grupo/total. Usar `inheritFromBefore` apenas quando a linha anterior for uma referência de formatação válida; preencher explicitamente valores, notas e link próprios para não herdar identidade ou histórico de outra conta.
3. Preservar a semântica de cada coluna: D sem prova fica vazio qualificado; H de conta de cartão fica fora do recorte, sem nova pendência de UI. Para conta de linha, H sem prova própria fica vazio pendente. Saldo API e gasto confirmados como zero são números, não justificativa para retirar uma conta cuja permanência ativa foi explicitamente autorizada. Registrar essa exceção por ID em `recurring_scope.zero_balance_active_exceptions` e na nota da conta.
4. Sob `writer.lock`, revalidar claim, workers e igualdade do snapshot imediatamente antes do batch. Persistir o `write-intent` antes de enviá-lo. Após resposta ambígua ou falha de validação, procurar o novo ID e reconciliar a estrutura antes de qualquer retry: `insertDimension` não é idempotente.
5. Ler o workbook completo. Exigir linhas anteriores idênticas por ID, nova linha igual ao payload, todas as abas alheias intactas e limites de grupos/filtro corretos. Conferir as fórmulas deslocadas nativamente e os totais calculados com Decimal; não assumir que inserir junto ao fim de um SUM incluiu a linha. Derivar a transformação de referências do layout real; não aplicar regex genérica a fórmulas arbitrárias ou entre abas.
6. Sincronizar `account_ids`, `recurring_scope.account_ids`, histórico e autoridade no contrato. Acrescentar a `pay_now_account_ids` somente contas de linha; preservar e unir pendências D/H anteriores, sem substituir suas autoridades pela da nova conta. Atualizar apenas o prompt necessário do mesmo job e verificar cadência, timezone, destino, estado e próximo tick inalterados. Se o prompt integra um hash de continuidade, reconciliar os pedidos pendentes pela receita de `recurring-refresh.md` antes de encerrar.
7. Executar `validate_workbook_readonly.py` no alvo live, registrar decisão/checkpoint e concluir com link da aba, nova contagem e ressalvas próprias da inclusão. Não reapresentar horários ou provas das contas preservadas como coleta nova.

## Reconciliação com Excel de Accounts

- Reconstruir registros multilinha pelo `ID:` literal na coluna Account: forma de pagamento e empresa alocadora podem estar nas linhas seguintes, com Account vazio. Descartar apenas linhas decorativas/zero-width; preservar nomes e IDs e exigir contagem de IDs únicos igual ao inventário extraído.
- Quando Rodolfo pedir somente contas com forma de pagamento, excluir o rótulo explícito `No payment method`; não excluir `Ad credit` nem contas sem gasto. `Ad credit` é elegível para conferência, mas não prova o funding padrão: confirmar por GET exato da conta antes de classificá-la em cartão ou linha. Não reaplicar exclusões de nomes de outro inventário.
- Comparar com IDs extraídos das notas e links da aba live, não por nomes ou pelo contrato isolado. Congelar o delta autorizado e confirmar identidade/BM/moeda/funding das novas contas; preservar cada linha anterior por ID e todas as outras abas. Novos D/H sem prova própria ficam vazios qualificados, nunca zero ou saldo de outra fonte.
- Congelar um único payload de publicação: o apply deve consumir os mesmos valores e timestamps do plano aprovado, não reconstruí-los com outro relógio. Após write já aplicado, validar pelo payload efetivamente enviado (`write-intent`) e preservar o plano preliminar como evidência distinta; não refazer a inclusão por divergência de timestamp ou por omissão de células vazias finais da API.
- Na igualdade de linhas vazias, normalizar somente células finais vazias omitidas pelo Sheets, preservando conteúdo, notas, formato e coordenadas. Corrigir apenas o verificador quando o erro for essa representação; revalidar todos os IDs/limites/totais/abas antes de fechar o contrato, sem replay do write.
- Atualizar o mesmo contrato e job para consumir os conjuntos canônicos dinamicamente. Superseder referências ativas a contagens históricas; preservar cadência, IDs antigos e gates de evidência. Inclusão não comprova autenticação PC1 nem refresh integral dos campos preservados.

## UI nova e fonte H autorizada

- H vigente por Rodolfo `1570815017794674749` é **Saldo pendente — Outstanding balance**, source `accounts_list_outstanding_balance`, com cabeçalho/BM/nome/ID e valor conferidos por linha nos pixels. A mudança de fonte supersede Current balance, não prova equivalência nem autoriza pagamento ou leitura de modal. Preservar horários e fontes históricas quando faltar prova nova; a recuperação deve exigir cobertura completa antes de declarar H integral.
- A busca Accounts por nome e clique no controle exato da conta recuperam detalhes quando a URL antiga redireciona à lista. Na rota direta atual incluir `business_id`, `asset_id` e `payment_account_id` exatos em `business.facebook.com/latest/billing_hub/accounts/details/`; ausência do rótulo Digital Trust no AX não invalida a conta, mas os pixels devem confirmar URL/BM/ID antes da prova histórica. O canário do worker canônico deve retornar a conta e as transações corretas, não apenas HTTP/exit0.
- Se o histórico só existir no AX abaixo do viewport, rolar dentro do painel visível com ponto fresco da captura. Scroll por elemento fora de tela pode ser no-op. Conferir deslocamento real; após no-op pixel comprovado, escalar uma vez a foreground, sem repetir inputs já eficazes. Somente screenshot com transações legíveis autoriza prova D.

## Histórico de cobrança versus instrumento

Rota exercitada: `/act_{account_id}/activities`, `business_id` exato, `category=BUDGET`, janela `since`/`until` e campos `event_time,date_time_in_timezone,event_type,translated_event_type,extra_data`.

- `extra_data` pode ser JSON string. `type=payment_amount` e `new_value` numérico fornecem o valor em unidades mínimas, mas não o instrumento.
- No caso inicial, `ad_account_billing_charge`, `payment_amount` e `action=67` foram **idênticos para Advertising credit e cartão**. Portanto esse triplo não é filtro de cartão.
- Na revalidação API de `1563948130024693871`, a projeção completa do AdActivity (inclusive actor/application/object/tool) e as fontes suportadas `CALYPSO`, `TAO` e `TAO_AD_ACCOUNT` mantiveram a mesma representação de crédito e cartão na conta-controle Eggbev: actor Meta, object ACCOUNT, tool Other e nenhum campo de instrumento. As oito contas foram repaginadas; 92 eventos de cobrança não expuseram instrumento. Não repetir essas variantes como se fossem filtros de cartão. A rota histórica `/transactions` respondeu `100: Tried accessing nonexisting field (transactions)` no v26.0; isso é incompatibilidade de rota, não token inválido nem prova de impossibilidade global da API. Evidência histórica: `/root/mgs-agent/reports/meta-card-api-retry-1563948130024693871.json`; revalidar antes de generalizar a outras versões/rotas/contas.
- Manter internamente timestamp e vínculo de conta; proteger `transaction_id`. Nunca derivar cartão a partir do ID ou de um limiar de valor.
- Procurar evidência suportada de instrumento no registro da transação; se os campos consultados não a trouxerem, declarar a limitação daquele endpoint, não de toda a API. Não inventar rota/field privado como se fosse público.
- UI aprovada/screenshot: exigir método visível, status pago, valor/data e vínculo inequívoco à conta. Screenshot recortado sem nome pode ser associado somente por contexto humano explícito e reconciliação única com a sequência e a célula exata, documentando essa limitação.
- Se uma janela longa falhar, usar intervalos diários semiabertos no timezone da conta, esgotar cada um e deduplicar internamente; preservar checkpoint e respeitar quotas. Não repetir broad cursor indefinidamente.
- UI PC1: carregar `secure-remote-windows-automation` e seu fluxo de navegador real, adquirir lease compartilhada, descobrir janela/perfil e conta antes da consulta, preservar abas preexistentes e liberar lease em finally. Descobrir runtime/interpreter atuais; não copiar o runtime path de um helper histórico. Sem credenciais/cookies exportados, sem alterações de browser/security.

## Invoices e Pay now

Rota `/{business_id}/business_invoices`, paginação completa e projeção explícita:

`id,invoice_id,ad_account_ids,currency,amount,amount_due,payment_status,invoice_date,billing_period,due_date`

- Projeção default pode trazer apenas `id`: não concluir ausência de invoice porque o join por conta ficou vazio nesse retorno.
- Unir por IDs exatos contidos em `ad_account_ids`, não nome ou diferença de valores.
- No retorno exercitado `amount` veio em unidades mínimas; usar também `amount_due.amount_in_hundredths` e a moeda do objeto. Guardar total original e pendência como medidas distintas.
- Número de invoice, competência e status são exibíveis; não publicar invoice download URLs protegidas.
- Modal Pay now: ler rótulo e período da UI/imagem. Valor permitido para pagar agora não é, sem prova, invoice de mês anterior nem total devido; cartão selecionado no modal não comprova uma cobrança passada.
- Para conciliar saldo corrente do mês, ler balance + Insights diário/agregado por GET batch coerente, e juntar os pagamentos confirmados da mesma conta/janela. Se houver igualdade, qualificá-la como observação daquele snapshot. Diferença não prova taxa, atraso, outra invoice ou limite.

## Layout, mutação e validação Sheets

- Resolver `spreadsheetId`, `sheetId`, header, schema e ID de conta nas notas antes de qualquer write; os índices mudam quando colunas/linhas são inseridas.
- Resolver o layout de dez colunas pelos headers e contrato vigentes: conta, forma, default, última cobrança no cartão, invoice, saldo aberto da competência de invoices, média de três dias, Pay now, saldo a pagar e gasto mensal autorizado. Não fixar nomes de meses no procedimento: competência de invoices e competência de gasto são independentes e devem ser confirmadas na aba live. O tratamento detalhado de invoices está em `references/september-invoices.md`; D e Pay now exigem provas próprias e não se inferem de invoice ou saldo aberto.
- Grupo cartão e grupo linha separados, com faixas de contas e subtotais inequívocos. Se surgirem funding desconhecidos no novo escopo, manter bloco explícito; não enquadrar à força em cartão/linha.
- Manter `RAW` para textos e números; usar `updateCells.userEnteredValue.formulaValue` ou modo USER_ENTERED apenas para fórmulas intencionais. Totais monetários: `ROUND(SUM(...),2)`.
- Nome exato da conta permanece texto; billing link em `userEnteredFormat.textFormat.link.uri`, ID e fuso em `note`. Rota efetivamente mostrada pelo usuário: `https://adsmanager.facebook.com/adsmanager/billing_hub/accounts/details/?business_id=<BM_ID>&asset_id=<ACCOUNT_ID>`. Não substituir por `/adsmanager/manage/accounts?act=...` (Summary). O ambiente pode validar também a variante `business.facebook.com/latest/billing_hub/accounts/details/`; não acrescentar parâmetros opacos não provados.
- Snapshot imutável de valores, fórmulas, notas, link/format e estrutura antes de mudar. Para excluir linhas zero, selecionar somente zeros numéricos do campo mensal autorizado, reunir intervalos contíguos e deletar em ordem inversa após congelar IDs. Não excluir contas Meta.
- Uma resposta ambígua de insert/delete exige readback estrutural antes de retry. Se valores já chegaram e só validação/format falhou, não reaplicar os dados.
- Readback obrigatório: conjunto de IDs de todas as contas, valores/fórmulas completas, cálculo independente de subtotais/total, todos os links para conta/BM certos, moedas, notas de instrumento, cores efetivas de pendência e outras abas preservadas.
- Cores Google podem vir float32 e em `backgroundColor` mais `backgroundColorStyle` espelhado. Aceitar somente equivalência RGB em precisão demonstrada; não enfraquecer validações de conteúdo nem repetir writes já corretos.
- Toda atualização é snapshot datado até aprovação separada de recorrência; não alegar refresh automático ou pagamento executado.
