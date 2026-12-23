# Meta Facebook Login for Business — seleção de token

## Regra de decisão

Antes da escolha, ler o contrato operacional, o checkpoint e a política vigente de seleção de perfil/app apontada no registro institucional. Comparar a decisão aprovada com as referências instaladas antes de carregar o token: configuração ainda produtiva pode estar supersedida. A automação contínua, sozinha, não autoriza trocar a identidade planejada do token.

- Se a operação registra `one_user_access_token_per_manager_profile=true` ou exige um token separado por perfil pessoal anunciante, usar **User access token**. O fato de o uso posterior ser automatizado não converte essa arquitetura em system-user.
- Use **Business Integration System User access token** quando a unidade de identidade pretendida for o Business Portfolio cliente e seus ativos explicitamente delegados, com ações programáticas/automatizadas server-to-server ou necessidade de evitar reautenticação futura.
- Use **User access token** também quando as ações ocorrerem em tempo real a partir da interação do usuário, quando a API exigir permissão administrativa do usuário ou quando os ativos só estiverem acessíveis pelo perfil pessoal e não puderem ser delegados por um Business Portfolio cliente.

Trocar User por system-user em uma iniciativa existente é mudança de arquitetura, não otimização local; exige confirmação explícita do dono e atualização/supersessão do contrato canônico antes de continuar.
## Validar substituição de perfil antes do cutover

Use quando houver correção explícita do anunciante ou divergência entre seleção aprovada e binding instalado; não transforme este diagnóstico em introspecção obrigatória de pedidos rotineiros.

1. Resolva na fonte canônica a credencial existente, identidade esperada, app emissor e autoridade para validação/cutover. Preserve título literal informado pelo operador como referência de busca, mas confronte-o com o item ID canônico e a identidade retornada: rótulo do perfil ou do cofre não prova titularidade. Se a substituição já estiver aprovada no mesmo recorte, não peça novamente esse OK; ausência de autoridade exige o gate próprio, não fallback.
2. Carregue `ares-meta-common.py` e resolva somente o item aprovado, cache-first, desempacotando o retorno: `token, _ = common.get_token_from_1password(item_name)`. Antes do HTTP, exija `isinstance(token, str) and bool(token.strip())`, sem imprimir o valor: o helper retorna `(token, metadata)`, e passar a tupla inteira pode gerar `code=190` por autenticação malformada, sem provar expiração ou revogação. Diante desse erro em uma sondagem manual, confira primeiro o tipo e o desempacotamento, corrija a chamada local e repita somente o GET autorizado; não invalide cache, force refresh, troque credencial ou proponha OAuth com base nessa tentativa malformada. Em sondagem separada, configure `ARES_META_TOKEN_CACHE_PATH` antes de importar o módulo, usando cache protegido específico da identidade/app; não sobrescreva o cache do anunciante anterior nem use `force_refresh=True` por padrão.
3. Sob grant técnico aplicável, valide a própria credencial com `graph_get_credential_metadata(account_id, token)` e `graph_get_credential_metadata(account_id, token, inspect_token=True)`. Exija HTTP 200, identidade exata, tipo esperado, `is_valid=true`, emissor aprovado e igualdade do `user_id` entre as duas leituras. Nunca faça introspecção de token alheio, bypass do guard ou impressão do segredo. Persista somente a projeção sanitizada dos campos necessários.
4. Após o checker positivo da conta, faça `GET act_<ACCOUNT_ID>` com `id,name,business,currency,timezone_name,account_status,user_tasks`. Confirme fonte/hierarquia e Page exatas do pedido, com mapping e denylist quando aplicáveis; resolva o Page Access Token apenas em memória. Para BOT com resolvedor canônico, use `eggbev_page_identity.resolve(..., ensure_pbia=False)` na sondagem: GET da Page e disponibilidade de token são evidências distintas da existência da PBIA. PBIA vazia não prova falta de acesso à Page e não autoriza inicialização durante um teste read-only; essa camada pertence à preparação persistida autorizada.
5. Compare o resultado com conta, contrato v3, configuração do Engine e binding efetivo do runner, incluindo `app_key` e tier observado. Registre separadamente acesso aprovado e integração pendente; não copie o tier histórico de outro app nem sele o manifest com identidade antiga. Se faltar integração de código, conduza manutenção isolada com verificação própria antes de retomar a transação. O teste acima não comprova cutover, write de campanha ou serving.

