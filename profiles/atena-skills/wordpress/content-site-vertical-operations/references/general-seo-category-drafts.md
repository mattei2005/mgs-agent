# Produção de artigos SEO por categoria em WordPress

## Objetivo

Produzir lotes SEO inéditos no padrão editorial e no status explicitamente solicitado: `draft` para revisão ou publicação já autorizada. Entregar mídia, taxonomia, links e metadados comprovados por readback, sem transformar o fluxo de rascunho em exigência de nova autorização para um lote cuja publicação já foi liberada.

## 1. Confirmar acessos e ativação antes da produção

### Autoridade editorial permanente da gestora

Raquel Oliveira é a gestora de conteúdo e tem autorização permanente de Rodolfo para lotes SEO e pedidos editoriais semelhantes. Não repita a exigência de aprovação do CEO quando Raquel já autorizou a rotina. Fonte canônica: `/root/mgs-agent/data/atena/editorial-manager-authority.json`. Quando faltar integração mínima de portal MGS allowlisted, resolva a dependência com dados reais confirmados conforme essa autoridade e preserve os registros existentes; não use a ausência de site_key para recusar novamente o pedido nem publique antes de concluir a integração. Menus e dependências fora das capacidades do Editor usam apoio técnico autorizado; não elevar função nem contornar segurança. Critical Subset, credenciais, plugin/runtime, mudança estrutural e restrições específicas de Finance/Router permanecem inalterados.

1. Aplique o gate canônico aos alvos solicitados e retenha somente os aprovados. Carregue o contrato de acesso dedicado de `content-publish-wordpress` antes de consultar credenciais.
2. Inspecione a estrutura real de `data/sites.json` e descubra candidatos por igualdade do domínio canônico ou de `urlsplit(wp_url).hostname`; não use busca por substring, pois um domínio pai pode coincidir com outro portal ou subdomínio. Refine os candidatos pelo idioma, país e vertical autorizados e exija um único contexto compatível; nunca use o primeiro registro do domínio como rota implícita. Registre o `site_key` por artigo, separado do ID real da categoria. Conte portais e contextos técnicos separadamente, pois um portal multilíngue pode exigir mais de uma rota. Não presuma que os registros ficam dentro de uma chave `sites`.
3. Para o preflight de acesso solicitado, valide o item dedicado sem imprimir segredos: domínio, username, ID real, role e presença da Application Password. Mesmo sem `site_key`, uma verificação autorizada somente leitura pode confirmar autenticação; isso não libera produção nem escrita direta.
4. Use `wp_curl_auth_http` para o smoke autenticado:

```text
GET /wp-json/wp/v2/posts?context=edit&per_page=1&_fields=id,status
```

Exija HTTP `200`, array JSON e apenas os campos solicitados. Para conferir identidade e capacidades quando a instalação permitir, consulte também:

```text
GET /wp-json/wp/v2/users/me?context=edit&_fields=id,slug,roles,capabilities
```

Compare ID/slug com o item dedicado e confira `edit_posts` e `upload_files`. Uma restrição específica de `/users/me` não invalida automaticamente o smoke de posts: reporte a capacidade não confirmada em vez de inventar uma falha geral ou fazer upload de teste. Capacidade declarada pela API não equivale a um upload executado.

5. Em lote, use concorrência limitada para GETs independentes, persista uma linha sanitizada por portal e agregue/deduplique por domínio. Confira cobertura contra o manifesto antes de informar totais. Registre HTTP, identidade validada, capacidades e ativação técnica, nunca o objeto bruto do vault.
6. Se foi solicitado confirmar acessos antes de produzir, comunique o resultado nesta etapa. Se faltar `site_key`, suspenda somente os writes até concluir a integração mínima coberta pela autoridade vigente. Para pedidos da gestora Raquel, aplique a autorização permanente acima sem exigir novo OK do CEO para a mesma rotina. Campo crítico desconhecido ou dependência fora do escopo exige escalonamento, não improviso. Não peça novas credenciais quando elas já passaram no teste.
7. Com a integração coberta pela autoridade vigente — autorização permanente editorial da Raquel ou autorização específica de Rodolfo — registre somente o mínimo confirmado por fonte/readback: domínio, `wp_url`, país, idioma, vertical, usuário/ID/role e referência exata da credencial. Registre webroot somente quando confirmado e necessário ao transporte escolhido: uma integração editorial exclusivamente REST pode omitir `wp_path`, como os registros REST já existentes, sem inventar caminho nem ampliar acesso para descobri-lo. Valide a configuração antes de qualquer write editorial.

Autenticação válida, permissão declarada e ativação do `site_key` são resultados distintos. Se houver bloqueio, informe o que foi efetivamente testado, a dependência exata e a ausência de writes; preserve o ponto de retomada sem declarar o lote produzido.

### Preflight representativo antes de escalar

1. Monte uma linha por portal com `site_key`, usuário/ID/função esperados por fonte vigente, capacidades lidas, idioma/mercado, categorias e regra de quantidade. Não reutilize asserts de função ou contexto de outro lote sem confrontá-los com o estado autorizado atual.
2. Inspecione `OPTIONS /wp-json/wp/v2/posts` e a rota real de análise/persistência com `yoast-wordpress`: instalação/owner/prefixo, versão, fonte do idioma por post e Researcher suportado. Resolva dependências sem inventar host, webroot ou campos REST.
3. Depois da autorização de produção, escolha um item real do briefing por combinação distinta e inclua variantes de tabela ou termos traduzidos. Complete texto revisado, mídia aprovada, taxonomia, cálculo genuíno e readback no status autorizado antes de multiplicar uploads/writes.
4. Mantenha esse item no manifesto e retome seus IDs; o piloto não autoriza publicação quando o briefing pede apenas draft nem cria justificativa para excluir um post de teste extra.
5. Use helpers parametrizados pelo manifesto vigente, não dependências físicas de diretórios de trabalho de um lote anterior. Preserve a versão já exercitada e valide contagem, identidade e idioma na cópia reutilizável antes de executá-la.

### Revisão paralela e reconciliação antes do primeiro upload

