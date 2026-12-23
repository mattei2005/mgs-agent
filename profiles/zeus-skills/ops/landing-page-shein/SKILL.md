---
name: landing-page-shein
description: "Use when operating SHEIN landing pages in WordPress."
version: 1.3.4
author: MGS Digital Corp / Zeus
license: Internal MGS
metadata:
  hermes:
    tags: [wordpress, shein, landing-page, direct-traffic, utm]
    related_skills: [wp-plugin-mass-operation]
---

# Landing Page SHEIN

## When to Use

Use quando Rodolfo pedir URLs, criação, edição, duplicação, implantação, auditoria ou melhoria das landing pages SHEIN no WordPress, incluindo identificação e comparação dos RECs de destino. Não usar para funis com lead/SMS nem para o plugin do Creditoparaveiculo.

## Escopo

Skill exclusiva das landing pages de tráfego direto SHEIN. Não misturar com `wp-quiz-lead-funnel` nem com o produto Creditoparaveiculo.

O plugin canônico é `mgs-direct-quiz`. Ele serve landings WordPress por gestor no padrão final SHEIN: V3 de categorias em `/quiz/us/sh3-g002/`, V2 em `/quiz/us/sh2-g002/` e V1 em `/quiz/us/sh1-g002/`. A interface administrativa permite criar, editar, ativar/desativar e duplicar configurações.

## Contrato do produto

- Sem formulário, lead, nome, telefone, SMS, REST de captação, relatórios ou CSV.
- Sem pixel, Facebook event, data layer ou configuração de campanha.
- Cada landing define o idioma público de forma explícita (`en` ou `es`); país não deve ser usado como inferência de idioma. O idioma controla `lang`, rótulos fixos, links jurídicos, disclaimer padrão e copyright, preservando configurações antigas em inglês.
- O evento do Facebook pertence ao artigo/REC de destino.
- A landing apenas renderiza o visual e encaminha os CTAs ao artigo. Mantenha a quiz sem anúncios, loaders ou gates de monetização; valide isso na rota pública. Quando houver pedido separado de Rewarded, diagnostique no REC com `publisher-ad-stack-diagnostics`. O Yes/No da quiz não é consentimento para anúncio.
- Preservar todos os parâmetros recebidos; parâmetros já fixados no destino vencem e aparecem uma vez.
- `utm_campaign` e `utm_adgroup` são definidos na criação da campanha no Facebook, nunca gerados pelo plugin.
- Rotas inexistentes devem retornar HTTP 404 real.

## Interface WordPress

No painel, usar o menu `Landing SHEIN`:

- `Todas as landings`: lista nome, gestor, modelo, URL, status e ações.
- `Nova landing`: cria uma configuração.
- `Editar`: altera nome, país, idioma público, gestor, slug, V1/V2/V3, logo, título, pergunta, botões, destinos, links jurídicos, status e noindex. No V3 também edita contador, chamada superior, seis categorias com imagem, CTA principal, microtexto e disclaimer.
- `Logo do site`: aceita URL direta e também oferece `Escolher na Biblioteca de Mídia`, com preview e opção de remover.
- `Duplicar`: copia apenas a configuração, abre a cópia inativa e limpa gestor/slug para impedir publicação acidental. Definir o novo gestor e slug correspondente antes de ativar.

## Fluxo de duplicação por gestor

1. Abrir `Landing SHEIN > Todas as landings`.
2. Na landing-base, clicar `Duplicar`.
3. Confirmar que aparece `Cópia criada inativa`.
4. Definir nome interno, gestor `Gxxx` e slug correspondente ao modelo: `sh3-gxxx` para V3, `sh2-gxxx` para V2 ou `sh1-gxxx` para V1.
5. Revisar modelo V1/V2/V3, copy, logo e destinos. No V3, as seis categorias e o CTA principal usam o destino da opção 1.
6. Manter ambos os destinos iguais quando esse for o desenho aprovado.
7. Salvar ainda inativa e validar a configuração por readback.
8. Ativar somente após conferir URL pública, mobile, CTAs e parâmetros.

## Duplicação/publicação restrita pelo Ares

