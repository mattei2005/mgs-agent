---
name: content-editorial-image-workflows
description: "Use when an article needs editorial images. Generate, QA, and integrate media."
version: 1.0.1
author: MGS Digital Corp
license: Proprietary
metadata:
  hermes:
    tags: [wordpress, images, editorial, mgs]
    related_skills: [content-site-vertical-operations, content-publish-wordpress]
---

# content-editorial-image-workflows

## When to Use

Use esta skill quando a tarefa envolver imagem editorial de artigo, especialmente:

- featured image de REC, P1, AD ou artigo SEO;
- imagem contextual de carro/finanças/cartão/produto para WordPress;
- aplicação de logo/site branding em imagem editorial;
- comparação/validação de imagem gerada por IA antes de publicar;
- reparo de composição, artefatos, legibilidade ou identidade visual.

Não use esta skill para criativos de anúncio, variações de campanha, vídeo, Canva/Drive criativo ou handoff de mídia — isso pertence ao Ares/Creative Operations.

## Princípio operacional

Imagem editorial deve vender o clique sem parecer peça de anúncio mal acabada. O produto/tema precisa ser protagonista, mas o branding do site deve funcionar como assinatura visual discreta, não como banner.

Sempre preservar:

1. realismo;
2. clareza do assunto;
3. composição editorial;
4. ausência de artefatos visíveis;
5. identidade correta do site/produto;
6. validação visual antes de declarar pronto.

## Workflow para featured image com logo do site

Use este fluxo somente quando o contrato do produto permitir branding e pedir o logo oficial. Não o aplique à fotografia SEO sem texto.

1. **Não pedir ao modelo para desenhar o logo final.**
   - Modelos de imagem costumam deformar texto, logotipo e símbolo.
   - Gere a cena sem texto, sem marcas e sem overlay.

2. **Promptar a cena com área limpa para branding posterior.**
   - Exigir 16:9, fotografia ultra-realista/editorial.
   - Definir protagonista e contexto.
   - Pedir fundo com bokeh/profundidade.
   - Bloquear texto, placas legíveis, selos, botões e logos.
   - Pedir canto inferior direito visualmente limpo quando o branding for aplicado ali.

3. **Aplicar o logo oficial depois, deterministicamente.**
   - Usar o ativo oficial do site.
   - Criar painel pequeno no canto, preferencialmente branco/translúcido, com cantos arredondados.
   - Adicionar sombra discreta.
   - Manter o painel pequeno: assinatura premium, não banner.

4. **Validar visualmente antes de publicar ou apresentar como final.**
   - O assunto continua protagonista?
   - O logo está legível e sem deformação?
   - O painel compete com a imagem?
   - Existem artefatos de IA em céu, bandeira, placas, mãos, texto ou fundo?
   - A imagem parece editorial/publicável, não um criativo bruto?

## Pitfalls comuns

