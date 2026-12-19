# Variação de copy em vídeo existente mantendo o carro/produto

Use quando Ares receber um vídeo base/anexo e o pedido for criar uma variação mantendo o mesmo produto/carro/cenas, trocando apenas a oferta/copy.

## Fluxo validado

1. Importar/baixar o anexo real da thread antes de editar.
2. Gerar contact sheet do vídeo original e analisar visualmente:
   - produto/carro principal;
   - cenas e enquadramentos;
   - textos existentes;
   - áreas seguras para nova copy sem esconder rosto, logo, faróis, volante/painel ou produto.
3. Montar a nova sequência de mensagens em blocos curtos, alinhada à oferta do pedido.
4. Editar por overlay/tarja quando o objetivo for variação rápida de copy mantendo o vídeo original.
5. Gerar contact sheet da variação e validar com visão antes de entregar.
6. Corrigir qualquer divergência de oferta antes do handoff. Exemplo crítico: valor `R$299` não pode aparecer como `R99` ou `R$99`.
7. Sanitizar metadata e entregar apenas o arquivo `.metadata-clean.*`.

## Checklist de validação visual

```text
Item                         Validar
---------------------------  ------------------------------------------------
Oferta                       Todos os valores e claims batem com o pedido.
Idioma                       Português BR quando público for Brasil.
Produto/carro                Continua visível e protagonista.
Texto                        Legível em mobile, alto contraste, sem cortes.
Áreas sensíveis              Não cobre logo, faróis, rosto, volante/painel.
CTA                          Presente e coerente com botão/campanha.
Metadata                     clean=true antes da entrega final.
```

## Montagem sobre vídeos reais enviados

Quando o gestor pedir para aplicar ao próprio vídeo a locução, textos, trilha ou estrutura aprovada, preserve a fonte e use só imagens desse arquivo na versão correspondente. Confirme os anexos humanos pelo ID e separe referências de estilo, inclusive Library. Anote in/out nos frames reais; acople fala, corte e re-hook à ação que o take permite mostrar, sem fabricar movimento, trocar SKU ou exigir que todos os vídeos mostrem a mesma coisa. Inspecione textos já gravados no vídeo e não sobreponha créditos ou marcas-d’água: prefira cortes com trechos coerentes e mova o texto novo para espaço livre. Confira o MP4 exportado e a simulação da proporção solicitada, não apenas a timeline de edição. Se o uso comercial não tiver evidência, mantenha a edição como prévia de revisão, sem promover ao estoque ou à campanha.

## Transferir o layout para lote misto

Ao aplicar um visual já aceito a novos anexos, congele a cobertura pelos IDs das mensagens e dos anexos; conte anexos e mídias únicas separadamente após verificar RAW por SHA-256. Classifique o que aparece em cada fonte antes de escrever a headline: um serviço, uma capa, um brinquedo e um tablet não representam o mesmo SKU, mesmo se forem enviados juntos. Se oferta/eligibilidade dos novos produtos não estiver comprovada, replique tipografia, cores e movimento em prévia com rótulos descritivos e CTA neutro. Não transfira o claim nem a liberação do lote anterior.

### Montagem em quadro nativo com nova locução