1. **Classifique pelo resultado.** Uma variante de LP existente em slug novo é duplicação, inclusive com título e pergunta diferentes; criação sem base ou edição de rota existente é outro fluxo. Resolva o host exato e a instalação em `context/acquisition.md` e confira a autorização da ação em `context/ares-asset-scope.md`. Não confunda propriedade, acesso geral ao host e permissão de publicação: o catálogo Smart Bidding não é pré-requisito para esse publicador.
2. **Vincule o pedido humano original e identifique se é individual ou em lote.** Preserve autor, thread, host e copy literal. Para uma variante individual com copy própria, use as URLs HTTPS de origem e destino no mesmo host, slug numerado novo e as linhas finais `Título: ...` e `Pergunta: ...`; em retomada, use apenas o vínculo autenticado já registrado no publicador. Para um intervalo explícito de gestores, mantenha **um pedido do Rodolfo**: em leitura, monte uma lista com a LP-modelo, os campos a copiar e, para cada gestor, a base ativa do próprio gestor e seu destino exato; confira o total, URLs únicas e ocupação das rotas. Não obrigue Rodolfo a digitar um pedido por gestor por causa da interface. Antes de escrever, comprove que **a política vigente e o publicador aceitam o lote**: permissão unitária não autoriza simular várias ordens humanas nem executar o lote por uma rota alternativa. Para lotes já autorizados, a mensagem de Rodolfo pode conter somente a URL-modelo e um comando com intervalo/lista explícita de gestores; use o mesmo ID no publicador dedicado, que preenche o par de rotas de cada gestor a partir da variante numerada. Exija prévias de todos os itens e respeite `historical_read_only=true`: pedido anterior à liberação não escreve mesmo se retornar `ready`. Se o lote estiver vedado, escale só a mudança de autorização necessária, sem inventar origem ou publicar versão parcial.
3. **Rode primeiro o gate da operação.** Execute `python3 /root/mgs-agent/scripts/mgs-domain-scope.py publish-shein-lp --agent ares --mode check --thread <thread_id> --message <pedido_humano_id>`. Para rota nova, exija `allowed=true`, `ready`, origem HTTP 200, destino 404 e, se houver copy própria, `copy_preview_verified=true`. A prévia deve preservar CTAs, URLs, scripts e assets, alterando apenas os dois textos e seus metadados nativos. Um `check --agent ares <URL>` negativo ou `run_dedicated_publication_check` só orienta a ir ao gate dedicado: não é prova de falta de permissão para publicar. Se houver recusa, verifique a chamada real e seu retorno no `state.db` antes de atribuí-la a permissões.
4. **Publique uma vez, no runtime do Ares.** Troque para `--mode publish` com os mesmos IDs. Não passe ao Zeus para reaprovar variantes cobertas, nem use painel, SSH direto, cópia HTML, credencial administrativa ou cache como atalho. Se o Ares insistir no gate geral após um handoff, prove que não houve escrita, leia o destino e retome o mesmo pedido numa sessão nativa do Ares pelo fluxo **Investigar e retificar resposta de outro agente**, pack 03 de `discord-ops`. Não repita instruções ao mesmo contexto esperando que a recusa mude; não inicie outro executor ou altere SOUL para destravar o pedido.
5. **Valide a publicação, não apenas a permissão.** Confirme o recibo do Ares, o mesmo ID WordPress em `--mode check`, o HTML físico e a URL pública limpa HTTP 200. Após falha ambígua, faça esse readback antes de qualquer repetição; um registro já publicado com a identidade certa não deve ser republicado. Compare os hashes da LP-base e das variantes preexistentes no escopo. Confira no navegador mobile o título e a pergunta literais, sem caracteres invisíveis nos novos textos, e faça um clique real com parâmetros de teste chegando uma única vez ao REC. No V3 a pergunta só aparece no metadado: valide-a ali, não no DOM visível. Para paridade estrutural, compare o restante do documento sem mascarar CTAs, URLs, scripts ou assets.
6. **Responda na origem com o link e o resultado verificado.** Em lote autorizado, confira o resultado por destino contra a lista original e separe publicado, já presente e pendente; releia o estado antes de retomar para não repetir escritas. Não peça reaprovação de uma ação já coberta nem transfira ao Rodolfo a validação técnica. Se ele pedir para corrigir o publicador e avisar antes de refazer o pedido, trate isso como pausa explícita na publicação: valide a capacidade sem escrita, verifique que nada novo foi publicado e só então avise. Se ainda houver bloqueio, diga qual etapa e qual decisão faltam; `ready`, handoff enviado ou permissão ativa não são publicação concluída.

## Entrega estática gerada pelo painel

Desde a v1.1.1, WordPress é o plano de controle e cada landing ativa é entregue por um `index.html` físico na rota pública. O request da landing não inicializa WordPress/PHP.

- Criar ou ativar publica o `index.html`.
- Editar regenera o arquivo por escrita temporária + rename atômico e valida readback/hash.
- Duplicar mantém a cópia inativa e não cria rota física.
- Desativar move o diretório gerado para arquivo reversível e devolve a rota ao 404 do WordPress; não apagar resíduos sem a confirmação exigida pelo Critical Subset.
- Alteração de país, gestor, modelo ou slug em landing ativa fica bloqueada; desativar primeiro, editar e então reativar. Isso evita duas rotas públicas concorrentes.
- O HTML estático deve carregar CSS/JS por HTTPS mesmo quando `plugin_dir_url()` é calculado dentro de WP-CLI atrás de proxy. Testar explicitamente mixed content; HTML 200 sozinho não prova CSS/JS funcionando.
- UTMs, `fbclid` e parâmetros personalizados continuam no JavaScript do arquivo estático, exatamente uma vez.
- Em deploy de upgrade, chamar `MGS_Direct_Quiz::sync_static_pages()` e validar no HTML público o marker `MGS Direct Quiz static`, versão, dois CTAs, zero formulário/input, zero `wp-includes`/tema e assets HTTPS.
- O browser deve provar largura mobile, execução do JavaScript e clique real; HTML estático sem CSS/JS pode parecer aprovado em checks de texto, mas falha no produto.