- **Logo gerado pela IA:** geralmente sai errado, ilegível ou com identidade alterada. Sobrepor depois é mais seguro.
- **Branding grande demais:** vira banner e reduz qualidade editorial.
- **Bandeiras, placas e textos:** aumentam risco de artefatos. Evite quando não forem essenciais. Se o contrato excluir texto, não aceite letreiro ou pseudo-texto como detalhe de fundo; aplique o gate de inspeção e correção abaixo antes do upload.
- **Extensão diferente do conteúdo:** APIs de imagem podem retornar bytes JPEG mesmo quando o arquivo de saída recebeu `.png`. Rode `file`/`identify`, alinhe extensão e MIME antes do upload, porque o uploader define `Content-Type` pelo nome do arquivo.
- **Alt desatualizado após regeneração:** reveja o texto alternativo contra a foto substituta. Se a pessoa, o equipamento ou o enquadramento mudar, corrija o alt antes do upload e confirme a versão final por readback; não descreva Steam, idioma, instituição, evento real ou profissão como se fossem visualmente comprovados por uma cena ilustrativa.
- **Hash público diferente do arquivo aprovado:** não conclua troca de foto ou regressão de cache só pela diferença binária. Confira o attachment/URL/variante real, dimensões, metadados disponíveis, comparação de pixels e revisão visual lado a lado. Se a cena e a composição estiverem preservadas, registre essa identidade editorial separadamente da identidade binária, que continua não comprovada; não atribua a transformação a um otimizador sem evidência e não repita upload para forçar o hash. A aprovação local pré-upload continua vinculada aos bytes exatos enviados.
- **Metadados de mídia incompletos:** após o upload, grave título e alt text e leia a mídia por ID; valide também a variante `large` usada no corpo e seu `Content-Type` público.
- **ALT e descrição renderizada do anexo:** um write somente de `alt_text` pode mudar `description.rendered`, pois o WordPress gera ali uma imagem de anexo usando o ALT atual mesmo quando `description.raw` permanece vazio. Compare os campos raw de título/legenda/descrição, IDs/URLs/detalhes da mídia e comprove que o único delta no HTML gerado é o ALT solicitado; não classifique essa derivação como alteração editorial da descrição, não reenvie conteúdo do post nem repita o write para satisfazer um assert defeituoso. Preserve pre-read/intenção e reconcilie o alvo antes da retomada.
- **Lazy-load em aba de browser oculta:** antes de classificar uma imagem ou autoria como ausente, confira `document.visibilityState`, traga a aba à frente e role o elemento real para a viewport; aguarde o carregamento com limite e valide `complete`/`naturalWidth` e o texto de autoria. Uma aba oculta pode suspender o lazy-load apesar de o arquivo responder HTTP 200. Não force `src`, eventos `load` ou conteúdo do DOM para fabricar aprovação; preserve separadas a prova de transporte e a de renderização.
- **Estado da imagem lido em clone:** use a cópia do corpo apenas para excluir widgets e extrair texto. Leia `currentSrc`, `complete`, `naturalWidth` e geometria no nó real conectado à página; uma imagem clonada pode estar sem recurso selecionado ou ainda carregando, produzindo falsa reprovação. Preserve o diagnóstico e refaça a observação sem reupload, alteração de `src` ou eventos artificiais.
- **Imagem impactante mas suja:** contraste e golden hour não compensam artefatos grandes ou texto estranho.
- **Comparação sem critério:** avaliar impacto visual e segurança de publicação separadamente.
- **Não confunda tática do prompt com exigência editorial.** Se uma recusa se basear no gesto proposto ou em literalidade técnica, confira o briefing vigente e reabra os arquivos existentes antes de gerar: compare em prancha cega, inspecione o JPEG escolhido em resolução nativa e confronte-o com as seleções vizinhas do lote. Uma situação pertinente basta; não precisa reencenar uma passagem específica. Preserve a recusa anterior e vincule a nova decisão a revisão, caminho, SHA-256, motivo e ALT factual. Não reabra por esse motivo variantes com defeitos independentes, como tipografia, anatomia ou repetição, nem reinicie a rodada de geração.

## QA de lotes e regeneração

1. Monte pranchas de contato com miniaturas suficientemente grandes e uma legenda externa por imagem, ligada a artigo, variante e caminho real. Inspecione um conjunto pequeno por vez; se um detalhe de mão, placa ou logotipo ficar inconclusivo, abra a imagem individual em resolução maior. Na pergunta ao revisor visual, peça primeiro a cena observada sem título ou ALT; depois informe o exemplo concreto do artigo e peça pertinência, defeito, decisão e ALT factual por asset. Identifique as legendas externas como fora do arquivo publicado. Julgue se a situação cotidiana visível contextualiza naturalmente o tema — por exemplo, alguém comparando papéis ou organizando despesas. Não exija que a imagem prove o que consta nos documentos, mostre todos os passos, explique o mecanismo do artigo ou reproduza o gesto proposto. Reprove se o vínculo com o tema depender inteiramente do prompt, do ALT ou de inferir um detalhe invisível. Reabra os originais selecionados e compare essas cenas entre artigos antes do manifesto de upload.
- Se o revisor visual confundir a legenda externa da prancha com watermark/texto da foto mesmo após instrução explícita, não regenere o asset com base nessa leitura. Produza uma prancha de QA sem legendas e um mapa separado de posições → local_id/caminho/hash, reabra a versão limpa e registre a decisão que supersede a falsa reprovação. Preserve a prancha legendada para o responsável; só defeito confirmado dentro da foto justifica regeneração.
- Em geração concorrente, mantenha os overrides de prompt em arquivo separado e importe o gerador aprovado sem regravar artigos ou helpers. Antes de gerar, consulte um ledger por artigo com revisão, gesto pretendido, motivo de cada reprovação e requisições consumidas. Trabalhe em rodadas delimitadas a até três requisições, ou ao limite menor do pedido; trocar executor, pasta ou variante não zera o orçamento da rodada. Persista cada asset e congele as variantes rejeitadas. Se o mesmo defeito de pertinência reaparecer, não abra outra rodada com a mesma ação em outro cenário: releia o artigo e selecione outro momento que possa ser mostrado sem interface, documento legível ou inferência de resultado. Compare as cenas anteriores e a nova antes de aprovar; se não houver uma ação alternativa reconhecível, mantenha o bloqueio em vez de acumular gerações. Se Pillow faltar no Python padrão, descubra e teste um ambiente já existente antes de propor instalação de runtime.
   - Se o gerador aprovado repetir requisições internamente e restar só uma na rodada, conte a tentativa antes do envio em um recibo local, use a trava já existente da rodada e bloqueie o retry no limite do transporte, sem alterar o helper compartilhado. Registre o gasto mesmo se não houver arquivo: o ledger de JPEGs bem-sucedidos sozinho não prova saldo. Relacione o recibo novo ao ledger anterior, sem tratá-lo como nova rodada.
