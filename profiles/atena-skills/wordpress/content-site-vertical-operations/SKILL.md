---
name: content-site-vertical-operations
description: "Use when MGS WordPress content or authors need safe changes."
version: 1.1.0
author: MGS Digital Corp
license: Proprietary
metadata:
  hermes:
    tags: [wordpress, seo, editorial, mgs]
    related_skills: [content-publish-wordpress, content-editorial-image-workflows]
---

# content-site-vertical-operations

## When to Use

Use esta skill para preflight de acesso editorial, lotes SEO por categoria, alterações de autores e mudanças editoriais em WordPress, inclusive quando **vertical, país ou idioma diferirem** dos registrados no `data/sites.json` ou na configuração técnica ativa.

**Na retomada:** separe autorização da operação, capacidade da identidade, segurança do save/inverso e confirmação pública. Se a gestora autorizar expressamente um ajuste localizado de tema, template ou renderer dentro da autoridade vigente, substitua a pendência de aprovação no checkpoint e na planilha, sem pedir de novo nem promover o artigo. Trabalhe a partir da primeira etapa ainda não provada: ensaie ou execute só o delta aprovado e mantenha as correções independentes em andamento. Prefira um inverso que restaure os componentes existentes sem exigir exclusão protegida, nova credencial ou novo transporte; se um desses atos for indispensável, delimite apenas esse gate. Uma prova local não comprova a rota de produção, e uma falha de acesso ou de contenção não revoga a autorização editorial.

Exemplos:

- domínio configurado como `gb/cc/en`, mas Rodolfo pede `br/car/pt-BR`;
- nova vertical em site já usado por outro produto editorial;
- REC+P1 adaptado por referência fora da vertical padrão do site;
- criação de categoria/tags para nova vertical antes da publicação.

## Autoridade da gestora de conteúdo

### Correção permanente — execução sem reautorização e comunicação nas threads

Consulte a autoridade permanente em `data/atena/editorial-manager-authority.json`. Aplique-a em threads atuais e futuras, inclusive retomadas de pedidos de Raquel: ela já é solicitante e decisora autorizada para Content Operations e dependências localizadas cobertas pela fonte canônica. Execute os pedidos dela nesse escopo sem pedir nova autorização a Rodolfo ou a outro agente e sem converter falha técnica rotineira em nova aprovação editorial. Atena investiga, corrige, valida e entrega o resultado na própria thread de origem; não substitua essa responsabilidade por uma cadeia de encaminhamentos nem apenas oculte a cadeia da conversa.

Não mencionar, marcar, chamar ou anunciar encaminhamento a Zeus nas threads humanas como etapa rotineira, nem citar seu nome como ressalva automática. A ausência de uma menção não elimina um gate obrigatório: se houver dependência realmente protegida, explicar somente a ação concreta bloqueada e a decisão necessária ao humano competente, preservando a coordenação interna obrigatória sem expô-la como tarefa da gestora. Não ampliar permissões, alterar credenciais, estrutura protegida ou Finance/Router por interpretação desta correção. Pedido explícito posterior de Rodolfo para uma notificação específica é tratado apenas no escopo desse pedido.

Esta regra supersede qualquer leitura dos passos de apoio técnico abaixo ou dos packs históricos de SOUL que exija handoff público, espera automática por outro agente ou repetição de autorização para rotina já delegada. As rotas de segurança obrigatórias permanecem internas e não são uma nova exigência de aprovação da gestora.

Trate pedidos editoriais de Raquel Oliveira como autorizados dentro de Content Operations: ela pode solicitar produção, revisão, categorias e publicação, quando esse for o status pedido, sem uma nova aprovação de Rodolfo para a mesma rotina. Consulte a fonte canônica `data/atena/editorial-manager-authority.json` e as permissões vigentes. Se faltar integração mínima de um portal MGS permitido, confirme os dados reais, registre e valide o `site_key` antes do primeiro write editorial; não transforme uma dependência técnica resolvível em nova exigência de autorização editorial. Não transforme uma falha no fluxo REST de Editor em encaminhamento técnico automático: investigue os mecanismos já disponíveis e autorizados, mantendo a resolução e o QA sob responsabilidade da Atena. Leve diretamente a Rodolfo somente um bloqueio real de decisão, credencial, permissão ou Critical Subset, delimitando o alvo e a decisão necessária; não amplie acesso nem improvise transporte para contorná-lo. Credenciais, elevação de função, plugin/runtime, mudanças estruturais, Critical Subset e restrições de Finance/Router permanecem sujeitos aos próprios gates.

### Continuidade autorizada e apoio técnico

Quando Raquel ordenar seguir ou concluir um pedido ContentOps já delimitado, execute as correções localizadas cobertas pela autoridade vigente, inclusive idioma, autoria, dados estruturados, categorias e sitemaps. Para cache seletivo, diferencie a aprovação de uma lista fechada da ordem expressa que, conforme a autoridade canônica, delega selecionar as renovações pontuais necessárias à entrega sem confirmação por URL. Na primeira, vincule a resposta ao conjunto e às camadas da proposta imediatamente anterior; ela não precisa repetir os literais. Uma troca de slug não transfere a autorização de cache do alias para a nova canônica: peça confirmação só para os novos alvos comprovadamente obsoletos e reúna-os em uma única pergunta. Na segunda, vincule cada alvo literal recém-diagnosticado à ordem vigente e prove a necessidade, a camada e a regenerabilidade antes de escrever, sem pedir novo aval individual dentro do recorte delegado. Fora do recorte comprovado, pare somente a cópia ou dependência que exige decisão própria; continue o restante autorizado. Nenhuma das duas rotas autoriza purge global, expansão de acesso ou alteração de configuração.

Execute a continuidade nesta ordem:

1. Recupere o saldo por objeto e critério no índice/checkpoint e nas provas mais recentes. Preserve as etapas concluídas e identifique a primeira operação sem comprovação; não refaça toda a auditoria quando a causa e o acesso faltante já estiverem demonstrados. Em resposta humana numerada ou com decisões diferentes por portal, associe cada decisão ao item anterior e separe os alvos liberados dos que aguardam ação humana. Se Rodolfo assumir uma transferência e disser que avisará, registre esse alvo como aguardando aviso, sem iniciar a migração nem presumir sua conclusão; continue os reparos independentes explicitamente liberados. Antes de aplicar essa espera numa retomada, confira decisões posteriores: se a orientação vigente permitir tentar o WordPress existente e aguardar a migração somente caso essa rota não resolva, preserve a condição e investigue apenas esse acesso já autorizado. Não transforme uma espera condicional em obrigação de migrar nem mantenha a pausa antiga como se não tivesse sido delimitada. Ao retomar após o aviso, recertifique instalação e acesso antes de reutilizar o vínculo técnico anterior, pois a migração pode mudar a origem.
2. Execute a operação pela rota disponível e autorizada, investigando alternativas já permitidas antes de declarar bloqueio. A capacidade insuficiente da Atena não invalida a autorização de Raquel. Somente se uma dependência concreta exigir outro executor pela rota institucional, coordene o recorte internamente, sem menções ou handoff público na thread humana e sem nova aprovação genérica. Inclua autoridade humana, alvos/IDs/URLs, evidências atuais, menor alteração pretendida, campos a preservar, canário/readback e writer exclusivo. Solicite execução do reparo delimitado, não apenas outra avaliação de prontidão nem nova aprovação genérica.
3. Preserve a resolução na origem e avance a primeira etapa ainda sem comprovação. Se o passo anterior realmente exigiu coordenação interna, verifique a mensagem exata e registre o executor exclusivo, sem transferir ao humano o acompanhamento. Não transforme esse caso excepcional em etapa obrigatória de todo pedido; isso recria a cadeia de encaminhamentos. Regra salva, solicitação entregue e apoio anunciado não executam a correção.
4. Confira recibos por ID e faça QA independente na URL pública normal antes de atualizar os critérios correspondentes. Uma sequência de saves não é uma transação do lote: se parar, reconcilie o prefixo confirmado e preserve o que já foi entregue. Se o gate recusou antes da intenção, confirme a ausência de intenção e a pré-imagem ainda intacta; só retome aquele ID com nova evidência de que a causa mudou. Se houve intenção e o retorno se perdeu ou foi inválido, trate a gravação como incerta, não como falha: mantenha a trava do escritor e reconcilie o ID por leitura independente antes de decidir, sem reenviar. Se a revisão já estiver gravada, prossiga apenas com os critérios públicos ainda pendentes. Ao integrar a planilha e o relatório, conte separadamente revisões salvas no WordPress e revisões verificadas na URL normal e no sitemap, quando exigido. A versão anterior também pode abrir e constar no sitemap. Confirme por leitura a atualização do relatório.

Não transforme falta de capacidade de execução em falta de autorização da gestora, nem deixe a continuação aguardando nova aprovação editorial. Salvar uma correção de procedimento não substitui retomar o pedido operacional já autorizado. Mantenha a conversa, a coordenação e o QA final com Atena, sem obrigar Raquel ou Rodolfo a coordenar agentes ou repetir o comando.

Ao explicar uma manutenção a Rodolfo, apresente primeiro o defeito em linguagem comum, o objeto que precisa mudar e o que será preservado; só depois descreva o acesso necessário. Defina termos como schema e sitemap na primeira ocorrência, em vez de abrir com WP-CLI, PHP ou uma lista de credenciais. Se o servidor for administrado por um parceiro e Rodolfo não tiver acesso, não coloque obter ou compartilhar credenciais como única saída: diferencie acesso existente para Atena de execução pelo administrador responsável. Apresente a execução pelo parceiro apenas como alternativa, sem afirmar que ele dispõe de um canal confirmado ou que já foi acionado; qualquer contato e intervenção seguem a autoridade vigente.

Não troque identidade, eleve permissões ou improvise transporte para contornar um bloqueio. Aplique gates críticos somente quando a operação concreta realmente os exigir, nunca como ressalva genérica para reabrir uma autorização já concedida. Os limites canônicos de credenciais, permissões, runtime crítico e Finance/Router continuam inalterados.

## Conclusão pública e renovação seletiva de cache