Ao encontrar erro no perfil antigo, confira essa seleção antes de pedir reautenticação ao operador: recuperar uma identidade aposentada pode não ser necessário para o pedido atual. Não promova resultados de leitura a um procedimento de migração concluído.

Quando o `190/459` persistir no GET da conta e da própria identidade após conferir o valor atual do mesmo item aprovado (sem substituir o cache produtivo), e a mensagem da Meta exigir login no Facebook e cumprimento das instruções, trate como reautenticação humana do perfil, não como conta ausente ou falta de delegação. Peça ao titular que conclua a etapa no Facebook, sem pedir segredos no chat. Retome o mesmo pedido com GET do vínculo original antes de propor troca de credencial; qualquer alteração de produção mantém seu gate crítico.

Quando a Meta retornar `190/460`, não exija um `190/459` anterior. Confirme primeiro o perfil e o app aprovados, separados do binding instalado. Leia uma vez o item e o campo canônicos diretamente no cofre e compare o valor em memória com o cache vinculado, sem atualizá-lo: um refresh normal pode gravar no cache antes de validar o emissor. Registre somente se os valores coincidem, a versão do item e HTTP/código/subcódigo. Com o valor atual do cofre, teste `GET act_<ACCOUNT_ID>` e, sob grant técnico, `graph_get_credential_metadata(account_id, token)` para a própria identidade. Se ambos retornarem `190/460` com mensagem de sessão invalidada, classifique como falha de autenticação, não de delegação. Peça ao responsável autorizado uma nova credencial para o perfil e o app já aprovados, em staging no cofre, nunca no chat. Valide o candidato em leitura antes de propor qualquer troca produtiva; diferença entre cache e cofre, por si só, não autoriza cutover.

## Pré-requisitos do system-user

Antes de concluir a configuração:

1. Confirmar que o app está associado a um Business Portfolio sob controle integral da MGS/Tech Provider.
2. Confirmar que esse portfólio é separado do Business Portfolio cliente que delegará os ativos.
3. Confirmar que quem autoriza tem controle total do Business Portfolio cliente.
4. Validar no wizard que as contas de anúncio/Páginas/Instagram necessárias aparecem para delegação.
5. Não clicar em **Create** até reconciliar os ativos e permissões mínimos.

System-user muda a unidade de identidade: é um token por Business Portfolio cliente/configuração delegada, não um token por perfil pessoal anunciante. Se a operação foi desenhada como “um token por perfil”, reavaliar a arquitetura antes da escolha irreversível.

### Business Integration System User app-scoped

Um **Business Integration System User** criado pelo Facebook Login for Business pode existir apenas como identidade app-scoped/backend e não aparecer em `Business Settings → System users`, ao contrário de System Users manuais do portfólio. Nunca concluir que ele não existe pela ausência na UI: validar `me?id,name,client_business_id` com o token e, por um acesso administrativo, os edges `/{APP_SCOPED_SYSTEM_USER_ID}/assigned_ad_accounts` e `assigned_pages`. A integração é revogada pelo cliente em `Business Settings → Integrations → Connected apps`.

Ativos novos no Business Portfolio não entram automaticamente no grant existente. Um Admin User ou Admin System User pode atribuir tarefas ao app-scoped System User pelos endpoints `/{AD_ACCOUNT_ID}/assigned_users` e `/{PAGE_ID}/assigned_users`; Business Asset Groups também permitem onboarding programático. Automatizar somente ativos allowlisted e reconciliados por operação/gestor, sempre com pre-read, menor permissão e readback. Não usar Admin System User para Campaign Ops diárias nem autoatribuir todo ativo novo do portfólio. Repetir o OAuth apenas quando o consentimento/grant não puder ser ampliado por atribuição administrativa, quando os scopes mudarem ou quando a conexão tiver sido revogada.

### Reparar delegação de leitura de uma conta de anúncios

Use esta receita somente após aprovação específica para conceder leitura à conta exata; cadastrar uma thread ou pedir relatório não autoriza alterar permissões.