- Ao retomar uma correção, confronte o ledger de sucessos com intenções, erros e o handoff da fase exata: um JPEG anterior de triagem não é uma chamada da rodada corretiva, e uma chamada sem JPEG continua consumindo saldo. Se restar uma única chamada, imponha o limite na fronteira do POST do helper autorizado (inclusive sem retry ou redirect automático), grave o recibo da tentativa antes do transporte e registre o desfecho separadamente. Uma nova pasta não altera o saldo.
2. Registre aprovação ou bloqueio por asset, não apenas uma aprovação geral da prancha. Em trabalho delegado, faça a revisão final do responsável antes de montar o manifesto de upload; aprovação do subagente não substitui esse gate. Abra o original quando a prancha suscitar dúvida. Separe os aprovados de uma variante bloqueada, mantenha o manifesto anterior imutável e gere um manifesto complementar apenas para a correção aprovada; confira caminho, SHA-256 e variante exatos para não enviar a versão rejeitada. Regere somente os reprovados.
- Em correção final de um subconjunto fechado, confirme que a nova família de variante ainda não existe antes da primeira geração. Preserve cada tentativa rejeitada com nome próprio e selecione retries por caminho + hash exatos num registro complementar; não sobrescreva o asset para manter um nome uniforme. Gere as pranchas finais a partir da seleção efetiva, não do primeiro checkpoint, e verifique que elas não incluem tentativas já rejeitadas. Separe aprovação técnica de pertinência contextual: livro sem título, aparelho de costas ou conversa em balcão não provam assunto financeiro; se essa relação continuar fraca, registre a limitação e exija decisão explícita do responsável, sem adicionar interfaces ou documentos fictícios.
3. Corrija a composição que favoreceu o defeito, não apenas repita o mesmo prompt: retire pessoas de um still life de equipamentos quando houver membros extras, use fundo liso quando surgir letreiro e enquadre veículos de perfil quando aparecerem emblemas frontais. Quando pessoas forem essenciais, atribua uma ação e um objeto a cada mão e deixe os antebraços rastreáveis no enquadramento; em recorte nativo, siga mão → antebraço → pessoa antes de aprovar. Reprove uma pega extra ou sem pessoa visualmente plausível: a sobreposição dos objetos pode esconder um membro impossível na prancha, e o ALT não corrige anatomia. Em fotografia sintética que deva evitar interfaces fabricadas, reprove também blocos, campos e linhas que simulem uma tela de consulta, mesmo sem palavras legíveis; desfoque não transforma pseudo-interface em evidência legítima. Recompose com a traseira do aparelho ou monitor integralmente voltada à câmera. Se linhas simuladas reaparecerem em papéis de apoio, retire essas folhas e use apenas o objeto indispensável à ação com a face visível em branco; pedir de novo que o modelo apague letras tende a manter a estrutura que as sugere. Essa regra não proíbe screenshots nativos de origem verificada. Preserve a pertinência ao artigo; uma cena limpa mas intercambiável com qualquer assunto não basta.
4. Inspecione novamente cada substituta antes do upload. Quando o briefing exigir foto sem marcas/textos, reprove também logotipos incidentais reconhecíveis em tampas de notebooks, calculadoras, grades e traseiras de veículos ou fachadas, além de placas e letreiros legíveis; uma cena bonita ou anatomicamente correta não dispensa esse gate. Não trate `sem marcas` no prompt como prova visual nem amplie a proibição a branding oficial expressamente solicitado. Se a prancha ou a vista inteira sugerir marcas em papel, mostrador ou tela, reabra o arquivo exato e dê zoom na região em pixels originais. Distinga vinco e sombra de linhas tipográficas simuladas. Sob regra sem texto, não dê passe só porque as letras não são legíveis; se o recorte continuar ambíguo, mantenha a variante sem liberação e recomponha com a face problemática realmente oculta.
   - Se o único defeito estiver na borda (por exemplo, um letreiro incidental), teste um recorte em pixels originais antes de regenerar. Use-o somente se remover todo o defeito, mantiver proporção e resolução úteis e preservar sujeitos, gestos e objetos que tornam a pauta reconhecível. Grave a derivada em novo arquivo (por exemplo, com `Pillow.Image.crop`), registre coordenadas e hashes do original e da derivada e reabra o arquivo exportado para aprovar seus bytes exatos. Se o corte prejudicar a cena ou deixar tipografia residual, recomponha em vez de disfarçar com desfoque. Não envie o original reprovado.
   - Quando houver autorização expressa para um teste local de profundidade de campo em um detalhe incidental do fundo, não trate o teste como exceção ao gate de pseudo-interface. Exclua o primeiro plano das amostras do desfoque para evitar vazamento de cor; reabra o JPEG exato em visão cega e depois em recortes nativos. Reprove se a limpeza eliminar a pista ambiental que distingue a ação do artigo de uma leitura genérica; mantenha a derivada apenas como evidência e não tente restaurar essa pista no ALT.