**Regra aprovada em `1564682255702687765`, corrigida por Rodolfo em `1564683223232159856`: uma publicação ou alteração só está concluída quando a versão atual estiver comprovada na URL pública normal; a própria Atena resolve a renovação de cache, sem encaminhamento rotineiro ao Zeus.** Mapear as URLs realmente afetadas, verificar a invalidação automática e, se falhar, investigar a causa, executar a correção seletiva segura dentro da autoridade vigente e revalidar até o resultado público. Exigir leitura de visitante sem login/query especial e QA desktop/mobile quando houver apresentação visual; sem OK por REST/publish, query-buster ou envio de handoff isolados. Não limpar o site inteiro, refazer texto ou repetir purge cegamente. Aplicar o procedimento e os gates completos de `references/targeted-cache-readonly-diagnostics.md`, seção **Regra ativa de conclusão pública**. Raquel mantém a conversa e os pedidos com Atena, dona da resolução ponta a ponta. Só um bloqueio real de decisão, credencial, permissão ou Critical Subset deve ser explicado diretamente a Rodolfo; não esperar Zeus como etapa padrão nem ampliar permissões por inferência.

## Regra central

Não publique conteúdo com configuração incompatível de país/língua/vertical.

Se o site key existente conflitar com o pedido atual:

1. Informe o conflito de forma objetiva.
2. Confira se o pedido e a autoridade vigente já cobrem a adaptação editorial; solicite decisão adicional somente para uma mudança de escopo ou ação sujeita a gate próprio, não para repetir a autorização da gestora.
3. Preferir criar um **novo site_key específico** para a vertical/idioma, em vez de sobrescrever o site_key existente.
4. Reusar domínio, credenciais e publishing user apenas quando a autorização cobrir essa extensão.
5. Reportar no final qual site_key, categoria e tags foram aplicados.

## Padrão seguro de novo site_key

Antes de criar ou reutilizar um `site_key`, resolva a tupla **domínio exato + idioma + país + vertical** para um único contexto compatível. Não selecione o primeiro registro do domínio: um portal pode atender mercados e idiomas diferentes. Registre a rota por artigo e mantenha o ID da categoria explícito no manifesto; `default_category` não substitui essa resolução.

Ao revalidar um alvo cujo registro canônico mudou de posição, resolva-o pelo identificador imutável e pelo hash exato já aprovado, dentro da coleção canônica indicada. Exija ocorrência única e confira domínio, instalação, owner e caminho; registre a nova posição em um binding local sem editar a evidência histórica. Não use o índice do array como identidade nem aceite apenas coincidência de domínio, pois inserções deslocam registros sem mudar seu conteúdo. Se o conteúdo/hash mudou de fato, reconcilie a mudança antes de operar; não repine nem desative o guard para fazê-lo passar.

Ao criar uma variação para novo país/idioma/vertical:

- preserve o key existente sem alteração destrutiva;
- crie um key nomeado pelo domínio + vertical + país, por exemplo `eggbev_car_br`;
- copie apenas campos técnicos estáveis: `domain`, `wp_url`, `credentials_ref`, `publishing_user`, `wp_path`, regras de hide quando aplicável;
- ajuste os campos editoriais/taxonômicos:
  - `country`;
  - `language`;
  - `verticals`;
  - `default_category`;
  - `default_button_color` quando o modelo de CTA exigir.

## Acesso WordPress dedicado da Atena

A Atena usa a identidade WordPress dedicada `atena`, por padrão com função `editor`, nos domínios ativos do portfólio. A credencial REST é exclusiva por domínio e deve ser resolvida no vault `MGS Conteúdo` pelo item exato `Atena WordPress - <domínio>`, campo `WordPress API / wp_app_password`.

Antes de integrar um novo `site_key`, publicar, rotacionar credencial ou diagnosticar erro `401`, carregue a referência canônica de acesso dedicado da skill `content-publish-wordpress`. A existência dessa credencial não libera o domínio para automação: `data/sites.json` continua sendo o gate técnico. Nunca usar a senha normal no REST, reutilizar Application Password entre domínios, elevar a Atena a Administrator ou expor qualquer segredo.

Em lookup de acesso por portal, resolva primeiro o título ou ID exato já apontado pela fonte canônica. Se o preflight informar referência ausente ou ambígua, confira quais famílias de título o resolver realmente consulta antes de concluir falta de acesso: um helper restrito ao item administrativo não testa automaticamente `Atena WordPress - <domínio>`. Carregue a referência de acesso dedicado, resolva o item exato do domínio permitido e execute o smoke somente leitura com a identidade, ID e função previstos; consulte um item administrativo histórico somente quando houver ponteiro canônico e autorização para aquela identidade. Não copie credenciais, troque de identidade ou amplie a busca por tentativa. Se precisar filtrar metadados de uma listagem, selecione correspondências exatas dos itens autorizados antes de imprimir qualquer resultado; substring de marca ou domínio-base também captura subdomínios e serviços fora do pedido. Retorne somente metadados mínimos dos alvos permitidos, nunca o inventário bruto nem valores de campos de credencial. Registre separadamente falha do resolver, autenticação comprovada e operação de manutenção disponível, pois um erro de lookup não prova ausência de login nem necessidade de migração. Ausência de menção a SSH/WP-CLI no item consultado prova apenas que aquela referência não certifica esse transporte, não que nenhum acesso de manutenção exista.

## Preflight de rewrite institucional/SEO

Se a equipe técnica já tiver aplicado uma promoção de função expressamente autorizada por Rodolfo, valide a mensagem humana real, a evidência técnica, o item dedicado e `users/me`/leitura nativa antes de adaptar o client. Restrinja a compatibilidade ao domínio, usuário/ID e função exatos confirmados; mantenha o padrão Editor nos demais alvos. Não rebaixe a conta para satisfazer um assert legado, não repita a promoção nem rotacione credenciais. Disponibilidade de Administrator não autoriza operações fora do escopo e não registra automaticamente metas de resultado no REST: abilities de consulta e schema devem ser validados separadamente da análise/persistência real.

Para publicar um ID quando houver filas nativas do WordPress ou saída renderizada de data dinâmica, consulte [Publicação editorial — efeitos nativos e reconciliação](references/scoped-publish-native-derivatives.md).

Antes de editar páginas ou posts existentes:

1. Resolver o domínio para um `site_key` exato em `data/sites.json` antes de qualquer write.
2. Validar o item dedicado pelo título exato, conferindo sem imprimir segredo: `site_domain`, `wp_user_id`, função esperada (`editor` por padrão; exceção exata somente com a promoção autorizada e verificada acima), usuário e presença de `wp_app_password`.
3. Fazer o smoke autenticado somente leitura definido na referência de acesso dedicado, usando `wp_curl_auth_http`; registrar apenas HTTP, tipo JSON e campos esperados.
4. Identificar post type e ID reais pelas rotas públicas (`posts`, `pages` ou CPT), pois a URL não prova o endpoint de atualização.
5. Capturar o baseline no HTML/DOM público final. Para corpo editorial, preferir `article .post_content`, `article .entry-content` ou o seletor específico do tema; não aceitar `.content_wrap` amplo sem validar uma amostra, porque o tema pode reutilizá-lo no menu mobile e gerar falso “sem Lorem” ou links errados.
6. Excluir navegação de posts, related widgets, breadcrumbs, metadata e menus da contagem/extração editorial, mesmo quando apareçam dentro de `article`.
7. Ler `meta[name="robots"]` e canonical no DOM público, não apenas em `yoast_head_json`: MU plugin, tema ou edge podem impor `noindex,nofollow` enquanto o REST mostra `index,follow`. Preservar a política de indexação pedida e conferir novamente no readback pós-write.
8. Só então preparar o payload e o QA de produção.

**Gate independente:** credencial válida e smoke REST `200` provam autenticação, não ativação editorial. Se não houver `site_key`, não improvise PUT/POST autenticado direto nem crie configuração por inferência. Para lotes editoriais solicitados pela gestora Raquel, a autoridade permanente de Rodolfo em `data/atena/editorial-manager-authority.json` permite resolver a integração mínima com dados reais confirmados, sem exigir novo OK do CEO para a mesma rotina; conclua e valide essa integração antes do primeiro write. Campo crítico desconhecido, credencial, mudança estrutural ou Critical Subset continuam bloqueando/escalando somente a dependência específica. Se houver fallback explícito de drafts, respeite o escopo e não substitua por publicação.

Se Rodolfo, depois de receber o bloqueio exato, **superseder o fallback e ordenar conclusão ponta a ponta**, trate a nova mensagem como autorização para registrar o `site_key` mínimo e continuar somente quando domínio, `wp_url`, país, idioma, vertical, publishing user/ID/role e referência exata da credencial puderem ser confirmados por fonte/readback. Não continue respondendo com drafts ou explicações de mecanismo depois desse override; execute e reporte o resultado. Campo crítico desconhecido, credencial alterada ou operação do Critical Subset continuam exigindo o gate correspondente.

## Rewrite de conteúdo existente sem quebrar o layout

Trate o texto aprovado como **fragmento editorial**, não como substituto automático do campo `content`.

1. Antes de qualquer write, faça GET autenticado na rota e ID exatos com `context=edit`; salve o raw content e os campos que precisam permanecer idênticos: `slug`, `status`, post type, `featured_media`, taxonomias, template, excerpt e meta.
2. Monte um manifesto de preservação com imagens do corpo, IDs de mídia, shortcodes/blocos, formulários, CTAs, links de tracking e robots efetivos no frontend.
3. Se o draft foi produzido como HTML sem imagens ou shortcodes, **não envie esse fragmento como o conteúdo completo** — isso removeria mídia e estrutura. Mescle somente títulos, parágrafos, listas e links aprovados dentro do raw markup existente.
4. Atualize um registro por vez e declare no payload apenas os campos autorizados; não altere slug, status, mídia, taxonomia, template ou indexação por defaults do provider.
   - Compare preservação editorial de excerpt por `excerpt.raw`, não pelo objeto inteiro: com raw vazio, o WordPress recompõe `excerpt.rendered` a partir do corpo e pode mudar o fallback após um reparo legítimo. Registre a derivação separadamente e confira o texto público, sem regravar excerpt nem reverter corpo correto para satisfazer um assert sobre o fallback antigo.
   - Compare também `comment_status` e `ping_status` no readback. Um POST contendo somente `content` pode normalizar um valor legado vazio para `closed`, mesmo sem enviar esse campo. Se o contrato exigir preservação exata, interrompa o lote e reconcilie os artefatos do alvo já alterado; não restaure campos não autorizados nem reenvie a intenção cegamente. Escale a decisão de aceitar a normalização ou autorizar restauração escopada.
5. Após cada write, valide REST e HTML público em desktop e mobile. Exija título/meta esperados, zero conteúdo demo, links internos corretos, inventário de mídia/formulários/CTAs/tracking preservado e robots efetivos inalterados.

