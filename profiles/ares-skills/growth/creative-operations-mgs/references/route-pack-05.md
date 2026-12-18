## Padrão para vídeo curto

Para Reels/Shorts/Stories, use cenas simples. Escolha a duração pela demonstração, pela leitura em celular e pelo benchmark da operação; a faixa abaixo é ilustrativa, não um mínimo:

```text
Duração sugerida: 15s / 20s / 30s

Cena 1 — 0-3s
Visual:
Texto na tela:
Fala/locução:
Objetivo:

Cena 2 — 3-8s
...

Cena final
CTA:
```

### Mestre 9:16 com recorte de Feed 4:5

Quando o gestor pedir uma única peça para Stories/Reels e Feed 4:5, renderize apenas o mestre 9:16. Componha headline, qualificadores, CTA e legendas dentro da interseção do recorte central 4:5 com as margens úteis da interface do placement; o 4:5 sozinho não é safe area. Não cubra o produto ou a ação decisiva: ajuste a posição por cena ou mova o texto para um plano com respiro. Simule localmente o recorte 4:5 do mestre, compare abertura, texto e fechamento dos dois enquadramentos e só depois entregue o mestre. O recorte de QA não é uma segunda entrega; a seleção do recorte no anúncio pertence à etapa de placement, não a este pedido criativo.

### Revisar alinhamento, movimento e locução de um piloto vertical

Quando o gestor pedir textos/CTA centralizados, use o eixo horizontal do vídeo inclusive durante a animação; escolha a altura por cena, dentro do recorte 4:5 e longe das sobreposições de interface. Mostre o detalhe do produto antes do CTA; quando o centro estiver ocupado, escolha outro plano/beat ou reduza o impacto sobre a demonstração. Pulse a escala discretamente sem deslocar a âncora ou simular controles do app. Teste centro e limites por frame e compare amostras do começo/meio/fim do movimento nos dois enquadramentos.

Se o feedback for de voz arrastada, preserve o roteiro aprovado, teste uma leitura mais conversada e meça pausas no stem de voz antes/depois, sem cortar fonemas para bater um número. Trilha original ou licenciada deve ficar bem abaixo da fala; confira o mix, duração, picos e áudio inteligível. Declare as mudanças de edição como hipóteses de teste, não ganhos de CTR. Não sobrescreva o piloto entregue ao preparar uma revisão.

### Benchmark de vídeo pelo acervo usado

1. Resolva o recorte de operação, formato e gestor. Para o padrão atual, rode `python3 /root/mgs-agent/scripts/ares_manager_storage_standard.py resolve --operation <OP> --format VID --manager <GESTOR> --state used`; valide o folder nativo e liste apenas esse destino autorizado em leitura. Forme a amostra pelo inventário + IDs nativos de estoque. Se for atalho, passe o ID lógico por `ares_archive_storage.resolve_media()` e valide `stock_file_id`, parent e hash; baixe o binário do `provider_id`, não o atalho. Use a versão realmente entregue do piloto e mantenha o universo listado separado dos MP4 efetivamente inspecionados.
2. Priorize as versões disponíveis da mesma oferta/produto com vínculo registrado a anúncio (`test_history`, `meta_ad_id` ou recibo de uso), depois escolha exemplos de categorias recorrentes e nomes distintos. Conte IDs únicos, não cópias ou menções repetidas. Se houver só presença em `Usados` ou volume de arquivos por tema, chame isso de presença/recorrência no acervo; não de frequência de entrega, vencedores ou CTR. Registre a cobertura do recorte e a fonte de qualquer dado de uso.
3. Meça dimensão e duração com `ffprobe`. Gere uma timeline de frames com timestamps densos no primeiro segundo, mais cortes, meio e último plano. Leia a peça em mudo: quando produto, oferta e condição ficam claros; por quanto tempo; se o final faz sentido sozinho; e o que a montagem encobre ou repete. Compare áreas/tamanhos na mesma escala. Simule também o Feed com `ffmpeg -i <MP4> -vf 'crop=iw:iw*5/4:0:(ih-oh)/2' ...` quando a fonte for 9:16; compare o texto que realmente sobrevive. Amostras indicam janelas, não o frame exato de aparição; para tempo exato ou suspeita de clipping, confira frames consecutivos. Recorte local não prova ausência de sobreposição da interface do placement.
4. Confira o áudio separando **ordem do roteiro, cadência e mix**. Compare loudness e picos com `ffmpeg -i <MP4> -vn -af 'ebur128=peak=true:framelog=verbose' -f null -`; avalie pausas da fala no stem quando disponível, porque trilha pode preencher silêncio sem corrigir a cadência. Se duas referências soarem iguais, `ffmpeg -v error -i <MP4> -map 0:a:0 -c copy -f streamhash -hash sha256 -` confirma identidade positiva de stream; conte o mesmo stream como uma referência de locução, não como duas escolhas independentes. Hash diferente sozinho não prova locução diferente. Transcrição automática incerta não sustenta citação literal ou condição comercial.
5. Recomende poucas mudanças por ordem de impacto, comparando evidências do piloto e do acervo. Se a imagem inicial não disser o que está sendo oferecido sem som, considere testar a oferta mais cedo em vez de só aumentar a animação. Se o CTA final perder contexto ou cobrir a melhor demonstração, considere reapresentar a oferta de forma compacta e deixar o produto aparecer antes. Preserve os qualificadores da oferta: o que uma referência promete não valida as condições do pedido atual. Proponha uma variável por teste mantendo as demais iguais; não conclua ganho sem medição. Encerre com a próxima decisão para o gestor, sem gerar ou publicar no pedido que era só de análise.

