# Retomada do refresh Meta por conta (read-only)

Use quando o Graph Batch de atualização de status/configuração de um relatório SHEIN expirar sem resposta. Confirme que o processo anterior encerrou e reconcilie batches já persistidos; preserve as leituras aproveitáveis.

- Mantenha o mesmo request, datas e conjunto congelado de IDs. Para a parcela faltante, releia `act_<conta>/campaigns` via GET paginado, com projeção de status/configuração e concorrência limitada entre contas. Retenha só os IDs selecionados; pare ao atingir cobertura e use GET individual somente para ausências ao fim da paginação. Contas com seleção vazia validada não precisam de leitura de campanha.
- Exija coincidência ID/conta/nome e cobertura exata, sem duplicatas, antes de materializar. Persista respostas projetadas e timestamp por conta em evidência recuperável. Atualize só status/configuração e seu timestamp; preserve Insights, SB, RPS, histórico e corte financeiro.
- Verifique com o layout atual que os IDs e as linhas renderizadas continuam iguais aos do recorte e que o corte do resumo ainda é o da SB. A prova live é cobertura exata da camada de status/configuração, seguida da validação integral; um GET 200 isolado não fecha a retomada.