Pitfall: `yoast_head_json` pode divergir do `meta[name="robots"]` renderizado quando tema, MU plugin ou edge impõe a política final. Preserve e valide a diretiva efetiva no HTML público; não tente “corrigir” a indexação durante um rewrite editorial.

## QA de layout e tabelas responsivas

- Se o contrato permite apenas CSS e a tabela renderizada não tem wrapper, delimite ao artigo e ao breakpoint a rolagem no próprio `table`. Confirme foco visível e preservação de legenda, cabeçalhos e células na árvore de acessibilidade; siga o procedimento de aceitação pública de tabelas em `content-article-quality-audit`, seção **Apresentação responsiva**.
- Comprove a largura em toda validação mobile, não apenas nas tabelas: configure o viewport antes/depois de navegar e registre `screen.width`, `documentElement.clientWidth`, `innerWidth` e `scrollWidth`. Para o perfil de 390 px, exija largura física/client correspondente e `scrollWidth<=clientWidth`; comparar só com `innerWidth` pode mascarar uma página expandida por overflow. Reclassifique leituras em outra largura como desktop e refaça os alvos, sem apagar o histórico.
- Normalize tabelas autorizadas durante a montagem, antes do primeiro cálculo de score e da publicação: preserve o `<table>...</table>` byte-exato dentro de `<!-- wp:table --><figure class="wp-block-table">…</figure><!-- /wp:table -->`. Não acrescente tabela onde não foi prevista, não corte células e não esconda overflow no body; confirme rolagem interna e acesso à primeira/última coluna.
- Em reparo já publicado, salve o baseline e envie apenas `content`. Reconcilie source, payload e receipt com o novo hash e recalcule sobre o rendered final, mesmo quando o texto visível permaneceu idêntico. Publicar primeiro para só então descobrir tabelas largas multiplica correções e pode deixar HTML anterior em cache.
- Traga a aba à frente e role imagem/autoria para a viewport antes de diagnosticar falha de lazy-load. Verifique o canônico real; se houver divergência, confronte a representação HTTP atual com a aba reutilizada, sem tratar query-buster como aprovação nem autorizar purge por inferência. A receita está em `references/targeted-cache-readonly-diagnostics.md`.
- Em um novo canário de rodapé, meça todos os textos e links da seção com `Range.getClientRects()` em cada largura solicitada, incluindo o controle com CSS já aprovado. A correção de dois nós comprovada a 390 px pode deixar um terceiro link exceder 360 px. Não copie o seletor histórico por inteiro sem comparar as causas; delimite somente os nós comprovados e mantenha os controles fora do novo write.
- Em overflow transitório, registre também amostras durante o carregamento: largura estável ao final não prova ausência de expansão enquanto anúncios ou transições entram. Separe simulação diagnóstica de QA real: depois da correção, repita visitas frias em primeiro plano, sem CSS injetado, com preenchimento real quando disponível e controle desktop; preserve loader, slots, pixels e conteúdo. Registre a largura e se houve preenchimento de anúncio na mesma amostra. Um artigo sem overflow observado em visitas sem preenchimento passa somente nas condições testadas; isso não encerra um defeito conhecido que depende de anúncio preenchido nem comprova o layout dos demais artigos.
- Não trate a borda de um preloader fixo (`left:0; right:0`) coincidente com a largura expandida como causa do overflow. Confronte os frames brutos e a ordem/limite do coletor: um recorte por visibilidade ou quantidade pode omitir o iframe, e uma gaveta inteiramente à esquerda não explica excesso à direita. Se a causalidade continuar ambígua, reproduza em Chromium local com CSS/imagem reais e um bloco neutro, medindo o documento com/sem cada nó, e use só a visita pública necessária para discriminar a hipótese. Se a caixa fixa acompanhar a expansão e removê-la localmente não reduzir o pico, não grave CSS para ela nem altere a geometria dos anúncios.
- Antes de um reparo editorial autorizado no objeto `custom_css` existente, inspecione a capacidade declarada pelo setting nativo e os filtros reais. `edit_post(ID_CSS)` pode negar enquanto a capacidade específica `edit_css` é legitimamente verdadeira para a identidade dedicada; não confunda esse resultado genérico com bloqueio definitivo nem conceda capacidades para fazê-lo passar. `edit_css=true` também não prova que o objeto existe: confira o registro do tema ativo separadamente e reflita o ramo de criação. Com `custom_css_post_id=-1`, a primeira gravação nativa pode criar o objeto/revisão e mudar uma opção do tema; não use isso quando configuração estiver vedada. Para overflow na carga inicial, aplique o replay de posição do CSS descrito em `content-article-quality-audit`, seção **Apresentação responsiva**, antes de certificar a rota de emissão. Preserve o CSS anterior byte-exato e acrescente apenas a propriedade e o seletor delimitados.
- Ao portar CSS crítico entre instalações com o mesmo tema, ligue o arquivo público à tag inline com a transformação real e compare a folha responsiva adiada e o JS de navegação. Reproduza o HTML original em Chromium isolado, com uma pausa após o cabeçalho e antes do artigo; compare a regra no head com a mesma regra entregue tarde. Use estados equivalentes (inclusive logo e fontes carregados) e registre os picos durante a decodificação separadamente. Antes de fixar o breakpoint, meça o cabeçalho também logo abaixo e acima do corte instalado e nas larguras intermediárias até a navegação desktop caber: passar nas duas larguras de celular não detecta a faixa em que o menu desktop já reaparece, mas ainda não cabe. Se a URL normal confirmar esse segundo defeito e o escopo cobri-lo, teste o menor corte que elimina a faixa e exercite menu, busca e teclado em ambos os lados; não amplie IDs, altere o breakpoint global ou esconda overflow para passar. Entregue ao writer único preimages e inversas distintos para fonte e HTML servido; o replay não certifica uma gravação nem o aceite público.
- Se nova prova pública confirmar uma lacuna de breakpoint no mesmo ID, meça as larguras com a fonte real antes do logo, logo antes da fonte e fallback puro; confirme o submenu aberto e o teclado em ambos os lados. Use o menor limite inclusivo que cobre o maior retângulo observado, inclusive larguras fracionárias; um `scrollWidth` inteiro ou uma tela estável após o carregamento pode ocultar a borda real.
- Ao estender um canário de CSS já instalado a uma lista fechada de artigos, preserve o arquivo anterior inteiro como prefixo e confirme por ID os mesmos seletores e listeners sem gate de largura. Use os readbacks normais mais recentes, inclusive quando o alvo aparece como controle protegido no recibo de outra publicação; uma captura intermediária de origem pode ter outro hash. Meça o overhang da busca aberta antes de incluir cada ID. Gere inversas byte a byte por família de representação comprovada, distinguindo HTTP de arquivo de cache em disco. Reaplique o delta só em memória a um controle já corrigido e a outro ID intacto: igualdade de geometria com o CSS adicional prova contenção sem criar candidatos para esses controles.
- Ao comparar cabeçalhos de artigos em categorias diferentes antes de estender seletores de CSS, isole no diff as classes exatas de item de menu ativo e teste ambas as variantes reais em replay no breakpoint e na busca aberta. Não normalize o HTML servido: exija que apenas a tag de CSS mude e que a inversa recupere os bytes anteriores. Um `ctime` histórico diferente não indica mudança de conteúdo quando a identidade do arquivo, demais metadados e hashes de disco/HTTP coincidem; vincule a observação atual e exija o fingerprint completo, inclusive `ctime`, no CAS e nos controles desta execução.
- Quando o setting nativo `edit_css` estiver autorizado mas a primeira criação não tiver uma inversa nativa pela identidade vigente, não confunda o direito de salvar com o direito de excluir o objeto/revisão. Avalie o hook de CSS crítico já carregado pelo tema e sua fonte exata no head: se o pedido cobrir o reparo no tema e o executor shell canônico puder substituir a fonte literal com CAS e inversa byte a byte, acrescente somente as regras por `.postid` ao ativo CSS existente, sem regravar PHP nem alterar `theme_mods`. Prove o resultado do formatador instalado, a ausência de efeito fora dos seletores/breakpoint e os readbacks das duas camadas de cache, sem limpar páginas de controle.
- Inspecione os callbacks de um save de CSS antes de executá-lo: mesmo um ajuste por artigo pode disparar limpeza ampla. Quando permitido e comprovado, isole somente o callback de cache exato durante a requisição e restaure em `finally`, inclusive sua ordem original; nunca remova controle de segurança ou altere hooks permanentemente. Registre a revisão nativa normal, preserve posts/metas e renove apenas o HTML realmente afetado sob os guards vigentes. Um save aceito não substitui a leitura pública e o teste de carregamento após a aplicação.
- Separe o ID lógico da contagem de gravações físicas: se a ordem limita a escrita a um único registro existente, confira as revisões criadas pelo save nativo e as gravações incidentais do bootstrap em um probe SQL somente leitura. Não suprima revisões ou outros hooks silenciosamente para encaixar um limite. Num writer WordPress por stdin, qualifique o mesmo núcleo em dois ambientes: gate vivo com sessão e transação SQL somente leitura desde a primeira consulta da aplicação, e ida/inversa no banco descartável com leitura independente. Vincule versão, código, slots e pré-imagens ao gate; compare arquivos antes do bootstrap e após o shutdown, incluindo o diretório real de temporários do CF7. O mesmo nome de transient pode resolver chaves distintas quando `ABSPATH` é relativo: derive as chaves da origem instalada e observe os bloqueios no gate sem permitir a escrita. No save autorizado, preserve o default somente leitura, abra uma única transação explicitamente gravável, impeça reconexão/replay no `wpdb` e só comite após verificar o shutdown. Não use um UPDATE de teste em produção para descobrir esses efeitos. Para CSS inline, restaurar o objeto nativo não retira versões já materializadas no HTML do cache de origem e da borda; se o rollback público exigiria invalidação não autorizada e não houver outra reversão comprovada, interrompa antes do canário. Compare os corpos por hash e registre separadamente CSS nativo, HTML público e simulação no navegador.
- Num canário de CSS inline cujo mecanismo nativo já foi certificado, faça o compare-and-swap dentro da transação: confira sob lock o preimage da linha e os IDs/hashes das revisões esperadas, além do snapshot anterior ao write. Guarde um backup exato do CSS e da cópia de origem delimitada. Prove o arquivo de origem e a URL normal separadamente: só invalide uma camada quando a leitura mostrar os bytes antigos identificados, e prove a regeneração da origem antes de decidir sobre a borda. Em falha de transporte, releia antes de qualquer nova tentativa; nunca repita um intent transmitido.
- Antes de renovar o HTML de um canário de CSS, compare a renderização anônima nativa em somente leitura com a cópia canônica. Uma visita sem cache pode reordenar o widget de relacionados e incrementar visualizações. Quando a preservação for obrigatória e a rota delimitada permitir, derive a tag de CSS pelo formatador nativo em processo local à requisição, reconstrua somente essa tag na cópia comprovadamente obsoleta e prove a inversa byte a byte. Substitua atomicamente somente o arquivo regenerável certificado, preservando proprietário, modo e vida útil; releia a origem via HTTP antes de decidir se a borda literal precisa de renovação. Se a equivalência ou a reversão não puder ser provada, pare antes do save; não force uma visita sem cache nem aceite alterações de relacionados por conveniência.
- Quando faltarem apenas os ramos de Duplicate Post e Imagify num save editorial sem attachment, confronte os hashes dos arquivos das classes efetivamente chamadas no save/encerramento (não apenas a versão ou o entrypoint) e reproduza os slots originais em WordPress/MariaDB descartável. Prove a ausência do marcador de republicação, os callbacks do pai e da revisão, `data=[]` e `auto_dispatch=false` no encerramento e a ausência de hooks de attachment; provoque somente no fixture um estado tardio pendente e confirme rollback por releitura independente. Refaça o gate vivo somente leitura: a expiração de transients de padrões pode adicionar DML de bootstrap mesmo com código e artigo idênticos. Não transforme esses bloqueios em permissão de gravar cache nem em passe para o primeiro write.
- Para cache frio de padrões que bloqueia o bootstrap, transplante a contenção de `query` para uma cópia descartável com um par de opções já vencido naturalmente; não renove, semeie ou simule o cache. Vincule chave, expiração, forma SQL, pilha, ordem e quantidade exatas à instalação e devolva consulta vazia para o `wpdb` reportar falha nativa, nunca sucesso sintético. Compare opções e arquivos após o shutdown, e exija ida/inversa e negativos com leitura independente. Se a origem já estiver quente, a contenção fria deve recusar; um gate original fresco e limpo pode comprovar a janela quente, não a rota fria.
- Quando faltar apenas paridade de bootstrap/encerramento de uma rota editorial, não repita um save no mesmo fixture parcial. Se a rota canônica já permitir PHP por stdin, qualifique o boot e o `shutdown` nativos com barreiras irrevogáveis do processo para arquivo/rede e transação SQL read-only antes de carregar componentes; faça controles negativos da barreira sem enviar dados, confira a mesma conexão/contadores e prove que nenhum callback de fila rodou. Registre tentativas SQL incidentais por fase e stack, não conteúdo de configuração. Preserve os callbacks/proteções instalados; esse gate certifica boot/encerramento em leitura, não os efeitos do save nem a liberação do writer.
- Ao retomar um canário de CSS com HTML antigo, confronte o preimage público de cada URL com a sua revisão histórica exata. Antes de materializar a revisão nativa atual no cache, prove que as regras intermediárias ausentes daquele HTML têm canônicos distintos e não podem atuar no alvo; o rollback do CSS de origem e o rollback do HTML em cache podem exigir versões diferentes. Vincule e valide a inversa de ambas separadamente.
- Para comparar geometria de controles em visitas frias, use x e dimensões absolutas e y relativo ao primeiro elemento do rodapé. Uma translação vertical uniforme causada pela posição da rolagem não é mudança de layout; mudanças na distância relativa, quebra, retângulos de texto ou truncamento continuam falhas.
- Em um canário que ajusta busca mobile, prove separadamente foco/Enter e toque no botão de envio: com a caixa aberta, meça campo, botão e fechar, valide que os três cabem e que o centro recebe eventos via `elementFromPoint`, e confirme o GET real tanto pelo teclado quanto por toque. Enter funcionando não prova acesso ao botão.
- Se a resposta normal no Chromium divergir do GET de identidade, preserve o corpo e o hash de cada perfil e faça diff antes de alterar o teste. Um beacon inserido pela borda numa representação comprimida pode ser a única diferença mesmo com cache `DYNAMIC`: limite a equivalência a essa inserção literal, com unicidade e igualdade exata de todos os bytes restantes. Não normalize o HTML indiscriminadamente nem intervenha na borda para igualar o teste.
- Compare também postmeta nativo antes/depois: o save pode invalidar automaticamente `_uag_css_file_name` e `_uag_page_assets`. Registre os deltas e diferencie derivados de cache dos inputs CSS/editoriais; não declare todas as metas idênticas nem restaure derivados fora do escopo. Separe aceitação editorial desses efeitos de prova pública de layout e de persistência de scores.