### Par de vídeo para testar só o texto do CTA

Use a mesma montagem, áudio, duração, momento de entrada e caixa/âncora/pulso do botão; não dimensione o botão pela largura de cada frase. Fixe o começo do CTA em um keyframe fechado nas duas variantes. Se o lookahead da compressão introduzir diferenças antes dessa entrada, parta de um único trecho de abertura e concatene somente o fechamento alternativo, sem recodificar. Compare a sequência decodificada de quadros antes do CTA, o fechamento contra seu render correspondente, o hash do áudio inteiro e os limites/legibilidade do botão nas duas proporções; não confunda pequenas diferenças de compressão ao redor do botão com uma mudança editorial. Sanitizar e verificar de novo ao trocar o contêiner. A verificação técnica não mede resultado de anúncio.

### Revisar energia e inteligibilidade com trilha

Quando a revisão pedir mais energia, alinhe cortes e entradas de texto aos acentos da trilha original/licenciada e separe a locução em frases. Meça as pausas no stem antes de cortar; conserve margens nas consoantes e faça fades curtos nas emendas. Atenue a música sob as vozes, compare os níveis dos dois stems nas janelas faladas e valide picos e transcrição do MP4 exportado, não só do WAV. Confira primeiro frame, cortes e CTA nas versões 9:16 e 4:5. Da referência externa, retire timing e estrutura, não áudio, oferta ou frases promocionais; a revisão não demonstra ganho de desempenho.

### G–D–M–R–Q–C em 15 s — hipótese de Nicolas

Quando o gestor pedir esse teste, use G Gancho (0–2 s, 5–7 palavras), D Descoberta (2–5 s, 8–10), M Mecanismo (5–9 s, 11–13), R Re-hook (9–11 s, 5–7), Q Qualificador (11–13 s, 5–7) e C CTA (13–15 s, 4–6). Trate 40–48 palavras e 2,8–3,2 palavras/s como metas iniciais, não como regra de campanha ou resultado comprovado. Conte por bloco (contrações EN-US como uma palavra) e confirme o áudio final por timestamps. Se um bloco atropelar a fala, corte redundância antes de acelerar; preserve consoantes e a pausa que dá impacto ao corte.

Para uma leitura mais nas entrelinhas, deixe a fórmula na montagem, não na fala: G nomeia o produto e convida a olhar; D soa como descoberta ou reação concreta, sem superlativo genérico ou depoimento inventado; M abre curiosidade sobre condições e passos reais sem narrar um manual; R deixa o contraste visual entregar a surpresa (ex.: apagar a luz e revelar o brilho); Q é curto e materialmente correto; C pede uma ação. O mistério fica na demonstração, nunca no que o usuário precisa pagar, fazer ou atender para se qualificar. Quando parte das condições ainda não estiver confirmada, convide a conferir os termos e retire também a alegação implícita. `Free` e `no shipping costs` são alegações independentes: só use cada uma com evidência específica para a oferta e o público, mantendo as condições materiais claras junto da alegação em tela e áudio quando aplicável. `Free …?` também sugere gratuidade; a interrogação não substitui prova.

