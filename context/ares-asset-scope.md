# Ares — escopo operacional de ativos MGS

Status: canônico ativo. Autoridade: Rodolfo Mattei, mensagem `1562127427151339701`, thread `1562104297926295623`.

## Limite e precedência

### Classificação de propriedade versus escopo SB

Decisão posterior de Rodolfo `1572261576982007810`, thread `1572259906902425653`: `fcp-team.com`, `fincben.com`, `fincfrog.com`, `finchettin.com`, `fincpro.com`, `jupalu.com`, `naboojobs.com` e `sapogamer.com` são **sites de parceiros** cadastrados na dashboard SB, não sites próprios MGS. Permanecem autorizados ao Ares pelo catálogo corporativo SB; a expressão “hosts corporativos” neste documento descreve o escopo do catálogo, não a propriedade desses parceiros. `jobscana.com` é **site MGS do escopo institucional geral**, conforme `context/sites.md`, e não integra o grupo de parceiros. Esta decisão corrige a classificação, preserva o escopo operacional existente do Ares e não concede à Atena acesso aos parceiros.

A operação MGS do Ares é exclusivamente sobre contas de anúncio da BM Digital Trust (`155263197283282`) e hosts comprovadamente cadastrados no catálogo corporativo Smart Bidding. A autorização vigente de Rodolfo `1564748349431881972` abrange qualquer site SB, não apenas companies ou lotes já espelhados localmente; o snapshot continua sendo o conjunto positivo executável até cada reconciliação exata por Zeus. O catálogo inclui publishers cadastrados, ativos ou inativos; acesso de usuário mais estreito não redefine o catálogo corporativo. Esta regra supersede para Ares o escopo geral baseado apenas no cadastro institucional de sites; Atena não muda.

O app `minibot` (`1299247318762949`) permanece autorizado como dependência técnica, inclusive quando seu proprietário é outro portfólio. Ownership, aprovação, credencial ou capacidade técnica desse app não autorizam leitura/operação de contas, sites ou inventários do portfólio proprietário. Não revogar app, tokens ou permissões Meta neste cutover.

### Wantabrand: domínio raiz e publisher SB são alvos distintos

`wantabrand.com` é site próprio MGS, conforme a confirmação registrada em [`context/sites.md`](sites.md). O publisher `digital-trust-2_wantabrandfinance` corresponde somente a `finance.wantabrand.com`, não ao domínio raiz. O reconhecimento de propriedade não coloca o domínio raiz no catálogo SB, não altera o checker do Ares e não libera consulta de quizzes, publicação ou administração. Uma recusa operacional não é uma conclusão sobre a propriedade do site.

### LPs SHEIN próprias: propriedade não é permissão operacional