## Cutover SEO atômico após o rewrite

Nunca remova `noindex` de parte de um lote aprovado. Antes do primeiro write de indexação:

1. Exija title, meta description e focus keyphrase finais com readback público para todos os alvos; metadata residual bloqueia o lote inteiro.
2. Identifique a camada que realmente impõe robots e sitemap — post meta, Yoast, tema ou MU plugin — e faça backup/readback dessa camada.
3. Quando a política bloqueia um post type inteiro, libere por allowlist de IDs aprovados e continue protegendo todos os outros registros demo; não desbloqueie o tipo inteiro.
4. Limpe somente páginas e sitemaps afetados, valide `index,follow`, ausência de `noindex` em HTML/headers, canonical self e inclusão real no sitemap.
5. Faça browser desktop/mobile e crawl de todas as URLs dos sitemaps; se qualquer gate falhar, restaure imediatamente a política anterior de `noindex`.
6. Depois do lote aprovado, faça crawl interno além dos sitemaps para descobrir páginas indexáveis fora deles, redirects, paginação e conteúdo demo residual. Reporte achados fora do escopo em vez de ampliar a correção silenciosamente.

Use `references/existing-wordpress-content-replacement.md` para a receita completa, incluindo CPT meta protegido, allowlist de indexação, sitemap e Search Console.

## Pacote de drafts quando o write está bloqueado

Se o pedido autorizar explicitamente drafts como fallback por falta de configuração:

1. Entregue **todos** os itens solicitados, mantendo URL, ID, post type e slug rastreáveis.
2. Para cada item, inclua H1, SEO title, meta description, excerpt, focus keyphrase, fontes consultadas, links internos aprovados e `body_html` completo.
3. Gere um índice consolidado e um manifesto de futura implantação que liste a mídia/layout a preservar e declare `write_performed=false`.
4. Rode QA determinístico no conjunto: contagem exata; IDs/URLs/slugs contra o brief; JSON parseável; faixas de palavras; titles/metas; allowlist de tags HTML; tags balanceadas; hrefs permitidos; zero Lorem/pseudo-Latin; zero alegações comerciais proibidas; zero parágrafos duplicados entre páginas.
5. Faça revisão editorial independente página a página para intenção de busca, especificidade, naturalidade, fidelidade às fontes e claims. Corrija os itens reprovados e repita o QA determinístico no artefato final exato.
6. Reporte separadamente o que está pronto em draft e o que continua público. Nunca use “13/13 concluído” para sugerir publicação quando `production_writes=0`.

## Diagnóstico somente leitura de menus localizados

Antes de classificar uma categoria vazia como oportunidade editorial, confronte o href literal do menu localizado com o ID REST, o arquivo público e o idioma renderizado. Um menu pode apontar para um termo vazio noutro idioma enquanto a tradução correta já contém o acervo. Use canonical, hreflang e alternate REST como evidência pública; confirme o idioma e a tradução nativos antes de fixar o destino. Resolva mercado com fonte canônica e corpus/tags de país, nunca pelo locale ou sufixo de slug. Separe **déficit real, destino editorial, capacidade de alterar o item de menu e aceite público**. Acesso para editar posts ou categorias não demonstra acesso ao menu: confira o recurso com a identidade autorizada e, se necessário, investigue a rota nativa existente. Uma auditoria pura não autoriza writes; se a correção localizada já estiver coberta pelo pedido da gestora, execute o recorte seguro sem novo aval e isole apenas o que ainda depende de ação técnica. Use a seção de menus de `references/general-seo-category-drafts.md` para aplicar e validar.

## Taxonomia e validação

O par canônico `lang_*` + país é obrigatório independentemente do tipo de artigo e identifica somente idioma/mercado; não é um limite de duas tags. Preserve tags temáticas/SEO pertinentes, `atena_agent` e as classes obrigatórias do contrato REC/P1/SEO. Ao corrigir idioma/país, remova apenas identificadores alternativos dessas classes, nunca as demais tags válidas. Detalhes e resolução de IDs: `references/general-seo-category-drafts.md`, seção 8.

Antes de publicar:

1. Resolver/criar a categoria da nova vertical.
2. Resolver/criar tags operacionais compatíveis com o pedido, como:
   - tipo do post (`rec` ou `p1`);
   - vertical;
   - país;
   - `lang_<idioma>`;
   - tema/produto limpo;
   - `atena_agent`.
3. Evitar tags comerciais não sustentadas por fato confirmado.
4. Validar que a publicação retornou o status correto e HTTP público esperado.

## REC+P1 adaptado por referência fora do runner padrão

Se o runner REC+P1 padrão não suportar a nova vertical ainda, mas Rodolfo autorizou a operação:

1. Preservar as regras editoriais essenciais do fluxo REC+P1.
2. Ler e comparar as referências enviadas.
3. Não inventar condições, taxas, aprovação garantida ou benefícios específicos.
4. Montar REC como pré-conversão para a P1.
5. Montar P1 como aprofundamento com CTA final validado.
6. Validar REC → P1 e P1 → destinos finais no HTML renderizado.
7. Informar no relatório que foi operação manual/adaptada por falta de suporte completo do runner, sem mascarar como runner padrão.

## Fidelidade a modelo de referência

Quando Rodolfo ou Raquel pedir conteúdo “igual”, “no mesmo modelo” ou “com o mesmo template”, trate como **fidelidade ao padrão observável**, não apenas inspiração temática. Em páginas institucionais, compare antes da primeira edição três coisas distintas: estrutura editorial, layout público em desktop/celular e tema/template realmente disponível no destino. Adapte a apresentação somente nas páginas autorizadas quando o tema for diferente; não anuncie equivalência técnica nem troque o tema global por inferência. Na continuidade de uma revisão institucional, “todas as páginas” se refere ao conjunto confirmado de páginas do WordPress, não automaticamente aos artigos, arquivos ou à home que lista posts. Use a receita de inventário e comparação em `references/existing-wordpress-content-replacement.md`.

