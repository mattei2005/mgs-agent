# Aquisição de Tráfego — MGS

> Status: proposta canônica v0.3
> Fonte-mãe: `context/company-os.md`
> Base operacional: `context/company-current-operating-model.md`

## Princípio

Aquisição é a frente que compra ou direciona tráfego para sites MGS, mede performance por gestor/site/campanha e conecta campanha, criativo, tracking e monetização.

Ares pertence a esta área, mas com limite claro: Ares é agente de campanhas. Ele não configura ChatPion/DigitalTrChat, quiz, SMS Funnel ou estrutura de SMS.

Política permanente de duplicação Meta, decisão de Rodolfo `1568722979569930414`: quando herdado habilitado, desativar **somente** `image_background_gen` nas cópias, sem nova pergunta; preservar origem e demais recursos. Fonte canônica, limites e QA: `context/meta-creative-copy-policy.md`. Essa decisão supersede a antiga preservação obrigatória desse único recurso, não as demais exigências.

---

## Canais de aquisição

```text
Canal / estratégia             Uso operacional
------------------------------ ------------------------------------------------
Facebook Ads                   Canal principal para campanhas de link click,
                               Messenger/MSG e outras estratégias aprovadas.
Google Ads                     Campanhas direcionadas principalmente para sites
                               MGS ou fluxos aprovados.
TikTok Ads                     Canal potencial/futuro para testes com Ares.
Tráfego direto                 Estratégia de envio direto para sites MGS.
ChatPion / Messenger           Estratégia Facebook/Messenger; não é escopo do Ares.
Quiz + SMS                     Estratégia montada/configurada por Rodolfo;
                               SMS Funnel pode ser usado para envio de SMS.
```

### Parâmetro de posicionamento em novas campanhas Meta de tráfego direto