5. Redija ou ajuste o alt text a partir da imagem final observada, no idioma do artigo, e não do prompt original. Uma regeneração pode retirar a pessoa, o laptop ou outro objeto; manter o alt anterior descreve algo que já não existe. Não afirme jogo, plataforma, instituição, profissão ou evento específico quando a foto mostra apenas uma cena conceitual genérica; não gere interface falsa para suprir essa ausência.
6. Após um ajuste exclusivamente textual, reaproveite a aprovação visual só após comprovar que a intenção, o conceito, a posição, o ALT e os bytes da imagem continuam válidos. Vincule o mesmo arquivo/hash e, se já existir, attachment à nova revisão em um registro complementar que preserve a aprovação anterior. Para infográficos, confira de novo os dados e ressalvas do texto de origem. Esse vínculo não transfere aprovação editorial ou Yoast da revisão anterior e evita regeneração ou upload desnecessários.

## Pertinência e diversidade entre artigos do lote

Conforme revisão de Raquel `discord:1560295338257023118#1562273124030873610`, compare as imagens finais lado a lado com os temas antes de liberar o lote. Além das pranchas por portal, reúna os clusters repetidos entre portais financeiros — por exemplo, conversas através de balcão e díades sentadas — numa prancha transversal das variantes realmente selecionadas. A aprovação técnica individual não comprova diversidade: preserve o representante mais pertinente e substitua apenas os duplicados por outra ação/enquadramento, reabrindo cada substituta. Registrar só mudança de pessoa, parede ou mobiliário não atende a este gate. Cada imagem deve ajudar a comunicar a intenção específica do artigo. Planeje conceito, composição, enquadramento, elementos, ambiente e ação próprios; não aceite a mesma composição apenas com outra pessoa, carro, ângulo ou cenário. Registre o motivo de preservar ou substituir cada asset. Não troque imagem correta para gerar diferença artificial. Faça QA visual das substitutas e confirme no resultado público a imagem interna e destacada efetivamente renderizadas.

### Gate de especificidade reforçado pela revisão humana

Fonte: Raquel, `discord:1560295338257023118#1562828122762649781`.