Antes de reescrever, compare a referência e reproduza o padrão pedido:

- estilo de título e subtítulo/excerpt;
- quantidade e ordem aproximada de parágrafos/seções;
- H2s, listas, tabelas, hiperlinks, imagens e FAQ;
- posição e formato dos CTAs;
- bloco final solicitado por screenshot ou URL.

Use GPT/LLM por padrão para reescrever o contexto de forma profissional e sem plágio. A estrutura pode seguir o modelo; a superfície textual não deve ser copiada. Se o usuário definir um “modelo 1/2/3”, salve o padrão aprovado como referência da skill para reutilização futura.

## Lotes de artigos SEO por categoria

Quando Rodolfo ou Raquel pedir verificação de acesso antes da produção, conclua e comunique esse preflight antes de gerar textos ou enviar mídia. Separe no resultado **autenticação editorial**, **permissões verificadas** e **ativação no fluxo técnico**: nenhuma dessas evidências substitui as outras. Não faça escrita de teste para provar acesso. A ausência de `site_key` bloqueia a produção automatizada, mas não transforma um smoke somente leitura bem-sucedido em falha de autenticação; siga o gate independente e a autorização de integração descritos acima.

Antes de escalar o lote, monte uma matriz por portal com identidade/capacidades reais, integração técnica, idioma/mercado, contexto de análise, schema SEO e transporte de persistência. Faça esse levantamento somente em leitura durante o preflight; não espere dezenas de uploads para descobrir um guard de função, locale ou scorer incompatível. Depois da autorização de produção, conclua um artigo real representativo de cada combinação relevante de instalação/idioma/transporte/template, incluindo variantes arriscadas como tabela e taxonomia multilíngue. Use os mesmos IDs na expansão; não crie posts extras descartáveis para testar acesso. Separe preparação local, write e aceite público: pesquisa, textos e QA visual podem avançar em paralelo dentro do escopo já liberado. Só expanda writes por combinação depois de comprovar os gates do status solicitado; se o piloto inclui publicação, isso inclui o seu QA nas URLs públicas normais, não apenas `publish` no WordPress e notas Yoast. Uma pendência de cache, sitemap ou template que impeça comprovar um gate exigido segura a expansão da combinação afetada, não o trabalho independente já liberado. Se o defeito for estrutural externo e os gates editoriais estiverem comprovados, encerre o editorial e mantenha o defeito em aberto conforme **Diferenciar artigo de componentes do site**. Respeite o gate específico para a próxima onda e qualquer pausa expressa; não use o fechamento editorial como autorização para iniciar outro lote.

Monte um manifesto por portal com idioma, categoria exclusiva, quantidade de artigos, mínimo de palavras, posição da imagem, relação entre imagem interna e destacada, fontes externas e status solicitado. Exigências explícitas do briefing prevalecem sobre o padrão inferido do corpus; não reduza um mínimo de palavras nem altere a posição da imagem para imitar referências mais curtas. Não confunda rascunho no WordPress com arquivo local de texto.

Vincule a revisão editorial independente à revisão exata do artigo e a aprovação visual final do responsável ao caminho, variante e hash da imagem. Bloqueie o primeiro upload se faltar uma dessas aprovações ou se os arquivos tiverem mudado; um sinalizador genérico de lote não comprova os bytes que serão enviados. Em trabalho paralelo, atribua faixas exclusivas de artigos aos revisores e mantenha ajustes de conceito visual em arquivo separado, evitando que dois trabalhadores sobrescrevam o mesmo JSON. Consulte a receita de revisão paralela em `references/general-seo-category-drafts.md`.

### Retomada para concluir um lote autorizado

Quando a ordem limitar a uma única criação de mídia e de rascunho, valide primeiro, somente em leitura, o schema REST, a precedência de parâmetros e as implementações instaladas. Se suportado, envie título/ALT no mesmo upload binário e inclua os blocos nativos de data e autoria, mais a seleção transitória do painel de autores, na criação do draft. Releia os dois IDs, comprove a remoção nativa da meta transitória, o único byline/data no render local e os bytes exatos do texto editorial e da foto. Não presuma que o recurso ou hook exista em outra instalação.

Em novo canário de uma rota já aceita, reutilize o código e as invariantes, nunca o binding ou a intenção de escrita do canário anterior. Cruze o inventário nativo de títulos/intenção com os pares locais mais próximos e, quando a rota permitir leitura do upload root, confira a ausência do nome e SHA-256 do original aprovado nos arquivos existentes. Na prova de browser, vincule `postid-*` ao post e `wp-image-*` ao attachment separadamente; role a autoria para a viewport e espere o texto visível antes de reprovar. Quando só as listagens públicas ficarem antigas, registre seleção nativa correta e ausência do card/URL no arquivo e no sitemap como gates independentes; não reenvie a publicação para renovar esses derivados.

Ao verificar unicidade depois da criação, combine a leitura nativa de todos os estados com o GET autenticado `context=edit` no ID exato. A coleção REST filtrada por `slug` pode continuar vazia mesmo com o rascunho confirmado por ambos; registre a limitação e não repita a criação para preencher o resultado da coleção.

Ao comparar a sondagem de colisões antes e depois do save de metadados da imagem, preveja o delta exato de `attachment.post_title` quando o título aprovado substituir o nome do JPEG. Preserve ID, slug, status, arquivo/hash e todos os outros candidatos e termos. Se uma comparação ampla parar antes da intenção do rascunho, confirme ausência dessa intenção e releia o título/ALT do mesmo anexo e a ausência do post; avance só a criação ainda não enviada, sem repetir upload, criação de termo ou save de metadados.

Ao abrir uma faixa independente com receita histórica, mantenha o pacote anterior imutável e gere um binding novo apenas para o artigo autorizado. Classifique journals de imagem local antes do primeiro write: só descarte um hit como não produtivo se o caminho, o ID, o hash da revisão e o contador explícito de uploads zero coincidirem; qualquer outro intent exige reconciliação por GET, não replay. Se faltar uma tag temática aprovada, prove nome/slug vagos em REST e dados nativos, examine os hooks de criação/limpeza e crie apenas esse termo com intent e readbacks próprios antes do draft. Isso evita confundir preparação de mídia com publicação anterior ou dispensar uma tag para liberar o canário.

Em upload e criação de draft certificados, diferencie compare-and-set recusado antes do mutador de um save incerto. Se o envelope provar zero SQL mutante e uma nova leitura confirmar um único attachment e nenhum post/termo novo, conserve o anexo e registre uma intenção separada para a primeira criação real. Compare as opções por chave: a fila `cron` pode mudar entre requisições independentes sem alteração de configuração. Exija comparação integral dentro de cada transação e trate o drift externo como tal somente após identificar o delta; jamais reenvie o upload nem restaure a fila.

Ao receber ordem para concluir, recupere o manifesto, os recibos e as provas atuais. Termine a primeira etapa autorizada sem comprovação. Se já houver um executor ativo, não reinicie seu trabalho nem crie outro writer: avance somente o recorte independente ainda sem executor e integre os resultados verificados quando chegarem. Não substitua publicação, correção ou QA por outra rodada de planejamento, documentação, readiness ou encaminhamento. Um adaptador local que só passa em testes negativos não comprova publicação. Se um contrato antigo exigir um executor que já não é o responsável autorizado, adapte explicitamente a proveniência da prova ao ownership vigente, preservando os controles reais; não invente callback de outro agente nem mantenha uma espera artificial por ele.

Em lote SEO, mantenha três frentes simultâneas: publicação dos próximos IDs com revisão e foto liberadas; revisão ou substituição visual por revisão; e correção/QA público dos IDs já publicados. Particione os IDs pelo alvo e pela combinação de instalação, idioma, template e transporte; registre a primeira ação autorizada de cada frente e execute-a no mesmo ciclo. Libere o subconjunto com foto e revisão comprovadas sem esperar todas as substitutas. Uma pendência em artigo publicado não é pré-requisito para publicar em uma combinação independente. Se o bloqueio atingir a própria combinação, execute as etapas autorizadas que já passaram por seus guards, inclusive mídia, rascunho autenticado e análise quando seguros, em vez de adiar toda a frente até o aceite público. Preserve o mesmo ID no próximo avanço e deixe claro qual etapa ficou pendente. Não abra a onda seguinte antes do aceite do piloto nem pule gates de mídia, Yoast e QA. Use `references/no-write-next-canary-handoff.md` para preparar e entregar os próximos canários.

Atribua um único writer por alvo e superfície de efeito, calcule em código a união e as interseções das faixas e reserve a integração do relatório a um executor. Inclua nas faixas as gravações indiretas e os objetos de controle exigidos por cada canário: mesmo URLs diferentes devem ser serializadas se compartilham um registro nativo, uma partição de sitemap ou o cache que a outra frente precisa provar intacto. Ao liberar a próxima escrita, releia o último recibo e recertifique os controles com o estado atual; um canário anterior pode ter mudado legitimamente a linha de base. Se o pedido abranger várias threads, enumere todas como entregas separadas e leia a continuidade de cada uma antes de criar trabalho. Confira os índices finais e overlays posteriores ao checkpoint para separar correção ainda necessária, prova pronta ainda não integrada e lote já encerrado; contadores históricos não são saldo atual. Preserve o writer já ativo, vincule a nova ordem e mantenha resultados separados por lote, pois uma nova conversa não é um novo conjunto de artigos. Execute o saldo autorizado e entregue uma mensagem com o resultado real em cada origem solicitada, verificando remetente, destino e ID da mensagem; um resumo na thread coordenadora não substitui essas entregas.

Comunique somente resultado material, decisão necessária ou entrega. Não repita confirmações de execução a cada callback de background. Quando perguntarem se o lote está em background, confira os executores vivos e diga quais etapas estão realmente ativas: revisão local, verificação de acesso e aplicação em produção são estados diferentes. Não descreva uma revisão de componente como reparo remoto em execução; quando os executores terminarem, retire essa indicação do relatório e do checkpoint. Só apresente bloqueio quando a operação exata estiver impedida: explique alvo, causa comprovada e decisão necessária, sem ressalva genérica que faça a rotina parecer parada.

### Execução visível e entrega final

Em pedidos de Rodolfo ou Raquel:

1. Recupere o checkpoint e abra apenas o índice e as provas que resolvem o próximo passo. Em registros grandes, filtre pelo agente e identificador da tarefa antes de imprimir; despejar o início de um JSON global não recupera a continuidade relevante.
2. Execute as ações autorizadas no turno ativo e deixe o acompanhamento pelo histórico real das ferramentas. Não envie mensagens de “em andamento”, anúncios de retomada ou promessas de trabalho futuro; não encerre um turno apenas para dizer que começou. Uma correção de procedimento salva também não substitui a execução pedida junto dela.
3. Se o bloqueio já estiver comprovado, investigue somente a dependência ainda não resolvida ou uma mudança material de acesso, instalação ou estado. Consolide um bloqueio comum por instalação, identidade e mecanismo (por exemplo, renderer do idioma), com a operação que falta, os IDs atingidos e o próximo teste que o desbloquearia. Reuse a prova comum só enquanto essas condições permanecerem as mesmas; associe separadamente a prévia, o resultado de Yoast e o último estado confirmado de cada artigo. Não repita a busca pela mesma capacidade a cada novo ID nem confunda um bloqueio de apresentação com impedimento para um rascunho ou QA independente já autorizado e preflightado.
4. Após a execução, valide os critérios pedidos e entregue um único resultado consolidado na origem. Reserve “concluído” para o resultado efetivamente comprovado; diferencie consulta de credenciais, diagnóstico, reparo e aceite público.
5. Se uma dependência concreta continuar incontornável após examinar as rotas permitidas, informe a operação não executada, a prova e o acesso ou decisão exatos necessários. Não peça nova aprovação editorial para uma ordem já autorizada nem sugira que existe trabalho em execução depois de parar.

Ao explicar uma mudança de comportamento, descreva a falha observável de condução; não atribua a modelo, atualização, configuração ou permissões sem evidência. Esta seção substitui orientações de emitir marcos intermediários sem entrega, preservando os gates protegidos e o escopo autorizado.

### Planejamento nominal e revisão de escopo

Quando Raquel pedir uma lista nominal antes de executar, entregue as pautas completas, agrupadas por portal, com quantidade, título proposto, categoria e intenção de busca. Quando pedir a distribuição do piloto já autorizado, apresente **portal, categoria, idioma/mercado e quantidade**, com o total conferido por código; trate a distribuição como entrega do pedido, não como novo gate. Aplique o tamanho mínimo indicado para esse lote, compute o piloto dentro do total aprovado e congele IDs estáveis para o piloto e o saldo, distinguindo vaga planejada de pauta definida. Em portal misto, identifique idioma e mercado por recorte. Se a aprovação cobrir piloto e ondas seguintes, expanda após o QA previsto, sem pedir outro aval intermediário. Mantenha a produção, as imagens e os writes suspensos somente enquanto a aprovação exigida estiver pendente; uma alteração de distribuição sem comando de execução não revoga uma pausa expressa.

Quando Raquel autorizar expressamente executar e completar um novo total com distribuição livre entre portais já mencionados, preserve as pautas aprovadas e calcule por código a quantidade complementar. Escolha os complementos somente entre os alvos admitidos desse conjunto, verificando categoria, idioma/país e sobreposição de intenção; distribuição livre não dispensa esses critérios. Atualize o manifesto e o checkpoint com a aprovação, as cotas resultantes e os itens acrescentados e prossiga sem exigir outra aprovação apenas para os complementos já autorizados. Preserve os demais requisitos e não trate o novo total como um segundo lote somado ao plano aprovado.

Ao receber uma nova distribuição, substitua somente os critérios explicitamente alterados, marque a versão anterior como supersedida e reconcilie manifesto, totais e trabalhos delegados antes de continuar. Diferencie cota nova por portal de saldo faltante por categoria: apresente complementos fora das lacunas como expansão proposta, sem inventar déficit. Não use o agrupamento do briefing como prova da vertical ativa; confronte o menu e o acervo e exponha qualquer adaptação proposta antes da produção. A receita está em `references/general-seo-category-drafts.md`, seção Planejamento aprovado, limites e datas editoriais.

### Relatório verificável de lotes SEO da Raquel

Quando pedirem as pendências para a gestora concluir, entregue uma lista numerada de frentes executáveis, agrupadas por portal ou mecanismo. Antes de buscar ou delegar um artigo pelo número exibido no relatório, reconcilie esse número com o `local_id` imutável, domínio, post ID e URL na projeção de publicação e nos recibos atuais. Não use a posição da linha nem o campo `number` do manifesto inicial como identidade: reordenação e agrupamento por portal podem fazer o mesmo número apontar para outro artigo. Exija correspondência única e inclua o vínculo reconciliado na delegação, preservando a numeração humana na resposta. Em cada item, identifique os posts/IDs, o defeito restante, a operação necessária, a dependência concreta quando houver e o critério de aceite. Diferencie número de frentes de número de artigos únicos afetados; não conte duas vezes um artigo com mais de um critério pendente. Preserve a numeração em ordens posteriores para executar determinados itens. Separe itens liberados de itens que aguardam aviso humano e não trate pedido de lista como execução concluída nem delegação de correção como publicação de novos textos. Quando perguntarem se Atena consegue concluir ou precisa de ajuda, responda primeiro o que pode executar com a autoridade e o acesso comprovados; peça somente a decisão ou o acesso concreto ainda indispensável. Diferencie dependência comprovada de capacidade ainda não verificada, pois uma falha de resolução de referência não prova falta de login e não justifica solicitar migração ou novas credenciais.

Em todo projeto ou lote SEO, aplique o padrão obrigatório SEO100 da skill `content-article-quality-audit`: projeção de 19 colunas, separadores por domínio, estilos do modelo e histórico em abas complementares. Use a ordem literal daquela skill; não volte à antiga lista numerada de publicação como modelo da planilha. Na conversa, agrupe o resultado por portal e indique idioma/país, usando o status e as notas reais, sem anexos não solicitados. Se a gestora pedir outra apresentação para uma entrega específica, registre apenas o override de exibição e preserve as evidências e a rastreabilidade.

Diferencie quantidade nova de meta final da categoria. Para a cobertura SEO de Finanças, Cartão de Crédito é a categoria principal em qualquer idioma: produza somente nas secundárias públicas até o mínimo de 15 elegíveis. Antes de congelar cotas, resolva a fonte ativa da chave `content.seo.finance.secondary-category-coverage` pelo MGS OS e confronte-a com a decisão editorial vigente do lote. Registre no manifesto os tipos excluídos e a decisão aplicável: excluir REC e P1 é diferente de excluir só REC. Quando P1 for elegível, conte-a apenas como acervo publicado, não como nova produção SEO. Aplique overrides autorizados somente ao recorte que cobrem; não use o total histórico como prova da regra nem replique um override de lote como política geral. Nos outros recortes, aplique o contrato vigente do lote. Conte todo o inventário publicado do termo nativo e resolva os IDs das tags, inclusive variantes localizadas; `category.count` sozinho inclui casos inelegíveis. Vincule publicações do próprio lote aos seus IDs, sem contá-las novamente como acervo anterior. Quando a regra mudar, preserve o piloto e o histórico, decomponha a mudança por portal/idioma/categoria conforme **Calcular novas publicações para uma meta de categoria** em `references/general-seo-category-drafts.md` e confira a cobertura no arquivo público no encerramento.

### Regras editoriais permanentes para SEO

Aplique ao preparar, revisar e liberar cada artigo:

1. Insira fontes confiáveis, preferencialmente oficiais e específicas, na frase ou parágrafo que sustentam. Não publique blocos finais de fontes/bibliografia nem chamadas numéricas; mantenha o inventário de pesquisa separado do corpo.
2. Confira o mercado real do portal em exemplos, legislação, instituições, moeda, vocabulário, contexto e links internos. Uma página no mesmo domínio e idioma pode tratar de outro país: leia seu conteúdo antes de aceitá-la como link interno. Prefira a versão local de uma fonte quando equivalente; não trate documentação técnica universal como legislação local.
3. Aplique o par de idioma/país **junto**, não no lugar, das tags temáticas/SEO pertinentes e `atena_agent`, conforme a seção de taxonomia.
4. Antes de distribuir a redação, compare as pautas por pergunta do leitor, decisão que o texto ajuda a tomar e desenvolvimento necessário, inclusive entre idiomas do mesmo portal. Título ou slug diferentes não distinguem a mesma intenção: substitua apenas a pauta redundante, preservando seu `local_id`, categoria e cota, e não libere sua revisão anterior. Varie formatos, aberturas, sequência e fechos conforme a intenção, sem impor listas de tamanho fixo. Preserve a identidade da categoria; esta regra SEO não substitui os contratos REC/P1.
5. Combine intenção/palavra-chave com benefício ou motivo claro para clicar quando houver ganho real, sem clickbait. Preserve títulos aprovados quando não precisarem de ajuste.
6. Preserve profundidade e naturalidade dos artigos aprovados; execute correções pontuais sem reconstrução desnecessária. Quando o contrato igualar primeira frase e `excerpt`, redija uma única abertura curta e derive o campo dela, não de um resumo independente. Valide essa relação na primeira entrega de cada frente de redação e novamente em todos os artefatos finais; encurtar a abertura pode derrubar um artigo no limite mínimo de palavras. Revalide o corpo exato após o último ajuste.
7. Nos lotes SEO, aplique o **Padrão obrigatório de imagem para SEO** de `content-editorial-image-workflows`: leia o artigo inteiro, represente o assunto específico em fotografia horizontal realista, natural, contextualizada no mercado e humanizada quando pertinente; varie as composições em todo o lote e não aceite texto visível ou infográficos. Use ALT factual no idioma e preserve a posição e o vínculo entre destacada e primeira imagem interna quando contratados. Em revisões retroativas, use a **Sequência para substituir imagens de textos aprovados** dessa skill para distinguir as trocas pedidas das reavaliações; mantenha o aceite anterior como histórico, não como prova de conformidade com o critério vigente.
8. Separe aprovação editorial, publicação e validação do Yoast. Metadados corretos não comprovam notas persistidas; registre divergências editor/frontend como pendência, usando `yoast-wordpress` para diagnóstico, sem declarar verde nem reescrever texto para mascarar ausência de análise.
9. Registre aprovação editorial condicionada sem reabrir os textos já aprovados nem declarar encerramento técnico. Varie ritmo, introduções, desenvolvimento e sobretudo conclusões nos próximos lotes; evite ressalvas recorrentes sem fabricar diferenças. Conclua apenas ajustes justificados no lote atual e só avance quando as condições humanas estiverem atendidas e houver briefing/autorização para o seguinte.
10. No fechamento técnico, confira separadamente imagem interna/destacada, OG, imagem de schema, idioma HTML/schema/OG e apresentação das datas. Compare instantes reais antes de corrigir datas: nomes de meses em outro idioma não autorizam alterar publicação ou modificação. Não atribua divergência ao cache sem prova da camada nem confunda indexabilidade pública com indexação no Google. Use `references/public-readonly-technical-audit.md` para a coleta e reconciliação.
11. Para leitura móvel, desenvolva uma ideia por parágrafo, normalmente em duas ou três frases curtas. Mire até 30 palavras; justifique exceções pela clareza, mas cumpra o teto quando o briefing o tornar estrito. Limite a quatro parágrafos sob cada subtítulo. Condense repetições ou abra outro subtítulo quando houver uma nova ideia. Não corte frases no meio nem transforme cada frase em um parágrafo. Preserve a abertura isolada quando a imagem tiver de vir imediatamente após a primeira frase. Meça o corpo final e revise coesão, mínimo de palavras, fontes, primeira frase/excerpt e posição da imagem. Compare a abordagem das aberturas e dos fechos no lote inteiro: varie o ponto de entrada (problema concreto, contexto ou orientação), preserve os que já funcionam e retire conclusões que só recapitulam o texto. Mudança de palavras ou aberturas literalmente únicas não prova variedade.