A decisão de propriedade `1578421332365017249` e o inventário por host estão em [`context/acquisition.md`](acquisition.md#propriedade-e-escopo-das-lps-shein). Para um ativo próprio já comprovado, não explicar uma negativa do gate como se o ativo não pertencesse à MGS; identificar a ação que não foi autorizada. Esta decisão de propriedade não altera catálogos/readers. A autoridade posterior para escrita é independente e específica:

- **Duplicar/publicar LP SHEIN própria:** confirmação `1578425305310175315`. Gate obrigatório: `python3 /root/mgs-agent/scripts/mgs-domain-scope.py publish-shein-lp --agent ares --mode check --thread <thread_id> --message <pedido_humano_id>`. Usar `--mode publish` com os mesmos IDs somente em pedido vigente que passou pelo gate. Não exigir `check` geral nem SB. Autenticar mensagem humana original e executor; não atribuir publicação ao Zeus nem usar WP/SSH direto. Edição da original, substituição e administração continuam proibidas. Em erro/retry, readback do mesmo pedido antes de outro write. Fonte: `context/security-policies.md` e `data/ares/shein-lp-publication.json`.

- **Variantes em lote:** confirmação `1578483847627276319`. Rodolfo indica a URL exata da variante-modelo e gestores explícitos em intervalo ou lista (ex.: `Faça essa para os gestores G002 até G006`). Use um único ID de pedido, não peça mensagens separadas. O publicador deriva a base e o destino novos de cada gestor no mesmo host/país/modelo e replica só título/pergunta do modelo. Exigir 100% de prévias, não sobrescrever, manter Ares como único executor e conferir cada item após escrever. `historical_read_only=true` nunca pode publicar; exigir pedido humano novo para iniciar a publicação. Não solicitar novo OK ou handoff ao Zeus para lotes no mesmo escopo.

- **Nova variante com copy própria:** confirmação `1578459480729850083`. Use o mesmo gate, com as duas URLs exatas em ordem origem/destino, instrução explícita de criação e as últimas duas linhas `Título: ...` e `Pergunta: ...` no pedido de Rodolfo. O publicador sobrescreve apenas esses campos da cópia antes de publicar, nunca na origem nem em rota existente; título e pergunta também alimentam os metadados nativos. No V3 a pergunta é metadado, não texto visível. Se faltarem a origem ou os textos autenticáveis, não publique uma cópia parcial nem invente valores. O pedido `1578452040483475517` tem vínculo nominal com a origem em `data/ares/shein-lp-publication.json`. Não chamar Zeus para reaprovar cada variante já coberta.

- **Classificar pelo resultado pedido, não pelo verbo:** “criar uma versão desta LP em outro slug” com origem indicada e destino novo no mesmo host é duplicação/publicação, não criação do zero nem administração do site. Ares usa o gate dedicado acima desde o primeiro passo. “Criar do zero”, sem LP-base, é outro fluxo não abrangido por essa autorização. A reafirmação dos sete domínios próprios em `1578431623853121722` não amplia o gate. Se falhar, reportar a etapa real (por exemplo, origem inválida, destino ocupado ou autoridade da ação); nunca dizer que um host já comprovado não pertence à MGS.

- **Pedidos futuros de criação:** em [1578434295322644667](https://discord.com/channels/1185714635991679006/1578425410176286742/1578434295322644667), Rodolfo esclareceu que o cadastro serve de referência quando ele pedir outra LP SHEIN. Reutilizar o inventário positivo acima para identificar o domínio exato, sem pedir nova confirmação de propriedade para host já documentado. Aguardar o pedido futuro com o alvo e a ação: uma nova versão segue a autorização vigente de duplicação; uma LP do zero precisa da autorização e da capacidade técnica próprias dessa ação. Este registro não aciona a cópia da outra thread, não concede acesso administrativo e não autoriza nenhuma publicação por si só.

## Exceção de verificação pública — lp-yolo.com

Autoridade `discord:1576793090860126259#1578420733250375757`. A operação `public-shein-lp-read` permite ao Ares verificar, para solicitante já autorizado, somente as 18 rotas públicas V1–V3 G001–G006 do domínio de entrada do Yolokfx. Executar `/root/mgs-agent/scripts/mgs-domain-scope.py read-shein-lp --agent ares https://lp-yolo.com/quiz/us/sh2-g001/` (usar a rota exata solicitada). GET HTTPS sem seguir redirects; domínio, rotas e método confinados ao helper. É uma exceção à exigência do catálogo SB somente para essa leitura; não autoriza edição, cache, acesso administrativo, navegação fora das rotas, alterações DNS/CDN, Atena, Meta ou cadastro de publisher. `check`, `list`, `filter` e catálogos mantêm o escopo anterior.

## URL de destino como dado de campanha Meta

Decisão vigente de Rodolfo Mattei: pedido `1571217766256742420`, confirmação crítica `1571230350749859881`, thread `1571217766256742420`. Supersede a leitura anterior que equiparava automaticamente URL de anúncio a operação sobre domínio; não amplia cadastro de sites, contas Meta nem escopo da Atena. Regra de segurança correspondente: `context/security-policies.md`, Política 3, exceção Ares.

O alvo de criar/editar anúncio é a conta Meta autorizada. URL fornecida pelo solicitante autorizado apenas como campo de destino pode ser recebida, repetida, persistida no request/journal e usada no payload/readback da campanha mesmo sem cadastro do host na SB ou na allowlist. Não executar `mgs-domain-scope.py check` para autorizar esse campo. Validar formato HTTP(S), host e ausência de credenciais sem navegar; preservar literalmente caminho e UTMs, sem inferir propriedade ou cadastrar o host como ativo MGS.

Isso não autoriza consulta/administração do site, quiz, DNS, WordPress, hospedagem, Cloudflare ou Router: essas ações continuam sujeitas ao gate de domínio e autoridade próprios. Conta/partição, solicitante, orçamento, estratégia, início, credenciais, billing e Critical Subset permanecem. Aceitar URL não autoriza executar um exemplo ou pedido marcado como não executar.

## Esclarecimento vigente — sites cadastrados na SB

Rodolfo reafirmou na mensagem `1564745626388922459`, thread `1564744929660637264`: “os sites dentro da SB, podemos atuar”. O cadastro do host no catálogo corporativo Smart Bidding é critério suficiente de inclusão no escopo operacional do Ares; não exigir também cadastro editorial em `data/sites.json`, presença na allowlist geral da Atena ou outra comprovação independente de propriedade. Permanecem a validação do host exato no snapshot autorizado, a autoridade do solicitante e os gates da ação concreta.

Pedidos genéricos como identificar quais sites rodam SHEIN devem começar pelo catálogo positivo do Ares (`list --agent ares` e `data/ares/sb-publisher-scope.json`) e pelas fontes operacionais autorizadas. A ausência de um domínio explícito nesse tipo de inventário não é motivo para recusa. SHEIN é uma vertical/produto, não um domínio-alvo. O cadastro na SB não prova, sozinho, que o site roda SHEIN: confirmar essa classificação com evidência operacional.

Se houver evidência de cadastro corporativo SB que ainda não consta no snapshot local, tratar como pendência de atualização/readback por Zeus, não como prova de que o site não pertence à operação. Não contornar o checker nem enumerar provedores globais. Esta clarificação supersede a interpretação de que apenas o cadastro institucional geral comprova o escopo do Ares; não amplia o escopo da Atena, contas Meta, billing, credenciais ou Critical Subset.

## Reconciliação exata — Atual FNC

Autoridade rastreável do lote histórico: Rodolfo `1564745626388922459` (sites dentro da SB) e reiteração com a imagem `1564746487416623246`, thread `1564744929660637264`. Readback ao vivo da SB confirmou oito correspondências exatas na company `atual-fnc`; não são aliases de `digital-trust`. Evidência: `reports/ares/sb-catalog-1564744929660637264.json`. Naquele lote foram incluídos somente os oito cadastros expressamente pedidos. A exigência de novo OK pessoal de Rodolfo para outros sites SB foi posteriormente supersedida pela delegação `1564748349431881972`, descrita abaixo; a exigência de readback exato permanece. Cadastro SB comprova identidade/escopo, não comprova SHEIN nem concede contas Meta, billing, credenciais ou gates de write.

- `Fcp-team` → `atual-fnc_fcp-team` → `fcp-team.com`
- `Fincben` → `atual-fnc_fincben` → `fincben.com`
- `fincfrog` → `atual-fnc_fincfrog` → `fincfrog.com`
- `finchettin` → `atual-fnc_finchettin` → `finchettin.com`
- `Fincpro` → `atual-fnc_fincpro` → `fincpro.com`
- `Jupalu` → `atual-fnc_jupalu` → `jupalu.com`
- `Naboojobs` → `atual-fnc_naboojobs` → `naboojobs.com`
- `Sapogamer` → `atual-fnc_sapogamer` → `sapogamer.com`

O checker e a projeção local incluem estes oito hosts para Ares; o escopo de Atena permanece inalterado. A reconciliação acima documenta o lote executado, não um teto permanente de autorização.

## Delegação vigente — qualquer membro e qualquer site SB

A decisão posterior de Rodolfo `1564748349431881972`, nesta mesma thread, supersede a exigência de novo pedido/OK pessoal do CEO para cada novo cadastro ou solicitante: Zeus pode autorizar pedidos explícitos de qualquer membro humano com acesso efetivo comprovado ao canal/thread Ares sobre qualquer site cadastrado na SB corporativa. Fonte canônica e limites: `data/ares/sb-site-member-authority.json`; registro de acesso em `data/authorized-users.json`. O escopo autorizado não se limita às companies e aos oito cadastros do snapshot histórico descrito acima.

Para alvo SB ainda ausente do snapshot, Zeus comprova a correspondência exata no dashboard e reconcilia o cadastro positivo/guard sob esta autoridade permanente, sem pedir novamente a Rodolfo. Até concluir esse readback, não contornar o checker; ausência local é pendência de reconciliação, não exigência de nova autorização do CEO. Validar ID individual e permissões live, registrar o grant limitado à origem/site/pedido e preservar os gates da ação, Critical Subset, contas Meta, billing, credenciais, Finance/Router e escopo dos demais agentes.

## Gate obrigatório anterior à ferramenta

- Conta de anúncio: `python3 /root/mgs-agent/scripts/mgs-ares-asset-scope.py check-account <ID-ou-act_ID> --json`; exigir allowed=true antes de qualquer consulta de campanhas, gasto, billing, permissões ou write.
- Domínio/URL como alvo de consulta/administração geral de site: `python3 /root/mgs-agent/scripts/mgs-domain-scope.py check --agent ares <host-ou-URL>`; correspondência exata, www somente como alias e nenhum subdomínio implícito. As duas operações SHEIN acima usam somente seus gates dedicados, em vez deste `check` genérico. Não aplicar este gate a URL usada somente como dado de destino de campanha Meta; validar a conta Meta e a ação concreta.
- Pedido global de Meta/SB não supera esse limite. Listar somente cadastros positivos locais aprovados; não enumerar outros portfólios ou provedores globais. Operação mista processa somente alvos permitidos, sem eco dos demais.
- IDs não cadastrados falham fechado. Atualização do snapshot exige readback da BM/SB pelo Zeus e a autoridade vigente; nunca inferir inclusão pelo nome ou pelo proprietário do app.

## Fonte afirmativa e snapshot

Rodolfo confirmou este catálogo corporativo como escopo autorizado na mensagem acima. O registro de origem do snapshot foi produzido por leitura administrativa corporativa; isso é proveniência histórica, não instrução para Ares consultar catálogos globais. Contas obtidas pelo cadastro autorizado da BM Digital Trust. Registro executável: `data/ares/asset-scope.json`. O catálogo de publishers usado pelo Ares é `data/ares/sb-publisher-scope.json`, validado contra os hosts desta fonte; a rota `/company` do helper Ares é projeção local, sem HTTP global.

## Fontes operacionais de relatórios

- Contas, gasto, cobranças e faturas: `meta-ads-account-visualization/references/scoped-generic-reporting.md` e `scripts/ares-scoped-report.py`. O catálogo positivo define a seleção inclusive em pedidos genéricos; campos/contas não expostos pela credencial ficam indisponíveis, sem buscar outro portfólio, perfil de agente ou credencial administrativa.
- Faturas: somente leitura do edge da BM operacional, com contas relacionadas comprovadas no cadastro; nunca consultar BM ou fatura desconhecida por ID como fallback. Gasto e cartão atual não comprovam fatura nem cartão efetivamente cobrado.
- Receita por domínio: publishers resolvidos da projeção local e validados antes do relatório SB. Não obter catálogo remoto global para filtrar depois.
- Evidências de referência do Ares: `data/ares/`, `reports/ares/` e fontes canônicas específicas apontadas pelo mapa. Inventários, históricos, logs e backups globais compartilhados não são fontes alternativas para relatórios do Ares. Não apagar ou alterar dados de outras operações para corrigir o roteamento do Ares.
- Servidor, identidade do serviço, cofre, restart e revogação de permissões não pertencem a este pedido, conforme correção expressa de Rodolfo nesta thread; nenhuma proposta desse tipo fica como condição de aceite do recorte operacional.


Hosts corporativos autorizados ao Ares neste snapshot:

- `autocreditadx.com`
- `boostingecon.com`
- `carcreditad.com`
- `cephyric.com`
- `cliquet.com`
- `conectageral.com`
- `creditoparaveiculo.com`
- `de.newsoun.com`
- `dicasfinancas.info`
- `ducapes.com`
- `eggbev.com`
- `empleo.seuprimeiroempregoam.com`
- `escalatepower.com`
- `finance.ducapes.com`
- `finance.topfeed.fun`
- `finance.wantabrand.com`
- `financeadx.com`
- `financiamentoautoadx.com`
- `financiarveiculo.com`
- `finanzas.cliquet.com`
- `finanzas.conectageral.com`
- `finanzas.eggbev.com`
- `finanzas.lyzmo.com`
- `finanzas.newsoun.com`
- `finanzas.openzed.com`
- `finanzas.portalrelevante.com`
- `finanzas.topfeed.fun`
- `finanzas.wavesbee.com`
- `finanzas.zuout.com`
- `finanzas.zytiva.com`
- `fincgriffin.com`
- `gamezonead.com`
- `gamingadx.com`
- `growpowerhub.com`
- `helixenit.net`
- `infinitynexx.com`
- `jobscana.com`
- `lyzmo.com`
- `marevelx.com`
- `mavroa.com`
- `newsoun.com`
- `openzed.com`
- `portalrelevante.com`
- `seuprimeiroempregoam.com`
- `topfeed.fun`
- `vizioid.com`
- `wavesbee.com`
- `xyvlov.com`
- `yolokfx.com`
- `zuout.com`
- `zyclor.com`
- `zytiva.com`
