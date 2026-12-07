---
name: content-article-quality-audit
description: Conferir artigos WordPress antigos/atuais de sites MGS, validando inventário completo via yydev-show-pages, tags REC/P1, links REC→P1, botões/CTAs e planilhas de auditoria.
---

# content-article-quality-audit

## Quando usar

Use esta skill quando Rodolfo ou Raquel pedir conferência/auditoria de artigos WordPress já publicados, especialmente:

- validar se todos os artigos de um site entraram em uma planilha;
- conferir tags de REC e P1;
- identificar artigos faltando tags padrão;
- mapear REC → P1 por botões/cards/LazyBlocks;
- encontrar links divergentes em botões/CTAs;
- auditar conteúdo antigo antes de correção editorial.

Esta skill é de **Content Operations** e pertence à Atena. Zeus pode auditar/orquestrar quando houver erro recorrente, divergência de contagem ou risco técnico.

## Definir cobertura antes da coleta

1. Classifique o pedido como inventário completo do site, lote fechado de artigos ou revisão de IDs existentes.
2. Para lote fechado, use o manifesto autorizado como denominador: preserve os IDs esperados, inclusive bloqueados e ainda não criados. Resolva cada número citado pela gestora para a tupla `número de revisão → ID local → domínio → post ID → URL` antes de consultar ou delegar; numeração do relatório, sufixo do ID local, ID WordPress e linha da planilha podem ser diferentes. Confira unicidade, cobertura e faixas de ownership em código; não derive o alvo do número isolado nem enumere o site inteiro para reconstruir um lote conhecido.
3. Para inventário completo de um site autorizado, use a lista autenticada de `yydev-show-pages` e reconcilie os IDs com os registros consultados. Uma contagem isolada ou um sitemap não prova cobertura integral.
4. Filtre registros institucionais por ID, chave ou fonte editorial pertinente **antes** de emitir saída; um lookup de continuidade não deve virar dump de registro global ou inventário de outros escopos.

## Inventário completo de um site

Quando esse for o escopo autorizado, consulte `yydev-show-pages`:


1. Logar no WordPress do domínio.
2. Abrir no navegador:

```text
https://dominio.com/wp-admin/admin.php?page=yydev-show-pages
```

3. Ler a seção:

```text
There are xxx published posts
```

4. Usar essa lista/contagem como referência para cobertura.
5. Só usar `post-sitemap.xml` como fallback/proxy quando não houver sessão WP Admin. Se usar sitemap, reportar que ele pode esconder posts e não é validação 100%.

## Estados e evidências por artigo