1. **Fixe produto, evidência e status por fonte.** Faça o contact sheet com timestamps antes de escrever. Diferencie o objeto demonstrado do acessório, assinatura, embalagem e itens de cena; abra com o produto da oferta em ação em vez de abrir pela embalagem/acessório. Registre no manifesto os in/out, roteiro, headline, CTA, subtítulo e lacunas comerciais de cada versão. Se o item não puder ser identificado, mantenha apenas base neutra e informe a dúvida específica; não paralise as outras peças. Produto confirmado com SKU ou termos ainda pendentes permite só prévia de revisão no nível confirmado. Não invente geração, bundle, taxa, prazo ou aprovação. `FREE …?` e um CTA de elegibilidade não substituem evidência de gratuidade ou a divulgação de condições materiais.
2. **Preserve a escala da fonte.** Leia dimensões/FPS com `ffprobe`; para montagem nativa, corte os trechos reais com `trim,setpts` e componha overlays no canvas da fonte, sem `scale`/`pad` na trilha base. Quando o produto, a ação ou o rosto ocupar a faixa, mude a altura ou a entrada do overlay, diminua só o gráfico ou escolha outro trecho. Para reduzir destaque de marca, use os timestamps do contact sheet para separar cenas de demonstração física das de catálogo, assinatura ou cartela promocional e escolher os in/out que preservam a ação e o sentido da locução. Diferencie os elementos que podem sair com o take de créditos e avisos que devem continuar legíveis: quando a cartela original não entrar na montagem, transcreva a atribuição e o disclosure verificados em uma linha de alto contraste dentro da área comum, sem criar uma duplicata visível nem sugerir novo endosso. Se não houver tomada adequada, use outra fonte autorizada sem o vínculo em vez de mascarar a identificação. Use inset/fundo derivado somente se o brief permitir esse layout; nunca como fallback para preservar o recorte. Em fotografia, aplique o CTA estático no formato original.
3. **Troque a faixa inteira quando o pedido for de transformação.** Gere e decodifique um canário EN-US no provider de voz aprovado; produza frases curtas por beat e alinhe cada fala com o que aparece no take. Se a frase não couber, reescreva antes de acelerar. Monte num stem independente; mapeie explicitamente apenas `[out]` e o áudio do stem (`-map '[out]' -map <índice_do_stem>:a:0`), nunca o áudio do RAW. No MP4, confira as janelas de fala, compare o PCM decodificado com o stem na mesma taxa/canais e faça decode integral. Hash AAC diferente do RAW, sozinho, não prova ausência de mistura do áudio antigo; comparação com o stem prova a origem da faixa, não naturalidade.
4. **Verifique pixels, duração e atribuição no exportado.** Compare resolução, FPS e frames esperados com `ffprobe`; compare regiões sem overlays com frames do RAW nos timestamps correspondentes, pois resolução igual pode ocultar um inset. Limite as saídas com duração fixa aos frames planejados, pois o loop do CTA pode estender o mux. No mestre e no recorte central `ffmpeg -i <mp4> -vf 'crop=iw:iw*5/4:0:(ih-oh)/2' ...`, inspecione abertura, viradas e CTA. Leia a linha de atribuição no frame exportado em resolução nativa e confira o contraste em tamanho de celular; a miniatura só prova posição, não legibilidade. Se um crédito ficar fora do recorte, use a área comum para a atribuição na montagem ou reponha a transcrição somente na versão recortada, conforme o entregável; não tape o original nem acrescente outra linha quando ele já estiver legível no quadro. Quando os novos cortes só reorganizarem a imagem, preserve a locução aprovada e compare o `streamhash` de áudio com o da prévia anterior; se os cortes mudarem o sentido da fala, revise a sincronização antes de entregar. Se houver pulso, valide também período e âncora no render decodificado. Sanitizar, verificar `clean=true` e separar prévia local, entrega em thread e autorização de uso.

## Entrega de prévias no Discord

Publique anexos somente quando solicitados, com a identidade Ares confirmada e na thread exata. Para um pedido de visualização após uma revisão parcial, use os arquivos da revisão corrente e mencione o subconjunto enviado; não republique o lote inteiro por padrão nem confunda prévia local com anexo recebido. Congele o conjunto dos arquivos sanitizados e use recibos retomáveis por mensagem: nonce estável, ID persistido e readback de autor, canal, anexos e arquivos. Se o SHA-256 do MP4 baixado do CDN divergir, não republique antes de reconciliar. A plataforma pode substituir `moov/udta/meta` por `skip` de mesmo tamanho e zerar o payload. Só aceite esse caso se a comparação estrutural localizar todas as mudanças nessa caixa, os hashes dos streams de vídeo e áudio forem idênticos e o arquivo remoto continuar `clean=true`. Registre hashes local/remoto distintos; rejeite alterações fora da caixa, inclusive em `mdat`. JPEG sem normalização confirmada exige igualdade do arquivo. Essa regra é de revisão no Discord, não flexibiliza QA de arquivo permanente ou estoque.

## Oferta persistente em duas faixas

Quando o gestor pedir destaque contínuo, coloque `FREE + nome do item` em uma faixa principal de alto contraste e um subtítulo de elegibilidade imediatamente abaixo, na mesma âncora horizontal. Compare o nome do item com o escopo da oferta; em prévia, não deixe a imagem sugerir que modelos adicionais ou dois produtos estão incluídos. Evite um terceiro CTA concorrente e não imite controles clicáveis do app. Preserve a ação e os créditos da fonte; se a faixa tocar uma legenda gravada, comprima ou reposicione o conjunto, em vez de apagar a legenda. Confira os textos desde a abertura até o último frame no mestre e no recorte de feed. Se o pedido é só de layout, mantenha os cortes e confira o hash da faixa de áudio antes/depois. Trate a hierarquia como hipótese criativa, não como melhoria de performance comprovada.

## CTA com pulso a partir de vídeo de referência

