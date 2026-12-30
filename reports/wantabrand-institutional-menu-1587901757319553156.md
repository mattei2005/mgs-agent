# Wantabrand — cabeçalho institucional e identificação no rodapé

Origem: thread Discord `1587891198159356095`, ordem de Raquel Oliveira `1587901757319553156`. Continuidade de `reports/wantabrand-editorial-cutover-1587896358478544986.md`.

## Decisão editorial do rodapé

Publicar no rodapé do Wantabrand a identificação `Mattei Services Inc — Business Number: 83-0795971`, conforme o par nome/número exibido no rodapé público da referência indicada por Raquel e a confirmação expressa de que o mesmo número se aplica ao Wantabrand. A decisão é sobre a linha de identificação a publicar, não uma verificação cadastral independente nem autorização para copiar a política ou outro operador de um portal de referência.

## Execução e controles

- Menu primário `238`, pai `50774`: `Institucional` passou a `Site Information`, apontando para a canônica `/about/`. Cinco filhos já usavam as canônicas em inglês e foram preservados: Contact, About Wantabrand, Terms of Service, Privacy Policy e Cookie Policy. Fashion, hierarquia, localização do menu e links do rodapé mantidos.
- Opção `theme_mods_carrino.carrino_footer_text`: preservado copyright, substituída somente a segunda linha pela identificação acima. Cor existente `#f67280`, demais ajustes, conteúdo e sitemap não alterados nesta etapa.
- REST e leitura nativa independentes confirmaram o delta exato. Submenu aberto e cinco destinos testados na home normal em desktop (hover) e mobile (toque na gaveta e expansão). Novo rodapé lido normalmente na home, Terms e artigo de controle após renovação de três representações de origem da lista já autorizada. Nenhuma limpeza global ou de borda.
- Restam quatro cópias do WP Fastest Cache que ainda servem cabeçalho/rodapé antigos em `/about/`, `/contact/`, `/cookie-policy/` e `/privacy-policy/`; nelas a versão fresca já tem o resultado, mas o aceite da URL normal depende da renovação dessas URLs novas, não incluídas na lista anterior. Cache de cada uma foi provado sem escrita; nenhuma expansão automática. Recertificar hashes e estado antes de executar, após confirmação dos alvos.

Evidência de continuidade: scratch `wantabrand-158789`, `stage3-final-matrix.json`, `stage3-pending-cache-targets.json`, `stage3-apply-result.json`; pré-imagens/recibos preservados. As URLs institucionais continuam retornando 200 com os textos editoriais em inglês.