Por [decisão de Rodolfo Mattei](https://discord.com/channels/1185714635991679006/1582481813970882575/1582481813970882575), a URL final de destino de cada anúncio em campanha nova de tráfego direto termina com `&placement={{placement}}`. O [OK de aplicação de Rodolfo](https://discord.com/channels/1185714635991679006/1582481813970882575/1582482409570697297) confirma todos os sites e todos os gestores autorizados, sem exceção por conta ou vertical. Vale para criação do zero, clonagem e duplicação, em CAR, SHEIN, Eggbev Direto e demais verticais de tráfego direto quando a rota estiver admitida. Não se aplica a BOT/Messenger e não muda a admissão de nenhuma rota.

Na nova campanha, acrescentar o parâmetro literal ao fim da query existente, preservando URL base, UTMs e os demais parâmetros conforme o contrato da operação. Se já estiver correto no fim, manter uma única ocorrência. Conferir no preflight e no readback do destino novo, sem mover UTMs de campo para acomodar o sufixo. A regra não autoriza editar a fonte, atualizar campanhas existentes retroativamente ou alterar configurações de posicionamento.

A [reafirmação de Rodolfo](https://discord.com/channels/1185714635991679006/1569763893138694167/1582765628400607386) confirma que não se pede nova autorização, em nenhum canal de tráfego direto, para aplicar essa regra à nova campanha ou corrigir o preparo que omite/codifica o sufixo. Se o preparo exigir correção técnica, limitar a manutenção à materialização desse parâmetro, separada da transação e com regressão/readback; retomar o mesmo pedido autorizado. Não ampliar essa dispensa para outros parâmetros, configurações, contas, campanhas existentes ou itens do Critical Subset.

### Alocação ativa de tráfego direto

Desde 2026-08-25, `yolokfx.com` e `vizioid.com` estão alocados em inglês para tráfego direto da operação SHEIN nos Estados Unidos. Desde 2026-09-11, `mavroa.com` integra a mesma operação em espanhol; `boostingecon.com` também integra a frente US-SHEIN-ES, confirmada por Rodolfo e validada em produção em 2026-09-23. GrowPowerHub (`growpowerhub.com`) e EscalatePower (`escalatepower.com`) também integram a frente US-SHEIN-EN, autorizada por Rodolfo nesta expansão. Os seis sites podem rodar simultaneamente por gestor.

Desde 2026-09-04, o intake de criativos dessa operação usa a pasta canônica `MGS-AGENTS/CRIATIVOS/SHEIN_US_EN` (Drive ID `1yV7Uge_KFN_Sih-iuVd7FY68cpfCUrxi`). Ao subir criativos de tráfego direto da SHEIN, o gestor deve informar `country=US`, `vertical=SHEIN`, `language=EN` e `strategy=tráfego direto`. O nome físico segue a ordem padrão `<VERTICAL>_<COUNTRY>_<LANG>`.

Desde 2026-09-11, a operação usa canais isolados por gestor, como exceção explícita ao padrão geral de canal por operação: `shein-g001` a `shein-g006`. O gestor atribuído pode solicitar e autorizar, no próprio canal e somente sobre suas contas/perfis anunciantes, criação, duplicação, clone, relatórios, organização de threads, otimização, pausa/reativação, exclusão/arquivamento, budget, schedule e ativação de campanhas. Budget exige valor e moeda exatos, pre-read e GET/readback, mas não uma segunda aprovação de Rodolfo. Billing, `account_spend_limit`, credenciais, ownership, permissões de app, pixel/CAPI, WordPress/quiz/SMS/ChatPion e acesso cruzado entre gestores permanecem fora dessa delegação. O contrato vivo é `data/ares/meta-ads/operations/SHEIN-US-DIRECT.json` e o procedimento específico é a skill `direct-traffic-shein-operations`; não herdar regras de CAR/CPV apenas porque ambas as verticais usam tráfego direto.

Fase inicial definida por Rodolfo em 2026-09-11: os gestores focam em criação do zero, duplicação e clone. Não há threads fixas; as seis threads de criação inicialmente abertas pelo Ares foram excluídas por pedido posterior de Rodolfo, com ausência 6/6 validada. Threads de Diário, Intraday/Otimização, Criativos e automações de relatório ficam adiadas até os gestores dominarem o fluxo de criação e Rodolfo avançar a fase. A futura pasta `SHEIN_US_ES` ainda não existe porque o intake espanhol não começou; quando surgir, EN e ES compartilham a mesma operação e diferem somente pela língua, mantendo assets/copy separados por idioma.

Arquitetura de credenciais planejada: um perfil anunciante e um User Access Token por gestor, armazenado no 1Password e referenciado por alias sem expor o segredo. Tokens de usuários distintos podem separar o limite de chamadas por usuário no Graph API, mas a Marketing API também aplica limites compartilhados por conta de anúncios, app, Business Use Case, access tier, bursts de mutação e objeto; separar tokens nunca é tratado como bypass de rate limit.

Para as landing pages desta operação, a fonte canônica é o plugin WordPress próprio `mgs-direct-quiz`:

- rotas públicas por gestor: V1 `/quiz/{pais}/sh1-gNNN/`, V2 `/quiz/{pais}/sh2-gNNN/` e V3 `/quiz/{pais}/sh3-gNNN/`;
- o número após `sh` corresponde ao modelo visual selecionado;
- modelos visuais configuráveis `V1`, `V2` e `V3`;
- cada configuração define idioma público explícito `en` ou `es`; país não infere idioma. O idioma controla `lang`, rótulos fixos, links jurídicos, disclaimer e copyright;
- painel restrito a criar, editar e duplicar configurações de landing;
- desde 2026-09-01, WordPress funciona como plano de controle: cada landing ativa é publicada como `index.html` físico e o request público não inicializa WordPress/PHP;
- criar, editar ou ativar sincroniza o arquivo estático de forma atômica com readback; duplicar mantém a cópia sem rota física até a ativação; desativar retira a rota estática de forma reversível;
- CSS e JavaScript do HTML gerado devem usar HTTPS; o JavaScript preserva UTMs, `fbclid` e parâmetros personalizados exatamente uma vez;
- nenhuma coleta de lead, SMS, evento Facebook ou configuração de campanha no plugin;
- o clique apenas encaminha o visitante ao artigo configurado, preservando os parâmetros recebidos; o artigo de destino é responsável pelo evento Facebook;
- padrão de entrada: `utm_source=facebook`, `utm_medium=gNNN-s`, `utm_campaign=<id da campanha>` e `utm_adgroup=<id do conjunto>`, com campaign/adgroup definidos na criação da campanha de tráfego direto no Facebook, não no plugin.

Runtime validado:

- Yolokfx: V2/V3 G001–G006 ativas em inglês; V1 configurada para G001–G006, com G004 inativa e as outras cinco ativas; CTAs para `https://yolokfx.com/rec-us-app-shein-circle-of-style/`;
- Vizioid: V1/V2 G002 e V3 G001–G006 em inglês; CTAs para `https://vizioid.com/rec-us-app-shein-circle-of-style/`;
- Mavroa: V1 G002 e V2/V3 G001–G006 em espanhol; CTAs para `https://mavroa.com/rec-us-app-shein-productos-gratis/`;
- BoostingEcon: V1 G002 e V2/V3 G001–G006 em espanhol; CTAs para `https://boostingecon.com/rec-us-app-shein-productos-gratis/`;
- GrowPowerHub: V2/V3 G001–G006 em inglês, doze rotas ativas e nenhuma V1; CTAs para `https://growpowerhub.com/rec-us-app-shein-circle-of-style/`;
- EscalatePower: V2/V3 G001–G006 em inglês, doze rotas ativas e nenhuma V1; CTAs para `https://escalatepower.com/rec-us-app-shein-circle-of-style/`.
- Wantabrand (`wantabrand.com`): uma V2 G002 em inglês em `https://wantabrand.com/quiz/us/sh2-g002/`, feita no modelo V2 do Yolokfx. Ambos os CTAs vão para `https://wantabrand.com/rec-us-app-shein-circle-of-style/`, com parâmetros preservados. WordPress `mgs-direct-quiz` v1.2.1, rota estática. Escopo: publicação da quiz apenas; não atribui campanha, publisher ou permissão ao Ares. Pedido `discord:1579566940211388467#1580931864418455615`.

O readback desta expansão substitui a descrição antiga limitada a V1/V2 G002 do Yolokfx; não altera suas configurações. GrowPowerHub e EscalatePower operam `mgs-direct-quiz` v1.2.1 com paridade ao V2/V3 live do Yolokfx, logos derivados dos originais para fundo claro e seis imagens V3 hospedadas no próprio domínio. Fonte de validação: `work/shein-growpowerhub-escalatepower-1556503439406534777/final-summary.json`; autorização: `discord:1556503439406534777#1556504079205924907`.

Mavroa e BoostingEcon operam `mgs-direct-quiz` v1.2.1 com idioma espanhol explícito e treze rotas físicas validadas em cada site. WordPress é mantido apenas como plano de controle para edição, duplicação e publicação.

### Propriedade e escopo das LPs SHEIN

Rodolfo Mattei determinou em [04/12/2026](https://discord.com/channels/1185714635991679006/1578420167635898573/1578421332365017249): **toda landing page SHEIN criada pela MGS é um ativo próprio da MGS**. A propriedade da página não depende de cadastro como publisher na Smart Bidding e não equivale à propriedade do domínio que a hospeda sem evidência independente. Não inferir propriedade a partir de marca SHEIN, URL em anúncio, nome parecido ou hospedagem compartilhada.

Inventário positivo dos hosts já comprovados nesta operação, por correspondência exata:

Rodolfo reafirmou em [04/12/2026](https://discord.com/channels/1185714635991679006/1578425410176286742/1578431623853121722) que os sete domínios da listagem do Ares são **próprios MGS**: `boostingecon.com`, `escalatepower.com`, `growpowerhub.com`, `mavroa.com`, `vizioid.com`, `yolokfx.com` e `lp-yolo.com`. Isso reafirma a propriedade dos sete; não exclui `lp-mav.com`, que já tem comprovação própria abaixo, nem muda as permissões de qualquer agente.

- **Sites com quizzes próprios e já no escopo geral do Ares via catálogo SB:** `boostingecon.com`, `escalatepower.com`, `growpowerhub.com`, `mavroa.com`, `vizioid.com`, `yolokfx.com`. O cadastro existente não autoriza por si só publicar quizzes.
- **Domínio de entrada do Yolokfx:** `lp-yolo.com`, próprio MGS; não é um novo publisher SB. Fora do gate geral do Ares; `public-shein-lp-read` mantém as 18 rotas já autorizadas. A cópia nova segue sua operação dedicada, não a exceção de leitura.
- **Domínio de entrada do Mavroa:** `lp-mav.com`, próprio MGS; não é um novo publisher SB. Fora do gate geral do Ares e sem a exceção `public-shein-lp-read`.

Para novos hosts, comprovar a implantação ou o vínculo de propriedade e reconciliar o host exato neste inventário antes de classificá-lo. Não incluir wildcard, subdomínio implícito, alias novo ou publisher por inferência. O inventário não concede acesso: leitura, publicação, WordPress e infraestrutura continuam sujeitos à autoridade da ação específica e aos gates vigentes em `context/ares-asset-scope.md` e `context/security-policies.md`.

Rodolfo confirmou em `1578425305310175315` a operação independente de **duplicação/publicação de LP SHEIN própria pelo Ares**. O fluxo individual exige um par por pedido; a confirmação posterior `1578483847627276319` acrescenta novas variantes em lote a partir de um modelo e de gestores explícitos em um único pedido humano. Usar somente a operação dedicada da Política 3. Não concede acesso administrativo, edição da origem ou inclusão como publisher. A exceção de leitura pré-existente não mudou.

### Domínio de entrada exclusivo — lp-yolo.com

Rodolfo confirmou (`discord:1576793090860126259#1578419757063868529`) que `lp-yolo.com` é parte da operação MGS de landing pages do Yolokfx, não um publisher distinto na Smart Bidding. A confirmação crítica `1578420733250375757` libera somente a verificação pública pelo comando `read-shein-lp`. A confirmação independente `1578425305310175315` cobre a duplicação/publicação restrita descrita acima. Nenhuma das duas libera edição da original ou administração. Ver `context/ares-asset-scope.md`.

Por instrução de Rodolfo `discord:1569723577178001430#1569743502701494457`, `lp-yolo.com` hospeda somente as quizzes SHEIN em inglês, no **MatteiInc01 (`162.55.28.178`)**, separado da instalação original de `yolokfx.com` no MatteiInc03JBF. A seleção do MatteiInc01 supersede o destino inicialmente proposto `46.4.95.117` para este domínio novo; não migra nem altera o Yolokfx original.

- V1/V2/V3 ativas para G001–G006: `/quiz/us/sh1-gNNN/`, `/quiz/us/sh2-gNNN/`, `/quiz/us/sh3-gNNN/`; dezoito rotas estáticas geradas pelo painel próprio.
- Todos os CTAs apontam para `https://yolokfx.com/rec-us-app-shein-circle-of-style/`, preservando parâmetros de entrada exatamente uma vez; o domínio de entrada não é um novo REC nem substitui os seis sites editoriais acima.
- RunCloud: servidor `290075`, webapp `3114713`, webroot `/home/runcloud/webapps/lp-yolo`, owner `runcloud`, PHP8.3, Native NGINX; WordPress como plano de controle e `mgs-direct-quiz` v1.2.1.
- Cloudflare: conta indicada `mattei20052@gmail.com`, proxy ativo e SSL **Full (sem strict)**, por decisão explícita de Rodolfo `discord:1569723577178001430#1569754093075963936`. Esta decisão supersede somente o modo Full (strict) inicialmente implantado neste domínio; preserva DNS, certificado de origem e demais sites. Readback API `full` e 18/18 quizzes HTTP200 em `work/lp-yolo-1569743502701494457/ssl-full-1569754093075963936-verification.json`. Credenciais exclusivas no 1Password, item `WordPress - lp-yolo.com`; nunca reutilizar credenciais da origem. Renovação corretiva autorizada em `1569745827201683529`, mantendo as identidades já criadas.
- Evidência: `work/lp-yolo-1569743502701494457/verification.json`; 18/18 rotas HTTP200 e mobile, três cliques reais com REC200/UTMs, painel autenticado e configuração original preservada. V1 G004 foi ativada somente no domínio novo, conforme pedido de todos os modelos/gestores; permanece inativa na origem.

### Domínio de entrada exclusivo — lp-mav.com

Rodolfo escolheu `lp-mav.com` (substitui a proposta `lp-mavroa.com`) e confirmou a implantação em `discord:1576692805965979776#1576717341461315829`, após informar a compra e delegação inicial. Escopo: Cloudflare na conta `mattei20052@gmail.com`, A `162.55.28.178` com proxy, SSL Full sem strict, painel dedicado e V1/V2/V3 em espanhol para G001–G006. Preservar Mavroa original, campanhas e budgets; todos os CTAs continuam em `https://mavroa.com/rec-us-app-shein-productos-gratis/`, com parâmetros preservados.

**Estado de implantação: publicado e validado em HTTPS público.** Rodolfo confirmou a troca de nameservers em `discord:1576692805965979776#1576787149418799136`; Google e Cloudflare confirmaram `chan.ns.cloudflare.com` e `kipp.ns.cloudflare.com`. A mesma zona `5e0a7f2be257ba49e5d4bd05454e4508` está **active**, com A/proxy e SSL **Full** preservados. A atribuição chan/kipp supersede apenas a referência inicial brit/jason; nameservers continuam sendo específicos por zona.

- RunCloud: servidor `290075`, webapp `3153778`, domínio `4412861`, webroot `/home/runcloud/webapps/lp-mav`, owner `runcloud`, PHP8.3, Native NGINX, plugin `mgs-direct-quiz` v1.2.1.
- Dezoito configurações e arquivos físicos publicados na origem: `/quiz/us/sh1-gNNN/`, `/quiz/us/sh2-gNNN/`, `/quiz/us/sh3-gNNN/`, G001–G006. V1 completada apenas na instalação nova; as treze configurações de origem Mavroa permaneceram iguais.
- Sete imagens locais e CSS/JS conferidos contra a origem; 18/18 HTTP200 direto à origem com Host explícito; 18/18 mobile em fixture abastecida pelo HTTP real da origem, três cliques/UTMs capturados e zero erros JS. Esses testes **não comprovam DNS, TLS público, carregamento real do REC ou login HTTP do painel**. HTML dos três modelos equivalente ao Mavroa salvo URLs de assets e hash de configuração; V1 sem logo já é comportamento original, não regressão.
- Credenciais novas e exclusivas no 1Password, item `WordPress - lp-mav.com`; identidade administrativa e credenciais de banco validadas sem exposição. Backup privado anterior à publicação: `/home/runcloud/backups/lp-mav-1576717341461315829`.
- Evidência e estado: `work/lp-mav-1576715990891372576/state.json`, `origin-http-validation.json`, `origin-assets-validation.json`, `origin-browser-validation.json`, `source-parity-validation.json` e `static-manifest.json`. Checkpoint `lp-mav-1576715990891372576`.
- Conclusão após o ajuste DNS: certificado de origem Let's Encrypt `2934643` via HTTP-01, válido até `2027-02-28T01:32:33Z`, com cadeia/hostname verificados; Universal SSL Cloudflare ativo e TLS público independente verificado. 18/18 rotas bare HTTP200, 18/18 mobile com parâmetros/CTAs corretos, nove assets com hash exato, três cliques reais V1/V2/V3 ao REC HTTP200 com UTMs preservadas uma vez. Painel autenticado lista as 18 landings e abre edição sem salvar alterações. Fonte Mavroa relida com as mesmas treze configurações; campanhas/budgets não operados.
- Evidência final: `public-http-validation.json`, `public-browser-validation.json`, `origin-https-validation.json`, `tls-origin.json`, `tls-public.json`, `cloudflare-final-readback.json`, `source-final-preservation.json`, no mesmo diretório/checkpoint. HTML público difere da origem somente pelo beacon Web Analytics injetado pela Cloudflare; a comparação removeu apenas esse script identificado, sem mudar a configuração da zona. Etapa anterior de bloqueio DNS e seus testes de fixture são históricos, supersedidos pela validação pública acima; nenhum objeto ou credencial foi recriado.

### Vizioid — escopo editorial sem finanças

Decisão ativa de Rodolfo em 2026-10-22 (`discord:1562971403525816392#1562986239601156216`): `vizioid.com` não deve manter conteúdo financeiro publicado. Conteúdos financeiros identificados devem ficar em **rascunho**, preservando texto, mídia, IDs e possibilidade de rollback; não excluir nem republicar automaticamente. Preservar SHEIN, moda, tendências, tecnologia/lifestyle e compras não financeiras. A decisão é específica do Vizioid, não autoriza alterações nos demais domínios. Evidência da aplicação e dos controles: `reports/vizioid-finance-draft-menu-1562986239601156216.md`. Esta decisão substitui qualquer inferência anterior de que a alocação SHEIN coexistiria com publicação financeira no Vizioid; o histórico técnico anterior permanece como baseline, não verdade ativa.

### Quiz de oferta — DicasFinancas BR-CC

`dicasfinancas.info` usa o plugin próprio `mgs-offer-quiz` v1.4.1 para uma landing V1 com paridade visual e textual validada contra a referência SoliciteFácil no viewport 390×844. O botão/formulário secundário de email permanece removido por instrução de Rodolfo. A prova social usa contador real diário compartilhado entre G001–G006: o primeiro page view exibe `1.892`, cada acesso seguinte soma `+1`, e a base reinicia automaticamente em cada nova data de `America/Sao_Paulo`:

- rotas ativas: `/quiz/quiz-v1-g001/` a `/quiz/quiz-v1-g006/`;
- cada rota é vinculada ao gestor homônimo G001–G006;
- WordPress funciona como plano de controle e entrega cada rota por `index.html` físico;
- a copy literal inclui `até / R$5.000 / aprovados na hora`, `Sem consulta SPC/Serasa`, `Sem anuidade`, `Sem taxa escondida` e `Ver ofertas agora`, conforme comparação marcada por Rodolfo;
- existe somente um botão `VER OFERTAS AGORA`; não há formulário, nome, email, telefone, lead, SMS ou evento de campanha;
- cada carregamento chama `POST /wp-json/mgs-offer-quiz/v1/daily-view`; a tabela `wp_mgs_offer_quiz_daily_views` incrementa atomicamente uma linha por data com `LAST_INSERT_ID`, e o frontend mantém `1.892` como fallback se o endpoint falhar;
- todos os CTAs apontam para `https://dicasfinancas.info/rec-br-cc-cartao-de-credito-nubank/`, destino confirmado por Rodolfo e validado em HTTP `200`;
- `utm_*`, `fbclid`, `gclid` e parâmetros personalizados recebidos são preservados exatamente uma vez; parâmetros já fixados no destino vencem;
- a landing não gera `utm_medium`: o gestor/campanha continua responsável pelo padrão `gNNN-s`;
- o artigo de destino pertence ao fluxo editorial e pode ser publicado posteriormente sem regenerar as quizzes.

---

## Gestores e rastreamento

Cada gestor tem um código usado no `UTM_medium`. Esse código permite atribuir receita/lucro por gestor, site e campanha, inclusive quando vários gestores rodam o mesmo site.

```text
Gestor     Código UTM_medium
---------  -----------------
Icaro      g001
Geizian    g002
Isliago    g003
Joe        g004
Kelly      g005
Nicolas    g006
```

Geizian tem duplo papel: é sócio/gestor operacional e também roda/testa campanhas como gestor `g002`.

Regra de tracking: `UTM_medium` deve carregar o código do gestor. Variações/sufixos operacionais podem existir em campanhas específicas, mas o código base do gestor precisa permanecer identificável.

---

## Facebook Ads

Facebook Ads é uma das principais fontes de aquisição da MGS.

Objetivos usados:

```text
Objetivo       Destino / uso
------------- ------------------------------------------------
Link clicks    Envia usuário direto para site MGS ou URL aprovada.
Messages/MSG   Envia usuário para Messenger, onde ChatPion/DigitalTrChat opera.
```

Operação típica:

1. Gestor escolhe site/vertical/campanha.
2. Gestor usa criativo aprovado no Google Drive.
3. Campanha recebe tracking com `UTM_medium` do gestor.
4. Usuário clica e entra no fluxo/site.
5. Receita é acompanhada por site/campanha/gestor.
6. ROI é acompanhado por gestor, Geizian e Rodolfo.

---

## Google Ads

Google Ads é usado para campanhas de aquisição, normalmente enviando direto para sites MGS ou fluxos aprovados.

Regra: custos, conversão, receita e ROI precisam ser reconciliados com as fontes de monetização e a planilha financeira.

---

## TikTok Ads

TikTok Ads é canal potencial/futuro para testes. Deve entrar no escopo do Ares apenas quando houver estrutura, criativos, tracking, budget e validação operacional aprovados.

---

## Ares — agente de campanhas

Ares é o agente de Growth / Media Buying.

```text
Escopo de Ares                  Status
------------------------------- ------------------------------------------------
Criar/analisar campanhas         Sim, conforme escopo aprovado.
Gerenciar campanhas              Sim, conforme permissão aprovada.
Analisar ROI/performance          Sim.
Usar criativos aprovados          Sim, via Google Drive.
Ler/escrever Drive de criativos   Sim, para organizar/usar assets de campanha.
Configurar ChatPion/DigitalTrChat Não.
Configurar quiz/SMS Funnel        Não.
Configurar estrutura SMS          Não.
Alterar budget crítico            Escala Rodolfo/Geizian.
```

Acesso humano ao Ares:

```text
Fase        Quem conversa com Ares
---------- ------------------------------------------------------------
Inicial     Rodolfo e Geizian.
Depois      Gestores treinados, após Ares estar aprovado, testado e
            com treinamento de uso concluído.
```

---

## Google Drive de criativos

O Google Drive de criativos aprovados é a fonte operacional para assets usados em campanhas.

Fluxo:

```text
1. Kelly/Rodolfo/Geizian/gestor pede ou envia criativo ao Ares.
2. Ares cria/trata, sanitiza, nomeia e inventaria.
3. Kelly/responsável aprova conforme o caso.
4. Ares salva no Drive, registra reserva/elegibilidade e concilia com a Meta antes do uso.
5. Ares acessa o Drive para usar/gerenciar assets em testes e campanhas.
6. Gestores também usam os assets aprovados nas campanhas.
```

---

## ChatPion / DigitalTrChat — Messenger

ChatPion/DigitalTrChat é estratégia de Messenger/Facebook usada com campanhas de objetivo MSG. No contexto MGS, o ChatPion operacional roda pelo dashboard `digitaltrchat.com`, configurado pelo dev da Smart Bidding.

Limite crítico: Ares não configura ChatPion/DigitalTrChat.

Responsabilidades:

```text
Parte                         Responsável
----------------------------- ------------------------------------------------
Cadastro de usuários           Rodolfo + Geizian.
Usuários por vertical           Rodolfo + Geizian.
Acesso aos usuários             Gestores conforme vertical/campanha.
Configuração operacional        Gestores.
Fluxos/bot/messages             Gestores conforme playbook e estrutura existente.
Broadcast Smart Bidding         Parceiro/estrutura Smart Bidding + gestores.
Escala/decisão crítica          Rodolfo/Geizian.
```

Fluxo típico:
```text
1. Admin MGS entra no DigitalTrChat.
2. Cria usuários por site/vertical.
3. Gestor loga com o usuário da vertical.
4. Gestor conecta um segurador/perfil Facebook.
5. O segurador tem várias páginas Facebook conectadas.
6. Em Bot Manager, configura flows de mensagens.
7. Campanha roda no Facebook Ads com objetivo Messenger/MSG.
8. Usuário clica no anúncio e abre Messenger com mensagem JSON pré-definida.
9. Usuário entra no drip de mensagens nas primeiras 24h.
10. Depois pode seguir para broadcast via Smart Bidding.
11. Usuário clica e vai para site MGS monetizado.
12. Receita/performance é acompanhada por site/campanha/gestor.
```

Observação: estratégia de bot/Messenger funciona para Facebook Ads, não para Google Ads.

---

## Quiz + SMS / SMS Funnel

Quiz + SMS é estratégia separada de aquisição/reaproveitamento. Pode capturar nome, telefone e, se usado, e-mail antes de enviar o usuário para destino aprovado.

Responsabilidade: Rodolfo monta/configura a estrutura do quiz/SMS. Ares não configura quiz nem SMS Funnel.

SMS Funnel é ferramenta externa usada para envio de SMS quando a estratégia exige.

Fluxo típico:
```text
1. Campanha roda no Facebook Ads ou Google Ads.
2. Usuário clica no anúncio.
3. Usuário abre o quiz.
4. Usuário responde perguntas.
5. Usuário preenche nome, telefone e, se usado, e-mail.
6. SMS Funnel envia SMS após alguns minutos.
7. SMS tem CTA e link.
8. Clique abre artigo/site MGS.
9. Receita vem da monetização do site.
```

---

## Operação típica do gestor

Gestores trabalham com:

- criação e acompanhamento de campanhas;
- uso de criativos aprovados;
- segmentação por país, idade, interesse, vertical e público;
- tracking com `UTM_medium` próprio;
- otimização de budget dentro de escopo aprovado;
- monitoramento diário de custo, receita e ROI;
- ajustes em criativos, públicos, campanhas e links conforme playbook;
- uso de ChatPion/DigitalTrChat quando a campanha for Messenger/MSG.

---

## Pixels e tracking

```text
Item                         Uso
---------------------------- ------------------------------------------------
GTM                          Google Tag Manager em sites conforme setup técnico.
Meta Pixel                   Pixel por vertical/site/campanha quando aplicável.
UTM_medium                   Código do gestor.
UTM propagation              Propagação de UTMs em WordPress/snippets quando aplicável.
pageview/session tracking     Anti-duplicação e controle de pageviews quando aplicável.
```

Alterações em pixels, GTM ou tracking crítico escalam para Rodolfo/Tech.

---

## Escalonamento

```text
Situação                                  Escalar para
----------------------------------------- -----------------------------------
Budget relevante ou risco financeiro       Rodolfo/Geizian
ROI anormal                                Rodolfo/Geizian
Pixel/GTM/tracking quebrado                Rodolfo/Tech
Credencial/dashboard externo               Rodolfo
Criativo sem aprovação                     Kelly/Rodolfo/Geizian
Uso de Ares por gestor ainda não treinado   Rodolfo/Geizian
ChatPion/quiz/SMS envolvendo Ares           Corrigir rota; Ares não configura
```