1. Inspecione o MP4 exportado (não só uma captura). Use `ffprobe` para dimensões/FPS e decodifique quadros consecutivos com `ffmpeg -i <ref.mp4> -an -vf scale=270:-2 -pix_fmt rgb24 -f rawvideo pipe:1`. Delimite a caixa pela cor dominante dentro de uma região plausível. Compare largura e centro ao longo de vários ciclos; procure o período que minimiza o erro entre séries deslocadas. Confira os frames e não deduza o preset do editor. Extraia estilo, não produto, promessas nem locução da referência.
2. Monte título fixo e CTA separado quando a referência usar essa hierarquia; não force duas faixas coladas. Anime caixa e texto como uma única camada, com escala ao redor do mesmo centro, sem imitar controles nativos. Faça um piloto sobre o take real; a aprovação visual valida a direção, não a performance. Após o aceite, reutilize a camada renderizada e a curva no lote. Não reabra o piloto aprovado só para aplicar aos outros.
3. Para revisão apenas visual, recomponha a partir do RAW e dos mesmos in/out do manifesto para não empilhar overlays antigos. Reutilize a faixa original com `-map <entrada_do_mix>:a:0 -c:a copy` e compare origem e exportado com `ffmpeg -v error -i <mp4> -map 0:a:0 -c copy -f streamhash -hash sha256 -`. Confira estabilidade da âncora e amplitude do pulso no render decodificado. Se a cor da caixa também estiver no produto, meça perto das bordas esperadas da caixa, porque medir toda a cor do quadro confunde CTA com a cena.
4. Valide início, máximo/mínimo do pulso, re-hook e último quadro, no 9:16 e no 4:5. Se a miniatura sugerir colisão, amplie o frame nativo e compare os limites do texto com os limites reais do recorte antes de mexer. Diferencie um overlay que esconde a ação de uma mão que já passa na frente do produto na fonte. Ajuste a altura por vídeo quando necessário, sem tapar a ação nem legenda/crédito gravado e sem alterar a animação em outra dimensão.

## Revisão só de locução

Se o gestor aprovar o visual e pedir só a nova voz, preserve roteiro e trilha quando não forem o alvo da revisão. Gere tomadas curtas de voz, valide o stem isolado e sincronize sem acelerar o vídeo. Substitua somente a trilha de áudio com `-map 0:v:0 -c:v copy`; com o MP4 sanitizado, prove a faixa de vídeo idêntica via `ffmpeg -v error -i <arquivo> -map 0:v:0 -an -f hash -hash sha256 -`, confira duração/picos e verifique que o hash da faixa de áudio mudou. Use uma revisão separada, sem sobrescrever a referência. Métricas e ASR não comprovam naturalidade; deixe a avaliação auditiva com o gestor.

Se o alvo da revisão incluir música, compare primeiro a mesma voz com o novo mix, depois uma locução redirecionada com a mesma proposta de trilha. Meça a última atividade do stem contra o início do CTA e o fim do vídeo: silêncio entre frases e ausência de fala no fechamento são problemas diferentes. Faça a trilha recuar sob a voz e acentuar as viradas sem depender de volume mestre. Valide roteiro em mono com banda reduzida, margem de pico após AAC e quadros idênticos. Se o STT local recusar o caminho de arquivo por incompatibilidade do PyAV, decodifique via FFmpeg para PCM mono 16 kHz e passe o buffer ao modelo já instalado; não altere o provider. QA com casos negativos: sem sobreposição do convite com o CTA, com diferença insuficiente de nível entre fala e música e com pico sem margem. Defina limites por peça, não como regra criativa nem como previsão de desempenho.

## Observações práticas

- Para criativos automotivos BR, usar frases curtas em caixa alta funciona bem: `COMPRE SEM ENTRADA`, `PARCELAS A PARTIR DE R$299`, `MESMO COM SCORE BAIXO`, `TOQUE EM SAIBA MAIS`.
- Ao usar `ffmpeg drawtext`, valide o símbolo de moeda no preview/contact sheet. Escaping incorreto pode remover `$` ou dígitos e alterar a oferta.
- Se a edição for apenas overlay/copy, deixe o status como `needs_review`/`precisa_revisao` até aprovação humana; não marque como aprovado. Identifique uma prévia sem selo interno no filename, no manifesto e na entrega. Ao retirar um selo que o Ares adicionou, exporte da composição original com a camada desativada; preserve marcas-d’água, créditos e avisos da fonte. Compare frames da abertura, re-hook e CTA no mestre e no recorte para confirmar que saiu só o selo próprio.