## Preflight de domínio exclusivo para quizzes

1. Separar **domínio de entrada** e **REC de destino**. Um domínio exclusivo para quizzes pode encaminhar os CTAs ao REC do site original; não copiar artigos, mudar `home` do WordPress original ou retirar suas rotas por inferência.
2. Conferir separadamente a zona exata na conta Cloudflare indicada, seu status, os registros A/AAAA/CNAME existentes e a delegação NS pública. Zona `active` e nameservers corretos não significam que exista um registro apontando para a hospedagem. Depois que Rodolfo informar que cadastrou o domínio, refazer a consulta exata em vez de reutilizar uma ausência anterior.
3. Resolver servidor e webroot pelo inventário e validar a instalação por `sudo -u <owner> wp --path=<webroot> option get home`; ler a versão do plugin e a option `mgs_direct_quiz_landings` em modo somente leitura. Usar a projeção de IDs, slugs, modelos, gestores e `active`, não um dump de banco ou credenciais.
4. Confrontar a matriz solicitada de modelos × gestores com as configurações da origem. Uma variante inativa na origem não cancela o pedido de publicá-la no domínio novo; registrar a diferença e preservar o status original. Não tratar simples cópia dos HTMLs existentes como entrega completa quando o pedido inclui painel de edição e todas as variantes.
5. Antes das escritas sujeitas a confirmação, apresentar numa única mensagem o diff DNS/SSL obtido do estado real e as operações sensíveis concretas ainda necessárias. Reutilizar as confirmações já dadas sobre domínio, modelos, gestores e REC; não reabrir essas decisões. Distinguir preflight concluído de hospedagem criada e páginas publicadas, pois leitura SSH e zona ativa não comprovam provisionamento.

Para provisionar hospedagem, painel e mídia próprios em um novo domínio de entrada, seguir `references/dedicated-quiz-domain-provisioning.md` depois deste preflight; não improvisar um clone completo do site editorial.

## Implantação segura

1. Confirmar domínio, webroot, rota livre e artigo de destino HTTP 200.
2. Criar backup de option/banco e do diretório do plugin.
3. Empacotar a fonte canônica e calcular SHA-256 por shell.
4. Implantar de forma transacional com rollback do diretório anterior.
5. Ativar e validar versão por WP-CLI.
6. Limpar cache do WordPress e CDN quando aplicável.
7. Comparar manifesto SHA-256 da fonte com produção.
8. Não excluir arquivos temporários sem a confirmação adicional do Critical Subset. Preferir caminhos únicos e mover pacote, script e staging para o diretório de backup/auditoria; se um arquivo remoto estiver sob ownership `runcloud`, usar `sudo mv` para o backup em vez de `rm`.
9. Na instalação nova em um WordPress editorial, compare `rewrite_rules` na mesma condição de bootstrap usada no backup, na ativação e no readback: o Yoast pode acrescentar rotas de sitemap por filtro sem que elas existam na option persistida. Diferença entre WP-CLI normal e `--skip-plugins --skip-themes` não prova mutação concorrente. Preserve as regras armazenadas e o `.htaccess`; se a ativação nativa precisar persistir a regra, delimite o flush à regra da quiz, sem hard flush. Valide separadamente o sitemap público e a rota inexistente. Em abort após mover o plugin, confirme por manifesto que os arquivos staged são os instalados e leia ativação, option e rota antes de retomar somente a etapa faltante.

## Validação obrigatória

- Plugin ativo e versão correta por readback.
- Interface administrativa contém criar, editar e duplicar.
- Duplicação cria nova ID, copia configuração, deixa `active=0` e limpa gestor/slug; restaurar estado original após teste controlado.
- Landing HTTP 200 e rota inexistente HTTP 404.
- Zero `<form>` e zero `<input>` na landing pública.
- O atributo `lang`, todos os rótulos fixos e todo o conteúdo visível devem corresponder ao idioma configurado; em espanhol, validar também `Política de Privacidad`, `Términos de Servicio`, `Descargo de responsabilidad` e `Todos los derechos reservados`, com ausência dos equivalentes ingleses.
- V1/V2: dois CTAs por padrão. Em variante de CTA único explicitamente autorizada, não renderize o CTA secundário; mantenha no primário `data-mgs-dq-cta` e o destino configurado. Valide a contagem por esse atributo, não por todos os links do card (o rodapé legal permanece). Se a alteração for condicional num template compartilhado, compare a prévia nativa também para as configurações não alvo e publique só a variante. V3: seis categorias + CTA principal, sete links no total, todos no mesmo REC.
- No V3, contador até meia-noite local, disclaimer recolhível, seis imagens próprias carregadas e zero overflow em 320×700, 360×800 e 390×844.
- Clique real em Chromium chega ao artigo HTTP 200.
- `utm_source`, `utm_medium`, `utm_campaign`, `utm_adgroup`, `fbclid` e parâmetros customizados chegam exatamente uma vez.
- Mobile sem overflow horizontal e card inteiro.
- Código fonte e produção com manifesto idêntico.
- Backups existentes por readback.