A receita de execução e os testes por objeto estão em `references/general-seo-category-drafts.md`.

Entregue o preflight quando ele for o resultado solicitado; em pedidos de execução, deixe o acompanhamento pelo histórico das ferramentas e comunique o resultado final ou um impedimento concreto que exija ação humana. Não envie avisos intermediários de andamento nem confirmações a cada callback de background. Em entregas parciais efetivamente comprovadas, informe quais objetos mudaram e entregue os novos links, preservando os já fornecidos. Mantenha o manifesto completo como fonte dos totais e distinga publicação editorial de pendências técnicas como sitemap/caches.

Separe nos informes as etapas de texto preparado, validação determinística, revisão editorial independente, imagem aprovada pelo responsável, rascunho salvo, publicação e QA público. Um `PASS` do redator ou do validador local não comprova revisão independente; texto completo e imagem aprovada não encerram uma entrega no WordPress. Ao receber cobrança de andamento, reconcilie os `local_id` dos artefatos com o manifesto e os recibos atuais antes de responder; checkpoint antigo não comprova atividade em execução nem publicação. Informe objetivamente o que está pronto, o que falta e se há decisão humana realmente necessária. Uma retomada do mesmo escopo já autorizado não pede nova aprovação editorial nem reinicia a produção dos textos existentes: avance a partir da primeira etapa ainda não comprovada. Quando a revisão humana pedir links ao concluir, entregue os links de edição ou públicos conforme o status solicitado, agrupados por portal e com título e estado real, somente após conferir os IDs; não substitua essa entrega por anexos ou por um aviso de que os arquivos locais estão prontos.

Quando Rodolfo ou Raquel pedir novos artigos “no mesmo padrão” de uma categoria, trate o arquivo completo da categoria como contrato editorial mensurável:

1. Resolva o ID e a contagem publicados da categoria e extraia todos os posts por esse ID; pagine quando o total exceder o limite da REST.
2. Meça no corpo editorial real, sem menu/widgets: palavras visíveis, H2/H3, parágrafos, imagens, listas, tabelas, abertura, fechamento, links, excerpt raw e relação entre featured e imagem interna.
3. Defina a faixa do novo lote a partir de mediana/dispersão e do padrão dominante, não de uma amostra isolada nem de uma meta genérica.
4. Compare cada tema proposto contra todos os títulos/slugs existentes e use fontes atuais verificadas quando houver claim de tendência.
5. Copie links internos do campo REST `link`; nunca derive URL do título. Exija HTTP `200` e URL final já canônica antes de inserir o href.
6. Reproduza posição da imagem, tamanho do primeiro parágrafo, quantidade de seções e uso real de listas/tabelas. Não acrescente FAQ, H1 ou CTA estrutural que a categoria não usa. Se o padrão dominante usa card ou CTA final, trate esse bloco como parte obrigatória do contrato: inspecione o fim de `content.raw`, preserve a estrutura padrão e o destino oficial, e valide href, atributos e HTTP antes e depois do write.
7. Para revisão humana, declare `status=draft` explicitamente e valide por `context=edit` título, slug, autor, conteúdo raw exato, excerpt, categoria, tags, featured media e meta. Valide também `content.rendered`, mídia e links.
8. Meta Yoast confirmada não equivale a score. Só informe SEO/readability numéricos quando houver scorer e readback reais; campo vazio continua “não analisado”.

Use `references/general-seo-category-drafts.md` para a extração, montagem de payload, mídia e QA determinístico do lote.

## Continuidade de lotes entre conversas

Quando houver um próximo lote durante a revisão do atual, recomende uma nova thread para o novo briefing e mantenha as correções da leva anterior na origem. Antes de prometer reaproveitamento, confira o registro de conhecimento e o checkpoint e leia as fontes e referências apontadas. Reaplique regras editoriais vigentes e carregue pendências técnicas como pendências, não como correções concluídas. Resolva novamente alvos, quantidade, categorias, mínimo, status e autorização do novo lote: aprovação/publicação da leva anterior não autoriza publicar a próxima. Não peça que o revisor recopie orientações já recuperáveis.

## Diferenciar artigo de componentes do site

**Fechamento editorial versus manutenção do portal:** compare o post, a saída pública e a evidência do componente compartilhado ou de um controle do mesmo template. Corrija o que pertence ao artigo e as dependências técnicas localizadas e reversíveis, sem aprovações intermediárias dentro da autoridade vigente. Encerre o editorial quando o artigo cumprir seus próprios requisitos e a versão correta estiver disponível ao visitante, mesmo se restar defeito estrutural preexistente de publicidade, carregador ou outro componente compartilhado fora da área editorial. Falha do próprio artigo, requisito editorial sem comprovação ou acesso público não confirmado continuam impedindo esse fechamento.

Registre a ocorrência externa separadamente, com efeito no leitor, URLs/IDs, evidência e responsável funcional. Agrupe a mesma causa sem atribuí-la a artigos em que não foi comprovada. Não marque QA público integral, não chame o defeito de corrigido e não assuma manutenção geral nem altere monetização para fechar SEO. Use `content-article-quality-audit` para conciliar o aceite e atualizar a planilha.

Antes de corrigir idioma, datas ou rótulos em lote, confronte o `content.raw`, o estado nativo do post e o DOM público do alvo com um controle do mesmo template. Classifique cada divergência onde ela nasce: revisão editorial, saída do tema/plugin ou representação antiga em cache. Compare `html[lang]`, Open Graph, schema e texto visível separadamente. Em páginas institucionais recém-revisadas, trate pedido de atualizar a data como a data visível de revisão, não como republicação nem mudança de vigência legal. Para datas geradas pelo tema, identifique se o renderer usa publicação ou modificação antes de escolher o dado e o formato. Preserve os timestamps originais de publicação salvo pedido explícito, e use o relógio e o idioma do WordPress para formatar a data civil solicitada. Não regrave posts, tags ou timestamps para esconder um defeito do renderizador. Veja a receita de datas editoriais em `references/existing-wordpress-content-replacement.md`.

Se a mesma causa estrutural atingir vários artigos, agrupe os IDs pela instalação e pelo renderizador. Avalie uma única correção delimitada: ensaie save e inversa separadamente quando houver estado compartilhado, certifique a rota instalada e verifique um canário público com controles fora do recorte antes de ampliar. Não troque o locale global nem comprometa outras páginas. Em paralelo, conclua e valide no mesmo ID as correções editoriais independentes já autorizadas, como texto, mídia e Yoast; mantenha o status de publicação exigido. Na planilha, encerre só o critério comprovado e vincule os demais à dependência comum. Se o acesso já foi confirmado, nomeie o próximo gate real (save, reversão ou resultado público), em vez de repetir o preflight ou pedir outra aprovação.

Quando um ajuste aprovado precisar de um mesmo formatador em dois pontos do tema ativo, use [Datas localizadas no tema ativo](references/localized-theme-date-canary.md) para ativação por canário, inversa sem remoção, verificação real de PHP-FPM e renovação seletiva sem alterar dados editoriais.

Quando um print destacar comentários, busca, related posts ou outro bloco supostamente inserido no artigo:

1. Identifique o bloco no print e confira sua ancestralidade no DOM publicado, usando o seletor editorial real; em WordPress, `.wp-block-latest-comments`, `.widget_recent_comments` e `#recentcomments` ajudam a localizar comentários recentes.
2. Compare com `content.raw` do post e com um artigo anterior do mesmo portal. Confirme presença fora do corpo e no controle antes de dizer que pertence ao template/widget preexistente.
3. Relate separadamente o que foi enviado no artigo e o que o tema/sidebar renderiza. Nomes estranhos sugerem spam, mas não provam classificação sem conferir os comentários.
4. Não remova comentários, widgets ou configuração como extensão silenciosa da revisão editorial; essa alteração exige escopo e autoridade próprios.

## Perfis de autor WordPress nos sites MGS

Quando o pedido envolver nome ou biografia do autor:

- use os nomes de exibição exatos `Atena` e `Raquel Oliveira`;
- use biografia corporativa genérica e reutilizável entre sites, salvo pedido explícito de texto por nicho; não deixe o perfil global preso à vertical do site em que a correção nasceu;
- faça pre-read do usuário por ID e altere somente `name`/`description`; preserve username, e-mail, role, slug, senha e Application Password;
- valide por readback autenticado e pela página pública do autor, confirmando ausência do nome antigo e presença da biografia;
- em lote, persista resultado por domínio e trate rota de usuários ausente ou identidade ambígua como exceção fail-closed; busca pública não prova ausência, pois o WordPress pode esconder autores sem posts publicados.

Use `references/wordpress-author-profiles.md` para o fluxo REST/WP-CLI e o QA de operações multi-site. Para traduzir somente a apresentação de autoria de um post sem tocar no perfil ou template compartilhado, use `references/post-scoped-native-byline-preview.md`.

## Invalidação localizada e validação de cache