- Separe conteúdo preparado, rascunho confirmado, `publish` observado, disponibilidade pública e QA integral. Use GET autenticado do ID exato para contar publicação no WordPress e registre o ID de edição do rascunho sem preencher URL pública. Preencha o link canônico real apenas quando a URL normal entregar o artigo esperado a um visitante; se só abrir em um perfil, registre qual abre e qual falha. Um 404 em desktop não torna o post rascunho quando `publish` e a leitura mobile estão comprovados.
- Em resultados mistos, derive por ID único os conjuntos de cadastrados, rascunhos, publicados no WordPress, acessíveis nos perfis verificados e aprovados integralmente. Conte publicação pelo `status` nativo do ID, não por célula de URL preenchida: um publicado pode estar inacessível, e a prévia de um rascunho pode abrir com login. Reconcilie os estados com o manifesto e o ledger antes de atualizar o saldo. Atualize a cobertura conforme o critério de elegibilidade do lote; restaurar links de acervo numa página paginada não cria publicações nem torna REC/P1 elegíveis. Nas colunas de notas, informe resultados comprovados; deixe cálculo não persistido identificado nas pendências, sem apresentá-lo como nota confirmada do WordPress.
- Vincule cada aceite ao domínio, post ID, URL, status e hash do corpo atual, com caminhos e hashes de evidências reais. Uma revisão de corpo exige nova análise e novas provas; não reaproveite silenciosamente o aceite anterior.
- Defina os gates pelo briefing antes de escrever o relatório. Quando `Não verificado` for expressamente aceito para uma métrica, mantenha a limitação explícita, sem nota/cor inventada nem bloqueio adicional não solicitado; isso não dispensa os demais gates ou supersede contratos com exigência de score mínimo.
- Use rótulos distintos para falta de comprovação e defeito observado: ausência nas páginas de arquivo consultadas não prova ausência no arquivo inteiro; divergência de HTML/schema pode exigir diagnóstico mesmo com cadastro correto. Ao encerrar um critério de um rascunho, atualize o motivo remanescente sem promover status nem preencher URL pública. Valide a partição por ID (`draft`, `publish` e aceite integral) antes e depois: um subtítulo de status pode mudar legitimamente sem mudar a contagem, e totais iguais não detectam uma promoção indevida compensada por outro ID.
- Superseda uma pendência histórica somente com prova atual do mesmo objeto e gate. Para integrar auditorias paralelas, aplique um patch de critérios à projeção mais recente, depois de conferir identidade, hashes das evidências e compatibilidade com a revisão atual; não substitua o registro inteiro pelo snapshot antigo do revisor, pois isso pode restaurar pendências já resolvidas ou apagar correções de outra frente. Resolver a bio não aprova automaticamente sitemap, idioma, layout ou o artigo inteiro. Conte separadamente artigos, URLs, critérios encerrados e células alteradas: essas quantidades podem se sobrepor e não são intercambiáveis.
- Grave cada nova coleta em arquivo/label próprio. Não sobrescreva evidências referenciadas por aceites com hash, pois isso invalida sua proveniência. Ao receber um callback ou retomar um QA independente concluído, use o identificador da execução para abrir seu recibo final exato; um recibo vizinho do mesmo portal não comprova o artigo ou critério retornado. Verifique hashes e critérios e reconfirme por GET autenticado o domínio, ID, URL, status e hash raw dos alvos; vincule essa nova prova aos overlays sem repetir o reparo. Se a conclusão já estiver integrada, não regrave nem envie novo informe sem mudança material. Uma nova resposta pública HTTP200 confirma disponibilidade, não substitui a prova anterior de DOM/desktop/mobile nem encerra sozinha idioma, autoria ou layout. Se a revisão raw divergir, suspenda apenas os critérios cujo vínculo foi invalidado e reconcilie-os antes de integrar.
- Antes de integrar um critério, compare também os IDs adicionais que o recibo menciona com a matriz vigente. Uma regeneração da partição pode revelar um post do lote já publicado cuja linha ainda está planejada. Reabra o recibo de publicação daquele ID, confira GET autenticado e URL pública normal e, se comprovado, integre a promoção da linha e o saldo da categoria na mesma atualização; encontrar o post no XML não basta para inventar resultado de publicação, notas ou aceite integral. Depois de integrar, recalcule na mesma matriz os critérios restantes, as explicações humanas e o aceite integral; atualize juntos os ponteiros do índice para matriz, snapshot remoto, verificação e saldo por portal. Preserve o conjunto anterior de aceites quando nenhum artigo tiver encerrado todos os critérios: uma correção real pode reduzir pendências por artigo sem aumentar o total de artigos com OK. Não deixe uma explicação antiga de bio ou um contador de células do incremento anterior acompanhar a nova prova.
- Ao consolidar métricas com níveis de prova diferentes, mantenha por artigo o método, o hash da revisão, a data observada e o alcance da validação. Distinga o manifesto completo do ledger de provas: este pode conter somente os artigos já verificados. Antes de preparar o write, calcule em código `faltantes = IDs_manifesto - IDs_ledger`, confira duplicatas e IDs estranhos ao lote e reconcilie o conjunto novo com os faltantes ou com substituições explicitamente comprovadas. Não exija que um ledger parcial já tenha o total final nem preencha registros ausentes com notas presumidas; exija cobertura exata somente depois de integrar as provas reais. Some por IDs únicos, sem interseção, os resultados anteriores ainda válidos e os novos; não apresente a soma como reanálise integral atual nem como prova numérica das duas camadas quando parte só tem postmeta numérico e classificação nativa do indexable. Quando o editor real produzir notas diferentes do cálculo offline, superseda somente as células e os critérios das notas pela prova persistida mais forte, preservando os artefatos anteriores e as pendências independentes. Atualize também o rótulo do resumo para refletir os níveis efetivamente comprovados, pois um cabeçalho antigo pode exagerar a garantia mesmo com números corretos.
- Compare taxonomia com a intenção final aprovada, não apenas com um payload intermediário: a montagem inicial pode conter só os termos operacionais, enquanto a resolução posterior acrescenta os termos temáticos corretos. Resolva os IDs nativos atuais e confira os nomes/classes esperados antes de declarar deriva ou restaurar um subconjunto antigo. Ao consultar `include`, use uma lista separada por vírgulas ou a serialização de array explicitamente suportada; repetir a chave escalar pode fazer o PHP manter só o último ID. Exija cobertura exata dos IDs solicitados e preserve as evidências da comparação antiga.
- Para conferir autoria e data visíveis, leia o cabeçalho do artigo e o bloco de autoria renderizados como visitante, em desktop e celular. Se o seletor encontrar a caixa mas o `innerText` vier vazio, traga a aba à frente e role o nó real antes de testar seu texto: `scrollIntoView({block:'center', behavior:'instant'})` evita medir no meio da animação de rolagem. Aguarde com limite até o nome e a bio aparecerem e o retângulo entrar na viewport; registre separadamente a amostra inicial. Confirme a mesma URL canônica, visibilidade computada e posição do nó; presença no DOM ou `textContent` sozinhos não provam apresentação ao leitor. Não faça essa rolagem interferir na amostragem fria do carregamento. Se `time`, `[rel=author]` ou as classes esperadas não retornarem nós, inspecione os elementos visíveis próximos ao H1 e à biografia: temas podem usar parágrafos ou spans sem marcação semântica. Compare o nome/link do autor e, se houver, o rótulo localizado dentro do mesmo bloco visível, normalizando espaços e quebras; uma string contígua como `Por Atena` pode não existir no HTML quando rótulo e nome são nós irmãos. Conte os créditos visíveis no documento inteiro e, quando houver link de autor, abra o destino normal e confirme a mesma identidade. Não transforme a falta de avatar ou de um prefixo separado em falha de autoria se o briefing não os exige e o bloco correto é visível; confirme a configuração nativa de avatares em leitura, sem alterá-la para satisfazer o teste. Registre o texto, seletor, localização e perfil; autoria ou data no JSON-LD não comprova exibição. Até localizar o elemento real ou demonstrar sua ausência no renderizador, use `não comprovado`. Confronte a data com o rótulo, o formatter instalado e o instante nativo correspondente (`get_the_modified_time` é modificação, não publicação); preserve a coluna Data como publicação e não altere timestamps para corrigir apresentação ou satisfazer um comparador.

## Apresentação responsiva: medir o defeito antes de fechar o critério

