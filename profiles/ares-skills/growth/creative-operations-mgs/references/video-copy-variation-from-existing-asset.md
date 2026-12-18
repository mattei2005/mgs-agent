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

## Oferta persistente em duas faixas

Quando o gestor pedir destaque contínuo, coloque `FREE + nome do item` em uma faixa principal de alto contraste e um subtítulo de elegibilidade imediatamente abaixo, na mesma âncora horizontal. Compare o nome do item com o escopo da oferta; em prévia, não deixe a imagem sugerir que modelos adicionais ou dois produtos estão incluídos. Evite um terceiro CTA concorrente e não imite controles clicáveis do app. Preserve a ação e os créditos da fonte; se a faixa tocar uma legenda gravada, comprima ou reposicione o conjunto, em vez de apagar a legenda. Confira os textos desde a abertura até o último frame no mestre e no recorte de feed. Se o pedido é só de layout, mantenha os cortes e confira o hash da faixa de áudio antes/depois. Trate a hierarquia como hipótese criativa, não como melhoria de performance comprovada.

## CTA com pulso a partir de vídeo de referência

Quando o gestor enviar um MP4 como referência de visual e movimento, inspecione o render e separe título, posição, cor, tipografia e pulso da oferta, do áudio e da mídia original. Para um *bump* sem deslocamento, estime período, largura e âncora em quadros consecutivos; cor dominante pode ajudar a medir a caixa, mas confira nos frames reais e não deduza o preset do editor. Anime a caixa e o texto juntos no mesmo centro; adapte o texto à elegibilidade real, sem imitar controles nativos. Renderize um piloto antes do lote, preserve cortes/áudio quando só o visual mudar e confira a faixa de áudio por hash, o centro/escala ao longo do MP4 e o contraste nos pontos de menor e maior tamanho em 9:16 e 4:5. A direção continua hipótese até o aceite e eventual teste; não presuma ganho.

## Revisão só de locução

Se o gestor aprovar o visual e pedir só a nova voz, preserve roteiro e trilha quando não forem o alvo da revisão. Gere tomadas curtas de voz, valide o stem isolado e sincronize sem acelerar o vídeo. Substitua somente a trilha de áudio com `-map 0:v:0 -c:v copy`; com o MP4 sanitizado, prove a faixa de vídeo idêntica via `ffmpeg -v error -i <arquivo> -map 0:v:0 -an -f hash -hash sha256 -`, confira duração/picos e verifique que o hash da faixa de áudio mudou. Use uma revisão separada, sem sobrescrever a referência. Métricas e ASR não comprovam naturalidade; deixe a avaliação auditiva com o gestor.

Se o alvo da revisão incluir música, compare primeiro a mesma voz com o novo mix, depois uma locução redirecionada com a mesma proposta de trilha. Meça a última atividade do stem contra o início do CTA e o fim do vídeo: silêncio entre frases e ausência de fala no fechamento são problemas diferentes. Faça a trilha recuar sob a voz e acentuar as viradas sem depender de volume mestre. Valide roteiro em mono com banda reduzida, margem de pico após AAC e quadros idênticos. Se o STT local recusar o caminho de arquivo por incompatibilidade do PyAV, decodifique via FFmpeg para PCM mono 16 kHz e passe o buffer ao modelo já instalado; não altere o provider. QA com casos negativos: sem sobreposição do convite com o CTA, com diferença insuficiente de nível entre fala e música e com pico sem margem. Defina limites por peça, não como regra criativa nem como previsão de desempenho.

## Observações práticas

- Para criativos automotivos BR, usar frases curtas em caixa alta funciona bem: `COMPRE SEM ENTRADA`, `PARCELAS A PARTIR DE R$299`, `MESMO COM SCORE BAIXO`, `TOQUE EM SAIBA MAIS`.
- Ao usar `ffmpeg drawtext`, valide o símbolo de moeda no preview/contact sheet. Escaping incorreto pode remover `$` ou dígitos e alterar a oferta.
- Se a edição for apenas overlay/copy, deixe o status como `needs_review`/`precisa_revisao` até aprovação humana; não marque como aprovado. Identifique uma prévia sem selo interno no filename, no manifesto e na entrega. Ao retirar um selo que o Ares adicionou, exporte da composição original com a camada desativada; preserve marcas-d’água, créditos e avisos da fonte. Compare frames da abertura, re-hook e CTA no mestre e no recorte para confirmar que saiu só o selo próprio.