## Entrega de URLs por site

1. Para pedidos de “landing pages de todos os sites SHEIN” sem menção a quiz, modelo ou gestor, entregar primeiro as URLs finais dos RECs, uma por domínio. Rodolfo distingue esse destino das entradas `/quiz/.../`; não substituir o pedido por uma lista V1/V2/V3 G002.
2. Resolver os domínios em `context/acquisition.md` e confirmar o destino no `href` dos CTAs da landing pública; não montar o slug apenas por analogia com outro site. Deduplicar destinos por domínio antes de contar.
3. Fazer GET de cada destino, seguindo redirects, e conferir URL efetiva e conteúdo SHEIN. Entregar bullets curtos com nome do site e URL limpa, sem acrescentar UTMs de campanha. Se houver destinos diferentes entre configurações, explicitar a diferença em vez de escolher um silenciosamente.
4. Delimitar a evidência: HTTP 200 comprova disponibilidade, não equivalência visual/editorial nem funcionamento de CTAs. Pedidos para conferir o “padrão do Yolo” exigem a comparação de REC abaixo, não repetir o teste de status.
5. Quando o pedido mencionar explicitamente **quizzes**, entregar as entradas `/quiz/.../`, agrupadas por site e modelo, não os RECs. Se usar um gestor como referência, identificá-lo no início e limitar a validação às URLs realmente conferidas; links G002 não comprovam publicação para G001–G006. Não sugerir trocar apenas o sufixo como garantia de rota ativa sem ler a configuração correspondente.
6. Quando Rodolfo pedir **todas de todos os gestores**, enumerar cada URL completa, agrupada por código/nome do gestor e ordenada V1/V2/V3; exemplos de um gestor ou instrução para trocar sufixos não satisfazem o pedido. Resolver nomes na fonte canônica e montar a lista a partir das configurações ativas. Persistir cada lote de verificações antes das assertions, contar/deduplicar por URL em código e conferir a matriz solicitada antes de declarar o total.
7. Separar inventário e disponibilidade: se a leitura WP falhar, um snapshot já validado pode fornecer os endereços, identificado como tal, enquanto GETs públicos verificam o estado atual. Não chamar o snapshot de configuração live nem esconder falhas numéricas atrás de uma assertion vazia. Em falha transitória, diagnosticar e repetir com backoff limitado; só declarar recuperação após revalidar todas as URLs afetadas.

## Inventário operacional e mudança de nicho

1. Para listar domínios da operação, partir de `context/acquisition.md`, aplicar as exclusões pedidas e deduplicar por domínio. Conferir uma rota SHEIN pública de cada site e informar idioma quando útil; não tratar os exemplos desta skill como inventário completo.
2. Distinguir as provas: landing HTTP 200 com conteúdo SHEIN comprova disponibilidade; configuração ativa comprova publicação; campanha entregando exige dados de Campaign Ops. Não afirmar tráfego ativo somente porque a landing está online.
3. Se a pergunta for sobre migração de cartão de crédito para SHEIN, separar implantação do site, indexação no Google e classificação dos anúncios. Uma dessas camadas não comprova as outras. Carregar `google-drive-agent-automation` e sua referência de Search Console para verificar propriedades, sitemaps enviados e inspeções de URLs.
4. Comparar o domínio de referência e os demais com os mesmos critérios: URLs antigas ainda indexadas, URLs SHEIN descobertas/indexadas, último rastreamento, sitemap, robots e canonical. Procurar evidência histórica antes de afirmar que o mesmo trabalho foi ou não executado; ausência de registro ou acesso é lacuna, não prova de ausência da execução.
5. Não apresentar 30 dias como prazo mínimo garantido para o Google reconhecer um novo nicho. Consultar a documentação oficial de recrawl (`https://developers.google.com/search/docs/crawling-indexing/ask-google-to-recrawl`): rastreamento pode levar dias a semanas, e envio de sitemap ou solicitação de rastreamento não garante indexação nem reclassificação publicitária. Manter diagnóstico somente leitura; submissão, remoção ou mudança de indexabilidade exige o escopo de escrita correspondente.

## Preflight e validadores sem falso negativo