1. Abra a URL canônica normal sem login em desktop e em pelo menos duas larguras móveis relevantes. Confirme a URL e `screen.width`/`documentElement.clientWidth` reais antes de medir; largura configurada no emulador não é prova da viewport usada. Em correção de navegação, meça também a faixa intermediária e os dois lados do breakpoint: o menu móvel pode caber enquanto o menu desktop ultrapassa a tela assim que volta a aparecer. Teste com menu e busca fechados **e abertos**. Confira retângulos, foco, teclado e acionamento dos controles: ausência de rolagem horizontal e possibilidade de enviar com Enter não comprovam que o botão esteja inteiro e acessível ao toque.
2. Em navegação fria, instale a coleta antes de abrir a URL (por exemplo, `Page.addScriptToEvaluateOnNewDocument` no Chromium) para amostrar `clientWidth`, `scrollWidth` e `getBoundingClientRect()` dos elementos que excedem a viewport. Registre as amostras do carregamento e repita após carregar fontes, rolar até a região afetada e estabilizar. Vincule o pico ao elemento e ao mesmo instante: um iframe com largura igual à viewport, mas deslocado à direita, pode causar o alargamento mesmo com o corpo e o rodapé corretos. Não atribua causa só porque um iframe está presente; caixa ou iframe visível também não prova anúncio preenchido. Repita em visita fria se o defeito for intermitente. Registre separadamente pico, largura estabilizada e preenchimento realmente observado; uma visita sem alargamento após a carga não encerra um defeito de inicialização reproduzido.
3. Se um rótulo visível não existir no HTML ou em `innerText`, inspecione o `content` computado de `::before`/`::after` do componente durante a carga e confirme com captura na mesma visita. Separe rótulo, estado `filled`, iframe e criativo efetivamente visível; nenhum deles substitui os demais. Quando a moldura estourar em fases diferentes, registre por fase o pico e os elementos que ultrapassam a largura no mesmo frame, sem atribuir à publicidade um pico anterior sem iframe. Não atribua ao loader o excesso só porque ele acompanha a largura já expandida; teste sem ele apenas em replay.
4. Em correção de rodapé, confira cada rótulo e link afetado na viewport; use um `Range` sobre o texto e registre suas bordas, visibilidade, quebras e destino. O retângulo do contêiner pode caber com os caracteres cortados. Compare antes/depois no mesmo artigo e em um controle não alterado, incluindo desktop. Declare corrigido apenas o rodapé se anúncio, carregador ou outra região ainda reproduzir alargamento; preserve esses critérios pendentes no relatório.
5. Se o cabeçalho estourar antes do CSS assíncrono e antes de qualquer anúncio, teste um frame com parser interrompido logo após o cabeçalho. Entregue a regra localizada antes desse frame (CSS crítico existente), não no corpo ou após a carga. O replay comprova a posição da regra, não a rota de gravação nem a correção em produção. Meça a borda máxima com logo e fontes em ordens diferentes, cheque as larguras intermediárias e ambos os lados do breakpoint; não copie o corte de outro portal por aparência. Revalide busca aberta, foco, toque e submenus: `scrollWidth` da página normal não prova que o botão cabe no overlay. Se o campo flex tiver mínimo intrínseco, teste `min-width` somente no input exato antes de alterar margens ou esconder controles. Não recorte, redimensione ou atrase anúncios para satisfazer esse teste; registre amostras com/sem iframe e não declare preenchimento não observado.
6. Em correção de tabela, localize o `<table>` renderizado e inspecione sua ancestralidade para encontrar o nó que realmente rola; não presuma que o tema manteve `figure.wp-block-table`. Confirme `scrollWidth`, `clientWidth` e as bordas desse nó; exercite teclado e roda/gesto até a última coluna e comprove que `window.scrollX` não se move. Compare cabeçalhos, células e links com a versão anterior, e confirme desktop e um post de controle. Feche o gate da tabela separadamente: largura final correta ou rolagem local funcional não elimina um pico da página provocado por outro componente durante a carga.
7. No fechamento, separe layout editorial validado, defeito de anúncio observado e cenário com anúncio preenchido não amostrado. A falta de preenchimento não reprova por si só um aceite editorial cujos critérios passaram, mas também não certifica o cenário com anúncio; registre a condição. Se já houve alargamento atribuído ao anúncio, mantenha essa pendência até revalidar a fase que reproduzia o defeito. Não use o teste sem anúncio para encerrá-la.

### Fechamento SEO em dois eixos

Siga `content-site-vertical-operations` para delimitar as correções editoriais e separar a manutenção do portal. Reconcilie **conclusão editorial** e **QA público integral** nesta ordem:

1. Faça GET autenticado do ID exato com `context=edit`, compare o SHA-256 de `content.raw` e confira a URL pública normal, os cards de categoria e o sitemap conforme o briefing. Integre os aceites anteriores ainda compatíveis, sem repetir correções. Se um hash antigo divergir, procure o recibo posterior que vincula a revisão final ao mesmo ID; reaproveite apenas os critérios preservados ou novamente comprovados. Leituras HTTP com perfis desktop/mobile não substituem o QA de geometria no navegador.
2. Cruze as evidências mais recentes com o lote inteiro, inclusive artigos já marcados `OK` usados como controle. Se um controle com aceite anterior reproduziu o defeito externo numa condição antes não testada, retire só o aceite integral daquele ID; preserve o aceite editorial e a prova anterior com seu alcance. Não estenda a classificação aos demais artigos por instalação ou template sem evidência individual.
3. Na aba `Artigos`, preserve as 19 colunas do SEO100. Use `OK` apenas para QA integral no recorte verificado e `Publicado — editorial concluído; pendência técnica externa` quando a prova editorial estiver completa e só restar manutenção externa. Na coluna `Pendências`, separe `Editorial:` de `Técnica externa:` e identifique sintoma, impacto, componente, responsável e condição não comprovada. Se ambos os tipos existirem, mantenha ambos e não feche o editorial. Se a causa não estiver provada, descreva a observação sem atribuição conclusiva. Preserve o histórico, as notas reais e os links.
4. Atualize `Artigos` e `Leitura` no mesmo batch. Derive os totais por ID único para publicados, concluídos editorialmente, QA integral e pendências de cada tipo. Reclassificar QA não altera quantidade publicada, cota, histórico de cache ou nota. Após a releitura, dê o link da planilha e explique qualquer delta de contagem por evidência nova, sem narrar o trace. Encerrar o editorial não dá baixa na manutenção externa nem autoriza novo lote.

## Aceite humano de um critério editorial

Quando a gestora autorizada validar explicitamente um componente antes listado como pendente, como biografia ou apresentação:

1. Confirme remetente, mensagem literal e escopo na origem; resolva os artigos afetados pela matriz atual. Interprete a validação apenas para o componente e os alvos identificados, sem transformá-la em regra global ou aprovação do lote inteiro.
2. Registre a decisão na fonte canônica da tarefa e vincule-a ao critério como **aceite humano**. Preserve a observação técnica anterior e diferencie `observado automaticamente` de `aceito pela gestora`; o aceite não comprova ativação de plugin, alteração de renderer ou novo teste público. Se o modelo usar um único booleano de liberação, registre também a base humana e a evidência da decisão para não apresentar esse booleano como resultado de um teste que não ocorreu.
3. Retire somente a pendência aceita da matriz e das explicações da planilha. Preserve os outros critérios, limitações de métricas, notas humanas e status; recalcule o aceite integral por artigo e os totais por IDs únicos, pois encerrar um componente pode não encerrar nenhum artigo.
4. Atualize apenas as células necessárias, faça GET de readback e sincronize os ponteiros do índice/checkpoint com a nova matriz e o saldo. Não deixe o relatório remoto sem a decisão nem o checkpoint repetindo o bloqueio supersedido.
5. Confirme brevemente o registro e o que realmente continua pendente. Não regrave um perfil já aprovado, não ative componentes e não reabra a mesma exigência por um diagnóstico histórico, salvo nova evidência material ou mudança de escopo.

