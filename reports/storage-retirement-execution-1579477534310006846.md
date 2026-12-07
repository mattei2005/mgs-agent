# Aposentadoria dos bancos históricos e plaintext — execução validada

## Autoridade e escopo

Rodolfo `344196393512075265`, thread `1578246901164150859`, confirmou com **Sim** na mensagem `1579477534310006846` a pergunta `1579346059333996706`. Identidade, origem e conteúdo foram lidos pela ferramenta nativa Discord. Confirmação vinculada ao manifesto SHA256 `e3f663adc0e51716b1c302f954d05183ad31b2259834f040bf784aa16824d2b0` sem reescrita do arquivo congelado.

**Concluído: 94 bancos removidos no MatteiInc01 e 94 arquivos intermediários removidos na VPS dos agentes.** Não houve redução ou ampliação de escopo. Executor único em foreground, sem worker sobrevivente ou novo cron.

## Preparação e execução

- Revalidação das 110 identidades da família financeira, 47 hashes integrais de dumps remotos e 141 hashes/fingerprints locais.
- Nova comparação integral dos 47 pares: schema, hashes ordenados de todas as linhas e estados de sequências iguais à proteção anterior. Nenhum novo export ou restore.
- 1041 fontes locais e inventário remoto de código/serviços/crons consultados: mesmos vínculos/seletores do inventário aprovado, nenhum novo consumidor dos alvos identificado no recorte.
- Executor selado, confirmação separada, canário de restore e de original, ordem congelada: 47 restores de prova, depois 47 históricos. DROP sem FORCE, sem término de conexão, sem alterações de usuário/grant/HBA.
- Cada ação teve intent durável, verificação nome/OID, ausência e journal. Após 94 ausências e nova conferência das cópias preservadas, canário de unlink e os demais 93 plaintexts; nenhum diretório removido.
- 18 testes do controlador, repetidos após as correções, e 9 testes adicionais da classificação de estatísticas: 27 casos distintos. Testes destrutivos foram mocks; execução real ficou restrita ao manifesto.

## Falhas recuperadas e causa

1. **Duas pausas preventivas nos prefixos 50 e 62.** A guarda de DML agregado detectou mudanças em dois candidatos. No primeiro, `pg_statistic` respondeu por 7 inserts e 18 updates; no segundo, por 7 inserts. Foram observados autoanalyze recentes dos catálogos compartilhados e ausência de DML nas tabelas de negócio; nova comparação integral de schema/linhas/sequências confirmou igualdade com os backups. A guarda foi refinada somente para essa reconciliação estrita, com recibo; OID/stats-reset, escrita de negócio, ausência de evidência ou diferença de conteúdo continuam bloqueando. Os prefixos concluídos não foram repetidos. Selos v1/v2/v3 e erros preservados.
2. **Timeout antes do primeiro unlink.** Nenhum intent ou arquivo excluído existia nessa tentativa. O erro foi registrado apenas como `TimeoutError`, sem frame da fase; o processo que eventualmente bloqueou a janela não foi capturado e não se atribui a causa a um worker específico. Inspeção de intents/journals e readback precederam a repetição segura, que concluiu. Essa limitação diagnóstica permanece explícita; não há falha operacional pendente. O aprendizado passou a exigir fase e frames sanitizados em timeouts futuros.
3. Uma leitura inicial do manifesto pelo helper paginado retornou somente 2000 linhas, causando erro de parse no coletor local. O arquivo completo foi lido e validado via shell antes de qualquer ação destrutiva; o manifesto permaneceu inalterado.

## Resultado e preservação

- 94/94 nomes-alvo ausentes, com journals local/remoto e intents exatos.
- Produção `mgs_finance` e 15 bases de QA/recuperação preservadas com nome/OID. Família financeira ficou com 16 bases.
- 94/94 plaintexts ausentes, diretórios pais e seus identificadores preservados.
- **47 dumps remotos e 47 cópias locais criptografadas preservados**, em dois hosts distintos, com hashes integrais novamente iguais. Mantidos também cinco arquivos privados adicionais de recuperação, provas, material GPG e backups anteriores fora do lote.
- Dash/PostgreSQL e gateways Zeus/Atena/Ares: mesmos PIDs observados; roles, memberships e HBA iguais; sem avanço de OOM do PostgreSQL; login HTTPS 200.
- O caminho de execução não efetuou escrita financeira na produção, restart, mudança de código produtivo, credencial, permissão, scheduler ou purga automática. Isto não afirma imobilidade de todos os registros produtivos durante atividade legítima de terceiros.
- Readback independente repetiu 94 ausências de bancos, 94 ausências de arquivos, 16 identidades protegidas, 47 hashes remotos, 47 hashes de ciphertext e cinco hashes privados adicionais.

## Espaço — medidas por host

Medida final do executor, com workloads dos hosts ativos:

- MatteiInc01: aumento líquido observado de **25.654.108.160 bytes (23,89 GiB)** livres; livre final **1.482.658.107.392 bytes (1380,83 GiB)**.
- VPS dos agentes: aumento líquido observado de **11.989.237.760 bytes (11,17 GiB)** na janela dos unlinks; livre final **51.277.754.368 bytes (47,76 GiB)**.
- O manifesto continha 21,51 GiB lógicos de bancos e 11,54 GiB alocados em plaintexts. Não são equivalentes aos deltas de filesystem; as variações líquidas incluem atividade concorrente. Não se atribui cada byte observado exclusivamente a esta limpeza.

## Evidências e continuidade

Raiz privada: `/root/.hermes/profiles/zeus/artifacts/storage-db-1579292079840825440/`.

- `retirement-approval-1579477534310006846.json` e manifesto original.
- `retirement-execution/execution-seal*.json`, `*-db-done.json`, `local/*-intent.json`, `local/*-done.json`.
- `retirement-execution/final-verification.json`, SHA256 `d882ecd2e485679bb8c2ed127c43808d8240276ffce15aab408c4adc495928eb`.
- `retirement-execution/independent-final-readback.json`.
- No remoto: `/home/zeus/mgs-finance-retirement-1579292079840825440/retirement-1579477534310006846/`, incluindo reconciliação do catálogo.

Supersede a pendência de autorização/execução do lote registrada em `reports/storage-db-protection-1579309749172707339.md`. A prova de proteção anterior continua histórica e válida, mas seus 47 restores já não existem; os backups retidos continuam recuperáveis mediante restauração autorizada. Não reaplicar DROP/unlink deste lote.

A iniciativa ampla permanece aberta para fechamento de tarefas/consumidores dos acervos e desenho/aprovação da prevenção diária. Os sete clusters locais restantes e as mídias continuam preservados. **Nenhuma rotina automática de limpeza foi ativada.**

Aprendizado persistido na skill Zeus `application-database-retirement-governance`, referência `runcloud-retirement-execution.md`: execução pós-confirmação, classificação de DML de catálogos, diagnóstico sanitizado de timeouts e distinção de espaço líquido/lógico. Inventário, checkpoints, audit e REPORT-INFRA compõem o fechamento registrado separadamente.