- Antes de confirmar quantas versões existem para todos os gestores, ler as configurações live com `slug`, modelo e `active`; configuração existente não significa rota publicada. A skill/checkpoint pode preceder expansões posteriores, portanto não afirmar ausência a partir desses registros.
- Em inventário somente leitura, a ausência do comentário `MGS Direct Quiz static` não prova indisponibilidade. Conferir status, URL efetiva, título, assets `mgs-direct-quiz` e REC dos CTAs para distinguir uma landing legada funcional de uma home/404 devolvida com HTTP 200. Em implantação nova, continuar exigindo o contrato estático e o marker da versão aprovada; não alterar produção só para satisfazer um detector de inventário.
- Para `country=us`, o campo de configuração `language=en` renderiza `<html lang="en-US">` e `es` renderiza `es-US`; fora de US, o template usa os códigos curtos `en/es`. Validar o atributo real e o conteúdo visível, sem exigir que o HTML seja igual ao código curto da option.
- Se o transporte padrão de urllib devolver 403, comparar uma única vez com curl e User-Agent normal ou com Chromium real antes de atribuir WAF/IP/credencial. Um 200 nessa comparação é falha do transporte inicial; não alterar regras Cloudflare ou produção para fazer o validador passar.
- Para a marca, o `custom_logo` pode ser apenas um recorte minúsculo. Ler o attachment, `post_parent` e metadados, e procurar o original em alta resolução na Biblioteca antes de ampliar/recolorir a miniatura. Preservar original e criar derivado separado quando a versão branca não for legível no card.

## Logos com canvas transparente excessivo

Se um logo quadrado aparecer minúsculo apesar do `max-height`, inspecione as dimensões e o bounding box real do alpha. Quando a marca ocupa apenas uma faixa central do canvas, prefira recortar o arquivo sem redesenhá-lo:

1. Calcule o bbox com alpha visível (limiar baixo, por exemplo `>=5`) para ignorar pixels residuais.
2. Preserve a marca integral e adicione margem transparente curta e equilibrada.
3. Redimensione para resolução web/retina proporcional; para logo horizontal, cerca de 600 px de largura é suficiente.
4. Importe o novo PNG na Biblioteca de Mídia, atualize a landing e valide por readback de attachment, dimensões e URL.
5. Faça screenshot Chromium mobile e confirme largura renderizada, centralização, legibilidade e zero overflow.

Não use geração por IA quando um recorte lossless resolve; geração só é necessária se o arquivo original estiver incompleto ou em baixa qualidade.

## QA mobile quando o browser principal falhar

Se o browser harness não iniciar o Chrome, não reduzir a validação a HTML estático. Usar Chromium real em foreground por Playwright ou CDP, sempre sem notificações automáticas no Discord, e validar:

1. viewport mobile 390×844;
2. screenshot de V1 e V2;
3. card inteiro e `scrollWidth <= innerWidth`;
4. clique real em um CTA de cada modelo;
5. destino HTTP 200 e parâmetros exatamente uma vez;
6. inspeção visual do logo sobre o fundo real da landing.

Se o logo oficial tiver texto branco sobre card branco, procurar primeiro uma variante oficial adequada. Se não houver, criar derivação lossless: preservar símbolo e cores da marca, recolorir apenas o texto branco para tom escuro, recortar o alpha visível, adicionar margem curta, salvar em resolução web/retina, importar como novo attachment e validar por screenshot. Não sobrescrever nem excluir o asset original.

## Subtítulo nativo JBF versus parágrafo no corpo

- Quando o pedido for mover a introdução cinza para o subtítulo nativo, verificar primeiro o campo `_jbf_secondary_title`, a caixa lateral `Jbf secondary title` e a renderização de `.jd-post-header`; `.cnh-article-subtitle` no `post_content` continua sendo conteúdo do corpo. Não substituir o campo nativo por `post_excerpt` nem mover anúncios para simular o resultado.
- Antes de preencher o campo, comparar a opção bruta `get_option('jbf_secondary_title_title_format', sentinel)` com `jbf_secondary_title_get_setting('title_format')` e ler o filtro `jbf_secondary_title_auto_show`. O helper pode mostrar um default correto enquanto o filtro usa diretamente uma opção inexistente; preencher o meta nesse estado faz título e subtítulo desaparecerem. Não tratar o default do helper como prova de configuração persistida. Configurar o formato global do tema é escopo distinto de editar um único artigo: pedir autorização quando o pedido original só cobrir a migração do texto.
- Após autorização da configuração, persistir um formato que mantenha `%title%` e `%jbf_secondary_title%`. Para preservar o H1 existente sem headings aninhados, usar o título como texto e um único `<span class='jbf-native-subtitle'>` em bloco com os estilos da introdução. Não envolver o título principal em outro span: a regra mobile pode inserir o anúncio após o primeiro span do cabeçalho. Confirmar que o slot usa o novo subtítulo como âncora e aparece depois dele. A regra desktop pode permanecer antes do cabeçalho; não alterar o wrapper por inferência.
- Antes de replicar entre sites, verificar também `jbf_secondary_title_auto_show` bruto e quantos outros posts têm `_jbf_secondary_title` preenchido. Se um site mantém exibição global desligada ou formato vazio com outros posts dependentes, preservar essas opções e os posts vizinhos: usar um adaptador MU mínimo para resolver formato/exibição somente no REC autorizado, com domínio e ID exatos, sem tocar no wrapper de anúncios. Fora da página singular alvo, manter a exibição anterior de listas/cards. Registrar hash, PHP lint, backup, inventário e REPORT-INFRA do adaptador e comparar os posts vizinhos por conteúdo/meta antes e depois. Validar a exibição real, pois copiar apenas o campo nativo não vence um `auto_show=off` preexistente.
- Fazer backup privado do post/meta, mover o texto original sem reescrever a copy, retirar somente o grupo correspondente do corpo e validar o campo em processo novo. Comparar texto autoral com o raw original: `wptexturize` pode trocar apóstrofos na exibição. Comparar mapas de meta por chave, não pela ordem dos registros.
- Testar a URL pública com título, subtítulo nativo único, ausência da duplicata no corpo e posição do anúncio. Se o título/subtítulo sumirem, restaurar imediatamente conteúdo e meta anteriores, validar o rollback público e não repetir a mutação antes de resolver o bloqueio. Preservar wrappers, regras de anúncio, CTAs e demais sites.

