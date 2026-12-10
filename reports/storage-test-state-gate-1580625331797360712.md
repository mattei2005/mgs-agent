# Qualificação funcional — lote de estados de teste encerrados

## Autoridade e resultado

Rodolfo344196393512075265, mensagem1580625331797360712, thread1578246901164150859: iniciar a qualificação. Identidade e conteúdo relidos nativamente. Direção vigente STORAGE-USEFUL-ONLY-1580622008746639361. Isso não confirma exclusão.

Resultado concreto: **12alvos locais qualificados**, compostos por9diretórios de bancos de teste e3arquivos de restauração produzidos pelos próprios testes, em dois trabalhos financeiros publicados e encerrados. Nenhum dado foi removido; nenhuma rotina de retenção foi instalada.

Pacote privado `/root/.hermes/profiles/zeus/artifacts/storage-useful-review-1580625331797360712/`.
Manifesto `08fa754501a0fc352860e9dfdf64b7310429643af3b5cb35506e946809369e64`.
Executor `gate.py` SHA256 `7f34df227e94c380cc6dffcc70da1f1a8ed60dfaecfbda8b8cb0121eec0ef5e0`.

## Problema, causa e solução qualificada

Problema: sob os candidatos de duas mudanças já aceitas permanecem bancos artificiais e arquivos de teste de restauração.

Causa comprovada: `tests/api.test.mjs`, `tests/workspace.test.mjs` e `tests/catalog.test.mjs` geram diretórios novos porrandomUUID. O testeAPI também gera `verified-db-backup-<UUID>.tar`, restaura em memória para validar, registra o resultado e encerra conexões. Os arquivos persistem depois da execução; não foi encontrada exclusão nesses caminhos. Não é cópia recursiva deprivate nem backup do banco produtivo: o backup produtivo é `finance-before.dump`, fora do lote.

Solução atual proposta: retirar somente os estados temporários exatos após confirmação. Correção de recorrência ainda precisa de política/implementação testada e confirmação própria; não declarar que esta qualificação ou a eventual remoção resolveu o produtor.

## Escopo exato

- `apps/finance-system/private/expense-sort-1579488095294853160/candidate/private/`:6diretórios UUID de testes e2arquivos UUID de restauração.
- `apps/finance-system/private/expense-sort-alpha-1579503142863773706/candidate/private/`:3diretórios UUID de testes e1arquivo UUID de restauração.
- Total:12alvos de primeiro nível,9441nós descendentes enumerados;9198arquivos e243diretórios. Nenhum hardlink regular externo encontrado.
- Reclaim físico estimado:2609913856bytes, aproximadamente2,43GiB. Não é economia observada: zero exclusões até o gate.
- Preservação:1093arquivos/links complementares,40fontes críticas, ambos os dumps produtivos, código, fixtures, capturas, logs e recibos de aceite. Pastas-mãe e demais materiais fora dos12alvos permanecem.
- Perda a confirmar: impossibilidade de reabrir exatamente esses nove estados artificiais e seus três arquivos de restauração. Os testes podem gerar novas instâncias, mas não foi prometida reprodução byte-idêntica do estado antigo. Nenhum lançamento financeiro ou backup produtivo faz parte do descarte.

## Provas reais