1. Valide o escopo da conta e autentique a aprovação na origem, vinculando uma resposta curta à pergunta que delimitou conta, System User existente, leitura somente e preservação do token. Com a identidade corporativa vigente, faça `GET /me?fields=id,name,client_business_id` e `GET /act_<ACCOUNT_ID>?fields=id,name,business,currency,timezone_name,account_status`. Diferencie identidade válida de grant ausente: uma recusa da conta não exige por si só outro token.
2. Use a rota administrativa de provisioning, separada do transporte de Campaign Ops e restrita aos alvos aprovados. Valide o administrador com `GET /me?fields=id,name`, o scope `business_management` em `/me/permissions` e a conta exata com `business,currency,timezone_name,account_status`. Não peça `client_business_id` a uma identidade User nem use a credencial administrativa como leitora de relatórios.
3. Leia integralmente `GET /act_<ACCOUNT_ID>/assigned_users?business=<BUSINESS_ID>&fields=id,tasks&limit=100`, seguindo os cursores. Calcule `tarefas_desejadas = tarefas_atuais ∪ {ANALYZE}` para o System User aprovado. Preserve uma comparação normalizada das demais atribuições, mas não imprima usuários alheios; ausência do alvo só é comprovada após paginação completa.
4. Antes do write, grave journal sanitizado com autoridade, conta, Business, System User, tarefas anteriores/desejadas e estado da tentativa. Se `ANALYZE` já existir, não envie POST. Caso contrário, faça um único `POST /act_<ACCOUNT_ID>/assigned_users` com `user`, `business` e `tasks=json.dumps(sorted(tarefas_desejadas))` no formulário; mantenha a credencial somente em memória e no header `Authorization: Bearer`. Não acrescente `ADVERTISE` ou `MANAGE` a um pedido somente de leitura. Se houver tentativa anterior ou resposta incerta, releia a atribuição antes de decidir sobre qualquer repetição.
5. Faça readback administrativo paginado, confirme a união esperada das tarefas e a preservação das demais atribuições. Depois repita o GET da conta pela credencial corporativa original, sem mudar a referência produtiva. Exija ambos os readbacks: POST aceito não comprova grant aplicado, e grant aplicado não comprova acesso do consumidor.
6. Registre nome, moeda e timezone efetivamente retornados. Trate uma divergência de fuso como dependência do relatório, não como autorização para alterar o fuso da conta ou copiar o período de outra operação. Concessão de leitura concluída não significa conta incluída no cron, coleta financeira validada ou entrega publicada; retome essas camadas pela rota própria e pelo mesmo pedido, salvo pausa ou mudança de escopo do operador.

### Acrescentar ADVERTISE a uma conta já delegada

Quando Rodolfo autorizar expressamente o reparo da conta para o pedido atual e futuros, persista em SHEIN a decisão em `SHEIN-US-DIRECT.json#/account_delegation_repair_authorizations/<account_id>` e registre/valide o apontador institucional. Vincule aprovação à pergunta original, conta, Business, System User existente, união mínima `ADVERTISE`/`ANALYZE`, origem e exclusões; use `repeat_approval_required=false` somente nesse recorte. Não reutilize a autorização de uma Page para a conta, nem de outra conta. Aprovação durável dispensa nova pergunta equivalente, mas não o pre-read/readback nem uma ordem comercial separada para cada campanha. Conta inicialmente sem atribuição segue os mesmos controles; não conceda `MANAGE` e não trate cadastro local ausente como falta de token. Essa persistência não comprova execução nem transforma o executor específico `page_provisioning` em provisionador de contas.

Exija confirmação crítica específica para a conta e o System User existentes; um pedido de campanha não autoriza alterar tarefas. Use a mesma separação de provisioning, pre-read paginado, journal antes do POST e readback com a identidade corporativa original descritos acima. Preserve as tarefas existentes e solicite somente a união com `ADVERTISE`, sem trocar token nem acrescentar `MANAGE`.

- Se o mesmo ativo tiver um pedido paralelo de relatórios, autentique a origem e leia o journal dessa rota: `ANALYZE` sozinho não cobre `ADVERTISE`. Use o mesmo lock de permissão do executor já ativo; espere a verificação do `ANALYZE` antes de calcular o delta separado de `ADVERTISE`, se aprovado na origem de campanhas. Confira a preservação das outras atribuições e do acesso corporativo, sem reaplicar a leitura nem tocar agenda. Se o executor já cobre `ADVERTISE`, não abra um segundo writer.

Para provar a identidade corporativa nessa rota use `common.graph_get('me', token, {'fields':'id,name,client_business_id'})`, não `graph_get_credential_metadata`: o helper de introspecção tem uma autorização própria e sua recusa não prova falha da conta. Se não houver executor específico de contas instalado, use a classe `ProvisioningTransport` já instalada com uma fronteira isolada que permita apenas a identidade administrativa, o GET da conta explícita e o edge `act_<ID>/assigned_users`; não chame o executor de Page com IDs trocados nem altere o guard operacional. Exercite negativos de outra conta, outro usuário, `MANAGE` e endpoint de campanha antes do plano; no apply, refaça a autenticação e o pre-read contra o plano. Com journal de POST existente, apenas reconcilie — nenhum retry automático. Uma confirmação pontual gera recibo e atualização do estado, não um grant durável para novas mutações.