- Defina o conceito pela intenção do artigo, não por um inventário recorrente de objetos. Franquia de seguro pede contexto de sinistro/análise de cobertura; combustível pede abastecimento/consumo; manutenção pede situação de oficina. Repetir compactos cinzas/prateados, chaves, papéis, envelopes e mesas com pequenas variações não comprova diversidade.
- Para jogos identificados, exija leitura visual do universo digital pertinente: maquete de prédios, peças de madeira/tabuleiro e cabana realista não substituem imagens adequadas de Roblox, Brawl Stars e Minecraft. Não fabrique screenshot, interface ou identidade do jogo; use fonte legítima e verificável ou cena editorial humanizada que mostre o contexto real sem afirmar que tela genérica comprova o jogo.
- Prefira pessoas em ação e situações naturais quando compatíveis com o tema, sem impor presença humana artificial em todas as imagens. Varie ação, ambiente, perspectiva, enquadramento, elementos e composição; evite metáforas abstratas e cenas intercambiáveis.
- Compare diversidade ENTRE artigos; neste lote SEO preserve a destacada igual à primeira imagem interna do próprio artigo e a posição aprovada. Substitua só assets realmente inadequados e reinspecione cada final antes do upload.
- Não aprove uma foto financeira só porque passou a ter pessoas: casal com notebook, atendimento e papéis podem continuar intercambiáveis. Avalie a substituta contra a intenção do artigo e contra as variantes aceitas do lote, inclusive de outra categoria. Reprove uma cena que sugira um recorte ausente no texto — por exemplo, um carro como protagonista em crédito pessoal geral — ou que apenas leve a repetição para outro grupo. Redefina ação e ambiente em vez de tentar salvar o conceito com ALT ou objetos recorrentes.

### Padrão obrigatório de imagem para SEO

Aplique a todas as produções e lotes SEO, inclusive a imagens anteriormente aprovadas quando a gestora pedir revisão retroativa. Não estenda a outros produtos por inferência.

1. Leia o artigo inteiro e vincule a direção visual à revisão exata. Priorize fotografia editorial de uma situação cotidiana que contextualize o assunto de modo natural, mesmo que não reproduza um exemplo nem explique detalhes técnicos. Na leitura cega, descreva a ação e o ambiente; depois confirme por que esse contexto combina com a pauta e não é tema alheio ou composição repetida. Reprove cena sem vínculo contextual observável; não exija que a foto mostre uma taxa, uma rubrica, um resultado ou o gesto preciso do prompt. Não crie documentos ou telas fictícias para preencher a lacuna. Para reavaliar uma recusa baseada em literalidade, siga a revisão dos arquivos existentes em **Pitfalls comuns**, sem afrouxar os demais critérios.
2. Exija fotografia horizontal, natural e de alto realismo, contextualizada no país/mercado e humanizada quando pertinente. Varie personagens, ambientes, objetos, perspectivas, enquadramentos e composições. Compare as variantes lado a lado em todo o lote e reabra os originais para decidir detalhes; reprove imagem genérica, repetitiva, artificial ou com artefatos evidentes de IA.
3. Não use títulos, frases, legendas, números ou elementos tipográficos inseridos, infográficos, painéis ou pseudo-screens. Confira no arquivo final a ausência de texto visível, marcas incidentais e tipografia simulada; reformule a cena em vez de desfocar ou apagar o sentido de uma apresentação fabricada. A exceção de diagrama da seção seguinte não se aplica a SEO.
4. Escreva ALT factual e descritivo no idioma do artigo, a partir da cena realmente observada, não do prompt. Preserve o mesmo attachment como destacada e primeira imagem interna quando o briefing exigir. Guarde `local_id`, revisão, caminho, hash, motivo da decisão, evidência visual e ALT.
5. Em revisão retroativa explicitamente solicitada, inventarie todas as imagens, inclusive as públicas. Preserve as aderentes e substitua somente as reprovadas. Em artigo publicado, mantenha ID, slug, texto, fontes, data de publicação e termos; troque só o bloco de imagem e a destacada. Valide cada superfície pela sequência abaixo. Quando o save atualizar a data técnica de modificação, confira a coerência com o `lastmod`; não a confunda com a data original de publicação nem a regrave para obter igualdade artificial. Se a alteração mudar a revisão relevante do artigo, recalcule e comprove a nota Yoast, sem recriar o post ou limpar cache globalmente.

