# Sites e Verticais — MGS

> Status: proposta canônica v0.3
> Fonte-mãe: `context/company-os.md`
> Base operacional: `context/company-current-operating-model.md`
> Regra: este arquivo é conceitual. Dados técnicos/automação ficam em `data/sites.json`; o escopo compartilhável de Ares/Atena fica em `data/mgs-domain-scope.json`.

## Princípio

Cada domínio MGS é um site. Dentro de cada site, a empresa pode operar uma ou mais verticais, definidas por país, nicho e idioma.

```text
Formato de vertical: {PAIS}-{NICHO}-{IDIOMA}
Exemplo: GB-CC-EN = Reino Unido / cartão de crédito / inglês
```

Este arquivo serve para entender a operação e o portfólio. Ele não substitui:

```text
/root/mgs-agent/data/sites.json
/root/mgs-agent/data/mgs-domain-scope.json
```

`data/sites.json` é a fonte técnica usada por pipelines automatizados, credenciais, templates, WordPress e publicação. Atualmente ele pode conter apenas sites já integrados ao pipeline automatizado; isso não significa que os outros sites não existam operacionalmente.

`data/mgs-domain-scope.json` é uma allowlist positiva e deliberadamente conservadora para Ares e Atena em canais compartilhados. Ela contém somente domínios MGS aprovados para divulgação/operação por esses agentes. Ausência significa bloqueio e nunca autoriza enumeração de RunCloud, Cloudflare ou outro inventário global para descobrir o domínio.

Resumo operacional atual:

```text
Camada                         Status
------------------------------ ------------------------------------------------
Portfólio conceitual            Lista sites/domínios/subdomínios e verticais MGS.
Automação em data/sites.json    Lista apenas sites prontos para pipeline automático.
Escopo Ares/Atena               Lista positiva compartilhável; ausência bloqueia sem confirmação lateral.
WordPress/dashboards externos   Vencem para estado técnico real quando validados.
```

---

## Convenção de vertical

```text
Código     Significado
---------  ------------------------------------------------
CC         Credit Cards / cartões de crédito
GAME       Games
JOB        Vagas de emprego / jobs
CAR        Carros / veículos
```

## Convenção de idioma

```text
Código     Idioma
---------  ------------------------------------------------
EN         Inglês; variante depende do país.
ES         Espanhol; variante depende do país.
DE         Alemão.
FR         Francês.
TR         Turco.
PT         Português de Portugal.
BR         Português do Brasil.
```

Observação: a operação usa histórico misto. Alguns sites usam domínio principal multi-idioma; outros usam subdomínios por idioma/mercado.

---

## Sites e verticais conceituais

### Cartões de Crédito — CC

```text
Domínio                         Verticais conceituais
------------------------------  ---------------------------------------------------
lyzmo.com                       US-CC-EN, GB-CC-EN
finanzas.lyzmo.com              US-CC-ES
eggbev.com                      US-CC-EN, GB-CC-EN
finanzas.eggbev.com             US-CC-ES
ducapes.com                     US-CC-ES
finance.ducapes.com             US-CC-EN
finance.topfeed.fun             US-CC-EN, GB-CC-EN
finanzas.topfeed.fun            US-CC-ES
zuout.com                       US-CC-EN, GB-CC-EN
finanzas.zuout.com              US-CC-ES
zytiva.com                      US-CC-EN, GB-CC-EN
finanzas.zytiva.com             ES-CC-ES, US-CC-ES
newsoun.com                     US-CC-EN, GB-CC-EN
finanzas.newsoun.com            US-CC-ES
de.newsoun.com                  DE-CC-DE
openzed.com                     US-CC-EN, GB-CC-EN
finanzas.openzed.com            ES-CC-ES, US-CC-ES
cliquet.com                     US-CC-EN, GB-CC-EN
finanzas.cliquet.com            US-CC-ES
wantabrand.com                  US-CC-ES
finance.wantabrand.com          US-CC-EN, GB-CC-EN
fincgriffin.com                 GB-CC-EN, TR-CC-TR, ES-CC-ES
financeadx.com                  US-CC-EN, US-CC-ES, CA-CC-EN, CA-CC-FR, MX-CC-ES
                                ZA-CC-EN, AR-CC-ES
marevelx.com                    DE-CC-DE, US-CC-EN, US-CC-ES, MX-CC-ES
helixenit.net                   DE-CC-DE, US-CC-EN, US-CC-ES, MX-CC-ES
infinitynexx.com                US-CC-EN, US-CC-ES, MX-CC-ES
vizioid.com                     US-CC-EN, US-CC-ES, MX-CC-ES
xyvlov.com                      DE-CC-DE, US-CC-EN, US-CC-ES, MX-CC-ES
wavesbee.com                    US-CC-EN
finanzas.wavesbee.com           US-CC-ES
conectageral.com                US-CC-EN
finanzas.conectageral.com       US-CC-ES
portalrelevante.com             US-CC-EN
finanzas.portalrelevante.com    US-CC-ES
```