Em extensão autorizada por uma lista explícita de threads, autentique a instrução e resolva cada thread pelo seu binding e mensagem humana originais. Confronte conta, Business e System User antes do plano; separe lock, journal e readbacks por conta, mantendo o mesmo pedido de origem. Reconcilie primeiro as contas já tratadas e escreva somente nas contas com tarefa ausente. Não trate a lista como autorização para outras contas, rotinas de relatório ou futuras mutações.

Antes do POST, salve a projeção normalizada ou digest das demais atribuições, para poder provar que permaneceram intactas mesmo se a sessão parar. Compare tarefas efetivas em dois lugares: GET paginado administrativo e `user_tasks` no GET corporativo da conta exata. Meta pode materializar `DRAFT` ao solicitar `ADVERTISE` junto de `ANALYZE`; numa atribuição inicial sem tarefas, solicitar somente `ADVERTISE` também pode resultar em `ADVERTISE`, `ANALYZE` e `DRAFT`. Aceite somente esses acréscimos implícitos no caso correspondente, com pedido mínimo comprovado, POST bem-sucedido, tarefas efetivas iguais nos dois readbacks e demais atribuições intactas. Registre-os separadamente do payload enviado. Se a verificação inicial rejeitar a normalização depois de um POST confirmado, retome só os GETs e compare com o mesmo journal; não repita o POST, não tente remover as tarefas às cegas e nunca aceite `MANAGE` como acréscimo implícito. Concessão concluída não comprova cadastro do executor, escolha da Page ou campanha criada.

### Reparar delegação de uma Página adicionada ao portfólio

Use esta sequência quando houver autorização explícita para corrigir permissões da Página; o pedido de campanha sozinho não autoriza atribuir ativos.

1. Resolva a Página pelos anúncios da campanha fonte, não por uma Page amostrada no cadastro. Preserve request, manifests e IDs já criados; consulte o estado antes de retomar, porque uma falha de preflight e uma execução parcial exigem ações diferentes.
2. Com a identidade corporativa vigente, consulte `GET /me/permissions`, `GET /{PAGE_ID}?fields=id,name,access_token` e `GET /{SYSTEM_USER_ID}/assigned_pages?business={BUSINESS_ID}&fields=id,tasks`. Percorra a paginação antes de afirmar ausência da Página. Separe scopes concedidos de delegação do ativo: erro `code=10` com scopes granted não prova necessidade de novo OAuth.
3. Confira primeiro os campos/edges permitidos pelo transporte da identidade administrativa; se o guard operacional não representar esse diagnóstico ou mantiver Page como GET-only, use o executor de provisioning autorizado, sem contornar o guard nem testar sucessivos itens do cofre pela mesma rota incompatível. Resolva internamente a credencial administrativa autorizada e valide-a por `GET /me?fields=id,name`, `GET /{PAGE_ID}?fields=id,name,business` e `GET /{PAGE_ID}/assigned_users?business={BUSINESS_ID}&fields=id,tasks`. Reserve `client_business_id` para validar uma identidade Business Integration System User: pedi-lo com User Access Token pode retornar `code=190` informando que o campo exige BISU, sem comprovar token inválido ou expirado. Classifique essa resposta pela mensagem sanitizada e pelo tipo de identidade antes de propor rotação, OAuth ou outro token; não repita o campo incompatível. Confira Página e portfólio exatos; não escolha credencial por título, antiguidade ou validade isolada. Use essa identidade somente para provisioning, sem mudar o token do runner ou ampliar a consulta para inventário global.
4. Leia a atribuição completa por paginação e filtre o System User exato antes de imprimir; exponha somente suas tarefas e a completude da consulta, pois outros usuários e cursores não ajudam a decidir esse reparo. Calcule `tarefas_desejadas = tarefas_atuais ∪ {ADVERTISE, ANALYZE}`. Antes de qualquer write, persista um journal sanitizado com mensagem/autoridade da aprovação, request original, Page, Business, System User e tarefas anteriores/desejadas. Valide a mensagem humana exata e seu vínculo com a pergunta de permissão; autorização para retomar a campanha não substitui aprovação de delegação.

   Quando a aprovação incluir expressamente pedidos futuros, registre a autorização durável no contrato da operação antes do reparo: delimite Page, conta, Business, System User, tarefas mínimas, origem da aprovação e exclusões; não amplie para outras Pages, contas, identidades ou campanhas automáticas. Em SHEIN, use `page_delegation_repair_authorizations[PAGE_ID]` com `repeat_approval_required=false`. Preserve backup, verifique que o diff contém somente a entrada autorizada e registre o apontador com `mgs-knowledge-control.py register`, seguido de `validate`. Não duplique essa autoridade em memória pessoal ou em uma regra com IDs na skill. Nos pedidos seguintes, consulte a autorização canônica e refaça as leituras de acesso/tarefas, sem pedir novamente a mesma aprovação dentro do recorte; aprovação persistida não prova que a delegação continua aplicada. Uma autorização apenas pontual permanece vinculada ao request, sem promoção implícita para uso futuro.