- Em pautas financeiras abstratas, peça primeiro uma leitura cega do original e depois contraste o original, as recusas e a seleção numa prancha sem legendas. Registre a situação reconhecível que contextualiza o tema e, separadamente, o que a foto não comprova. Uma cena natural de planejamento familiar pode contextualizar decisões sobre dívidas sem distinguir juros de principal. Não descarte uma boa fotografia por faltar essa distinção nem use o ALT para inventá-la. Se a relação com o assunto continuar inexistente ou o conjunto ficar repetitivo, busque outra situação editorial. Reabra livros, papéis e roupas antes de dar passe: o título original fornecido ao gerador como contexto pode aparecer como texto legível mesmo num prompt que o proíbe. Se o helper aprovado concatena o `title` ao prompt, passe um descritor neutro da cena só na cópia em memória; preserve o título editorial literal, o caminho e o hash da revisão na intenção e no recibo. Isso reduz vazamento de manchete sem alterar o artigo nem o gerador compartilhado; ainda inspecione o arquivo final.

- Para conferência de uma unidade veicular com telefone, primeiro peça uma leitura cega da cena; depois confira em recortes nativos a direção do gesto, o olhar de quem consulta o aparelho, a geometria do carro e eventuais marcas. Aceite quando o gesto e os olhares vincularem claramente a consulta àquele carro, mesmo com a tela oculta e sem um toque demonstrável. Segurar o telefone sem olhá-lo ou indicar uma região sem conexão com a consulta continua genérico. Não use o ALT para converter uma indicação da traseira em conferência de placa, laudo ou resultado. Se o vidro introduzir marcas semelhantes a carimbo, retire-o da composição: baixar o vidro não elimina a moldura nem eventuais marcas nos outros painéis.

- Quando a pauta exigir que duas pessoas confrontem fontes distintas, exigir um vínculo visível entre as ações: apresentar uma fonte ao interlocutor, direcionar o olhar à fonte que a outra pessoa segura ou indicar o objeto que o outro examina. Corpos voltados um ao outro e objetos próximos não bastam; se o corte esconder os olhos, a conferência precisa se sustentar por outro gesto observável. Tela oculta e pasta neutra continuam suficientes como objetos, sem inventar conteúdo nem alegar que a foto comprova o resultado.

- Se o corpo também oferecer o momento de separar registros antes de explicar um veículo a outra pessoa, trate-o como ação diferente da consulta a duas fontes: enquadre um par apontando e posicionando dois envelopes opacos, fechados e separados na mesma superfície junto a um só carro, sem telefone. Na leitura cega, verifique se os gestos convergem para o mesmo envelope e se a faixa livre entre eles torna a organização legível. Antes de reprovar uma suposta abertura, confira em recorte nativo se o contorno escuro é sombra de papel sobreposto ou se há aba levantada, cavidade ou conteúdo à mostra. Descreva a pega e a posição no ALT; uma foto imóvel não prova se a pessoa abaixa ou levanta o envelope, nem mostra o conteúdo ou o status do veículo.

- Para fotografar a comparação entre duas variantes com nomes quase iguais sem fabricar fichas, mostre dois conjuntos de folhas do mesmo formato, lado a lado, com as faces visíveis em branco e abas lisas diferentes. Um dedo que referencia a aba de um conjunto enquanto a outra mão levanta a primeira folha do outro torna a conferência mais clara do que mera organização. Confirme no zoom o que foi levantado e descreva só o gesto no ALT, sem alegar identificação do produto ou decisão concluída. No lote, distinga a comparação de pares equivalentes da consulta a uma folha avulsa e um livro aberto.

- Quando duas pautas próximas exigirem decisões diferentes, torne visível o gesto que as separa, não o dado: duas folhas apresentadas lado a lado diante de um só carro ilustram comparação de ofertas; uma folha em conferência e a versão anterior fechada, com dois carros em planos diferentes, ilustram a revisão quando muda a unidade. Aprove a pertinência sem fingir que papéis neutros provam a oferta, o estado cadastral ou a decisão. Na prancha final, compare esses pares usando apenas a variante selecionada; reabra o original nas áreas onde aparecerem números, texto simulado, reflexo que pareça interface ou anatomia inconclusiva.

- Para ilustrar uma pausa antes de usar um carro, mantenha a chave visível e retida junto ao corpo de quem está ao alcance da porta fechada, com um gesto de espera dirigido ao interlocutor. A ligação entre gesto, chave e porta dá contexto sem encenar entrega, oferta, exame de peça ou proibição. Na leitura cega, teste se a pausa é plausível sem título e, no ALT, descreva o gesto, não o motivo nem a situação cadastral.

### Direção visual para outros produtos editoriais