## Seletores confiáveis no QA das páginas públicas

- No disclaimer, o V2 usa `.mgs-dq-footer-disclaimer` e `footer a`; o V3 usa `.mgs-dq-disclaimer-box p` e `.mgs-dq-disclaimer-box nav a`. No V3, abra pelo botão e confirme estilo computado, links e fechamento: `footer a` retorna zero por estrutura, não por remoção dos links.
- No V3 estático, o contêiner da imagem é `span.mgs-dq-category-image` e o `<img>` fica aninhado; leia `currentSrc`, `complete` e `naturalWidth/naturalHeight` no `<img>`. O texto da categoria está em `.mgs-dq-category-name`. Não procure uma classe de imagem diretamente no `<img>`, porque isso produz falso negativo apesar de a página estar correta.
- Em artigos com CSS inline, nomes como `cnh-rec-quiz-wrap`, `cnh-rec-logo` e `cnh-rec-headline` aparecem primeiro dentro do `<style>`. Ao validar a ordem visual, ancore no `<section class="cnh-rec-quiz-wrap">` renderizado ou consulte o DOM; nunca use a primeira ocorrência textual do nome da classe no HTML inteiro.
- Um falso negativo do validador não autoriza alterar produção novamente. Inspecione o DOM real, corrija o seletor e repita a leitura antes de concluir que existe regressão.
- Quando o logo SHEIN parecer maior apesar dos limites existentes, compare a largura renderizada e o `max-width` computado com a referência, em desktop e mobile, e leia todas as regras CSS que realmente correspondem ao `<img>`. Um refinamento posterior `.cnh-article-wrapper img { max-width: 100%; }` pode vencer `.cnh-rec-logo img` por mesma especificidade e ordem. Para um ajuste restrito ao REC autorizado, prefira qualificar as duas regras existentes como `.cnh-article-wrapper .cnh-rec-logo img`, preservando os limites medidos na referência e sem alterar CSS global, arquivo da imagem, copy ou CTAs. Valide a URL limpa, geometria, carregamento e screenshot após o preloader.
- Ao comparar RECs, abra referência e alvo no mesmo viewport mobile e confronte H1/subtítulo, `.cnh-rec-headline`, `.cnh-rec-question`, rótulos/ícones/URLs dos CTAs, avaliação, logo, selo, ordem dos blocos e títulos/CTAs do restante do artigo. Leia o DOM renderizado e inspecione screenshots: classes CSS e estrutura iguais não comprovam paridade de copy, e uma réplica do quiz V3 não comprova paridade do REC.
- Antes de capturar screenshots, aguarde o preloader desaparecer e confirme que o conteúdo está visível, não apenas presente no DOM; `document.readyState=complete` e `wait_for_load()` podem anteceder a remoção do overlay. Guarde uma captura distinta por domínio para não comparar arquivos sobrescritos. Se a captura mostrar somente o logo do preloader, aguarde e recapture antes de concluir que faltam componentes.
- Recorte e ausência de impressão publicitária não provam ausência de componente; diferencie slot configurado, iframe carregado e anúncio efetivamente exibido. Não altere monetização por diferença isolada de impressão. Relate diferenças confirmadas separadamente da causa histórica ainda não apurada; uma versão pública divergente, sozinha, não identifica autor, data da alteração nem cache como causa.
- Se a URL com parâmetros mostrar a copy nova e a URL limpa parecer antiga, compare a URL limpa por HTTP independente e pelo navegador com cache desabilitado antes de purgar produção. Cache local do navegador pode simular cache público obsoleto.
- Ao duplicar o modelo V2 para outro gestor, a prévia nativa deve alterar apenas o identificador público `data-manager` e o marcador de hash, além dos campos internos da nova configuração; não mascare outros deltas. Se o corpo recebido no Chromium divergir do `index.html` e do GET limpo, compare os bytes também com a LP-base no mesmo navegador. Ignore apenas a linha exata de um beacon de borda preexistente comprovado nas duas páginas, exigindo paridade integral no restante; não altere produção/CDN nem registre tokens ou HTML bruto no diagnóstico.

