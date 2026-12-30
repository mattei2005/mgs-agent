# Wantabrand — revisão institucional e modelo de leitura

Origem: Discord `1587905709381652582`, Raquel Oliveira, thread `1587891198159356095`. Complementa os inventários anteriores do cutover e do cabeçalho.

## Direção editorial institucional

O recorte institucional em inglês apresenta o Wantabrand como publicação sobre tendências de moda e lifestyle, comportamento de consumo, compras, produtos e varejo. Moda é parte do recorte, não tema exclusivo. A aplicação é institucional e não migra o acervo nem muda automaticamente a rota técnica de publicação do portal.

## Inventário aplicado

- Cinco páginas existentes: About `4581`, Contact `5276`, Cookie Policy `51059`, Privacy Policy `4575`, Terms of Service `4578`. IDs, slugs, status, linkagem de política vigente, formulário `6177` e âncora `#disclaimer` preservados. Cinco meta descriptions distintas atualizadas pelo Yoast e relidas por ID. About recebeu texto fluido com cobertura de moda, lifestyle, hábitos de compra e varejo. Contact revisado e políticas organizadas em seções numeradas e links relacionados, mantendo práticas e datas do Wantabrand sem importar cláusulas da referência.
- `blogdescription`: tagline mais ampla, conferida como description publicamente emitida na home. Nenhum ajuste global do Yoast.
- Modelo público: Yolokfx usa tema `jbf-wp-theme-main`; Wantabrand usa Carrino, sem JBF instalado ou template atribuível equivalente. A apresentação de coluna única, hierarquia e fonte foi adaptada só aos cinco IDs no objeto `custom_css` Carrino `51020` existente, usando a fonte pública Montserrat. Nenhum tema/plugin foi instalado, substituído ou ativado. Cabeçalho, rodapé, menu e artigo de controle preservaram sua apresentação.
- Medições: coluna 798 px em desktop e 358 px em viewport de 390 px, corpo 16/28 e título 32 px desktop/28,32 px mobile; fonte carregada e zero overflow no recorte testado. O formulário e a âncora foram observados no render. Artigo de controle permaneceu com corpo 18/27 e título 52 px.
- Cache WP Fastest Cache: três cópias obsoletas na lista previamente aprovada renovadas (home, Terms of Service e page-sitemap.xml). Aceite normal confirmado. O conteúdo, layout e meta novos de About, Contact, Cookie e Privacy estão gravados e verificados no render fresco, mas as quatro URLs normais ainda servem cópias antigas de origem e aguardam aprovação exata já solicitada na thread. Nenhuma limpeza global ou de borda.

Pré-imagens, comparações e recepção por ID no scratch `wantabrand-158789`; principais readbacks `stage4-pages-apply-result.json`, `stage4-layout-apply-result.json` e `stage4-public-matrix.json`.

## Fechamento da renovação seletiva

Raquel confirmou a lista fechada de quatro endereços na mensagem `1587909771208691854`, em resposta à proposta `1587909672227049605` e aos links literais da mensagem `1587908018303934721`. Quatro cópias comprovadamente antigas de origem foram renovadas: About (`/about/`, canário), Contact (`/contact/`), Cookie Policy (`/cookie-policy/`) e Privacy Policy (`/privacy-policy/`). Os endereços normais retornaram HTTP 200 com revisão, descrição Yoast, canônica própria, menu e rodapé esperados. QA desktop/mobile: fonte carregada, coluna de 798/358 px, sem overflow e formulário Contact em inglês. As representações de cache de home, Terms, sitemap e artigo de controle ficaram idênticas. Sem nova gravação editorial, limpeza global ou limpeza de borda. Recibos `stage5-canary-receipt.json`, `stage5-rest-receipt.json` e fechamento `stage5-final.json`. Nenhuma pendência deste recorte.

## Datas de revisão visíveis

Raquel solicitou em `1587916232085209371` a data de hoje em todas as páginas institucionais. O relógio do WordPress (`America/New_York`, locale `en_US`) confirmou `December 30, 2026`. O rótulo `Last updated: December 30, 2026` foi atualizado em Cookie Policy, Privacy Policy e Terms of Service e inserido no topo de About e Contact. A gravação teve somente `content` no payload e preservou datas de publicação, slugs, meta descriptions, formulário e links. As cinco URLs normais e o sitemap de páginas foram relidos depois da renovação das seis cópias de origem já cobertas pelas confirmações anteriores. Controle de cache da home e do artigo verificado intacto. Desktop e celular confirmaram a data visível; nenhuma limpeza global. Evidência `stage6-final.json`.