Ao aplicar o mesmo roteiro a um lote, varie sinônimos, fraseado e CTA sem mudar a ação desejada nem elevar a promessa. Dê a cada peça um re-hook que descreva o que a tomada realmente mostra naquele instante, não uma frase reaproveitada por sinônimo ou um recurso de outro SKU. Antes de fechar o lote, confira as seis falas por peça, as transições reais e o áudio do MP4. Se pausas e pontuação obrigarem a comprimir muito um bloco curto, reescreva a frase e compare a transcrição no novo mix; se só o áudio mudou, confirme que os quadros foram preservados. Variações que mudam fala e imagem juntas servem para explorar ângulos, não para atribuir efeito isolado ao CTA.

### Reputação de técnicas criativas por evidência

- Em cada novo brief, consulte os aprendizados do mesmo gestor/operação, oferta ou categoria, formato/placement e objetivo. Considere primeiro as técnicas com evidência comparável; não copie condições comerciais de outro criativo nem imponha a técnica quando o brief mudar. Sem par relevante, mantenha a técnica como candidata a teste.
- Diferencie **hipótese**, **feedback de direção** (preferência do gestor, registrada sem alegar aceite final), **QA verificado** (áudio/visual comprovado, sem inferir impacto) e **resultado comparável** (variante × controle em um teste válido). Feedback e QA ajudam a decidir o que tentar ou reaproveitar na execução, mas não dão reputação de performance. Priorize um sinal positivo comparável de forma provisória só no mesmo recorte; dê preferência mais forte ao efeito repetido em testes independentes. Evidência negativa ou conflitante reduz a prioridade; dados insuficientes deixam o resultado inconclusivo, não vencedor.
- Isole uma mudança por teste e mantenha oferta/destino, público, placement, janela e demais elementos comparáveis. Escolha antes a métrica principal pela hipótese (ex.: retenção para gancho/re-hook, CTR de saída para CTA) e cheque conversão/custo ou ROI quando houver dado e volume comparável, sem promover clique às custas do resultado final. Quando houver feedback ou teste novo, vincule técnica, contexto, variante/controle, hipótese, período, volume, métrica e fonte ao registro existente do criativo/teste; quando faltar algo, registre a lacuna. Atualize a referência da skill com o aprendizado reutilizável e o limite de transferência, sem transformar achado isolado em regra universal. Esse fluxo acontece na revisão dos pedidos, não autoriza rodar campanhas, monitorar em background ou alterar orçamento.

### QA de causa e efeito em demonstração gerada

Quando a abertura depender de uma reação ao toque, confira a sequência em amostras densas desde antes do contato até depois da retirada. Compare a posição do dedo e o ponto da reação no mesmo frame: encostar no vidro e mostrar um brilho forte em outro ponto não demonstra resposta. Se houver atraso evidente, reação persistente após a retirada ou duplicação da silhueta no pullback, descarte esses trechos. Em prévia de conceito, é permitido simular a reação com um efeito rastreado e identificado como simulação, e cortar para um plano limpo; revalide o timing, o enquadramento e a legibilidade no render. A simulação não comprova recurso do SKU nem autoriza copy de oferta ou veiculação.

### Triagem de reenvios em um lote de referências de vídeo

Compare o SHA-256 de cada anexo com os demais e com o **RAW** do recibo/manifesto do piloto anterior na thread, não apenas com o hash das versões renderizadas. Uma igualdade com o RAW reutiliza a linhagem e não vira uma nova fonte. Para hashes diferentes, compare os streams de vídeo/áudio separadamente e procure sequências alinhadas em amostras densas, inclusive com deslocamento, escala, recorte central e espelhamento. Use similaridade como triagem e confirme candidatos em frames reais: semelhança de produto, pose, cenário ou um quadro isolado não é duplicata. Teste o método com um controle positivo recortado/reencodado e um negativo parecido; reporte separadamente os reenvios históricos e a duplicação interna do lote. A liberação de um RAW reenviado não se estende a outros anexos, e uma condição promocional embutida não comprova a condição da nova oferta.