1. Reconcilie `expected_ids` do manifesto com os `local_id` lidos nos JSONs. Exija igualdade dos conjuntos, ausência de IDs repetidos e corpo completo por item; contar arquivos ou somar resumos dos redatores pode ocultar uma falta compensada por duplicidade.
2. Passe a primeira peça de cada frente pelo mesmo validador que o consolidador usa e devolva a divergência antes de multiplicar a redação. Na recepção do conjunto, rode o contrato sobre cada JSON exato e compare por `local_id` e hash; se o mesmo campo falhar em várias frentes, diagnostique a implementação comum antes de reescrever. Para um desvio localizado, preserve os insumos originais, salve uma revisão que mude somente o campo/bloco afetado e reconte no HTML visível. Registre aprovação de formato e pendências de pauta como critérios distintos: um texto com intenção repetida não está apto à revisão de liberação só porque passou no validador. Nenhum desses estados, sozinho, prova revisão independente ou publicação.
3. Distribua a revisão independente em faixas exclusivas e defina um contrato único de saída antes da delegação: `articles` com `local_id`, `decision` (`approved` ou `blocked`), `article_sha256`, `findings`, `corrections`, `limitations` e `sources_checked`. Para artigos já publicados, congele antes da distribuição o `GET /wp-json/wp/v2/posts/{id}?context=edit` de cada ID do manifesto e vincule `local_id`, domínio, ID, URL, status e SHA-256 de `content.raw`. Declare por ID se o `excerpt.raw` deve permanecer vazio (o tema gera o resumo) ou acompanhar a primeira frase (resumo cadastrado). Separe no contrato a abertura visível do valor a persistir: a mesma regra de redação não autoriza preencher um campo vazio em todos os portais. Releia e compare o hash e os campos protegidos antes de aplicar a revisão, para não sobrepor uma edição humana posterior. Gere o hash de aprovação somente após revalidar o JSON final. Use o mesmo algoritmo e a mesma serialização determinística no revisor e no consumidor.
4. Mantenha redação/revisão, imagem e preflight técnico com ownership separado. Enquanto revisores editam os artigos, registre melhorias de prompts e composição em overrides próprios da frente visual; não sobrescreva o JSON compartilhado para ajustar somente a imagem. A geração local pode avançar em paralelo, mas o upload continua condicionado ao texto final aprovado e ao QA visual final do responsável.
5. Ao consolidar os retornos, releia os relatórios e os arquivos finais, compare os conjuntos de IDs e confira os hashes atuais. Revalide apenas as aprovações invalidadas por mudanças; não aceite o relato do trabalhador como substituto da prova nem reescreva os itens já corretos.
6. Antes de liberar writes, exercite o bloqueio sem realizar upload: aprovação ausente, decisão bloqueada ou hash divergente deve impedir a operação. Registre separadamente esse teste negativo, o preflight somente leitura e o canário real; testar o guard não comprova que criação, persistência de scores ou publicação funcionaram.

## Entrega exclusivamente local, quando expressamente solicitada

Quando o briefing limitar a tarefa a JSONs locais, aplique o gate de domínio e use a REST pública para inventário; não consulte vault, não teste credenciais, não crie categoria e não altere configuração para produzir texto. Registre separadamente a cobertura pública completa e a impossibilidade de inventariar drafts/privados. A ausência de acesso a `excerpt.raw` deve permanecer explícita: `excerpt.rendered` pode ser fallback automático e não prova que o raw esteja preenchido.

Persista cada pequeno batch como um JSON completo por artigo e mantenha um manifesto com caminhos absolutos, palavras, fontes, inventário e `production_writes=0`. Em diretório compartilhado entre redatores, derive a lista de validação dos `local_id` do assignment exato, nunca de um glob global de `articles`; exija igualdade entre conjuntos e recuse sobrescrever arquivos já existentes de outro trabalho. Vincule cada `source_urls` ao URL final devolvido pelo extrator e ao arquivo de evidência substantiva, sem converter recuperação por extrator em alegação de HTTP direto. Valide o conjunto relendo os JSONs finais, não apenas os textos geradores. Conte palavras no texto das tags editoriais, excluindo comentários, scripts, atributos e ALT; registre também a contagem conservadora de tokens alfabéticos sem números, para que tabelas e cálculos não façam um artigo curto passar no mínimo. Um marcador editorial de imagem e prompts/ALT completos atendem à preparação local quando a geração foi delegada, mas não constituem imagem gerada ou QA visual; registre a obrigação de usar o mesmo futuro ID na imagem interna e destacada quando o briefing exigir. Sugestões entre novos artigos devem apontar para `local_id` em `pending_internal_links`, sem href inventado; os links já inseridos devem vir literalmente da REST, ter mercado verificado, GET 200, URL final igual e canonical self. Distinga recuperação de conteúdo oficial por extrator de evidência HTTP direta: uma resposta 200 pode conter só shell JS ou interstitial, e um bloqueio direto pode ter recuperação substantiva por outro transporte. Preserve o método, o erro original e a proveniência recuperada sem alegar HTTP 200 direto onde houve bloqueio ou timeout. Se o extrator recuperar espanhol de uma rota `/es/`, mas o GET atual redirecionar para inglês, use no corpo o destino efetivo lido, explicite o idioma e registre a divergência; a cópia recuperada não comprova espanhol entregue ao leitor atual. Quando uma rota oficial antiga tiver migrado, descubra e leia a seção no destino atual antes de trocar o href, conservando a falha e a evidência originais. Se a extração de um PDF entregar texto substantivo correto, mas devolver a raiz do site no campo URL, mantenha separadamente a URL solicitada, o metadado anômalo e o trecho recuperado; não transforme esse metadado em prova de redirect ou canonical. Em evidências por artigo, copie trechos do resultado persistido e associe cada um à URL realmente citada, incluindo o status HTTP direto independente quando disponível.

## 2. Inventariar a categoria completa

Resolva o termo pelo slug:

```text
GET /wp-json/wp/v2/categories?slug=<category-slug>
```

Registre `id`, `count`, `name`, `slug` e idioma efetivo do site. Se o nome do briefing diferir apenas em acentuação, compare os nomes Unicode sem acentos somente para descobrir um candidato único; preserve o nome, slug e ID reais retornados pela API. Não crie categoria duplicada por `Notícias` versus `Noticias`, não normalize identificadores e não aceite múltiplos candidatos sem resolver idioma/contexto. Depois consulte:

```text
GET /wp-json/wp/v2/posts?categories=<id>&per_page=100&page=<n>&_fields=id,date,slug,link,title,content,excerpt,featured_media,categories,tags,yoast_head_json
```

- Compare o total coletado com `category.count`.
- Reconcilie também com o sitemap de posts antes de declarar inventário completo. Filtros de plugins podem suprimir uma classe de posts na coleção REST mesmo com `X-WP-TotalPages=1`: se o sitemap trouxer URLs ausentes ou `category.count` divergir, leia o HTML canônico dessas URLs, extraia o ID real de `postid-<id>` e consulte `GET /wp-json/wp/v2/posts/<id>` individualmente. Agregue por ID, confirme categoria e `link`, e exclua somente raízes/home que não são posts; não atribua a divergência a cache sem verificar.
- Se `X-WP-TotalPages > 1`, percorra todas as páginas e dedupe por ID antes de analisar.
- No WPClient que serializa query com `urlencode(..., doseq=True)`, envie `include` como CSV (`','.join(map(str, ids))`) tanto em posts quanto em mídia. Uma lista gera parâmetros `include=ID&include=ID` e o WordPress pode retornar só o último registro; exija igualdade do conjunto de IDs e cobertura antes de concluir que os demais objetos não existem. Exercite um lote real maior que um ID, pois smoke unitário não detecta esse erro.
- Para cada post, use `content.rendered` para métricas visíveis e faça uma amostra autenticada `context=edit` para conferir `content.raw` e `excerpt.raw`.
- Não use apenas a primeira página do arquivo visual: temas antigos e posts fora da dobra continuam bloqueando duplicidade.

### Calcular novas publicações para uma meta de categoria