5. Se as tarefas necessárias já estiverem presentes, pule o POST e siga ao readback; reenviar uma atribuição já correta não acrescenta evidência. Caso contrário, envie `POST /{PAGE_ID}/assigned_users` com `user={SYSTEM_USER_ID}`, `business={BUSINESS_ID}` e `tasks=json.dumps(tarefas_desejadas)` como array JSON serializado no formulário. Mantenha a credencial administrativa em memória e no header `Authorization: Bearer`, nunca no journal ou na saída. Não conceda `MANAGE`, publicação, mensagens ou outras tarefas sem necessidade e autorização próprias. Registre no journal o HTTP e o resultado sanitizado; em resposta incerta, releia a atribuição antes de repetir, porque a Meta pode ter aplicado o write.
6. Faça dois readbacks: confirme a união esperada das tarefas pelo edge administrativo e repita `GET /{PAGE_ID}?fields=id,name,access_token` com a identidade corporativa original, sem trocar a credencial do runner. Exija ID correto e Page token disponível somente em memória; sucesso administrativo sozinho não prova que o runner terá acesso. Registre apenas `page_token_available=true|false`, nunca o valor. Depois retome o mesmo input com dry-run central, sem novas cópias implícitas. Se surgir outra falha, preserve o reparo como concluído no journal/checkpoint e diagnostique a nova etapa; não repita o POST de atribuição nem peça novamente a mesma permissão.

### Executor administrativo isolado e compatibilidade do guard

Quando houver grant canônico exato e ordem explícita para resolver a lacuna de provisionamento, separe a manutenção administrativa da transação de campanha. O módulo instalado `ares_campaign_v3.page_provisioning` representa essa fronteira: `PYTHONPATH=/root/mgs-agent/scripts python3 -m ares_campaign_v3.page_provisioning --request-id <request-original> --page-id <Page-exata> --maintenance-message-id <ordem-humana>`, primeiro sem e depois com `--confirm-execute`. Não trate o módulo como executor universal: ele exige o `initial_request_id` do grant e mensagens de aprovação/manutenção compatíveis; rejeição de outro pedido exige resolver suporte, não adaptar IDs nem reutilizar autoridade alheia.

Preserve o transporte normal de Campaign Ops e seu bloqueio de POST de Page. O transporte administrativo separado deve validar grant/conta/Business/Page/System User e mensagens/permissão live, carregar somente a identidade administrativa já vinculada ao diagnóstico em cache isolado, validar identidade/scopes/ownership, completar a paginação e comparar a união exata de tarefas. Persistir intenção antes de um único POST, sem retry automático; conferir as tarefas e o digest das demais atribuições e exigir acesso da identidade corporativa original. Não usar HTTP ad hoc, alterar o guard ou substituir a identidade de campanhas. Execute os negativos de boundary e preservação em `tests/test_ares_page_provisioning.py`, confira que o guard produtivo continua negando o mesmo POST e conclua inventário/REPORT-INFRA antes de retomar o runner central.

Uma falha de pós-processamento após o reparo não reabre o provisionamento: confira state/checkpoint/provas e retome somente o mesmo request e IDs. Registre separadamente reparo administrativo, QA e publicação; ausência do módulo ou testes offline verdes não comprovam efeito Meta.

Não confunda acesso restaurado com campanha concluída: quota, comparação semântica, renderer QA e ativação continuam sendo etapas independentes.