### Variação de vídeo não é só legenda/overlay

Quando o pedido for “faça uma variação desse criativo/vídeo”, trate como recriação criativa, não como edição superficial, **salvo quando o solicitante pedir para usar os próprios vídeos enviados e aplicar locução, textos, cortes ou trilha**. Nesse caso, parta dos takes reais, sem substituir o visual por cenas geradas; siga `references/video-copy-variation-from-existing-asset.md` e não tire licença comercial do simples envio.

```text
Pedido/sinal do usuário                         Interpretação operacional
──────────────────────────────────────────────  ─────────────────────────────────────────────
“variação desse criativo”                       Nova peça com linguagem derivada da referência.
“mesma oferta / mesmos gatilhos”                Manter promessa/copy central, não necessariamente reaproveitar frames.
“mantendo o carro”                              Preservar tipo/cor/modelo aproximado do carro como referência visual.
“outra pessoa, outro cenário, outra voz”        Recriar vídeo do zero: novo apresentador, novo ambiente e nova narração.
“só troca a copy/legenda”                       Aí sim é permitido editar o mesmo vídeo com overlay.
```

Antes de entregar uma variação final, confirme que há mudança real em pelo menos 3 dimensões quando o usuário pediu recriação: pessoa/apresentador, cenário, enquadramentos/cenas, voz/narração, ritmo/movimento, props/ambiente. Se o resultado for apenas imagem animada, slideshow ou motion leve por limitação de backend, rotule claramente como **preview**, não como vídeo final profissional.

Quando o conjunto de anúncios trata o **mesmo produto como categoria** — por exemplo, três anúncios de “e-bike” — e o usuário pede exemplares diferentes, cada anúncio deve usar uma identidade de produto realmente distinta, não a mesma bike reencenada. Validar uma imagem-base mecânica por exemplar e derivar da própria bike os ângulos, os recursos citados, a locução e a ordem do review; nunca narrar componentes que a imagem-base não comprova.

Para classificar visualmente uma bicicleta como **e-bike**, cor, geometria ou aparência moderna não bastam. Antes da animação, a imagem-base precisa comprovar ao mesmo tempo: bateria elétrica plausível e visível, motor no cubo ou central, e display/controle de assistência no guidão; validar também cabo de potência e integração mecânica quando visíveis. Se um desses três sinais principais estiver ausente ou ambíguo, reprovar a base e gerar outra — nunca entregar ou rotular a bicicleta como elétrica.

Para anúncios de financiamento/auto com gatilhos fortes, mantenha a oferta legível e curta, mas evite alterar o valor ou a promessa. Exemplo de checagem obrigatória: `Sem Entrada`, `Parcelas a partir de R$299`, `Score Baixo`, `CTA` aparecem corretos e sem erro de leitura.

### Convites pessoais em vídeo — integração profissional de foto e texto

Quando o vídeo for convite pessoal/familiar com foto de criança/pessoa e referência visual, trate como **composição por slides/cenas**, não como fundo + foto quadrada + caixas de texto.

Regras obrigatórias:

```text
Item                       Regra de qualidade
─────────────────────────  ─────────────────────────────────────────────
Foto da pessoa/criança      Integrar em elemento do cenário: para-brisa, círculo, porta-retrato, placa, janela etc.
Máscara da foto             Acompanhar o formato real do elemento; nunca entregar foto quadrada/retangular colada se o cenário pede curva/círculo.
Textos                      Usar placas, fitas, madeira, pergaminho, folhas ou elementos do tema; evitar caixas brancas/TXT sobreposto.
Estrutura                   Preferir slides: 1) hero/foto, 2) convite, 3) dados fixos e legíveis.
Dados críticos              Data, horário e endereço devem ficar estáveis tempo suficiente para leitura em celular.
Validação                   Gerar contact sheet e checar se foto/textos parecem parte do design antes de entregar.
```

Se o usuário disser que “os fundos ficaram bons” mas criticar foto/texto, preserve o fundo aprovado e refaça **layout/compositing**, não gere novo conceito do zero. Ver detalhe em `references/personal-invitation-video-workflow.md`.

### Variação rápida de copy em vídeo existente