1. Separe no manifesto `target_eligible_count`, IDs publicados elegíveis, IDs excluídos e `new_article_count`; mantenha as regras de inclusão do briefing explícitas.
2. Classifique tipos por IDs de tags/categorias resolvidos e confirmados, usando slug/título apenas como alerta de inconsistência. Não deduza que toda página com nome de produto seja REC nem que todo conteúdo da categoria seja SEO.
3. Calcule por código `new_article_count = max(0, target_eligible_count - eligible_existing_count)` e some as quantidades novas de todos os recortes. Não some a meta final da categoria como se fosse produção adicional.
4. Reconcilie acervo REST, sitemap e leituras individuais antes de comunicar o total; filtros podem ocultar justamente a classe que o briefing manda excluir.
5. Antes de publicar ou revisar cotas, releia os IDs do acervo e identifique separadamente os posts do próprio lote por recibo de ID. Produção publicada do lote reduz o saldo **a publicar**, não a cota total original; publicação legítima de outro lote pode fazer cair a cota. Não apague conteúdo para ajustar a conta.
6. Para explicar uma revisão de critérios, congele o mesmo inventário atual de IDs por domínio, idioma/mercado e termo nativo. Aplique nele a regra anterior e a vigente; a diferença entre esses cálculos isola o efeito da regra de elegibilidade. Compare a aplicação da regra anterior ao manifesto anterior para medir deriva de acervo e reconcilie separadamente recortes que entraram ou saíram do escopo. Confirme os conjuntos de IDs, a soma das parcelas e as cotas resultantes por código. Recorte já auditado que passou de cota zero para positiva não é categoria ou portal descoberto.
7. Mostre por recorte cota anterior, cota vigente, justificativa e saldo; preserve snapshots, IDs do piloto e linhas supersedidas sem contá-las como ativas. No encerramento, confira novamente os IDs e a presença pública. Excluir um tipo da aritmética não autoriza mover, ocultar ou reclassificar posts publicados.

### Reconciliar categorias e corrigir menus localizados

1. Ligue o href efetivo do menu ao termo por ID e leia `pll_get_term_language` e `pll_get_term_translations` quando a instalação usar Polylang. Confirme no arquivo da tradução o idioma e os posts elegíveis por ID. Se a tradução correta já existir, reconcilie a cota com seu acervo e corrija a referência do menu em vez de criar termo duplicado, mover posts ou renomear slugs. Só crie categoria quando a resolução provar que o termo necessário não existe. Preserve o denominador original e registre o destino corrigido como projeção rastreável.
2. Confirme capacidade na ação exata: `OPTIONS /wp-json/wp/v2/menu-items` prova exposição do schema, não acesso. Teste leitura dos itens e menus em `context=edit`; um `403` nessa rota, mesmo com acesso a posts e `manage_categories`, justifica investigar a rota nativa já autorizada, não elevar a função nem declarar falta de autorização. Antes de WP-CLI/PHP, confirme `siteurl`/`home`, instalação e proprietário real do webroot; não deduza caminho ou usuário pelo domínio.
3. Leia todas as associações de localização/idioma do menu identificado e, no Polylang, compare o mapa do tema ativo com o href das homepages localizadas. **Não altere um item compartilhado com outro locale fora do recorte:** o slug ou nome do menu aparenta exclusividade mesmo quando dois locales usam o mesmo ID. Capture backup dos vínculos, IDs, destinos, rótulos, posição e hierarquia; valide rollback, executor único e ausência de deriva antes de um canário.
4. Quando o item correto já existe mas aponta para outro termo, use a menor operação nativa autorizada para trocar apenas o vínculo do item fixado ao termo traduzido. Preserve o ID, layout, hierarquia e demais itens. Se falta o item, acrescente pelo fluxo nativo, por exemplo `wp menu item add-term <menu-id> category <category-id>`, sem criar menu paralelo por conveniência ou reordenar os anteriores. Faça readback em nova consulta e compare os snapshots; mantenha em separado a prova de que a correção foi salva e a prova de que ficou pública.
5. Confira o href e o rótulo na homepage normal em desktop e no menu mobile realmente aberto; comprove também a URL canônica e o conteúdo do arquivo da categoria. Se só a variante com query refletir a alteração, não amplie o canário nem repita o write; diagnostique a camada conforme `targeted-cache-readonly-diagnostics.md` e mantenha pendente só a rota afetada. A variante fresca não prova correção pública nem autoriza purge.

## 3. Transformar o corpus em contrato estrutural

Calcule programaticamente, por post e por categoria:

- palavras visíveis;
- quantidade de parágrafos e tamanho do primeiro parágrafo;
- H2/H3 e ordem das seções finais;
- imagens no corpo e relação `featured_media` ↔ `wp-image-<id>`;
- listas, tabelas, FAQ, CTA e links;
- SEO title/meta existentes;
- excerpt raw vazio ou preenchido.

Use mediana e padrão dominante para os aspectos não definidos no briefing. Mínimo/máximo ajudam a detectar outliers, mas não devem virar a faixa automática do novo lote. Se quase todos os posts usam abertura curta, uma imagem logo depois e 10–13 H2s, replique isso no payload final sem contrariar exigências explícitas de extensão ou layout. Se o usuário pedir priorizar as melhores referências, selecione-as após medir o corpus completo; não confunda o padrão mais frequente com a melhor qualidade editorial.

Pitfall: conte texto do corpo, não alt text, menu, related posts, breadcrumb, sidebar ou comentários de bloco. Esses elementos inflam métricas e produzem um “mesmo padrão” falso.

Inspecione também o trecho final de `content.raw` em várias referências. Cards comerciais e CTAs podem estar em `wp:html`, portanto não aparecem como `wp:buttons` nem como estrutura evidente no arquivo visual. Se o bloco final for dominante na categoria, omiti-lo quebra a fidelidade estrutural. Conte o texto visível do card na faixa de palavras e registre destino, `target` e `rel` no contrato.

## 4. Escolher temas e fontes

1. Compare títulos e slugs propostos com o corpus completo; use similaridade textual como alerta, não só igualdade exata. Inspecione a pergunta respondida e o desenvolvimento necessário antes de decidir: termos genéricos de produto podem elevar a similaridade entre pautas distintas, enquanto títulos diferentes podem esconder a mesma intenção.
2. Prefira intenções específicas e úteis em vez de outra versão do mesmo tema amplo. Compare também as pautas novas entre portais e idiomas; traduções e mudanças cosméticas não criam individualidade. Quando dois títulos exigirem repetir a mesma linha do tempo, explicação ou checklist para alcançar o mínimo de palavras, una a cobertura ou substitua uma pauta por um problema realmente distinto. Trate isso como risco editorial de sobreposição; sem dados de consultas e URLs concorrentes, não declare perda de ranking ou canibalização comprovada.
3. Para tendências, valide a afirmação em fonte primária ou editorial confiável antes de escrever.
4. Cite a fonte dentro do artigo quando ela sustentar um claim datado ou mensurável. Em conteúdo financeiro/jurídico, confira a versão consolidada vigente e a revogação de cada dispositivo citado: uma resolução pode continuar válida em um artigo e ter outro substituído por norma posterior. Não use PDF antigo como prova da atribuição legal atual. FAQs oficiais de consumidor também podem conservar limites monetários antigos: confronte valores com a regra e a data de vigência antes de citá-los. Se uma extração de parte normativa retornar apêndices ou um recorte sem o dispositivo necessário, busque e leia a seção exata; domínio oficial e extração bem-sucedida não comprovam o conteúdo jurídico pretendido. Na entrega local, reconcilie cada URL citada com evidência substantiva salva, excluindo candidatos com erro ou apenas shell, e registre separadamente os transportes que falharam.
5. Preserve um manifesto `source_urls` de pesquisa fora do corpo publicado; fonte de pesquisa não autoriza copiar estrutura verbal ou frases. No artigo SEO, insira cada fonte naturalmente na frase/parágrafo que ela sustenta. Não publique blocos finais “Fontes”, “Fuentes consultadas”, “Sources”, bibliografia ou citações numeradas [1], [2], [3]. Priorize fontes confiáveis, oficiais quando possível, específicas e adequadas ao idioma e mercado do portal.
6. Mantenha exemplos, legislação, instituições, moeda, termos, contexto cultural, fontes e links internos coerentes com o país/mercado canônico do portal. Não transfira regras dos EUA para um artigo da Espanha; fonte estrangeira técnica universal pode ser pertinente, mas não deve fundamentar condição legal/local de outro mercado. Confira também o idioma real do conteúdo de cada destino externo, não só seu domínio/país ou a língua da âncora. Conforme Raquel `discord:1560295338257023118#1562829266020868157`, priorize versões oficiais no idioma do artigo quando sustentarem o mesmo claim; um portal ES/EUA não deve mandar sistematicamente para páginas em inglês só porque são oficiais/americanas. Verifique equivalência substantiva, região, URL canônica, HTTP e links após a troca, sem inventar rotas /es/ ou traduzir URLs por inferência. Se não houver equivalente confiável acessível, dose a exceção, contextualize o idioma de destino e registre a justificativa; não troque por fonte genérica na língua certa que perdeu a informação necessária. Valide a URL final após redirects e o texto substantivo: uma rota CFPB `/es/` pode redirecionar para inglês, enquanto uma página FDIC `/espanol/` pode conter espanhol mesmo com `html lang=en`. Nem rota nem atributo `lang` isolados comprovam a língua entregue ao leitor.
7. Separe evidência qualitativa de interesse — consultas encontradas, dúvidas recorrentes e cobertura recente — de métricas de procura. Não apresente presença em SERP ou em reportagem como volume de busca ou crescimento medido; registre a limitação quando não houver dado quantitativo verificável.