Fontes oficiais do payload: Meta, [System User Permissions](https://developers.facebook.com/docs/marketing-api/system-users/guides/permissions/) e [Pages — Business Management APIs](https://developers.facebook.com/docs/marketing-api/business-asset-management/guides/pages/).

## Páginas próprias versus compartilhadas

- Não exija que uma Página externa vire propriedade do Business Portfolio cliente apenas para usar um Business Integration System User token. Ativos próprios **ou compartilhados** podem ser usados, mas o app recebe somente os ativos explicitamente designados na autorização.
- Para Página de anunciante/cliente, prefira **Request shared access**, confirme a aprovação e conceda apenas as tarefas necessárias. Use **Add an existing Facebook Page** somente quando a transferência/centralização de propriedade for realmente pretendida.
- Preserve propriedade na origem para reduzir acoplamento administrativo e facilitar revogação, mas não prometa isolamento absoluto: restrições de Página ainda podem afetar anúncios, contas e outros ativos relacionados segundo a aplicação de políticas da Meta.
- Antes do login, confirme que Página e conta de anúncios estão visíveis no mesmo Business Portfolio cliente e que o autorizador tem controle total desse portfólio.

## Seleção de tipos de ativos

Selecionar um tipo o disponibiliza no fluxo de autorização. A caixa **Asset Required** é que obriga o usuário a conceder pelo menos um ativo daquele tipo no login. Aplique privilégio mínimo: não exponha tipos sem uso; use tipo opcional ou configuração separada quando a necessidade não for universal.

- **Instagram accounts:** não selecionar apenas porque haverá posicionamento no Instagram. Quando o anúncio usa a própria Página como identidade/voz no Instagram e não há conta profissional conectada para administrar, `Pages` cobre a identidade necessária; selecione Instagram somente para uma conta profissional real que a integração precise acessar.
- **Pixels:** quando apenas uma operação usa um pixel compartilhado, pode ser selecionado com **Asset Required desmarcado** em uma configuração geral; durante a autorização relevante, conceda explicitamente o pixel. Para campanhas que criam ou alteram ad sets com `pixel_id`, validar a permissão real sobre o pixel e seu compartilhamento com cada ad account. Uma configuração dedicada continua preferível quando for necessário isolar acesso.
- **Catalogs:** selecionar somente para fluxos de catálogo/dynamic ads.

## Permissões para configuração Ares Ads

Para uma configuração dedicada a Campaign Ops/Marketing API, comece pelo conjunto mínimo:

- `ads_management`
- `ads_read`
- `business_management`
- `pages_manage_ads`
- `pages_read_engagement`
- `pages_show_list`

### Leitura de engajamento de posts usados em anúncios

- No fluxo normal de prova social, usar diretamente a identidade da própria Page para ler posts/reactions/comments/shares. Resolver o Page Access Token uma vez por Page por `GET /{PAGE_ID}?fields=id,name,access_token`, validando o ID retornado; reutilizá-lo somente em memória durante o request e agrupar posts únicos da mesma Page em Graph Batch de até 50. Não começar pelo token corporativo nesse endpoint para depois corrigir um erro conhecido.
- Marketing API, conta, campanha, ad set, anúncio e creative continuam usando a credencial corporativa canônica. A identidade da Page é uma rota de leitura, não um cutover de token nem ampliação de permissões.
- Cada leitura de post deve pertencer à Page resolvida; posts de Pages diferentes exigem resolução e batch separados. Não consultar `/debug_token`, refazer OAuth ou descobrir permissões no pedido rotineiro quando a rota da Page funcionar; esses passos ficam reservados ao diagnóstico de falha real.
- Se GET do post/reactions/comments/shares retornar `code=10` citando `pages_read_engagement` ou Page Public Content Access, não concluir ausência de scope apenas pela mensagem. Conferir `/me/permissions` e a atribuição da Page ao System User.
- Quando `pages_read_engagement` já estiver `granted`, obter internamente o Page Access Token da própria Page por `GET /{PAGE_ID}?fields=id,name,access_token` usando o token corporativo autorizado; repetir a leitura dos mesmos posts com essa identidade da Page. Manter o token derivado apenas em memória, sem imprimir ou persistir.
- Classificar como contexto de autorização inadequado para o endpoint quando a consulta corporativa falhar e a mesma consulta com Page token retornar HTTP 200. Não reautorizar OAuth, ampliar permissões, trocar credencial produtiva nem solicitar Page Public Content Access nesse cenário.
- Continuar usando o token corporativo para Marketing API; o Page token derivado atende somente a leitura Page/Post account-scoped. Readback exige os mesmos post IDs e contadores reais; `shares` ausente significa indisponível, não zero.

`ads_read` cobre Ads Insights; não adicionar `read_insights` apenas para relatórios de anúncios. Não misturar permissões de bot, Messenger, publicação orgânica, moderação, lead forms ou Instagram em uma configuração de Ads quando esses fluxos não fazem parte do escopo. Remover esses itens da configuração não revoga permissões globais do app nem altera outras configurações existentes.

O conjunto mínimo é recomendação de governança, não bloqueio técnico. Se todas as permissões selecionadas já tiverem Advanced Access vigente e o dono autorizado decidir conscientemente criar uma configuração ampla para múltiplos fluxos do mesmo app, manter o conjunto ampliado não inicia nova revisão nem executa ações por si só. Registrar que o trade-off aceito é maior escopo no consentimento/token e maior superfície de impacto; não alegar App Review adicional sem evidência do dashboard.

Antes de criar, reconciliar o contador exibido pelo seletor com a lista visível; dependências automáticas podem acrescentar permissões. Nunca clicar em **Create** com item não identificado.

## Migrar uma operação de User token para BISU

1. Leia o contrato e todas as referências atuais de credencial antes de tocar no cutover. Preserve o User token vigente como rollback; nunca o sobrescreva com o candidato.
2. Em operação multi-gestor, monte primeiro uma matriz `gestor → contas → Pages → Pixels → Instagram → Business Portfolio`. Com o token vigente, confirme `business`/ownership em batches account-scoped; uma conta apenas descoberta no Business Portfolio não entra automaticamente no Ares sem gestor, operação, tracking, modos e autoridade resolvidos.
3. Classifique cada ativo como `owned` ou `shared`. Para ativo externo, solicite acesso compartilhado; nunca faça claim ou transfira ownership silenciosamente para simplificar o BISU.
4. Sonde o BISU candidato com `/me` e GETs diretos dos mesmos IDs pelo helper canônico. Classifique a recusa pelo código, subcódigo e mensagem sanitizada da Meta, não pelo HTTP: um `400` pode exigir verificação de login em vez de indicar falta de delegação. Só conclua que falta grant após validar a identidade pretendida e conferir a atribuição do ativo exato pela rota autorizada. Se a Meta exigir login interativo para um perfil pessoal, peça a verificação ao titular apenas se aquele perfil já for o aprovado para a operação. Preserve as referências produtivas; não troque token, conceda permissões ou peça novo OAuth por inferência.
5. Autorize somente os ativos mínimos da operação. Defina conscientemente a granularidade: um System User amplo simplifica automação, mas aumenta blast radius e torna a autoria Meta comum; System Users/autorizações separados por gestor reduzem impacto. Em ambos os casos, preserve attribution local por `request_id + gestor + conta`.
6. Armazene o novo token em item próprio no cofre e valide `/debug_token`, App ID, `client_business_id`, scopes, conta, Página, Pixel, timezone, moeda, saúde e headers de uso. Não persista token ou Page token em contrato, state ou audit.
7. Execute smokes read-only e dry-run; só então atualize referências canônicas, caches e allowlists de forma atômica. Um canário `PAUSED` é uma autorização de write separada e não fica implícito na migração da credencial.
8. Reporte o benefício correto: BISU melhora identidade server-to-server, estabilidade e independência de reautenticação humana. Se app, conta e `ads_api_access_tier` permanecerem iguais, não alegue aumento do teto principal da Marketing API; User e BISU continuam sujeitos aos limites account/app/BUC e diferem principalmente na camada de identidade e em certos limites Graph/Pages.

## Aposentar ou excluir credenciais do cofre

1. Comece por um inventário seguro do cofre: liste somente item ID, título, categoria, status e presença/comprimento dos campos secretos. Nunca imprima o valor de token, App Secret ou credential.
2. Cruze título **e** item ID contra scripts, contratos, contas, configuração do Engine, skills, crons, systemd e perfis ativos. Classifique referências de produção separadamente de audit, snapshot, backup, script one-shot e metadata de rollback; `zero refs no Ares` não prova ausência de consumidor externo.
3. Faça readback vivo antes da remoção. Use `/me` para validade/identidade e `/debug_token` para App ID, User ID, validade e expiração; compare o substituto por identidade, app, `client_business_id`, scopes e acesso direto às contas/Páginas/Pixels exatos. Token inválido e sem referência ativa pode ser removido; token válido de outra operação exige auditoria própria.
4. Nunca delete um item misto só porque o User token deixou de ser usado. Se o mesmo item também guarda App Secret, Configuration ID ou credencial de provisioning, preserve o item e trate a remoção do campo `credential` como ação separada.
5. Quando o substituto usa **outra identidade**, preserve o token antigo até um canário de write `PAUSED` separadamente autorizado confirmar campanha, ad set, anúncios, Page, Pixel e lineage. Quando token antigo e novo têm o mesmo System User, app e scopes, exija ainda readback do ativo e registre conscientemente a perda de rollback antes de retirar o grant antigo.
6. `op item delete <ID> --vault <VAULT>` envia o item para **Recently Deleted**, recuperável por 30 dias; `--archive` apenas arquiva. Faça pre-read de ID+título, execute pelo ID e confirme que `op item get <ID>` falha enquanto todos os keepers continuam presentes.
7. Diferencie três ações: remover do cofre, revogar o token na Meta e remover o app em `Connected apps`. Excluir o item do cofre não revoga o token remoto; remover a conexão pode invalidar todos os grants relacionados e nunca é consequência implícita de uma limpeza no 1Password.
8. Depois da remoção, atualize metadata de rollback para refletir `Recently Deleted`, registre se houve ou não revogação Meta, valide a credencial substituta por readback e deixe explícitos os itens preservados e por quê.

## Comparar apps e decidir cutover

Ao comparar um app novo com o app operacional, siga esta ordem:

1. Identifique nome e App ID de ambos. Se a captura não mostrar a identidade, trate o app como não identificado e não associe um ID por semelhança.
2. Separe quatro evidências que não são equivalentes:
   - **App Dashboard:** `Approved`/`Renewed` prova o nível concedido à permissão ou feature no app.
   - **`/debug_token`:** prova validade, App ID e scopes concedidos ao token; não prova Advanced Access do app para usuários externos.
   - **Header vivo:** `ads_api_access_tier=standard_access` em resposta da conta prova o tier operacional da Marketing API; aprovação visual sem esse readback ainda não fecha o runtime.
   - **Readback do ativo:** conta, Page, Instagram e pixel acessíveis provam somente a delegação efetiva daquele token sobre aqueles ativos.
3. Normalize os nomes e calcule interseção, itens exclusivos e contagens por código, não de cabeça. Exclua ou rotule separadamente features como `Business Asset User Profile Access` e scopes automáticos como `public_profile`, para não comparar categorias diferentes como se fossem permissões OAuth idênticas.
4. Classifique cada item exclusivo pelo fluxo que ele habilita. Não atribua ganho de Campaign Ops a permissões de outro produto:
   - `instagram_content_publish`: publicação orgânica;
   - `instagram_manage_comments`: comentários e menções;
   - `instagram_manage_messages`: Direct inbox/CRM;
   - `instagram_manage_insights`: métricas orgânicas da conta e conteúdo;
   - `pages_user_timezone`: personalização e horário de mensagens no Messenger.
   Essas permissões não melhoram criação, entrega, revisão, ROI ou Ads Insights de campanhas apenas por estarem aprovadas.
5. Compare tier e quota separadamente das permissões. Se ambos os apps retornarem `standard_access`, substituir um pelo outro não aumenta o teto principal da Marketing API. Uma divisão real de consumidores entre apps pode isolar parte do uso por app+conta, mas só declare ganho depois de tokens distintos e headers vivos mostrarem a separação; mover todos os consumidores apenas transfere a mesma carga.
6. Antes de recomendar migração global, compare o benefício específico com o custo do cutover. Tokens são vinculados ao app e não são reaproveitados: emitir/autorizar novos tokens, reconciliar ativos, atualizar referências 1Password/configurações/cache/allowlists, executar smokes read-only/dry-run e validar conta, Page, Instagram, pixel e header vivo. Objetos de campanha existentes permanecem, mas a identidade da aplicação que os opera muda.
7. Prefira coexistência controlada: mantenha o app validado em produção, valide o novo em uma conta não crítica e faça canário `PAUSED` somente com autorização de write própria. Use o novo como contingência ou app dedicado a Instagram/Messenger quando esse for o benefício real; não faça cutover apenas porque a lista de permissões é maior.

Reporte a conclusão primeiro, depois um bloco alinhado com tier, validação viva, itens comuns e exclusivos. Declare explicitamente quando App ID, token ou header do novo app não estiverem disponíveis.

## Fonte oficial

- Meta, Facebook Login for Business: https://developers.facebook.com/docs/facebook-login/facebook-login-for-business/

A documentação oficial define User token para ações em tempo real baseadas na entrada do usuário e Business Integration System User token para automação contínua, server-to-server e Ads Insights automatizado.