**Propriedade — Wantabrand.** Rodolfo Mattei confirmou que o domínio exato `wantabrand.com` é site próprio MGS ([decisão de 08/12/2026](https://discord.com/channels/1185714635991679006/1579566940211388467/1579841628007301120)). O domínio raiz é distinto de `finance.wantabrand.com` para fins de autorização. Este registro confirma propriedade; não cadastra publisher na Smart Bidding nem concede acesso ao Ares ou permissão sobre quizzes. O escopo operacional do Ares é definido em [`context/ares-asset-scope.md`](ares-asset-scope.md).

**Declaração de propriedade — Eggbev.com.** Rodolfo aprovou a redação pública exata **“Eggbev.com Blog is owned by Mattei Services Inc.”** ([decisão no Discord](https://discord.com/channels/1185714635991679006/1582148778738061353/1582444473152045129)). A declaração consta no rodapé da [quiz pública US/EN](https://eggbev.com/quiz/us/cc-v2-form/) e nas cinco páginas legais indicadas, incluindo os [Terms of Service](https://eggbev.com/terms-of-service/). O registro se limita à declaração pública do blog; não muda permissões, titularidade de outros domínios ou fluxos de campanhas.

### Games — GAME

```text
Domínio                         Verticais conceituais
------------------------------  ---------------------------------------------------
gamingadx.com                   US-GAME-EN, BR-GAME-BR, MX-GAME-ES
gamezonead.com                  US-GAME-EN, BR-GAME-BR, MX-GAME-ES
gamehubad.com                   US-GAME-EN, BR-GAME-BR, MX-GAME-ES
```

### Carros / Veículos — CAR

```text
Domínio                         Verticais conceituais
------------------------------  ---------------------------------------------------
fincgriffin.com                 US-CAR-EN
creditoparaveiculo.com          BR-CAR-BR, PT-CAR-PT
financiamentoautoadx.com        BR-CAR-BR, PT-CAR-PT
financiarveiculo.com            BR-CAR-BR, PT-CAR-PT
autocreditadx.com               US-CAR-EN, MX-CAR-ES
carcreditad.com                 US-CAR-EN, MX-CAR-ES
autolendpro.com                 US-CAR-EN, MX-CAR-ES
```

### Vagas de Emprego — JOB

```text
Domínio                         Verticais conceituais
------------------------------  ---------------------------------------------------
seuprimeiroempregoam.com        US-JOB-EN
empleo.seuprimeiroempregoam.com  ES-JOB-ES
```

### Cobertura de ownership do escopo compartilhável

Os hosts abaixo também são MGS e completam a cobertura do registro compartilhável. Esta seção afirma somente ownership/escopo corporativo; vertical, status ativo e readiness de automação continuam nas fontes operacionais correspondentes.

```text
Host                             Base afirmativa
-------------------------------- ----------------------------------------------------
app.conectageral.com              Subdomínio do domínio MGS conectageral.com.
app.portalrelevante.com           Subdomínio do domínio MGS portalrelevante.com.
boostingecon.com                  Operação MGS US-SHEIN-ES em context/acquisition.md.
cephyric.com                      Rodolfo: site MGS/G002, decisão 1547707970731638945.
dicasfinancas.info                Quiz/oferta MGS em context/acquisition.md.
es.seuprimeiroempregoam.com       Subdomínio do domínio MGS seuprimeiroempregoam.com.
escalatepower.com                 Rodolfo: site MGS/G002, decisão 1547707970731638945.
growpowerhub.com                  Rodolfo: inclusão pontual Ares/Atena, confirmação 1560385234242109461; operação US-SHEIN-EN em context/acquisition.md.
jobscana.com                      Rodolfo: site MGS no escopo institucional geral/Atena, decisão 1572261576982007810.
mavroa.com                        Rodolfo: site MGS/G002; operação US-SHEIN-ES.
spaziokitchensandbaths.com        Rodolfo: domínio institucional MGS, decisão 1554865878225387561.
topfeed.fun                       Família MGS Topfeed, decisão 1548113083774541935.
yolokfx.com                       Operação MGS US-SHEIN-EN em context/acquisition.md.
zyclor.com                        Site inativo MGS/SB, decisão 1550483550027911290.
```

Toda entrada de `data/mgs-domain-scope.json` deve aparecer literalmente neste arquivo. Inventário RunCloud, acesso WordPress, receita, rede de monetização ou conta de parceiro não são prova isolada de ownership.

---

## Classificação de portfólio vigente

Decisão de Rodolfo `1572261576982007810`, thread `1572259906902425653`, em 17/11/2026. Supersede a classificação da lista de conversa anterior, sem excluir instalações, arquivos ou histórico:

- **Sites MGS no escopo institucional geral:** registro positivo `data/mgs-domain-scope.json#/domains`; inclui `jobscana.com`. A inclusão no escopo não configura automaticamente publicação editorial em `data/sites.json`.
- **Sites de parceiros presentes na dashboard corporativa SB:** `fcp-team.com`, `fincben.com`, `fincfrog.com`, `finchettin.com`, `fincpro.com`, `jupalu.com`, `naboojobs.com` e `sapogamer.com`. Permanecem no escopo específico do Ares conforme `context/ares-asset-scope.md`; não pertencem por essa classificação ao portfólio próprio MGS nem ao escopo geral da Atena.
- **Site institucional da empresa:** `matteiservicesinc.com`. Categoria separada dos sites de operação; esta classificação não amplia a allowlist de Ares/Atena.
- **Outros projetos e exclusões do escopo geral:** cadastro reservado a Zeus–Rodolfo em `/root/.hermes/profiles/zeus/data/site-portfolio-private.json`. Não reproduzir nomes ou contagens desses grupos em inventários/reports compartilhados. Exclusão de escopo não equivale a exclusão de site, backup ou infraestrutura.

O cadastro reservado consolida a lista completa para Zeus; as allowlists por agente continuam sendo os gates executáveis. Ownership, acesso técnico e presença na SB são dimensões distintas; a inclusão de parceiros no catálogo corporativo SB não afirma propriedade MGS.

## Hospedagem vigente

Confirmação de Rodolfo em 21/10/2026, mensagem Discord `1562595243084484661`, thread `1562582544292249772`:

- A hospedagem atualmente usada é **Hetzner + RunCloud e Hostinger**. Hetzner/Hostinger são provedores de infraestrutura; RunCloud é a camada de gestão dos servidores correspondentes, não um terceiro provedor de máquinas.
- Emails de DigitalOcean e outros fornecedores são avisos informativos de segurança; recebê-los não comprova infraestrutura ativa nesse fornecedor nem comprometimento de recursos MGS.
- Referências anteriores a AWS/Bitnami/DigitalOcean devem ser tratadas como históricas para o escopo de hospedagem atual, até nova evidência explícita. Esta confirmação não afirma exclusão de dados, encerramento de contas ou remoção de backups.
- A lista de provedores não substitui o vínculo live domínio → webapp → host nem comprova instalação de um patch em cada servidor. Inventário/runtime continua sendo a fonte para versões e exposição reais.

## Rede de monetização vigente

Smart Bidding/JBF é a referência operacional atual para os sites migrados. ActiveView permanece somente no conjunto protegido definido em `context/monetization.md`.

Regra operacional vigente desde 2026-09-17:

```text
Smart Bidding   Dashboard/rede principal da operação ativa MGS.
ActiveView      Ativa apenas no conjunto protegido confirmado por Rodolfo.
```

Os sites protegidos AV não devem ser alterados, limpos ou migrados sem nova instrução explícita de Rodolfo. Fora desse conjunto, nenhum site MGS deve carregar `scr.actview.net`, solicitar GAM/blocos AV (`198073784`, `22048006626`) ou manter configuração ativa de provider ActiveView.

Blocos AV desabilitados em sites migrados são resíduos históricos e não provam uso ativo. Não reativar nem remover automaticamente apenas por terem sido encontrados em auditoria.

Se houver dúvida, vence a decisão explícita mais recente de Rodolfo registrada em `context/monetization.md` e no knowledge registry, conciliada com o runtime real.

---

## Relação com conteúdo

Atena usa sites/verticais para gerar e publicar conteúdo conforme escopo aprovado.

```text
Conteúdo                  Uso
------------------------  ------------------------------------------------------
REC                       Recomendação/artigo comercial.
P1                        Página de continuação/conversão.
REC + P1                  Fluxo combinado.
Artigo SEO                Conteúdo de apoio/categoria/long-tail.
```

Para operações automatizadas, Atena deve consultar `data/sites.json`. Se o site não estiver no JSON, não assumir que está pronto para pipeline automático.

Regra prática: ausência em `data/sites.json` bloqueia automação, não bloqueia existência operacional do site. Para ativar um site no pipeline, antes é necessário validar credenciais, WordPress, template, categoria, usuário publicador, caminho técnico e política de publicação.

---

## Relação com campanhas

Gestores e Ares usam sites/verticais como destino de campanhas.

```text
Item                       Regra
-------------------------  -----------------------------------------------------
UTM_medium                 Deve carregar código do gestor.
Criativos                  Devem vir do Google Drive de criativos aprovados.
Pixel/GTM/tracking          Escala Rodolfo/Tech quando houver risco.
ROI                        Deve conectar custo de campanha + receita do site.
```

Ares pode trabalhar com campanhas e análise de performance, mas não configura ChatPion/DigitalTrChat, quiz, SMS Funnel, blocos AdOps ou estrutura técnica do site sem escopo/aprovação.

---

## Stack técnica padrão dos sites

```text
Camada                     Uso
-------------------------  -----------------------------------------------------
WordPress                  CMS principal dos sites.
Tema custom                Estrutura visual/funcional.
Yoast SEO                  SEO editorial.
WP Rocket                  Cache/performance quando instalado.
Lazy Blocks                Blocos customizados, incluindo estruturas de anúncio.
Cloudflare                 DNS/CDN conforme site.
GTM / pixels               Tracking e integração com ads.
Blocos de anúncio          Monetização via Smart Bidding/ActiveView.
```

A stack real pode variar por site. A fonte técnica deve ser validada em `data/sites.json`, WordPress, RunCloud/VPS, Cloudflare, ClouDNS ou dashboard externo conforme o caso.

**Exceção DNS ao uso de Cloudflare:** `deolhonoworld.com`, `newsfolha.com` e `scorexboost.com` usam **ClouDNS (`cloudns.net`)**. O cadastro canônico das zonas e a rota de acesso estão em `context/cloudns.md`, seção “Provedor DNS dos três domínios”. Confirmação de Rodolfo: `1570877248305635521`. Esta referência não amplia o escopo compartilhável de Ares/Atena nem autoriza alterações DNS.

Responsabilidade por camada:

```text
Camada                         Dono / fonte
------------------------------ ------------------------------------------------
Site WordPress / setup técnico  Rodolfo / Tech / WordPress.
Conteúdo editorial              Raquel / Atena / Content Operations.
Campanhas e tráfego             Gestores / Ares conforme escopo aprovado.
Criativos aprovados             Kelly / Ares / Google Drive.
Monetização / blocos            Smart Bidding ou ActiveView + Rodolfo/AdOps.
Financeiro / ROI                Rodolfo / planilha financeira.
```

---

## Observações operacionais

### Subdomínios e histórico

A MGS tem histórico misto de organização:

```text
Modelo novo / multi-idioma       Um domínio pode servir várias verticais.
Modelo legacy / subdomínio        Subdomínio por idioma/mercado.
```

Não existe padrão rígido universal. Cada site deve ser tratado conforme sua configuração real.

### allautolan.matteiservicesinc.com — arquivo de backup

**Fora do escopo geral vigente**, por decisão de Rodolfo `1572261576982007810`. A descrição abaixo permanece como histórico e orientação de preservação; não é uma inclusão no portfólio ativo.

Por decisão explícita de Rodolfo na thread `1556664785427496991`, `allautolan.matteiservicesinc.com` existe exclusivamente como backup dos artigos de loan-car. Não é destino de publicação pública nem de indexação: os artigos devem permanecer em rascunho e o host deve manter o bloqueio de indexação. Essa decisão se aplica somente a esse host, não ao domínio pai `matteiservicesinc.com` nem aos sites de origem.

Estado validado em 2026-10-05 por Zeus: 331 artigos em rascunho, zero artigos publicados, conteúdo e metadados preservados; WordPress `blog_public=0`, homepage com `noindex, nofollow`, `robots.txt` com `Disallow: /`, sitemap público em 404 e todas as 331 URLs de artigos em 404. Backup e evidências: `/root/.hermes/profiles/zeus/backups/allautolan-1556664785427496991/`. O bloqueio técnico não comprova remoção imediata de URLs eventualmente já indexadas pelo Google.

### fincgriffin.com

`fincgriffin.com` é uma exceção operacional em infraestrutura externa, sem SSH/SFTP conhecido para agentes. Desde 2026-08-17, Zeus possui acesso programático validado ao WordPress via WP Admin e REST usando o item `Fincgriffin Wordpress` no 1Password. Instalação/ativação de plugins deve usar REST autenticado; configurações devem usar o formulário real do WP Admin com readback autenticado. Operações de arquivo que dependam de SSH/SFTP continuam manuais até existir uma rota validada.