### Recuperação de evidências públicas em lotes locais

- Em fontes oficiais SPA, diferencie shell de página e conteúdo substantivo. Se o extrator falhar, recupere pelo navegador real, aguarde a hidratação e persista URL solicitada/final, método e texto lido; não transforme HTTP 200 com menu em prova do conteúdo.
- Em códigos legais extensos, confirme que os artigos citados realmente aparecem na extração. Uma resposta truncada antes dos dispositivos exige recuperação pontual por DOM ou outro transporte oficial; preserve o erro original e os trechos recuperados.
- Confronte manuais operacionais antigos com a norma vigente antes de descrevê-los como fluxo atual. Uma página de serviço que promete integração não prova que o sistema também conclui transferência de propriedade, contratação ou liberação de garantia.
- Valide a focus keyphrase também por quantidade de termos, conforme o briefing: uma expressão composta hifenizada pode continuar sendo um único termo. Ajuste SEO title, meta e excerpt no idioma do artigo, sem alterar o título aprovado, e valide novamente o JSON exato.
- Ao preparar muitos artigos, salve evidência por local_id com os transportes reais e compare cobertura de arquivos ao assignment por código. Compartilhar uma fonte entre artigos não dispensa ligá-la ao parágrafo e ao artefato individual que a utiliza.

## Variação, títulos e refinamento editorial em escala

- Em SEO, varie naturalmente formatos, número de itens, aberturas, expressões e sequência de seções conforme a intenção: listas de 5/7/8/10/12 itens, guias sem numeração, comparações, perguntas e respostas, passo a passo e checklists. Oito itens é permitido, não é modelo obrigatório.
- Preserve a identidade de categorias consolidadas (especialmente moda), mas não produza traduções ou versões excessivamente próximas entre portais. Esta regra é de diversificação SEO, não substitui modelagem contratual REC/P1.
- Combine palavra-chave/intenção com benefício, curiosidade ou motivo claro para clicar quando isso melhorar o título, sem clickbait nem prejuízo ao SEO. Título aprovado não exige alteração cosmética.
- Não reconstrua artigos aprovados quando a revisão pedir ajustes pontuais. Preserve profundidade, naturalidade e mínimo do briefing.
- Preserve imagens aprovadas que atendam ao critério vigente de `content-editorial-image-workflows`, seção **Padrão obrigatório de imagem para SEO**. Se a gestora solicitar revisão sob padrão novo, reconcilie o conjunto exato de imagens locais e publicadas e reavalie somente o gate visual; preserve os textos aprovados e as imagens ainda conformes. Mantenha a posição após a abertura exigida e ALT factual no idioma do artigo.

## 5. Montar o artigo no formato do site

- Não inclua H1 no corpo quando o tema renderiza o título do post como H1.
- Reproduza o tamanho observado da abertura. Quando ela for a primeira frase e também o `excerpt`, redija um único texto no idioma do artigo com a focus keyphrase e use-o para preencher os dois campos. No QA local, extraia o texto visível do primeiro `<p>` antes do marcador de imagem, decodifique entidades HTML, compare com o `excerpt` e confirme uma única ocorrência no corpo. Um resumo escrito à parte pode respeitar o tema e ainda quebrar o contrato. Preserve o tratamento de `excerpt.raw` definido para o tema no QA público.
- Posicione `<!-- wp:image ... -->` conforme o briefing; se não houver instrução, use o ponto observado no corpus. Quando a exigência for logo após a primeira frase, encerre o parágrafo nessa frase e insira o bloco antes da próxima frase, não depois de um parágrafo com várias sentenças.
- Aplique a regra de leitura móvel do `SKILL.md`. Na prévia e no readback, percorra em ordem os `<p>` editoriais não vazios e os subtítulos reais; cada subtítulo encerra o grupo anterior e reinicia a contagem. Extraia o texto contínuo de cada parágrafo com `textContent` ou `html.parser.HTMLParser` (`convert_charrefs=True`), juntando trechos inline sem inserir espaços artificiais; exclua widgets, comentários e ALT. Use o mesmo critério de palavras no antes/depois de todos os IDs. Registre por ID o maior parágrafo, os trechos acima do alvo e a quantidade de parágrafos por seção. Verifique coesão e variedade numa releitura humana: uma contagem aprovada não comprova que frases da mesma ideia ficaram juntas ou que os fechos deixaram de se repetir. Confira novamente mínimo de palavras, links/fontes, primeira frase, modo de excerpt e posição da imagem no corpo final.
- Não acrescente lista, tabela ou FAQ se o padrão dominante não usa esses blocos.
- Quando o artigo autorizado já tiver tabela, preserve o `<table>` completo dentro do bloco nativo `<!-- wp:table --><figure class="wp-block-table">...</figure><!-- /wp:table -->` quando necessário ao estilo do tema. Prove no canônico que o `overflow-x:auto` fica no contêiner, sem expandir a página, e que a primeira e a última colunas continuam acessíveis. Não esconda overflow no body nem corte/reduza informação para passar o QA; wrappers preservam texto, células e fontes, mas exigem novo hash/readback e análise sobre o corpo final.
- Deixe `excerpt` explicitamente vazio quando o corpus usa fallback do primeiro parágrafo **somente se o briefing não exigir o resumo cadastrado**. Quando exigir igualdade entre excerpt, primeira frase e resumo WordPress, envie o texto explicitamente no campo `excerpt` e confira `excerpt.raw` e a primeira frase pública; fallback não comprova preenchimento.

### Planejamento aprovado, limites e datas editoriais

Para lotes que exigem uma lista antes da execução:

1. Monte a matriz da versão vigente com alvos já admitidos pelo gate, cota por portal, categorias candidatas, idioma/país por artigo e status `proposto`. Recupere os manifestos canônicos dos lotes anteriores antes de classificar um portal como ainda não atendido. Separe essa classificação de credencial disponível, integração e publicação validada.
2. Faça o inventário público paginado de IDs, títulos, slugs, links, categorias e tags; aprofunde a leitura do corpo quando necessária para resolver mercado, intenção ou possível duplicidade. Declare que a cobertura pública não inclui drafts/privados; nem paginação completa da coleção prova ausência de filtros REST. Use a reconciliação de sitemap da seção 2 antes de afirmar contagem elegível completa.
3. Entregue um manifesto com portal, idioma/país confirmado, ID/nome real da categoria, título proposto e intenção específica por artigo. Em portais mistos, derive o cabeçalho do conjunto de mercados de todas as linhas e mantenha a indicação por artigo; escolher o primeiro item mascara diferenças entre categorias.
4. Compare as pautas entre si e com o acervo, some e deduplique por código e confira cobertura e cotas por portal. Diferencie uma cota fixa de novos artigos do saldo necessário para atingir uma meta da categoria. Se a nova distribuição exigir complementos além das lacunas anteriores, identifique-os como expansão proposta e inclua-os na aprovação; não aumente a pendência histórica para fazer a conta fechar.
5. Quando chegar uma revisão humana, preserve as exigências não alteradas e marque o plano anterior como supersedido. Atualize o manifesto e o checkpoint, comunique o novo recorte a quem recebeu delegação e reaproveite somente achados compatíveis. Se a delegação já terminou, trate seu resultado como evidência da versão antiga, não como revisão ou autorização automática da nova lista.
6. Comece a produção e os writes somente após a aprovação exigida. Se a aprovação também autorizar completar um novo total com distribuição livre em portais já mencionados, mantenha os itens aprovados, calcule `complemento = total_autorizado - quantidade_aprovada` e selecione apenas o complemento dentro desse conjunto admitido. Se a diferença for negativa, reconcilie a redução em vez de excluir itens arbitrariamente. Confira a soma final e a diversidade de intenções antes de dividir o trabalho; não peça outra aprovação somente pela escolha dos complementos que já ficou delegada. Preserve mínimo de palavras, limites SEO, datas, idioma/mercado, mídia e QA não alterados pela autorização. Não infira autorização de correção de menu a partir de diagnóstico ou de cota delegada isoladamente. Se o pedido já cobrir a correção editorial localizada, resolva a tradução existente e o vínculo exato conforme a seção de menus, sem pedir novo aval ou preencher um termo vazio paralelo. Um agrupamento financeiro no briefing também não autoriza reconverter silenciosamente um portal cujo acervo e menu são de moda: exponha o conflito e apresente a alternativa como proposta.

Quando o briefing estabelecer título SEO até 60 caracteres, meta description até 150 e excerpt/primeira frase até 100, conte Unicode incluindo espaços e pontuação nos campos finais exatos e exija a palavra-chave principal nos três. Valide separadamente título do post e título SEO: um não comprova o outro. Refaça contagens após qualquer ajuste e após o readback, registrando valores cadastrados, não apenas os propostos. A primeira frase deve coincidir com o excerpt explícito; preserve somente a normalização tipográfica de renderização já permitida no QA. Evite abreviações com ponto nessa frase, inclusive `vs.`, quando o contrato exige uma única sentença inequívoca. Se a palavra-chave aprovada do título contiver essa abreviação, escolha outra expressão temática literal de 2–5 palavras já presente no título e ajuste somente palavra-chave, meta e excerpt, sem mudar o título aprovado; revalide também o primeiro parágrafo exato.

Quando o usuário pedir datas variadas como em lotes anteriores, recupere a decisão e os valores efetivamente usados antes de definir o calendário. Registre a janela e os horários como proposta até a aprovação, preserve o instante técnico real de criação/execução no audit e confira data local, GMT, data pública e schema após publicar. Uma data editorial retroativa não autoriza atribuir conhecimento de fatos divulgados depois dela nem tratar o instante de execução como histórico; para notícias factuais, escolha uma data compatível com a divulgação das fontes. Não altere datas do acervo preexistente para acomodar o novo lote.

Use a mesma mídia no corpo e em `featured_media` quando o briefing exigir; sem instrução explícita, siga a relação confirmada no corpus. Compare o ID de mídia, não apenas URLs, pois o corpo pode usar uma derivada da mesma imagem. Use o tamanho WordPress `large`, não a URL original, para o bloco do corpo:

```html
<!-- wp:image {"id":123,"sizeSlug":"large","linkDestination":"none"} -->
<figure class="wp-block-image size-large"><img src="https://...-1024x....jpg" alt="Alt factual" class="wp-image-123"/></figure>
<!-- /wp:image -->
```

## 6. Links internos sem adivinhação

Selecione links no inventário e copie o valor literal de `link` do post escolhido.

Antes do write:

1. Faça HEAD/GET com redirects habilitados.
2. Exija HTTP `200`.
3. Compare a URL final com o href planejado.
4. Se houver redirect, substitua o href pela URL final/canônica e repita o teste.

Pitfall: nunca monte slug a partir do título. WordPress pode ter removido palavras, acrescentado sufixo ou alterado o slug depois da publicação, produzindo 404 ou redirect silencioso.

Para CTA externo padronizado pela categoria, valide separadamente o destino oficial e preserve os atributos observados no modelo, incluindo `target="_blank"` e `rel="nofollow sponsored noopener noreferrer"` quando aplicáveis. No readback final, exija o link, o texto do botão e o card renderizado; validar apenas os links internos não prova que o padrão comercial foi reproduzido.

## 7. Mídia editorial

1. Leia o artigo inteiro e identifique a ação ou decisão específica que a imagem deve ilustrar antes de definir a composição. Gere fotografia original horizontal, realista, contextualizada no mercado e sem texto nem infográficos, conforme **Padrão obrigatório de imagem para SEO** de `content-editorial-image-workflows`.
2. Faça QA visual de realismo, anatomia, crop, texto, placa, logo, watermark e relevância. Compare as imagens entre artigos para detectar conceitos repetidos; o prompt ou o histórico de aprovação não comprovam o conteúdo do arquivo atual.
3. Confirme assinatura de arquivo, MIME e dimensões antes do upload; a extensão deve concordar com o conteúdo real.
4. Sob o lock do único executor, procure intenções e recibos anteriores e reconfirme o candidato logo antes do primeiro upload. Valide título, slug e mídia nos registros acessíveis, inclusive rascunhos, privados, lixeira e outros tipos que disputem a mesma URL quando a instalação os expuser. Um `404` público comprova só ausência pública; não exclui colisão com um objeto não publicado. Check antigo ou divergente exige nova leitura; qualquer colisão ou intenção de efeito incerto exige reconciliar o objeto existente, não repetir `POST`.
5. Faça o upload do canário e registre o ID devolvido; releia o attachment antes de montar o payload do post. Grave `title`, `alt_text`, `caption=""` e `description=""` explicitamente e valide a mídia no mesmo ID. Não promova arquivo local, preflight somente leitura ou upload verificado a rascunho ou publicação.
6. Leia a mídia por ID e capture a URL `large`; exija HTTP `200` e `Content-Type` de imagem tanto na original quanto na derivada.
   - Se `large` não existir nos tamanhos realmente enumerados pelo attachment, não invente URL, não repita upload nem altere registro de imagens/plugin. Em temas que retornem um equivalente nativo confirmado, como `jbf_server_large`, registre nome/dimensões/crop e use sua URL literal com o `sizeSlug` correspondente. Valide a mesma mídia, transporte e renderização; sem equivalente comprovado, bloqueie o alvo. Em retomada após upload concluído, releia o ID já recebido e reconcilie metadados/transporte antes de continuar, sem novo POST de mídia.