## Conferência semântica de JSON-LD e idioma público

1. Colete a URL canônica normal como visitante, sem query de diagnóstico, e salve HTML, HTTP, URL efetiva, instante e SHA-256 em uma nova evidência. Extraia todos os blocos `script[type="application/ld+json"]` com parser HTML e interprete cada JSON; não procure defeitos apenas por regex no HTML inteiro. Registre JSON inválido separadamente, sem tratá-lo como grafo vazio aprovado.
2. Percorra recursivamente objetos e arrays, preservando o caminho de cada propriedade e o `@type` do nó. Para detectar host IP literal, aplique `urllib.parse.urlsplit(valor).hostname` e `ipaddress.ip_address(host)`; não confunda números em caminhos, hashes ou texto com endereço de servidor.
3. Separe ocorrências em `@id` das propriedades que representam recursos ou ações, como `url`, `contentUrl`, `urlTemplate` e itens de breadcrumb. Um `@id` pode ser somente identidade de nó: sua aparência legada, isoladamente, não comprova destino quebrado nem autoriza migração. Preserve referências entre nós e confirme a semântica antes de propor alteração. Conte identificadores e URLs de recurso separadamente; excluir falsos positivos de identidade não encerra os recursos realmente incorretos do mesmo artigo.
4. Para idioma, confronte separadamente `html[lang]`, `meta[property="og:locale"]` e `inLanguage` nos nós do documento, identificados por tipo e URL do artigo. Não use o idioma institucional de `WebSite` ou do logo como substituto da declaração de `Article`/`WebPage`, nem altere o idioma global para satisfazer um teste por artigo.
5. Compare `datePublished` e `dateModified` aos instantes nativos em GMT antes de abrir uma pendência. Se os instantes forem iguais e a fonte do renderer instalado confirmar que ele só emite `dateModified` quando a modificação é posterior, registre a omissão como esperada. Não salve o post só para gerar `dateModified`; confira a data visível separadamente.
6. Integre somente o critério demonstrado na revisão atual. HTTP200, parser executado ou nova coleta não significam correção; mantenha o gate pendente enquanto o campo incorreto continuar presente e preserve os demais aceites.

## Conferência pública de sitemaps e arquivos de categoria

1. Leia o índice de sitemap na URL normal como visitante, valide seu XML e extraia os filhos dos elementos `loc` efetivamente anunciados. Para uma conferência integral do sitemap, visite todos esses filhos dentro do domínio permitido e reconcilie a cobertura com a lista anunciada; para uma conferência restrita, registre explicitamente quais partições foram verificadas. Não derive a lista de nomes presumidos nem aceite o índice válido como prova dos documentos filhos. Salve os bytes completos e valide cada documento com parser XML, por exemplo `xml.etree.ElementTree.fromstring(raw)`, antes de procurar as URLs dos artigos. Se a navegação Chromium devolver o HTML da transformação XSL do sitemap, obtenha os bytes originais por GET direto à mesma URL normal com o mesmo perfil de visitante (por exemplo `context.request.get` do Playwright); não confunda o HTML apresentado pelo navegador com os bytes recebidos no transporte. HTTP200 bruto com warnings HTML antes da declaração XML continua sendo sitemap inválido; não remova o prefixo para fabricar um documento aprovado.
2. Compare cada `loc` literal com a URL canônica do artigo. Use variantes com query ou no-cache somente para diagnosticar divergência de representação; registre separadamente XML válido, presença do artigo e correspondência de `lastmod` com a modificação nativa. Uma variante válida não aprova a URL normal inválida.
3. Reconfirme o ID nativo do termo e navegue as URLs públicas reais do arquivo. Descubra a paginação também por `<link rel="next">` no cabeçalho; um card encontrado na página seguinte não encerra a ausência na primeira se a consulta nativa o coloca nela. Registre associação, presença em cada página e atualização da primeira página separadamente. Primeiro inspecione um card visível de controle no DOM para identificar o contêiner repetido da listagem principal; o tema pode usar `div` em vez de `<article>`, e zero nós do seletor não prova ausência de posts. Teste o seletor no controle antes de buscar o href literal do alvo dentro do card, usando o ID/classe do post quando exposto. Não aceite menu, related, schema ou sidebar. Registre, para cada página consultada, URL efetiva, canonical, ordem dos cards e IDs da consulta principal. Se duas páginas repetirem cards, compare a consulta nativa com os cards renderizados pelo template para cada número de página: seleção nativa distinta com cards repetidos já na renderização de origem indica defeito de paginação do template, não prova cache obsoleto da página seguinte. Aplique a mesma separação se a página seguinte exibir só parte da seleção: compare conjuntos e ordem por página e liste os IDs faltantes; só atribua à camada de cache depois de confrontar a renderização nativa e a representação pública do mesmo endereço. Registre a divergência como pendência do arquivo, sem invalidar um card comprovado na primeira página nem renovar a próxima por inferência.
4. Se a associação estiver correta, mas o card não aparecer nas representações públicas consultadas, teste somente em leitura a consulta principal com categoria e idioma explícitos, por exemplo `wp(['cat' => $term_id, 'post_type' => 'post', 'post_status' => 'publish', 'lang' => $lang])`, omitindo `lang` sem Polylang. Valide `is_category()` e `get_queried_object_id() === $term_id`; em site multilíngue, confira também o filtro de idioma aplicado e o idioma nativo por post, não o locale global nem `pll_current_language()` isoladamente. Só definir `REQUEST_URI` no bootstrap CLI pode executar a consulta da home e produzir um falso positivo. Registre IDs devolvidos, exclusões e paginação da consulta validada; ela serve para diagnosticar seleção nativa, não para aprovar a listagem pública ou atribuir a ausência ao cache.
5. Mantenha os critérios independentes: presença comprovada na categoria não encerra sitemap, e associação ou consulta nativa correta não comprova card público. Quando uma publicação deslocar o último card de uma página cheia, compare a ordem anterior e a nova, e confirme na consulta/renderização nativa da página seguinte para onde ele foi. Registre `deslocamento nativo` como prova distinta de `card visível na página seguinte`; não abra ou renove um cache irmão fora do escopo só para comprovar preservação. Ao integrar um recibo de outra frente, confira a semântica dos indicadores contra a evidência: `true` em um grupo de pendências pode significar “falta validar”, não “passou”. Resolva divergências pelo card observado ou pelos `loc`/`lastmod` do XML normal antes de atualizar a planilha. Ao não localizar um artigo, diga “ausente nas páginas consultadas” até comprovar a cobertura completa do arquivo; não declare ausência global por amostra.