Fora de SEO, use a seguinte direção somente quando o contrato do produto permitir. Comunique especificidade pela cena, ação e enquadramento; infográficos úteis não são proibidos por esta seção, mas não amplie essa possibilidade para SEO.

- Priorize imagens realistas, humanizadas e contextualizadas, com pessoas, ambientes, ações e situações cotidianas quando pertinentes. Prefira não utilizar textos: o assunto deve ser comunicado visualmente, sem criar falsa interface ou evidência documental.
- Compare o conjunto por portal, especialmente financeiro: tabelas, gráficos, números, textos e painéis técnicos não devem predominar. Mescle fotografias, composições criativas e infográficos; use gráficos/tabelas somente se agregarem valor demonstrável, sem impor quota artificial.
- Preserve imagens corretas e diversas; substitua somente as excessivamente técnicas, inadequadas ou repetitivas. Registre decisão e motivo por artigo, comparando cenários, objetos, enquadramentos e conceitos entre todos os assets. Avalie a composição inteira: uma miniatura humana subordinada a um grande painel continua sendo uma peça predominantemente técnica. Não reprove automaticamente screenshots ou interfaces nativas pertinentes de jogos/aplicativos como se fossem painéis editoriais; confirme origem, contexto e ausência de interface fabricada.
- Mantenha a imagem destacada igual à primeira imagem do artigo, com ALT factual no idioma e validação real pública/OG após a troca. Cache social antigo é pendência técnica separada; não equivale a upload falho nem autoriza purge global.
- Quando uma cena natural não explicar uma comparação, fluxo ou faixa que seja central à pauta, prefira um diagrama editorial simples a uma metáfora fotográfica genérica. Use somente relações e dados já sustentados no corpo; monte rótulos, setas e escalas deterministicamente (por exemplo com Pillow ou SVG), recalcule valores em código e identifique no próprio visual todo cenário hipotético. Abra o render final e confira legibilidade em miniatura, cortes, unidades, proporções, direção de leitura e ALT factual no idioma do artigo. Preserve essa solução como exceção útil, não como estilo padrão para a categoria.

## Sequência para substituir imagens de textos aprovados

1. Congele o manifesto dos posts existentes e leia a mídia atual; compare destacada e primeira imagem por ID, incluindo as variantes realmente enumeradas no attachment.
2. Inspecione o conjunto antes de gerar. Registre por artigo cena observada, preservar/trocar e motivo concreto; planeje cenas novas somente para o subconjunto que precisa de troca. Reutilize uma foto-base sem painel apenas se o arquivo original tiver resolução suficiente e passar no QA; não amplie automaticamente um recorte de miniatura.
3. Gere ou prepare somente as substitutas justificadas. Separe plano de cena, arquivo gerado e aprovação visual; nenhum desses estados comprova upload ou aplicação no WordPress. Redija o ALT da imagem final observada, não do prompt.
4. Antes do primeiro upload, confira se a rota autorizada consegue concluir a troca sem efeitos amplos. Inspecione em leitura os hooks reais de criação de attachment, atualização de título/ALT e salvamento do post publicado: plugins de cache e assets podem agir até em `publish→publish` ou ao editar só mídia. Não envie um anexo para descobrir esse efeito nem presuma que uma opção rotulada “por post” isola a execução. Se a rota passar, faça novo `GET` com `context=edit`, preserve o baseline e altere somente o bloco de imagem identificado e `featured_media`; compare byte a byte todo o raw restante para proteger texto, fontes, links, CTAs e posição. Pare se o bloco estiver ambíguo ou houver edição concorrente, em vez de usar regex amplo.
   - Separe callbacks de geração de assets e limpeza de cache dos callbacks de telemetria que rodam no mesmo save. Inspecione a implementação instalada e o valor atual das opções antes do upload: o tracker incremental do Spectra pode avançar `uagb_block_usage_data.last_updated` mesmo quando a primeira imagem é o único delta e a contagem de blocos não muda. Se o escopo admitir esse derivado nativo, exija mapa fresco, mesma contagem por chave, previsão e readback de exatamente essa chave, e preserve configuração, privacidade e eventos; não silencie a telemetria nem grave o timestamp manualmente. Se não admitir, pare antes do upload. Confira também se a rota REST ou `$fire_after_hooks=false` mantém o mesmo `save_post`.
   - No save `publish→publish`, rastreie também `publish_post → _publish_post_hook → do_pings → do_all_pings → generic_ping`. `ping_status=closed` e pingbacks padrão desativados não impedem a notificação externa quando `generic_ping` está registrado e `ping_sites` contém um destino. Prove os callbacks e valores efetivos em leitura, não dispare o evento para testá-lo, e pare antes do upload se não houver rota autorizada que contenha esse efeito: rollback de SQL/arquivos não reverte um ping já entregue.
   - Ao reutilizar guardas locais de outro canário, compare também o que o recibo **permitiu**. Uma proteção `pre_http_request` no save não protege a futura requisição do WP-Cron; se o canário anterior gravou `do_pings`, ele não certifica contenção de ping, mesmo se a fila já estiver vazia no readback. Um guard de agendamento por si só também não comprova preservação: `_publish_post_hook` pode gravar `_encloseme` antes de programar o evento. Prove o marcador, a fila e o despacho separadamente, sem dispará-los; guarde a QA pública independente se o write não passar.
   - No save nativo, inspecione o fan-out do Yoast até o armazenamento: um watcher pode atualizar `lastmod` e `updated_at` de home, autor e termos, mesmo preservando o conteúdo. Não suponha que uma mudança de imagem seja só uma escrita de indexable. Quando a autoridade admitir isolamento por requisição, confira se o filtro nativo de persistência permite proteger apenas a projeção regenerável de cada objeto não autorizado, por ID/tipo e caminho de chamada, sem desligar o watcher, alterar opções ou interferir na derivação desejada. Compare todas as linhas protegidas e restaure os filtros em `finally`; se não houver contenção certificada, pare antes do upload.
   - Não use `$id` ou `$post` globais para guardar o novo attachment em PHP executado pela CLI: o Yoast pode renderizar conteúdo com `setup_postdata()` durante o save e sobrescrever o global; sem post principal, `wp_reset_postdata()` não o recompõe. Use variáveis locais com nomes exclusivos e confira raw, destacada e datas separadamente.