Não faça uploads antecipados enquanto o texto ainda pode ser abandonado: mídia órfã transforma uma reprovação editorial em cleanup destrutivo.

## 8. Categorias e tags

Resolva categoria e tags pelo helper oficial antes de montar o payload. Para artigo SEO, use classes compatíveis com o corpus e o pedido, por exemplo país, idioma, `seo`, categoria/vertical, tema limpo e `atena_agent`.

- O par padronizado de idioma/país é obrigatório em **qualquer tipo de artigo**, não limita o conjunto inteiro de tags. Mantenha `lang_*` + código do país real do portal: EN/EUA `lang_en` + `us`; ES/EUA `lang_es` + `us`; PT/BR `lang_pt` + `br`; ES/Espanha `lang_es` + `es`; EN/Reino Unido `lang_en` + `gb`. Outros mercados seguem a mesma convenção conforme fonte canônica, sem inferir país pela língua. Remova somente identificadores alternativos de idioma/país (English, Español, Spanish, Português, United States etc.); preserve ou inclua tags SEO pertinentes ao tema e `atena_agent`, além das classes exigidas pelo contrato do artigo. Não substitua todo o conjunto pelo par de idioma/país e não remova tags temáticas válidas ao padronizar esses identificadores. Não renomeie nem apague termos globais.
- O nome solicitado da tag não deve conter hífen; use espaço em termos compostos.
- Slug auto-gerado com hífen pelo WordPress é normal.
- Não aplique tag comercial sem o artigo tratar daquele assunto.
- No readback, compare conjuntos de IDs porque a REST pode reordenar tags. Se uma consulta de coleção com `include` omitir ou acrescentar termos, leia cada ID esperado diretamente; não interprete uma coleção filtrada incompleta como tag ausente.
- Para tags padronizadas com nomes duplicados em termos legados, prefira o ID cujo slug seja exatamente `lang_*` ou o código do país e confirme o nome por casefold; não selecione o primeiro resultado da busca. Preserve a capitalização de um termo canônico existente (`BR`, slug `br`), sem criar/renomear termos globais para forçar minúsculas. Se nem slug/nome identificarem candidato único, interrompa a resolução em vez de associar um ID ambíguo.
- Em sites multilíngues com Polylang, resolva primeiro o idioma real do post e as traduções nativas dos termos (`pll_get_term_language`, `pll_get_term_translations`/`pll_get_term`) por acesso autorizado. O WordPress pode trocar automaticamente um ID estrangeiro pelo ID traduzido no save; igualdade de nome ou slug canônico não prova o idioma do termo. Valide o nome/semântica do alvo traduzido, use esse ID no payload e mantenha comparação exata de conjuntos no readback. Se a divergência já ocorreu, reconcilie o post e atualize o manifesto esperado com o mapeamento nativo confirmado; não repita POST nem renomeie/exclua tags globais. Um sufixo local de slug, inclusive em `lang_*`, não deve levar à seleção de termo de outro idioma; nunca adivinhe a tradução pelo sufixo.
  - Se a conclusão nativa de tags exigir receipt/ID real, evite dependência circular com um mapa completo anterior à criação: prepare um mapa somente leitura com IDs existentes corretos e nomes faltantes explícitos; crie o draft real apenas com esses termos confirmados e categoria no idioma certo. Preserve payload/intenção originais. No mesmo ID, conclua idioma e tags ausentes pela API nativa autorizada, sem reatribuir termos compartilhados, e vincule o conjunto final a prova de preservação, hash do manifesto e payload. Use essa prova como delta explícito na análise/publicação; não sobrescreva o histórico nem marque o draft liberado antes do readback completo.
  - Quando a criação tiver retornado taxonomia discrepante, mantenha esse receipt e o readback como históricos. O estado corrente recuperado deve ser uma projeção explícita de nova prova no mesmo ID, vinculada por hashes à intenção original, à revisão e ao GET atual. Faça QA e relatório consumirem essa camada corrente verificada; não transforme a resposta original em sucesso nem trate seu status histórico como se fosse o estado atual do WordPress.
- Se uma criação REST já tiver normalizado idioma/categoria/tags para o contexto global errado, não repita a criação nem trate o readback original como correto. Com autorização explícita de reparo das associações do POST, faça fork exclusivo dos helpers, preserve snapshots/hashes/intenção/receipt originais e confirme nativamente a categoria de destino. Aplique primeiro `pll_set_post_language` ao mesmo post ID, depois a categoria e o conjunto final de tags por APIs nativas; nunca reatribua idioma de termo compartilhado. Reconheça a supersessão somente por prova exata do delta autorizado e de preservação.
- Persista o snapshot nativo e o GET atuais antes de qualquer assert de freshness. Se o guard bloquear, não descarte a observação divergente nem repita automaticamente o write; reconcilie o alvo e prepare outro plano somente após explicar a deriva. Após publicação mínima, separe a mudança legítima de permalink/hash de proveniência do scorer de alterações dos inputs linguísticos, notas e assessments: preserve ambos os cálculos e compare os demais valores exatos, sem reutilizar o hash do draft como se fosse o da URL publicada.
- Antes de criar tags, reconcilie os nomes existentes por comparação Unicode/casefold para evitar `SEO` versus `seo`. Preserve nome/slug/ID canônicos existentes, deduplique o payload por ID e crie apenas os termos realmente ausentes. Se o helper retornar `400 term_exists`, faça GET no `term_id` fornecido e confirme o termo antes de retomar; nunca repita POST cegamente nem renomeie o termo para satisfazer a capitalização do draft.

## 9. Criar rascunhos com payload explícito

Antes do primeiro write, consulte `OPTIONS /wp-json/wp/v2/posts` com a identidade editorial e confira `schema.properties.meta.properties` para as chaves SEO que pretende enviar. A presença no schema confirma registro do campo, não gravação nem score: a comparação com o GET do draft continua obrigatória. Não instale plugin nem altere runtime para contornar campo ausente sem a autorização técnica correspondente.

Payload mínimo:

```json
{
  "title": "...",
  "slug": "...",
  "content": "...",
  "excerpt": "",
  "status": "draft",
  "author": 11,
  "categories": [123],
  "tags": [1, 2, 3],
  "featured_media": 456,
  "meta": {
    "_yoast_wpseo_title": "...",
    "_yoast_wpseo_metadesc": "...",
    "_yoast_wpseo_focuskw": "..."
  }
}
```

Crie um post por vez e persista ID/status/slug após cada resposta. Em falha posterior, retome pelo ID já criado; não repita POST sem readback.

Separe o payload original de criação do manifesto da etapa atual. Um payload salvo com `status=draft` não deve levar o verificador a exigir draft depois de uma publicação autorizada: receba o status esperado da etapa explicitamente e compare os demais campos preservados. Não reverta o post nem altere o histórico de criação para fazer um assert passar.

Em progresso parcial, congele os manifestos já executados e crie o próximo manifesto com o subconjunto exato, hashes e estados atuais. Não reconstrua um lock antigo supondo que todos os itens continuam draft quando parte já está publicada. Source aprovado, payload final, receipt e cálculo devem apontar para a mesma revisão de conteúdo antes do próximo write.