## Explicar pendências de um relatório existente

1. Localize o checkpoint da iniciativa e siga seu índice até a projeção e o relatório atuais. Confira também os índices finais dos pacotes apontados: um checkpoint ou recibo geral pode continuar antigo enquanto o executor já gravou resultados posteriores. Se um índice final declarar relatórios anteriores supersedidos, siga os caminhos e confira os hashes da versão indicada antes de integrar. Não use os contadores iniciais do manifesto nem uma mensagem antiga como estado vigente: o manifesto pode preservar o plano enquanto os recibos registram a execução posterior.
2. Leia a aba exata da planilha pela API e resolva as colunas pelo nome do cabeçalho vigente, não por posição fixa. Se os IDs técnicos não tiverem coluna própria, use o manifesto como denominador e reconstrua o mapa artigo → linha a partir dos IDs estáveis que o contrato já preserva na coluna de histórico. Busque o token inteiro; aceite um `#número` como ID WordPress somente na posição ou com o rótulo definidos no contrato, pois o histórico também cita mídia, revisões e outros posts. Exija correspondência única e confronte domínio, título e URL (ou ausência de URL pública no rascunho) com o GET autenticado do ID exato. Use o mapa de linhas anterior só como referência: a gestora pode ter reordenado a aba. Não recrie a coluna de ID nem use o número da linha como identidade. Agregue os motivos por artigo antes de emitir saída; não imprima todas as células nem o registro institucional inteiro para responder uma pergunta de andamento.
3. Reconcilie os motivos com as evidências atuais por artigo. Use o relatório consolidado para os totais registrados, mas a prova mais recente do mesmo objeto/gate para saber o que ainda falta; um diagnóstico antigo de biografia ou layout pode ter sido supersedido sem encerrar outros gates. Separe explicitamente intervenção ainda necessária, intervenção concluída sem integração no relatório e aceite final ainda não comprovado. Não interprete a quantidade de status pendentes como quantidade de defeitos reais ou de publicações faltantes. Não apresente uma coleta histórica como nova verificação pública.
4. Agrupe a explicação em linguagem editorial: presença em categoria/sitemap; autoria; idioma/datas/canonical; layout; fontes externas. Separe falta de comprovação de defeito confirmado e indique quais grupos dependem de execução editorial, manutenção técnica ou decisão humana. Não atribua todos os casos a cache nem trate indexação no Google como requisito automático de QA.
5. Abra com a distinção entre publicado e validado; mantenha artigos ainda não publicados em grupo separado. Dê um exemplo específico apenas quando sustentado pela evidência atual. Se informar contagens por motivo, deduplique por ID e avise que os grupos podem se sobrepor; não some pendências sobrepostas como se fossem artigos diferentes.
6. Ao explicar cache, diga primeiro qual objeto está desatualizado e se pertence à produção atual: por exemplo, cópia da página anterior à correção da biografia ou listagem anterior à publicação. Evite apenas “versão antiga”, pois isso pode parecer reaproveitamento de texto de outro lote. Separe cópia pública desatualizada de defeito real de idioma, data ou layout; não recomende reescrever o artigo nem regravar um cadastro já correto para corrigir sua representação pública.

### Reconciliação após interrupção ou mudança de thread

1. Quando o pedido for analisar o saldo após `/stop`, faça somente leitura; não reative scripts de aplicação para descobrir se terminaram. Leia os recibos de efeito e readbacks existentes: uma promessa de execução não comprova efeito, e ausência de resposta no chat não prova ausência de trabalho concluído.
2. Para cada lote relacionado, consulte o fim da própria thread e sua fonte canônica final antes de listar pendências. Não transporte automaticamente o saldo antigo da thread principal: outra execução pode ter encerrado o lote ou um componente enquanto a conversa principal ficou parada.
3. Monte o saldo por objeto e critério, preservando resultados concluídos e deixando explícitos os alvos ainda sem prova. Separe o escopo do pacote de sua consequência editorial: URLs de cache resolvidas não são artigos integralmente aprovados; erros de um subconjunto não são a contagem global do lote.
4. Responda com o que falta executar, o que falta apenas consolidar e o que não deve ser repetido. Se a investigação corrigir seu informe anterior, diga isso diretamente. Identifique a primeira etapa sem comprovação e a dependência exata, sem atribuir causa ao travamento do agente a partir das pendências dos sites.

## Colunas padrão da planilha

Para auditoria REC/P1 completa, usar:

1. `Data REC`
2. `Artigo REC`
3. `Tags REC`
4. `Data P1`
5. `Artigo P1 / Link Final`
6. `Tags P1`
7. `Tipo`
8. `Links nos botões`
9. `Alerta links`
10. `Tags faltando` quando Rodolfo pedir auditoria de tags padrão.

Manter uma linha por REC/artigo principal. Se uma P1 já aparece na coluna E como destino de uma REC, ela **não deve aparecer duplicada na coluna B**.

## Descoberta REC → P1

A relação REC→P1 vem dos links reais dentro do artigo, não do slug.

1. Abrir o artigo público.
2. Extrair links apenas do corpo editorial real:
   - `article.main-content`, `jd-post-content`, conteúdo do post;
   - botões/cards/LazyBlocks;
   - comentários HTML com LazyBlock devem ser desempacotados para leitura.
3. Ignorar:
   - menu;
   - footer;
   - sidebar;
   - breadcrumbs;
   - related posts;
   - category/tag/archive links;
   - social links;
   - imagens e anexos.
4. Se muitos RECs apontarem para a mesma P1 sem sentido, parar: provavelmente o parser capturou related posts/widget, não CTA real.
5. Seguir redirects de links internos antes de classificar P1. A URL final/canônica é a que deve ir na coluna E.
6. Manter URL original em `Links nos botões` quando for útil para auditoria, especialmente IP legado ou typo corrigido por redirect.

## Tags REC/P1

Para cada URL interna representada na planilha:

1. Extrair post ID do HTML público:
   - `postid-123`;
   - `/wp-json/wp/v2/posts/123`;
   - shortlink `?p=123`.
2. Buscar dados pela rota correta:

```text
/wp-json/wp/v2/posts/{id}?_fields=id,date,link,slug,tags,title,status
```

3. Resolver tags via:

```text
/wp-json/wp/v2/tags?include=...
```

4. Não confiar só em `/wp-json/wp/v2/posts?slug=...`; em sites MGS essa rota pode retornar `[]` para posts publicados e causar falso “sem tag”.
5. Coluna `Tags REC` e `Tags P1` não devem ficar vazias para artigo interno.
6. Se a rota correta por ID confirmar `tags: []`, escrever exatamente:

```text
SEM TAGS NO WP
```

Não apagar a linha e não deixar vazio.

## Auditoria de tags faltando

Quando Rodolfo pedir para identificar tags padrão faltando, adicionar coluna `Tags faltando`.

Não tentar adivinhar qual país ou vertical específica deveria ser. Validar só a presença das classes obrigatórias.

Para REC, deve existir:

- uma tag de vertical, ex.: `cc`, `emp`, `car` etc.;
- uma tag de país, ex.: `br`, `us`, `es`, `za` etc.;
- uma tag de língua, ex.: `lang_en`, `lang_es`, `lang_pt` etc.;
- a tag `rec`.

Para P1 interna, deve existir:

- uma tag de vertical;
- uma tag de país;
- uma tag de língua;
- a tag `p1`.

Formato da coluna:

```text
OK
REC faltando: vertical, país
P1 faltando: língua, p1
REC faltando: país | P1 faltando: p1
N/A
```

Use `N/A` apenas quando a linha não for REC/P1 interna auditável, por exemplo artigo SEO sem P1 interna.

## Links e botões

Para cada artigo:

1. Conferir todos os botões/cards/LazyBlocks dentro do corpo editorial.
2. Preencher `Links nos botões` com todos os destinos encontrados.
3. Se mais de um destino real aparecer, preencher `Alerta links` com:

```text
LINKS DIFERENTES NOS BOTÕES
```

4. Se houver mais de uma P1 interna possível:

```text
MAIS DE UMA URL INTERNA/P1
```

5. Se link com IP legado for canonicalizado:

```text
IP LEGADO CANONICALIZADO
```

6. Se tudo estiver consistente:

```text
OK
```

## Fontes públicas: transporte, conteúdo e aderência factual

- Registre separadamente HTTP/URL final efetivamente observados, recuperação de conteúdo substantivo e sustentação do trecho citado. Texto obtido pelo extrator sem status/frescor expostos não autoriza declarar GET direto 200 ou recurso atual comprovado.
- Não rotule 403, desafio 202 vazio, falha TLS ou timeout como link morto/404. Use tentativas independentes limitadas e mantenha a limitação explícita; não troque hrefs só para esconder uma barreira de acesso.
- Compare o parágrafo exato com a fonte lida. Não equipare automaticamente materiais, termos legais ou características parecidas. Se um termo não estiver sustentado, registre a lacuna e prepare a menor correção editorial com revisão/hash/análise correspondentes; não fabrique apoio factual ou recalcule uma nota fixa.
- Confira o conteúdo e o destino final mesmo com HTTP 200: uma página de erro devolvida com sucesso não comprova acesso à fonte original e tampouco é um HTTP 404. Preserve o código real, a URL final e o significado editorial da resposta em campos separados.
- Identifique a rota de comprovação: status de navegação observado no navegador com documento substantivo pode provar acesso por essa rota, mas não equivale a GET direto sem cache. Registre quando status, frescor ou URL final não forem expostos pelo extrator; recuperação substantiva e transporte são provas distintas.
- Confirme a URL efetiva e o documento selecionado em cada coleta DOM, principalmente após outra invocação ou mudança de abas: `about:blank`, aba antiga e shell inicial de SPA não são a fonte solicitada. Aguarde o conteúdo específico renderizar e salve o estado antes de uma asserção; um limiar de tamanho isolado não distingue bloqueio, conteúdo curto legítimo e carregamento incompleto. Só aceite HTTP200 quando o corpo correspondente for o documento substantivo, não uma mensagem de acesso negado.
- Para encerrar uma pendência de fonte, confira o hash da evidência e releia o post exato, vinculando domínio, ID, URL, status, hash do corpo e href citado à revisão avaliada. Atualize somente o gate demonstrado; se o artigo tiver outras fontes pendentes, não feche o gate agregado de links. Deduplique URLs e artigos separadamente, pois uma fonte pode sustentar vários artigos e um artigo pode citar várias fontes.

## Escrita em Google Sheets

Drive e Sheets usam exclusivamente a Service Account corporativa `mgsagent@mgs-core-prod.iam.gserviceaccount.com`, projeto `mgs-core-prod`, pelo helper `/root/mgs-agent/scripts/mgs_google_workspace_auth.py`. Confirme a identidade/projeto e use somente os IDs de arquivos do escopo. Falha de acesso/API bloqueia a escrita externa: não usar token pessoal, consentimento de navegador, edição pública/browser paste ou outra identidade como fallback. Preserve o snapshot local e reporte o bloqueio. Arquivos novos de automação vão para `MGS-AGENTS`; Sheets existentes precisam estar compartilhadas com a SA.

Valide o range escrito por GET da API e igualdade integral com a base local; export CSV é evidência complementar quando disponível, não substituto da identidade canônica.

### Apresentação de planilhas para revisão humana

Em todo projeto ou lote SEO, aplique o padrão visual SEO100 sem esperar novo pedido: aba principal `Artigos`, cabeçalho congelado, subtítulos mesclados por domínio, cores, larguras e formatação do modelo real. Mantenha a planilha e suas permissões em reformas. Preserve cobertura, comparativo de cotas, cache seletivo, progresso e dados históricos em abas complementares. Isso não altera os esquemas de REC/P1.