Em correções editoriais, limite a limpeza às **URLs específicas afetadas**, nunca ao site inteiro por conveniência. Enumere os URLs literais com a evidência da divergência, identifique a camada e confira se a renovação automática já entregou a versão atual; se entregou, não limpe novamente. A própria Atena investiga, executa a correção seletiva segura dentro da autoridade vigente e valida o resultado, sem encaminhamento rotineiro ao Zeus nem espera pelo retorno dele. Não substitua esse escopo por purge de host, prefixo, wildcard ou global; inspecione também os efeitos indiretos de métodos apresentados como “por URL”. Leve diretamente a Rodolfo somente bloqueio real de decisão, credencial, permissão ou Critical Subset, com diagnóstico e alvos exatos. Confirme depois as mesmas URLs canônicas, sem query; chamada aceita ou encaminhamento não comprova limpeza. Use `references/targeted-cache-readonly-diagnostics.md` para o preflight técnico e a distinção entre correção da cópia antiga e prevenção de recorrência.

### Eggbev/Cloudflare APO

Após atualizar conteúdo publicado no Eggbev, não confie apenas na resposta REST ou no WordPress admin. O Cloudflare APO pode servir HTML antigo em URL canônica com `cf-cache-status: HIT`.

Valide assim:

1. REST do post confirma título/conteúdo/excerpt/meta.
2. URL pública com `Cache-Control: no-cache` ou query cache-buster mostra o conteúdo novo.
3. Browser/DOM confirma elementos visíveis essenciais: título, CTAs, FAQ/details, tabela e links.
4. Se somente a variante fresca refletir a atualização, mantenha a URL canônica como pendente e diagnostique a camada real. Não troque o slug, reenvie o corpo nem faça novo upload para contornar cache: isso altera o alvo ou cria efeitos editoriais desnecessários. Invalidação deve seguir escopo técnico autorizado e os gates críticos aplicáveis; urgência de revisão não os substitui.
5. Depois de eventual reparo autorizado, valide novamente a URL canônica original e suas prévias sociais. Informe o que mudou e o que permanece pendente; a variante com query não comprova propagação.

## CTA final por referência/screenshot

Quando Rodolfo pedir “mesma estrutura” de CTA e enviar screenshots de hover:

- inspecione o HTML da referência quando possível;
- se screenshots/hover enviados pelo usuário corrigirem a interpretação, use os URLs confirmados pelo usuário;
- valide que os URLs aparecem no HTML publicado;
- se páginas oficiais retornarem 403 server-side por bloqueio externo, reporte isso como limitação de validação do destino, não como ausência do CTA, desde que o URL seja oficial/confirmado e esteja no HTML.

## Exceção Eggbev CAR BR / estratégia de chat: AD — Artigo Direto

Para Eggbev CAR BR/PT-BR, quando o contexto for funil de tráfego vindo de Facebook/chat/AI/ofertas, não assumir REC+P1. Rodolfo definiu esse tipo como **AD — Artigo Direto**:

```text
Facebook Ads -> URL de chat -> conversa -> botão final -> uma única URL de artigo
```

Nesse caso, o artigo de destino é **um artigo único de tráfego direto**, não é REC nem P1 tecnicamente. Não criar P1 salvo pedido explícito. Gatilhos equivalentes: `estratégia de chat`, `artigo de chat`, `tráfego direto`, `AD`, `artigo direto`. Se uma P1 tiver sido criada por engano e Rodolfo autorizar, excluir a P1 e mídia P1 escopada após verificar ID/slug/título, remover links REC -> P1 e trocar CTAs pelo bloco/destino correto do AD.

## Blocos CTA por screenshot e Google Auto Ads

Quando Rodolfo pedir bloco visual de botões por screenshot, reproduzir a estrutura visual, mas manter os botões dentro de **um único bloco HTML isolado** quando houver risco de anúncio entrar entre eles. Evitar três `wp:buttons` separados para blocos empilhados. Usar um contêiner único com classes/atributos como `mgs-car-options mgs-no-ad no-ad`, `data-no-ad="true"`, `break-inside:avoid`, `page-break-inside:avoid` e `contain:layout paint`. Se Rodolfo pedir para “subir um bloco acima”, mover o HTML para a fronteira editorial anterior no raw content, não apenas ajustar margem/CSS.

Para Eggbev CAR BR, quando o print/pedido mencionar o bloco de três botões finais, manter o layout azul já aprovado e usar os CTAs oficiais: `SIMULE AGORA – ITAÚ →`, `SIMULE AGORA – BANCO DO BRASIL →`, `SIMULE AGORA – CREDITAS →`, cada um com a legenda `Você será redirecionado para o site oficial.`. Se o pedido for trocar o bloco do começo, remover totalmente labels antigas como `CARRO PARCELADO SEM ENTRADA`, `BANCOS LIBERADOS` e `VEÍCULOS DISPONÍVEIS`. Se o pedido for trocar o CTA final `SAIBA MAIS`, substituir **somente** o botão final e sua legenda imediata; preservar FAQ, aviso `Atenção:` e demais blocos finais. Pitfall: regex amplo de `wp:buttons` até `SAIBA MAIS` pode apagar FAQ/aviso. Procedimento e validações: `references/eggbev-car-br-reference-image-and-cta-block-repair-2026-07-02.md`.

## Persuasão em rewrite de artigo por referência

Quando o pedido for seguir o mesmo modelo, preserve a estrutura e reescreva de forma mais persuasiva: **benefício percebido primeiro, ressalva factual depois**. Não abra conversão com negativas, mas nunca prometa aprovação, taxa, oferta, elegibilidade ou disponibilidade sem fonte. Exemplos e receita visual: `references/eggbev-car-br-persuasive-rewrite-and-image-branding-2026-07-02.md`.

## Imagem destacada e imagem interna por referência

Quando Rodolfo reprovar uma imagem como feia/irreal, com branding errado ou igual à imagem da referência, verificar a referência antes de gerar fallback. Procurar `og:image`, imagens visíveis no corpo e imagens próximas da tabela/CTA. A referência define estilo/composição, não autoriza copiar a mesma foto: se o artigo pronto usa uma foto específica, criar/substituir por imagem original com sujeito adequado ao artigo atual. Exemplo Eggbev CAR BR: para financiamento de veículos, trocar o carro da referência por um compacto/popular coerente com o mercado brasileiro, sem placa ou logo de montadora legível. Se usar imagem de referência como base técnica, remover/cropar/cobrir branding de terceiro, watermark, faixa colorida e placa legível; validar visualmente antes do upload.

Para imagens internas usadas no artigo Eggbev, substituir marca de outro site por Eggbev quando a peça visual tiver canto/overlay de marca, mas **não** colar o logo do Eggbev como recorte dentro de caixa branca. Recriar a assinatura visual de modo integrado: wordmark/texto `eggbev` no canto, letras bonitas, sem caixa branca, com fundo transparente ou grafismo leve na paleta do site. Validar que não sobrou texto como `wallet`/`wallet wisdoms`, que a placa não está legível, que não há imagem idêntica à referência e que a imagem continua natural.

Depois de `featured_media` ou troca de imagem interna, atualizar/refresh Yoast quando necessário e validar que o HTML público/`og:image` mostra a nova imagem e não a antiga.

## Arquivos de referência

- `references/customizer-footer-copy-repair.md` — distinguir aviso de rodapé do corpo, corrigir somente a cópia armazenada por idioma e comprovar preservação/renovação da URL específica sem alterar templates ou locale.

- `references/no-write-next-canary-handoff.md` — pacote local para próximo canário: hashes/revisões, colisões em todos os estados, controles públicos e primeiro write exclusivo.
- `references/local-batch-source-evidence-qa.md` — evidências por artigo, recuperação de shell/PDF escaneado e validação final de lotes locais.
- `references/localized-document-language-existing-renderer.md` — localização por documento usando renderer instalado, efeitos do save WPCode, slashing/ativação em processos separados, canário e QA público preservando locale global.
- `references/public-readonly-technical-audit.md` — auditoria pública sem credenciais/escritas: HTML/head, robots, imagens sociais/schema, datas principais, sitemaps e reconciliação determinística.

- `references/targeted-cache-readonly-diagnostics.md` — prova de camada WPFC por corpo/hash, Reflection de efeitos CDN/Yoast/nginx e distinção entre API URL e primitiva de arquivo; diagnóstico sem purge.
- `references/general-seo-category-drafts.md` — procedimento para analisar uma categoria completa, reproduzir seu padrão mensurável e criar lotes de artigos SEO em draft com mídia, links, Yoast e readback.
- `references/wordpress-author-profiles.md` — padronização segura de nome e biografia de autores, inclusive em lotes multi-site, preservando identidade e credenciais.
- `references/scoped-author-security-exception-qa.md` — somente após decisão de segurança específica: guards por requisição, cache/OPcache, estágio atômico, controles negativos e limites da página-base.
- `references/existing-wordpress-content-replacement.md` — receita para trocar conteúdo demo em posts/páginas/CPTs existentes, preservando blocos, mídia, metadata suportada, rollback e QA desktop/mobile.
- `references/eggbev-car-br-manual-rec-p1-2026-07-01.md` — caso Eggbev CAR BR/PT-BR, novo site_key seguro e padrão de CTA final com Itaú, Banco do Brasil e Creditas.
- `references/eggbev-car-br-reference-model-1-cache-2026-07-01.md` — correção de modelo CAR BR: fidelidade estrutural a referência, bloco final REC com FAQ/CTAs e validação de cache Cloudflare APO.
- `references/eggbev-car-br-rec-only-funnel-featured-repair-2026-07-01.md` — correção do funil REC-only longo, cleanup de P1 criada por engano, blocos de screenshot e troca de featured image a partir da referência.
- `references/eggbev-car-br-cta-isolation-and-branded-image-2026-07-01.md` — correção final de layout: mover CTA um bloco acima, isolar os 3 botões contra Google Auto Ads e trocar imagem de referência com branding externo por versão Eggbev.
- `references/eggbev-car-br-persuasive-rewrite-and-image-branding-2026-07-02.md` — reforço do padrão de rewrite persuasivo/benefit-led e branding integrado de imagem sem recorte bruto de logo.

## Relação com outras skills

Esta skill complementa `content-generate-rec-p1` e `content-publish-wordpress` quando a configuração do site ou da vertical ainda não é coberta pelo runner padrão. Use `content-article-quality-audit` para os critérios de aceite público. Em caso de conflito, siga a autoridade canônica e a rota operacional vigente; escale somente a ação estrutural protegida ou a dependência técnica concreta, não a entrega editorial inteira.