## 10. QA final no objeto exato

Faça GET autenticado por ID com `context=edit` e compare contra o payload:

- ID, status esperado no manifesto da etapa (`draft` ou `publish`), slug, autor e título;
- `content.raw` byte a byte;
- excerpt;
- categoria e conjunto de tags;
- featured media;
- focus keyphrase, SEO title e meta description.

Depois valide `content.rendered`:

- diferencie tipografia do WordPress de alteração semântica: `wptexturize` pode converter apóstrofo ASCII em aspas curvas. Normalize somente essa tipografia e whitespace na comparação visual da primeira frase; mantenha a exigência de `content.raw` byte a byte;
- ao comparar parágrafos com links ou ênfase inline, extraia o texto contínuo do elemento (`textContent` ou equivalente), sem inserir um espaço artificial entre todos os eventos `handle_data` do parser. Um espaço criado antes de vírgula após `</a>` produz falso bloco ausente; confirme a diferença no DOM e corrija o comparador, não o artigo correto;
- quando o tema repetir `.entry-content` no resumo, exclua `.custom-excerpt` e confirme o início e o encerramento antes de escolher o contêiner. Em revisão de parágrafos, compare a sequência de nós `<p>` e subtítulos dentro desse corpo com a revisão aprovada, preservando as fronteiras e normalizando só a tipografia já prevista. Não teste trechos por substring no texto concatenado: um parágrafo novo mais curto pode já estar contido em um único bloco antigo, e a primeira frase também pode aparecer no cabeçalho. Preserve o diagnóstico anterior e corrija a extração, não o artigo correto;
- detecte placeholders por marcadores delimitados, não por palavras comuns: um regex case-insensitive para `TODO` também encontra «todo» em espanhol e produz falso bloqueio;
- remova IDs numéricos de citação dentro de links quando não existir lista correspondente; preserve a fonte contextual nomeada e seu href;
- palavras/H2/parágrafos continuam na faixa;
- ao excluir mídia da contagem, não descarte todo `<figure>`: o wrapper Gutenberg `figure.wp-block-table` contém texto editorial de células. Conte `td`/`th` uma única vez e exclua ALT/arquivos/imagens e widgets, sem remover as palavras da tabela;
- exemplos financeiros mantêm quantias e percentuais em notação legível, sem escrever números por extenso para elevar a contagem alfabética; refaça a prova conservadora após essa normalização;
- abertura curta preservada;
- uma imagem, ID, URL e alt esperados;
- zero placeholder;
- hrefs exatos e canônicos;
- nenhum bloco removido pelo parser do WordPress.

Diagnóstico de legibilidade em inglês:

- sentenças com mais de 20 palavras: `<25%`;
- sentenças com transição: `>=25%`;
- voz passiva candidata: `<10%`.

Esses diagnósticos sustentam qualidade editorial, mas não são um score Yoast. Se `_yoast_wpseo_linkdex` ou `_yoast_wpseo_content_score` permanecer vazio, reporte “não analisado”; nunca converta metadados corretos em uma pontuação inventada.

## 11. Publicar com autorização editorial vigente

A autorização antecipada para produzir e publicar cobre esta etapa; não peça outro OK por artigo ou por retomada do mesmo lote. Respeite nova pausa expressa, mudança de escopo e gates próprios de operações técnicas.

1. Antes da transição de status, faça novo GET autenticado por ID com `context=edit` e compare o draft atual com o payload aprovado. Se alguém editou o post durante a revisão, valide o objeto atual exato; não reenvie o payload antigo por cima da revisão humana. Quando houver restrição de cache, confirme em leitura os efeitos reais da transição e da eventual reversão conforme `targeted-cache-readonly-diagnostics.md`; um POST só com `status` ainda aciona hooks de produção.
2. Publique um post por vez com o menor payload possível:

```json
{"status":"publish"}
```

3. Após cada write, releia por ID e exija `status=publish`, slug/título/autor preservados, `content.raw` exato, excerpt, categoria, conjunto de tags, featured media e meta SEO inalterados.
4. Valide a URL pública com HTTP `200`, canonical self, robots efetivo `index,follow`, `og:image` da featured e presença real no sitemap. Releia também a contagem da categoria quando o pedido depender do lote completo.
5. Faça browser/DOM mobile no conteúdo renderizado: H1, imagem, links, CTA/card comercial, bloco de autoria, biografia e ausência de overflow. Use cache-buster apenas para diagnóstico; aprovação pública exige o mesmo URL canônico sem query e a distinção entre cache de origem e da aba de QA. No tema CompanyBRS, inspecione `.single-post-content` (outros temas usam `.jd-post-content`) e aguarde o carregamento completo/role o bloco de autoria para a área visível antes de concluir que nome ou biografia estão ausentes; uma leitura precoce pode retornar esses campos vazios.
   Em temas que inserem o raw diretamente em `article.main-content > .content-wrapper`, confirme essa ancestralidade e exclua `.header-post` somente da cópia usada na extração editorial. Preserve H1, byline, data visível e resumo do cabeçalho como evidências separadas. Não use `.content-wrapper` genérico nem declare corpo ausente por faltar um seletor de outro tema.
   No QA mobile, configure também user-agent móvel e touch antes da navegação, registrando `navigator.userAgent` e `navigator.maxTouchPoints`; reaplique em cada batch/chamada, pois a sessão nominal pode persistir enquanto overrides de UA/touch são reiniciados. Valide os valores no próprio resultado de cada URL, sem aceitar apenas um arquivo de perfil da primeira chamada; `mobile=true`/390 px isolados não alteram necessariamente o UA desktop. Um anúncio desktop de 728 px servido ao navegador com UA desktop pode produzir `scrollWidth=748` sem defeito do corpo editorial. Identifique o elemento excedente e refaça a URL canônica com o perfil móvel completo, preservando o diagnóstico; não esconda anúncios/CSS nem altere conteúdo correto para fabricar PASS. Reaplique o viewport na página atual antes/depois da navegação e registre/assert `screen.width`, `document.documentElement.clientWidth`, `innerWidth` e `visualViewport.width` no mesmo resultado. Compare o `scrollWidth` com `clientWidth`, não apenas com `innerWidth`: uma tabela larga pode ampliar `innerWidth` e mascarar overflow real. Nome de sessão, etiqueta “mobile” e configuração anterior não provam a largura atual. Se houver deriva, reclassifique a observação como desktop e refaça as URLs afetadas; se a largura física/client estiver correta mas houver expansão/overflow, corrija o componente editorial sem esconder/cortar conteúdo e revalide a URL canônica.
   Em CDP desktop (`mobile=false`), configure também `screenWidth`/`screenHeight` explicitamente: `width` pode ajustar o viewport sem atualizar o `screen.width` físico reportado. Preserve observações com largura divergente como diagnóstico, sem aprová-las como o perfil solicitado, e faça nova passagem em lotes médios com retomada por IDs ainda não coletados. Aguarde a imagem/autoria e uma largura estável depois do carregamento; slot de anúncio tardio ou conexão CDP interrompida não justifica editar artigo correto. Faça recheck frio da URL canônica, guardando o achado anterior e a evidência que o supersede; sem forçar `src`, eventos, conteúdo ou CSS para fabricar aprovação.

   No desktop, não exija `clientWidth == innerWidth == screen.width` quando a barra vertical clássica ocupa parte da viewport. Registre a diferença `innerWidth - clientWidth`, a presença real de rolagem vertical e a largura física/viewport pedida; uma viewport de 1280 com client de 1265 e scrollWidth de 1265 não prova overflow horizontal. Preserve o diagnóstico inicial e valide `scrollWidth <= clientWidth`, sem esconder a barra nem alterar CSS para satisfazer um assert excessivamente estrito. Essa distinção desktop não relaxa o perfil móvel físico de 390 px.