## Duplicação literal com slug fora do padrão nativo

- Para um pedido do Rodolfo ao Zeus que exige um sufixo literal fora do padrão nativo, não converta para a convenção numerada do Ares nem publique um HTML órfão. Confirme no código **live** a validação da rota física e a do salvamento no painel: são gates distintos. Se for necessário adaptar, delimite à instalação, slug, país, modelo, gestor e novo ID exatos; mantenha as demais rotas rejeitadas como antes. Faça prévia com o renderizador nativo antes de alterar o plugin; para cópia literal, aceite somente a diferença do hash de configuração no HTML. Verifique em processo separado que todas as configurações antigas continuam idênticas e só há uma nova entrada, e teste os CTAs em mobile com a mesma atribuição. Preserve o backup privado da classe e da option e inventarie a exceção para não perdê-la em upgrade.
- Se o WP-CLI retornar o HTML da home em vez de `option get`/`eval`, compare o marker do WP Fastest Cache; `--skip-plugins` não pula `advanced-cache.php`. Use `--url=https://<host>/wp-admin/ --skip-plugins --skip-themes`, valide `get_option('home')` e exija o JSON esperado; não altere cache/configuração de produção para fazer o CLI passar.

## Preservação de configurações existentes em upgrades

O inventário pode estar defasado em relação às landings criadas depois do último rollout. Antes de atualizar o plugin, ler a option live em cada site, registrar contagem/rotas/status e tratar o runtime como fonte de verdade. Fazer backup da option completa, do plugin e de todo o diretório `quiz`; depois do rollout, comparar cada configuração antiga por ID e exigir igualdade integral, permitindo somente o novo item autorizado. Regenerar e validar todas as rotas ativas, não apenas a nova.

## Edição de copy em rotas estáticas e cache

- Em ajuste tipográfico para todos os quizzes SHEIN, enumere o inventário de hosts e as options live, incluindo os domínios dedicados e slugs de variantes; não reutilize a matriz histórica de gestores. Classifique por DOM se há parágrafo ou só link `Disclaimer`. Não acrescente conteúdo nem altere o tamanho do link em um pedido de fonte do parágrafo. Verifique por diff toda a matriz, inclusive as rotas sem parágrafo que devem ficar idênticas; preserve diferenças legítimas de template e versão.
- Quando um ajuste visual valer só para uma landing física, condicione a regra do template compartilhado pelo host canônico do WordPress, país, modelo e slug exatos. Renderize a prévia no WP-CLI com plugins/tema ignorados e compare o HTML antes/depois byte a byte, exceto o delta autorizado; não regenere páginas vizinhas. Mantenha o backup privado: rode o template de staging diretamente no processo `wp eval` quando o usuário do site não puder ler o diretório de backup. Confirme a rota pública sem query, o estilo computado no mobile e uma rota vizinha inalterada.
- Para copy ou disclaimer ausente, teste primeiro a URL exata enviada por Rodolfo, inclusive o host. Vincule-a ao WordPress de origem e leia separadamente a option, o `index.html` físico e a URL pública limpa. O site editorial e o domínio de entrada da mesma operação podem ter instalações e HTML independentes; sucesso em um não prova o outro. Confirme o texto visível no rodapé, não só a presença de um link `Disclaimer`. Se o arquivo daquele host já não contém o texto, corrija a publicação autorizada antes de considerar cache: purga não cria conteúdo ausente.
- Para acrescentar o aviso somente a quizzes sem parágrafo, fixe a lista por instalação, país, modelo, slug e ID. Reaproveite `$disclaimer_text` do próprio template (idioma, publisher do REC e customização por quiz), sem deduzir a marca pelo domínio de entrada. Prove que remover o novo parágrafo da prévia PHP e do HTML publicado devolve o conteúdo anterior; a posição exata da indentação não deve confundir a checagem da prévia. Valide a matriz não alvo por hash e o aviso visível com os links legais preservados no celular.
- O WP Fastest Cache pode interceptar `/quiz/.../` e servir `wp-content/cache/all/quiz/.../index.html` antigo, enquanto `/quiz/.../index.html` já mostra o arquivo novo. Compare as duas URLs, localize a cópia obsoleta e mova somente o diretório de cache afetado para dentro do backup reversível; não apague para contornar o Critical Subset. Valide novamente a URL pública sem `index.html`.
- Backup JSON criado com `sudo tee` fica root-owned. Antes de usá-lo em rollback via `sudo -u runcloud wp eval`, faça `chown` para o owner, mantenha `chmod 600` e exercite decode/readback; um rollback que suprime erro de permissão pode restaurar os arquivos e deixar a option divergente.
- No V3, `question` pode permanecer armazenada e aparecer no metadado sem estar visível; preserve-a em uma troca somente de título. Quando a remoção da própria pergunta for explícita, limpe o campo da configuração e verifique o parágrafo e o `meta description`: se ambos reutilizarem a pergunta, não renderize elementos vazios na variante. Confira também a distância entre título e CTA no mobile, sem alterar o CSS compartilhado para corrigir uma variante.

