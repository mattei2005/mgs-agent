# MGS Router 0.2.2 — parâmetros literais de destino

**Autorização:** Rodolfo, Discord [`1586059738913841213`](https://discord.com/channels/1185714635991679006/1586053173225726256/1586059738913841213). A atualização de acompanhamento [`1586060691746594929`](https://discord.com/channels/1185714635991679006/1586053173225726256/1586060691746594929) confirma a edição que o próprio Rodolfo deixou na landing `Sms`. Essa edição é a revisão 45 e foi preservada durante toda a publicação do código. Não se publicou a URL de teste no Router, não se alterou a configuração de atribuição e não se escreveu no WordPress.

## Contrato ativo

A aplicação aceita parâmetros personalizados em URLs públicas HTTPS. O painel salva e relê o texto literal, inclusive macros externas como `{{placement}}`. O Router não executa macros externas: no redirecionamento, escapa espaços, chaves e demais bytes aplicáveis no query string, preservando seus valores decodificados, escapes preexistentes, ordem e chaves repetidas. A aprovação é para a sintaxe de parâmetros, não para destinos públicos arbitrários definidos pelo visitante.

Os limites de HTTPS, tamanho, credenciais na URL, caracteres de controle, portas permitidas, rede privada, nomes/caminhos e loops do Router continuam. A autenticação, o controle de revisão e a confirmação de impacto nas rotas continuam. O modo padrão mantém o query string de entrada; as macros UTM nativas continuam funcionando. No modo Keitaro, só macros UTM nativas exatas são substituídas, sem anexar parâmetros da entrada. Não mudou a precedência dos UTMs fixos versus os vindos do SMS: se ambos existirem, o modo padrão continua preservando os dois. Não usar esta entrega para inferir um novo contrato de atribuição.

## Evidência e rollback

- Chromium isolado: abrir a landing já usada, colar a URL exata com espaço/chaves, confirmar o impacto, receber HTTP 200 no save e reler o mesmo valor após recarregar.
- Go: 91 testes, `go test -race`, `go vet`, binário instalável e validação `--check` com a revisão de produção. Validação em produção: 33 assinaturas HEAD idênticas em 16 hosts, duas contas autenticadas, origem do login nativo e 446 rotas/944 destinos intactos. Nenhum clique GET de QA nos hosts públicos.
- Backup privado: `/root/.local/share/mgs-router-rollbacks/1586059738913841213/` (binário anterior, snapshot de configuração com estado privado e backup SQLite consistente, mais `release.json`). A volta de código exige primeiro `--check` do binário antigo com o **estado atual**, pois parâmetros literais recém-salvos podem torná-lo incompatível. Se falhar, manter o parser compatível e preparar correção; nunca sobrescrever o catálogo/rotas com snapshot apenas para fazer rollback do binário.