Ordem literal de `Artigos`: Domínio; Título; Caracteres do título; URL pública completa; Categoria; Palavra-chave foco; Tags; Quantidade de palavras; Excerpt / primeira frase; Caracteres do excerpt; Meta description; Caracteres da meta; Yoast SEO; Yoast Legibilidade; Data; Status; Idioma/País; Pendências; Origem do snapshot e histórico. Use a classificação real do Yoast separadamente para cada nota (`Verde (85)`, `Laranja (60)`, `Vermelho (30)`); mostre só a cor se ela foi comprovada sem pontuação; sem prova, registre `Não verificado` ou deixe vazia a nota de uma pauta ainda não analisada. Não invente dados para linhas planejadas. Reserve `OK` para o aceite público integral. Use a [receita de projeção a partir do SEO100](references/seo100-report-standard.md) para construir, migrar ou verificar esse layout.

Quando a gestora pedir reorganização, aplique o formato solicitado sem mudar os resultados da auditoria: domínio na primeira coluna, linhas de subtítulo por domínio, categorias/tags apenas com nomes e IDs técnicos fora da apresentação. Preserve a relação interna artigo → linha em artefato local, incluindo os ainda não publicados, e conte somente artigos, nunca as linhas de subtítulo. Traduza cada pendência a partir da evidência atual do objeto, diferenciando defeito observado, falta de comprovação e dependência de autorização; não exponha dicionários, flags ou pendências históricas já supersedidas. Mantenha limitações aceitas do Yoast separadas de bloqueios reais.

Execute a reorganização nesta ordem:

1. Leia os valores, a estrutura/formatação e as permissões do arquivo exato; preserve esse estado e confira fórmulas, notas, mesclagens e proteções antes de montar a transformação.
2. Resolva as colunas pelo cabeçalho e prepare a matriz final local. Preserve títulos, URLs, notas reais, datas e status; remova IDs apenas da exibição de categorias/tags e das colunas dispensadas, mantendo a rastreabilidade local.
3. Agrupe os artigos por domínio e insira subtítulos visualmente destacados, sem tratá-los como registros. Para esse formato de revisão, substitua a numeração pelo domínio na primeira coluna e evite duplicar a antiga coluna Portal.
4. Prepare pendências curtas e específicas a partir dos gates atuais. Identifique separadamente o que falta comprovar, o defeito observado e quem precisa decidir ou intervir. Não transforme limite de acesso a uma fonte em link quebrado nem nota não verificada aceita no briefing em reprovação editorial.
5. Use somente a Service Account canônica. Quando a própria gestora autorizada pedir edição no arquivo identificado, confira `capabilities.canShare` e percorra `permissions.list` até o fim, filtrando a permissão ativa pelo e-mail exato. Se já for `writer`, não regrave; se existir como leitora/comentarista, atualize a mesma permissão; se não existir e o compartilhamento exato estiver autorizado, crie somente `type=user`, `role=writer` para esse e-mail. Releia a permissão por ID e compare a lista antes/depois para provar que não houve duplicata nem mudança de outros acessos. Não altere pasta, grupos, domínio ou visibilidade do link.
6. Releia os dados imediatamente antes do write. Se houver edição humana desde o snapshot, reconcilie-a antes de aplicar a transformação. Após o write, compare todas as células com a intenção, valide texto literal, agrupamentos, IDs removidos, estados preservados e uma linha além do fim.
7. Registre o novo contrato de apresentação e o mapeamento interno na continuidade da tarefa. Não execute um atualizador remoto que ainda emita o esquema antigo; adapte e teste sua projeção antes de reutilizá-lo, preservando as edições humanas.

**Pitfall de Google Sheets:** uma célula mesclada não pode atravessar a fronteira entre colunas congeladas e não congeladas. Para subtítulos mesclados na largura inteira, congele apenas o cabeçalho ou mantenha todas as colunas da mesclagem do mesmo lado. Uma rejeição de batch por esse conflito exige GET para confirmar o estado, preservação da intenção anterior e envio de uma nova intenção corrigida, sem replay cego.

Para atualizar o relatório:

1. Reutilize o Spreadsheet ID e a aba confirmados; preserve outras abas, colunas humanas e ACLs. Recriação ou limpeza ampla não é pré-requisito de atualização. Em acompanhamento de produção SEO, mantenha uma linha por artigo do lote com portal, idioma/mercado, categoria, título, URL pública, notas reais de SEO e legibilidade, status, pendências e soluções verificadas. Separe pendência ainda aberta de solução já comprovada. Ao recalcular cotas, preserve os IDs e publique o agregado por categoria em aba distinta; se guardar linhas excluídas como histórico, rotule-as e tire-as do denominador ativo. Não preencha URL, nota ou estado de publicação por inferência.
2. Monte a matriz completa em snapshot local, na ordem de colunas pedida, antes do write. Envie valores `RAW` e formato `TEXT` para preservar URLs, identificadores e datas literais, sem fórmulas ou coerção numérica.
3. Confira por GET a igualdade de todas as células e a quantidade exata de linhas; leia também uma linha além do fim esperado para detectar resíduos. Se o batch ampliar um log ou a grade, atualize o readback para alcançar a última linha prevista mais a linha de controle; um range fixo antes do fim pode esconder um write já confirmado. Se o GET estiver truncado, amplie a leitura e compare os recibos sem reenviar o batch.
4. Se houver linhas antigas excedentes, limpe somente o intervalo residual confirmado e autorizado. Revalide valores e formatação após a escrita; alguns writes normalizam o formato de célula.
5. Rotule snapshots de progresso como progresso e mantenha timestamps de observação, pois GETs entre vários sites não formam uma transação única. Leia também as abas de resumo/leitura do mesmo relatório: contadores iniciais nelas podem permanecer antigos mesmo quando a aba de artigos já evoluiu. Recalcule os totais atuais pela matriz de critérios e pelos IDs únicos; atualize apenas os indicadores cobertos pela prova disponível, sem inferir nova análise global de Yoast ou novo GET de todo o lote a partir da reconferência de um subconjunto. Numa publicação elegível, atualize linha, resumo e saldo da categoria exata juntos, inclusive no comparativo se ele reproduzir o saldo, sem recontar o acervo histórico nem alterar a cota. Num aceite de artigo já publicado, atualize só a contagem de QA; isso não cria publicação nem consome outra vaga. Preserve datas e hashes da coleta inicial com rótulo explícito de snapshot histórico e registre separadamente o instante da consolidação. Inclua as abas de resumo alteradas na intenção e no GET pós-write; confira que as demais abas, inclusive controles de cache, permaneceram iguais.
6. Para resolver apenas algumas pendências em uma planilha já revisada pela gestora, faça um patch nas células correspondentes em vez de regenerar a matriz inteira. Localize cada artigo pelos cabeçalhos e pela identidade conferida. Para texto corrido, registre a pré-imagem literal do trecho supersedido, exija uma única ocorrência na célula relida e troque só esse trecho. Se o novo texto já estiver presente, reconcilie por leitura antes de gravar; se o trecho sumiu, aparece mais de uma vez ou foi editado de forma inseparável, interrompa só a célula afetada. Compare o restante da célula byte a byte antes do commit, para conservar anotações humanas e pendências de outras frentes. Construa e serialize toda a intenção primeiro: derive os contadores da matriz prevista por ID único e reúna linhas, subtotais, resumo e entradas de histórico afetadas em um só `spreadsheets.batchUpdate`. Não faça writes separados que possam deixar a linha e o saldo divergentes. Grave texto literal: em `updateCells`, declare `userEnteredValue.stringValue` e limite `fields` a `userEnteredValue`; se o estilo também precisar mudar, especifique-o separadamente só para a célula afetada. Use um único integrador e reconcilie qualquer alteração observada na releitura anterior ao commit; essa releitura não é um lock contra o editor humano. Valide por GET os ranges e compare a matriz inteira com o snapshot mais os patches previstos, conferindo também a contagem de status. Se a resposta do batch for incerta, faça esse readback antes de reenviar. Registre before/after, sem promover o artigo inteiro a OK por ter encerrado um único gate.

   - Ao reconciliar renovações sucessivas da mesma URL, conte operações comprovadas pelo recibo de efeito, não pelo número de alvos ou pela geração que está no ar. Use camada, URL/chave de dispositivo e identidade do recibo para deduplicar; quando houver gerações consecutivas, confronte o hash pós-operação anterior com o preimage do sucessor. Registre uma renovação histórica comprovada que faltava no ledger sem repeti-la, e use a leitura pública mais recente para fechar presença, ordem e `lastmod`. Se duas tentativas corresponderem ao mesmo efeito ou se a continuidade não estiver comprovada, mantenha a divergência separada sem inflar o total.
   - No readback de `updateCells`, o Sheets pode representar `userEnteredValue.stringValue=""` como ausência de `userEnteredValue`. Reconcilie somente essa normalização documentada nas células explicitamente limpas: exija valor vazio no GET de valores e igualdade integral de notas, formatos, validações, proteções, mesclagens e demais células. Uma diferença de representação de vazio não autoriza replay do write; preserve o recibo e finalize por verificação somente leitura.
   - Ao preencher células antes vazias com domínio ou URL num log, mesmo `fields=userEnteredValue` pode gerar `userEnteredFormat.textFormat.link`. Persista o preimage do grid. No GET, não exija hyperlink automático em domínio sem esquema: ele pode permanecer texto puro. Se houver link, confira o destino literal permitido pela coluna e a convenção nas linhas adjacentes; quando a coluna exigir um href explícito, grave e valide esse href em vez de depender da heurística. Reconcilie apenas a presença/ausência desse link nas células novas, depois de verificar valores, demais abas, notas, validações e formatos preexistentes. Não repita o batch para corrigir a comparação do verificador.

## Validação final obrigatória

Antes de dizer que terminou:

- [ ] cobertura e IDs batem com o manifesto do lote fechado; em inventário completo, foram reconciliados com `yydev-show-pages` quando disponível;
- [ ] se usou sitemap, reportou que é fallback e listou diferenças;
- [ ] coluna B está A-Z se Rodolfo pediu ordenação;
- [ ] sem linhas totalmente vazias;
- [ ] título preenchido em cada linha de artigo; linhas de subtítulo identificadas separadamente e excluídas das contagens e dos testes de campos obrigatórios;
- [ ] `Tags REC` sem vazio para URL interna;
- [ ] `Tags P1` sem vazio para P1 interna;
- [ ] `SEM TAGS NO WP` só quando `/posts/{id}` confirmou `tags: []`;
- [ ] P1 representada na coluna E não aparece duplicada na coluna B;
- [ ] `Links nos botões` preenchido;
- [ ] `Alerta links` preenchido;
- [ ] `Tags faltando` preenchida quando existir essa coluna;
- [ ] GET da API confirma integralmente a matriz final e detecta linhas excedentes; CSV, quando usado, também bate com a base local.

## Entrega e escalonamento

Entregue o relatório solicitado e os bloqueios materiais, não o trace completo da coleta. Em lote ativo, registre os resultados parciais na planilha e mantenha as frentes independentes; não interrompa o trabalho para pedir autorização intermediária já delegada ou enviar um informe que só repete o estágio. Trate o retorno de subagente como insumo interno: reconcilie o efeito e comunique apenas avanço verificado ou novo bloqueio material, distinguindo pendência já registrada de mudança real. Informe falha, efeito parcial e limitação de prova sem transformar hipótese em causa. Quando perguntarem se está tudo corrigido, separe a intervenção exata concluída do fechamento do lote e da prevenção de recorrência; não apresente limpeza bem-sucedida como correção automática do plugin. A Atena mantém a resolução e o QA ponta a ponta conforme `content-site-vertical-operations`, sem encaminhamento técnico rotineiro ao Zeus. Leve diretamente a Rodolfo somente um bloqueio real de decisão, credencial, permissão ou Critical Subset, com operação, alvos e decisão exatos; não use ressalvas genéricas como se fossem impedimentos confirmados. Um retorno técnico não amplia o escopo nem substitui a comprovação pública do critério correspondente.

Ao explicar impedimento de manutenção, separe autorização editorial, capacidade técnica, segurança do salvamento e resultado público. Identifique a primeira etapa que falta provar para o objeto exato. Quando capacidade, autorização ou outro gate for comprovado, retire a pendência antiga da planilha e descreva o novo bloqueio; mantenha a classe real de publicação e feche só os critérios comprovados. Por exemplo, um canário público de idioma pode liberar a próxima etapa sem provar que a transição de rascunho é segura ou que o canário passou no layout móvel. Uma prévia correta não prova gravação nem publicação. Se não houve reparo e não há executor ativo nessa etapa, diga que está bloqueada; não peça aprovação já concedida, não repita o diagnóstico resolvido nem descreva uma frente parada como em andamento.