## Imagens de categorias no V3

- Quando a imagem recebida já vier como card vertical com o rótulo embutido, recorte somente a área visual em quadrado antes de importar; o plugin já renderiza o rótulo e manter o rodapé original cria texto duplicado.
- Para cards pequenos, exporte derivados em WebP `400×400`, removendo metadados e usando qualidade visual equivalente a `78–82`. Como alvo operacional, mantenha cada imagem abaixo de 25 KB e as seis abaixo de 100 KiB; compare o peso anterior e posterior por cálculo real e aprove a compressão por inspeção visual.
- Preserve os arquivos originais, os derivados e seus SHA-256 no backup; não sobrescreva nem exclua attachments antigos. Troque apenas as `image_url` das seis categorias e mantenha um rollback da option e do diretório `quiz`.
- `wp media import --title` pode definir o `post_name` a partir do título, e não do nome do arquivo. Capture o ID retornado por `--porcelain` ou resolva o attachment pela URL exata com `attachment_url_to_postid()`; não dependa de `get_page_by_path()` com o filename presumido.
- Plugins de otimização de mídia podem regravar o arquivo durante o import e alterar o SHA-256. Registre separadamente o hash da fonte preservada e o hash do arquivo público; aceite a produção somente após validar MIME, dimensões, limite de bytes, URL pública, carregamento real e QA visual.
- Se o backup/staging for criado com `sudo`, entregue ownership do diretório-pai ao usuário do webapp antes do import. Ownership correto somente no arquivo não basta quando o processo não consegue atravessar o diretório.
- No readback final, valide as seis labels na ordem, seis `currentSrc` exatos, `naturalWidth`/`naturalHeight`, imagens completas, ausência de rótulos antigos, zero overflow mobile e um clique real com tracking preservado.

## Estado validado

- Para o conjunto completo e atual de sites/modelos/gestores, consultar `context/acquisition.md` e depois ler a option live por site; esta seção contém exemplos, não um inventário exclusivo. GrowPowerHub e EscalatePower operam V2/V3 G001–G006 em inglês com `mgs-direct-quiz` v1.2.1 e REC `/rec-us-app-shein-circle-of-style/` do próprio domínio, sem V1. Yolokfx possui V2/V3 G001–G006 ativas; V1 está configurada para seis gestores, mas G004 permanece inativa.
- Plugin canônico mais recente: `mgs-direct-quiz` v1.2.1, com idioma público explícito `en/es`, manifesto de 15 arquivos e frontend entregue por `index.html` físico gerado pelo painel. Mavroa opera v1.2.1; Yolokfx e Vizioid permanecem em v1.2.0 sem alteração neste rollout.
- Interface administrativa em cards, com Biblioteca de Mídia para logo e categorias, idioma público e modelos exibidos como V1/V2/V3.
- Yolokfx G002 V2: `https://yolokfx.com/quiz/us/sh2-g002/`.
- Yolokfx G002 V1: `https://yolokfx.com/quiz/us/sh1-g002/`.
- Vizioid G002 V2: `https://vizioid.com/quiz/us/sh2-g002/`, nome interno `SHEIN US — G002 — V2`.
- Vizioid G002 V1: `https://vizioid.com/quiz/us/sh1-g002/`, nome interno `SHEIN US — G002 — V1`.
- Vizioid e Yolokfx possuem V3 ativa para `G001`–`G006`, nas rotas `/quiz/us/sh3-g001/` até `/quiz/us/sh3-g006/`.
- Mavroa opera em espanhol com V1/V2 G002 (`/quiz/us/sh1-g002/` e `/quiz/us/sh2-g002/`) e V3 G001–G006 (`/quiz/us/sh3-g001/` a `/quiz/us/sh3-g006/`). Todos os CTAs usam `https://mavroa.com/rec-us-app-shein-productos-gratis/`.
- As expansões V3 por site foram validadas como idênticas no contrato do modelo; somente identidade de configuração e conteúdo localizado variam.
- O V3 aceita seis imagens configuradas por landing, contador até meia-noite local, CTA principal e disclaimer recolhível. No Yolokfx e nas réplicas GrowPowerHub/EscalatePower, o conjunto atual é Women/Men/Home/Shoes/Electronics/Others com seis WebP 400×400; SVGs são somente o fallback, não prova do asset live.
- Destinos em Yolokfx/Vizioid: `/rec-us-app-shein-circle-of-style/` no próprio domínio. Destino em Mavroa: `/rec-us-app-shein-productos-gratis/`.
- Logo Vizioid para card branco: attachment `62160`, `600×181`, `https://vizioid.com/wp-content/uploads/2026/08/vizioid-logo-dark-600.png`.
- Logo Mavroa para card branco: attachment `62285`, `600×141`, `https://mavroa.com/wp-content/uploads/2026/09/mavroa-logo-dark-600.png`; derivação lossless preserva o símbolo oficial e usa wordmark escuro.
