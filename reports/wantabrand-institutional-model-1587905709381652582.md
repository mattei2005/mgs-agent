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

Pré-imagens, comparações e recepção por ID no scratch `wantabrand-158789`; principais readbacks `stage4-pages-apply-result.json`, `stage4-layout-apply-result.json` e `stage4-public-matrix.json`. Antes de qualquer renovação posterior, recertificar os alvos de `stage4-pending-cache-targets.json`. Não repetir os saves editoriais confirmados.