Quando o usuário enviar um vídeo base/anexo e pedir uma **variação mantendo o mesmo carro/produto**, trate o asset original como referência obrigatória antes de editar.

Fluxo mínimo:

```text
1. Baixar/importar o anexo real.
2. Gerar contact sheet do original e analisar produto, cenas, textos e áreas seguras.
3. Trocar apenas a copy/overlay quando o pedido for variação rápida, sem alterar o carro/produto.
4. Gerar contact sheet da variação e validar visualmente a oferta exata antes de entregar.
5. Se houver valores monetários, confirmar no preview que `R$299`, `R$399` etc. não perderam símbolo/dígito por escaping de ferramenta.
6. Sanitizar metadata e entregar somente `.metadata-clean.*`.
```

Ver detalhe em `references/video-copy-variation-from-existing-asset.md`.

### Gate obrigatório para vídeo com referência externa ou backend específico

Quando o usuário pedir vídeo criativo baseado em **referência externa** (YouTube Shorts/Reels/TikTok/link) ou exigir backend específico (**GPT/OpenAI** e/ou **Grok/xAI**), não comece a produzir a peça final antes de validar os pré-requisitos.

```text
Etapa  Regra
─────  ─────────────────────────────────────────────────────────────
1      Capturar/analisar a referência real: vídeo, frames ou anexo.
2      Se o vídeo externo exigir login/cookie/anti-bot, tentar rotas técnicas razoáveis; se continuar bloqueado, parar e reportar o bloqueio antes de criar.
3      Validar backend solicitado: GPT/OpenAI via image_generate; Grok/xAI via `/root/mgs-agent/scripts/mgs-grok-generate.py --profile ares`, conforme pedido. O wrapper deve resolver o profile explícito no contexto Hermes, não apenas por `HERMES_HOME`.
4      Separar autenticação de capacidade comercial. Antes de lançar job longo/background xAI, fazer preflight bounded: confirmar credencial no profile e executar um canário pequeno. `403 team has no credits` é bloqueio de billing/licença, mesmo com chave válida; não repetir a submissão.
5      Se Grok/xAI estiver sem autenticação ou créditos e o usuário tiver exigido Grok, não substituir por GPT/local/Veo sem autorização explícita e nunca rotular fallback como Grok. Se Grok foi apenas escolha interna do Ares e o usuário pediu o resultado, é permitido usar um backend corporativo já aprovado: listar modelos disponíveis, gerar um canário, validar o arquivo por ffprobe/contact sheet e registrar o provider real.
6      Só produzir a versão final depois que referência e backends mínimos estiverem resolvidos ou o fallback permitido tiver passado no canário.
7      Preflight de duração deve usar o limite vivo do endpoint. No xAI validado, reference-to-video rejeita duração acima de 10s e video edit rejeita fonte acima de 8,7s; tratar a mensagem da API como verdade se o limite mudar. Para edit, reduzir a fonte de forma explícita (trim ou aceleração controlada) antes do upload, sem repetir a chamada rejeitada.
8      Se geração multi-shot alterar rodas/quadro/texto ou criar ghosting, não entregar. Preferir uma imagem-base Grok aprovada mecanicamente por variante e então image-to-video com uma tomada contínua, movimento material de câmera/ambiente e QA quadro a quadro. Se o resultado for só motion leve, continua sendo preview; só promover a final quando ffprobe, contact sheet e inspeção visual aprovarem consistência do produto, copy e enquadramento.
9      Referência em vídeo com fala deve ser analisada como arquivo audiovisual completo antes do prompt final: validar duração real, transcrever a locução com timestamps, mapear cenas/ações por tempo e registrar música/efeitos. Contact sheet sozinho não comprova narrativa, timing nem áudio.
10     Em vídeo Grok multi-shot, inspecionar transições em pelo menos 4 fps quando o QA de 1–2 fps indicar dissolves. Se houver dupla exposição, remontar somente trechos comprovadamente limpos com cortes secos e revalidar o vídeo inteiro, áudio e sequência antes de sanitizar.
```

Regra prática: se o pedido é “faça igual/ inspirado neste link” e o link não foi visto de verdade, o status correto é `bloqueado`, não `em_criacao`. Entregue evidência curta do bloqueio e a ação necessária para desbloquear.