5. Após aplicar, releia mídia e post exatos e confira arquivo original, variante interna, ALT, destacada e corpo público. No navegador, registre `currentSrc`, classe/ID do attachment, `complete` e `naturalWidth > 0`; confira a variante entre as URLs enumeradas pela mídia. Não exija que `naturalWidth` seja igual à largura do original ou do atributo HTML: `srcset` e otimização responsiva podem entregar outra resolução legítima. Preserve IDs/URLs dos artigos; não substitua o artigo inteiro por um fragmento sem os demais blocos.
6. Se uma transação reverter o vínculo editorial, reconcilie post, attachment e arquivos separadamente: o JPEG e as variantes podem permanecer em disco. Antes de tentar de novo, confira o mesmo destino, caminho literal, owner, ausência de symlink, hash/MIME/dimensões do original e de cada variante e ausência de attachment ou referência concorrente, inclusive em estados não publicados. Só então registre os arquivos íntegros pela rota nativa já autorizada, com nova intenção ligada à reversão comprovada. Não sobrescreva, duplique upload, exclua mídia nem reenvie um mutador incerto.
7. Valide separadamente a imagem do artigo, o Open Graph, a imagem efetiva do schema e, quando fizerem parte do aceite, a miniatura do card na categoria e a entrada de imagem no sitemap publicado. Amarre a miniatura ao permalink no card real, à variante registrada do anexo e ao `currentSrc` carregado em desktop e celular; a imagem correta no corpo ou na prévia social não comprova essa listagem. Se somente a miniatura estiver antiga, preserve o post e o attachment e siga o diagnóstico de camada da `content-site-vertical-operations`; não faça novo upload nem regrave o artigo. Após o readback, feche só o critério de mídia comprovado, sem encerrar datas, rótulos ou layout pendentes.

## Comparação de alternativas geradas

Ao comparar duas imagens, classifique separadamente:

- impacto/CTR potencial;
- limpeza técnica;
- realismo;
- protagonista e leitura rápida;
- integração do branding;
- riscos de publicação.

Uma imagem pode ganhar em impacto e ainda perder para publicação se tiver artefato grave. Recomende regenerar inspirando-se na composição vencedora quando o conceito é bom, mas o acabamento falha.

## Referências

- `references/car-branded-featured-image-logo-overlay-2026-07-02.md` — lição Eggbev CAR BR: gerar cena limpa e aplicar logo oficial depois, evitando artefatos e logo deformado.