6. Quando houver divergência de canonical, presença na categoria ou sitemap, compare o readback nativo e a URL pública normal com a variante fresca de cada objeto afetado. Registre os resultados por critério: um sitemap atualizado na variante fresca não explica, por si só, uma categoria que continua sem o artigo também na variante fresca. Para canonical curto de rascunho, confira se a URL nativa e o HTML fresco já mostram o permalink publicado; se sim, preserve slug, status e conteúdo e diagnostique a cópia antiga, sem salvar novamente o post. Comprove a camada e siga `targeted-cache-readonly-diagnostics.md` antes de qualquer invalidação. Não use uma variante fresca para dar aceite público, nem trate defeitos distintos como um só.
7. Reporte publicação apenas para os IDs cujo status `publish` foi relido por REST e cuja URL pública respondeu com o documento do mesmo post. Se algum gate público continuar pendente, marque o artigo como **publicado — validação pública pendente**, não `OK`. Registre o critério faltante, não repita a publicação e não expanda writes na combinação afetada antes de reconciliar o canário. Siga com combinações independentes já liberadas; só declare o lote encerrado quando a cobertura integral estiver reconciliada.

## Gate de revisão transversal de lote SEO

Correção editorial de Raquel, fonte `discord:1560295338257023118#1562273124030873610` (supersede qualquer uso do padrão dominante como fórmula fixa para SEO):

1. Faça a estrutura nascer do tema e da intenção de busca. Não imponha a sequência abertura explicativa → contextualização → blocos → exemplo/checklist → conclusão cautelosa. Varie naturalmente entradas, desenvolvimento, número/tipo de H2/H3, listas, perguntas, exemplos, comparações, tabelas pertinentes e sobretudo encerramentos; não altere texto correto só para fabricar diferença.
2. Compare todos os artigos do lote antes de liberar: registre por artigo a intenção, abertura, sequência de seções, transições, exemplos/checklists e fecho, procurando repetição sistemática inclusive entre portais. Proximidade temática não dispensa desenvolvimento próprio.
3. Planeje e compare imagens por assunto: composição, enquadramento, elementos, ambiente, ação e conceito visual. Trocar ângulo, pessoa, carro ou cenário da mesma cena não resolve repetição; a imagem deve comunicar o tema específico. Preserve assets já pertinentes e realmente distintos.
4. Mantenha fontes oficiais/confiáveis contextualizadas no corpo, sem bloco artificial final de Fontes/Sources/Fuentes.
5. Após publicar, comprove a URL canônica pública e a presença do artigo no arquivo público da categoria correta, percorrendo a paginação necessária e registrando URL/ID por item. Status publish, category.count, associação REST ou sitemap isolado não comprovam presença na categoria. Se o arquivo continuar omitindo os posts, diagnostique em leitura e escale a dependência técnica sem alterar plugin/runtime por inferência.
   - Valide o host de cada href real antes de seguir a paginação e antes de aceitar redirects. Não consulte destinos fora do escopo nem reconstrua uma URL trocando seu host; percorra somente outras âncoras canônicas de paginação realmente presentes. Registre a cobertura limitada sem expor o alvo descartado, preserve a falha original e não transforme esse limite em ausência comprovada do artigo.
6. Só conclua após conferir o resultado público renderizado de cada alvo: URL funcionando, categoria correta, corpo completo, imagem correta, idioma/mercado correto, autoria/bio no idioma e links externos funcionando. Resposta de sucesso WordPress não substitui esse gate. Faça uma segunda passagem pública depois das correções e mantenha falhas/limitações explícitas, sem converter bloqueio externo em link validado.
7. Na autoria Atena, preserve primeira pessoa e adapte a biografia ao idioma editorial real do portal (PT-BR, espanhol ou inglês), sem alterar identidade, credenciais ou função. Use o contrato atualizado em `wordpress-author-profiles.md`; locale do usuário/admin não define o idioma do conteúdo.
8. Em revisão de lote existente, reconcilie os mesmos IDs e URLs e preserve o que já está correto. Uma ordem de não iniciar o próximo lote permanece ativa até nova autorização humana.

## Revisão humana de continuidade: individualidade sem refação geral

Complemento de Raquel `discord:1560295338257023118#1562828122762649781`: mantenha o próximo lote parado até revisar o atual; preserve o que já está bom. Em cada artigo, justifique apenas mudanças necessárias. Compare aberturas, desenvolvimento, transições e principalmente conclusões entre os pares: não repetir explicação → exemplo → checklist → fecho cauteloso. A intenção de busca define a estrutura, sem variação artificial. Reforce links internos úteis entre os novos artigos, sobretudo onde a cobertura estiver fraca; confirme destino/conteúdo/mercado, sem inserir links só para cumprir quota. Mantenha fontes oficiais contextualizadas, exemplos concretos e QA público de publicação, categorias, imagem destacada igual à primeira interna, links, idioma e bio por portal. A comparação visual e o critério de imagem humanizada compatível estão em `content-editorial-image-workflows`, seção Gate de especificidade reforçado pela revisão humana.

## Aprovação editorial condicionada e próximos lotes

Registre separadamente aprovação editorial, ajustes solicitados e condições de encerramento. Preserve os textos aprovados; uma aprovação condicionada não encerra pendências técnicas, autoriza refação geral ou constitui briefing do próximo lote.

- Nos próximos lotes, varie ritmo, introduções, desenvolvimento e principalmente conclusões; compare ressalvas e construções recorrentes para evitar aparência de escrita padronizada. Não use variação artificial ou reescrita desnecessária como meta.
- Preserve fontes oficiais contextualizadas, profundidade e linkagem interna estratégica. Para as imagens, aplique **Padrão obrigatório de imagem para SEO** de `content-editorial-image-workflows`.
- Separe imagem/corpo/featured corretos de divergências na prévia social; confira OG e Twitter no canônico. Trate cache como hipótese até identificar a camada responsável. Não refaça upload ou corpo para contornar a divergência e não execute purge/configuração fora dos gates técnicos. Se `twitter:image` estiver ausente, registre o fallback de OG e calcule a união dos artigos afetados, não a soma dos canais. Use `public-readonly-technical-audit.md` para a receita de coleta.
- Confira metadados, canonical, schema e indexabilidade efetiva no HTML/headers e sitemap. Indexabilidade não comprova indexação no buscador: sem evidência de Search Console, declare a indexação efetiva não confirmada. Datas e `html lang` do template e erro 403 de arquivo de autoria exigem diagnóstico e encaminhamento técnico quando fora do acesso editorial.

## 12. Relatório ao Rodolfo

Liste por categoria:

- título;
- post ID;
- palavras visíveis;
- status real;
- media ID;
- link de edição `<https://.../wp-admin/post.php?post=<id>&action=edit>`.

Feche com validações agregadas e pendência humana. Diga explicitamente que nada foi publicado quando todos os objetos permanecem em draft.
