# Continuação do saneamento — sete estados locais de teste qualificados

Autoridade preparatória: Rodolfo `344196393512075265`, mensagem `1579274039300726887`, thread `1578246901164150859`, identidade e contexto lidos no Discord. Dono único: Zeus. **Estado atual: lote executado e validado sob confirmação `1579280138602938479`; fechamento em `reports/storage-seven-execution-1579280138602938479.md`. Não reaplicar.** A iniciativa integral permanece aberta. O conteúdo abaixo preserva a preparação histórica, quando nada havia sido excluído; seus estados de aprovação pendente foram supersedidos pelo fechamento.

## Novo lote qualificado, já presente no levantamento anterior

Somente sete árvores PGlite na VPS dos agentes, sob `apps/finance-system/private/`:

- `network-month-1552101423754514465/stage-db-v7`
- `rate-propagation-1552079131628281897/stage-db`
- `notice-1569167402279764110/stage-db`
- `m2-share-1552317922892849192/stage-db`
- `expense-save-1552090743085076510/stage-candidate`
- `expense-save-1552090743085076510/stage-baseline`
- `save-perf-1552071425156845749/stage-db`

São sete estados de ensaio de seis alterações concluídas: vínculos mensais de redes, propagação de câmbio, comunicado de outubro, RevShare M2, salvamento de despesas (antes/depois) e desempenho do salvamento. **7162 arquivos + 189 diretórios = 7351 nós; 1457991680 bytes alocados/reclamáveis estimados (~1,36 GiB)**. Arquivos de link único, sem dupla contagem; não é economia já realizada.

### Por que a classificação mudou

A preservação anterior tratava leitores locais de ensaio com caminho fixo como dependência ainda pendente. A investigação separou os helpers históricos das rotas operacionais atuais: seis checkpoints de encerramento, 21 recibos positivos de stage/publicação/produção e journals committed confirmam a conclusão dessas mudanças. A conciliação M2 anteriormente pendente também foi encerrada por `1552327479627087913`; a fonte atual é `reports/finance-m2-settlement-1552327479627087913.md`.

A varredura atual de 1041 fontes de aplicação/scripts/serviços/crons não encontrou seleção dessas árvores nem de seus diretórios de tarefa. Nenhum processo referenciava alvos ou diretórios donos. Seis leitores históricos de stage, situados nas tarefas encerradas, foram explicitamente identificados e preservados como código/evidência; não são apresentados como leitores que continuarão reabrindo o estado apagado.

**Efeito irreversível:** os sete estados históricos exatos deixam de existir; não será possível reabri-los diretamente nos helpers antigos. Um futuro ensaio exige novo estado isolado preparado e validado. Não se promete replay idêntico nem restauração desses estados. A direção vigente permite aposentar testes históricos sem conservar cada versão única, desde que a operação atual e as provas necessárias permaneçam protegidas.

### Preservação e verificações

- Sete outros clusters locais fora do lote: cinco ainda selecionados por QA/default/latest e dois sync-browser sem vínculo individual de encerramento conclusivo.
- 185 arquivos protegidos conferidos por SHA-256: inputs, snapshots de trabalho, recibos, relatórios, código de ensaio e seletores de QA. A classificação não apaga seus diretórios pais, candidatos, backups ou inputs.
- Nenhum caminho `.hermes` selecionado, nenhum arquivo versionado no alvo, nenhuma alteração de código produtivo, sessão/browser, credencial, banco remoto, backup remoto, cache ou agenda.
- Duas capturas de metadados dos alvos coincidiram; preflight real passou, com serviços Zeus/Ares/Atena/Router ativos e login público da Dash HTTP200.
- Unidade falha histórica `mgs-hermes-cutover-1577938928885960705.service` reconciliada por audit/inventário como substituída pela ativação validada `1578057603550814320`; não foi reiniciada nem ocultada.
- Seis negativos de escopo recusados; apply sem aprovação recusado antes de mutação. Ordem dos 7162 unlink/189 rmdir exercitada **somente com chamadas destrutivas mockadas**; metadados de todos os alvos e hashes protegidos iguais depois. Zero exclusões reais.

## Identidade congelada

Raiz privada: `/root/.hermes/profiles/zeus/artifacts/storage-qualification-1579274039300726887/`.

Manifesto `manifest.json`:
`062d7b5edf1b0b9cf798bdab24eb04b20cf5081a50c5e6f4a98ee61081b467dc`

Executor `package.py` e índices estão vinculados em `seal.json`. Após confirmação nativa exata: registrar final-approval com autor/thread/pergunta/resposta e hashes; rerodar preflight; executar apply uma vez; conferir journal por conjunto/tipo/contagem, ausência, preservação, PIDs/HTTP e espaço observado. Em timeout/falha, somente status/post e diagnóstico do trecho restante, nunca replay cego. Nenhuma aprovação anterior cobre este lote.

## Saldo independente — não encerrado por este lote

1. **62 bancos auxiliares remotos:** inventário live, 13979813650 bytes lógicos (~13,02 GiB), todos sem conexões nas amostras; 63 identidades nome/OID incluindo produção iguais à coleta anterior. Sete CLIs contêm oito nomes em allowlists explícitas, não seleção automática de produção. A leitura não executou DROP/export/restore/escrita financeira. Varredura de lineage concluída em 23919 fontes declaradas, zero erro de leitura e 440 arquivos grandes excluídos; localização de relatórios/recibos não equivale à qualificação de todos os bancos. A análise diferencia publicação final de preflights e reconhece sucessores de checkpoints antigos, mas ainda não há lote DROP aprovado/preparado.
2. **42 raízes dos agentes:** conteúdo medido e separado em mídia, provas, snapshots, bibliotecas e caches; 11 raízes com correspondência de checkpoint e 31 sem correspondência nesse join. 295 arquivos ainda presentes têm metadados iguais aos bindings históricos de arquivo remoto. Isso **não** é recertificação atual do provedor nem fechamento de tarefa; nenhum foi adicionado ao lote. Raízes scratch em uso e caches permanecem fora. Não chamar todo o saldo indispensável nem duplicata descartável.
3. **Prevenção diária:** não ativada; continua posterior ao saneamento/gate próprio. Não houve novo backup integral, restore, cron, writer paralelo ou alteração de retenção.

## Recuperação de ferramentas e aprendizado

A primeira busca ampla de lineage excedeu180s, sem processo sobrevivente. Foi substituída por índice persistido e lotes limitados; cobertura final verificada por índices únicos, sem reaproveitar uma varredura incompleta como prova negativa. Dois problemas de apresentação/parsing (JSON paginado e lista versus objeto) foram corrigidos sem acesso de escrita à produção. O subcomando de help do controlador foi corrigido antes da gravação de checkpoints.

Skill Zeus `vps-maintenance-and-backup-governance`, `references/full-vps-cleanup-inventory.md`: distinguir leitor histórico de tarefa encerrada de QA corrente; preservar provas/inputs e declarar perda de reabertura histórica, sem prometer replay. Readback confirmou uma ocorrência. Artifacts de investigação foram criados pelo próprio trabalho e não integram a economia proposta.