1. Descoberta de31clusters em27raízes de revisão sem erros:16PostgreSQL/PGlite locais e15MariaDB daAtena. A identificação exige PG_VERSION+base+global ou ibdata1+mysql, sem duplicar subdiretórios de banco.
2. Checkpoints das duas mudanças `completed_verified`; recibos de publicação, fingerprints financeiros e gates retidos. Os três casos nativos de banco/API/catalog/workspace passaram em todos os logs usados, inclusive a rodada cujo erro global foi de outro teste e foi corrigido na publicação final.
3. Censo de36367fontes executáveis/configurações/evidências delimitadas, zero erro. Seis menções exatas: todas emJSONs de aceite mantidos. Zero referência executável exata ou seletor dos prefixos testados; zero processo oucron consumindo os alvos. Isto não afirma varredura textual de todos os arquivos de todo o disco.
4. Fábricas UUID extraídas do código retido foram executadas isoladamente noNode, sem abrir banco nem escrever arquivo; geram novos caminhos diferentes dos históricos.
5. `git ls-files` para os12alvos vazio, antes do fingerprint. Duas passagens de metadata ordenada iguais; permissões/tipos/inodes/links/tamanho/mtime fixados. Diretórios não são mounts nem symlinks.
6.14testes do verificador passaram: escopo/contagem/identidade, redução/expansão, caminhos externos, preservação, drift, ausência de autorização e recusa de reutilizar `entao comeca`. Ordem completa de remoção e journal testados comunlink/rmdir/autorização/escritas mockados. **Zero remoção real nos testes.**
7. Preflight real finalPASS:12alvos/9441nós/1093proteções. Todos os alvos continuam presentes. Manifesto inalterado.
8. MatteiInc01: serviço financeiro ativo, WorkingDirectory `/home/mgsfinance/releases/pg-auth-1545934831664242748`;PostgreSQL ativo. Nenhuma escrita remota. Endpoint público redireciona303 para/login e retorna200 ao seguir o redirect; isso prova disponibilidade do login, não aceite financeiro autenticado. Zeus/Atena/Ares ativos semrestart.

## Limitações, demais classes e recorrência

O lote é independente do restante, não substitui o objetivo de armazenamento útil de toda a VPS. As26raízes anteriores tiveram ownership reconciliado em `remaining-26-owner-reconciliation.json`, sem promover toda preservação a necessidade permanente. Não concluir auditoria funcional global a partir dessa reconciliação.

Os15MariaDB descobertos daAtena pertencem ao fluxoSEO245, com revisão atual registrada; não foram confundidos com testes financeiros encerrados. Os sete outros clusters financeiros ficam fora desta proposta por dependências/QA e provas específicas ainda retidas. Mídias, bibliotecas, recuperaçãoSpazio, acervoseditoriais, backups remotos e caches pausados não são alvos. Não apagar provedores mantidos para os lotes antigos nem reaplicar as exclusões já concluídas.

O limite de sete dias vale para cópias que tenham utilidade temporária demonstrada. Estes12alvos são resíduos dos testes encerrados, propostos sem retenção adicional; se o proprietário quiser manter esse histórico de teste, não executar. O pacoteGAMv2 permanece inativo/incompatível com a direção nova; nenhuma política recorrente foi ativada.

## Falhas de verificação recuperadas

- O primeiro censo de referências misturou código com grandes payloads históricos e excedeu600s. Processo encerrado confirmado, sem recibo final nem mutação. Refeito o censo delimitado de consumidores/configuração com índice persistido, checkpoints de cobertura e filtro literal antes de regex;36367fontes concluídas sem erro. Passo incompleto não foi reutilizado como prova.
- O primeiro probeHTTP esperava200 direto, mas recebeu303 legítimo para autenticação. Corrigida a interpretação e seguido oredirect:200/login. Não foi incidente daDash nem houve reparo de produção.

## Próxima barreira

Confirmação crítica explícita deste manifesto e perda de histórico de teste, preservando1093complementares e dumps produtivos. Depois, revalidar exatamente o mesmo lote, executar umaúnica vez e conferir ausência/journal/proteções/serviços/espaço antes/depois. O executor bloqueia replay porstartmarker e requer autorizaçãonativa posterior aesta preparação; não usar mensagens de início como aprovação.

Sem confirmação, nenhuma exclusão. Iniciativa-pai permanece aberta para os demais consumidores e prevenção. Não háworkerbackground. Aprendizado salvo na skillvps-maintenance-and-backup-governance, referênciafull-vps-cleanup-inventory.md, sobre classificação de testes efêmeros, prova de fábricaUUID e censo limitado/persistido.
