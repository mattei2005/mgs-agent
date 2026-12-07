# Acervos e prevenção — revisão delimitada e proposta de descarte

Autoridade preparatória: Rodolfo `344196393512075265`, mensagem `1579499689802338305` (“ok pode seguir”), respondendo à proposta `1579499628347265026`, thread `1578246901164150859`; leitura nativa Discord confirmada. Escopo: investigar acervos, qualificar descarte e preparar prevenção em simulação. **Não autoriza exclusão nem implantação de retenção automática.**

## 1. Cobertura e limites

- Reutilizado o inventário de42raízes; novo censo delimitado observou20,365GiB alocados. Esse número é ocupação, não economia disponível.
- Qualificação arquivo a arquivo dos295objetos locais que já tinham vínculo de arquivo remoto.86passaram;209continuam preservados, com motivo individual registrado.
- Referências consultadas em317553fontes, suplemento de1094fontes de scripts dos perfis/repositório/coletor,26542documentos do engine/audit e controles locais. Esses conjuntos podem se sobrepor: **não somar os números como arquivos únicos.**14arquivos grandes inicialmente excluídos foram lidos em streaming para referências exatas, sem imprimir conteúdo financeiro ou credenciais; zero referências de alvo nesses14.
- Somente caches já pausados foram mensurados; nenhum foi promovido a descarte. Processos observados referenciavam scratch protegido, não os86alvos.
- Resultado por raiz:3raízes com lote parcial de arquivos;5raízes de cache fora do descarte;12preservadas por dependência/recuperação ainda não fechada;22com evidência histórica/estado ainda sem reconstrução e fechamento suficientes. Não se afirma que todos os bytes das42raízes foram certificados como necessários ou aposentáveis. **A revisão integral da iniciativa-pai continua aberta.**

## 2. Lote preparado — exige confirmação crítica própria

Origem: subconjunto recém-qualificado dos acervos já apresentados, não resíduo criado por esta análise.

-54vídeos de execuções diárias CPV concluídas.
-20vídeos/cópias de seleção do lote CPV misto encerrado e sua sucessão de QA validada.
-12vídeos do lote CPV C32–C35 concluído.
-Total:**86arquivos locais individuais**,743518208bytes alocados (**709,07MiB;0,692GiB**). Nenhuma pasta, script, JSON, banco, estado de campanha ou arquivo remoto faz parte da exclusão.

Manifesto SHA256:
`04370fafeb82f54aca050ac5fe13950b68fd2bddc15aba709cda74c6cae62bb8`

Provas:
-84IDs lógicos/providers únicos resolvidos pelo consumidor nativo e lidos integralmente pelaSA canônica; SHA256/tamanho iguais aos86arquivos locais. Repetições locais explicam86caminhos para84provedores.
-21fontes de fechamento conferidas por hash, incluindo estado de execução, finalização e sucessões explícitas. O stale `POSTPROCESS_PENDING` de21/08 foi reconciliado com o recibo `COMPLETE_VALIDATED`, sem reexecutar campanhas.
-295hashes locais conferidos:86alvos+209preservados. Complemento dos três workroots congelado:368nós retidos, sendo328arquivos com hash e40diretórios. Todos permanecem fora da exclusão.
-Preflight real: fingerprints completos, nlink1, ausência de descritores abertos, vínculos simbólicos nos roots delimitados e mounts sobre alvos; fontes de fechamento iguais. Produtor diárioCPV continua pausado por configuração já existente, sem mudança de agenda.
-Oito testes negativos recusam redução de escopo, hash/inode alterado, diretório, ativação recorrente, ator errado, remoção de proteção e alteração de evidências.

Efeito de uma futura aprovação: retirar somente as cópias locais redundantes. As mídias, IDs, estoque, linhagem, provas e campanhas ficam preservados no provedor/Meta. Reabrir a cópia local exigirá download dos mesmos bytes pela rota canônica; não se promete reconstrução automática de todo o workspace histórico. Os arquivos ainda existem; **economia efetiva nesta etapa:zero**.

## 3. Mídias preservadas — lacuna exata

-3arquivos em workroot compartilhado com pedido explicitamente suspenso: falta fechar a fronteira por asset.
-9do ensaio moto: falta vínculo exato entre o pedido falho e a correção aceita para aquela cópia.
-4de geração/QA: sem recibo terminal correspondente de campanha.
-13em investigação com múltiplos requests/recuperações: falta fechamento inequívoco por arquivo.
-11com estado canônico `COMPLETE_POSTPROCESS_FIRST_DELIVERY_PENDING`.
-35de análise/prestage sem entrega terminal comprovada.
-30do fluxo legado com leitores de retry/ativação e fronteira por execução ainda não encerrada.
-104referências Meta Library: pertencem a snapshots/baselines; arquivo remoto íntegro não prova aposentadoria de cada baseline local.

Essas209mídias não foram chamadas de inúteis nem de permanentemente indispensáveis. São preservadas até resolver os predicados, sem reativar pedidos suspensos, mudar campanhas ou pedir que o CEO julgue nomes técnicos.

## 4. Prevenção — causa rastreada, candidato e simulação

### 4.1 Importação GAM

**Problema:**o produtor pode reutilizar um dump remoto e ainda assim transferi-lo integralmente para cada novo diretório local.

**Causa comprovada:**`finance_gam_revenue_sync.py:backup_before` testa a existência remota, mas sempre executa transferência e `run_dir/mgs_finance-before.dump` antes do apply/readback. O housekeeping existente governa nomes `.bak/.backup/.old/.orig/~` e famílias específicas; não cobre esse `.dump` por simples extensão.

**Estado atual:**8dumps locais,1,676GiB alocados;8hashes SHA256 realmente lidos e distintos.3resultados são `partial_applied` e5`applied`; todos foram preservados. Portanto, **não existe economia imediata demonstrada por deduplicação entre esses8arquivos**.

**Candidato inativo testado:**armazenamento protegido por SHA256, mantendo o pathname esperado por cada execução por hardlink. Duas execuções sintéticas com os mesmos bytes realizaram um download e compartilharam um inode; bytes diferentes permaneceram separados. Dez testes passaram, incluindo replay idempotente, raiz indevida antes do transporte, divergência de arquivo existente, tamanho/hash inválidos, symlink e reserva de disco. Não houve chamada real de importação nem alteração no produtor.

Limite:isso evita repetição de cópias iguais, mas não limita versões diárias realmente diferentes. Retenção histórica exige sua própria política e confirmação; não foi instalada.

### 4.2 Política candidata e monitoramento

- Mídias: janela proposta de revisão após7dias do fechamento comprovado, arquivo remoto íntegro, ausência de consumidor e evidência compacta preservada; aprovação exata antes do descarte atual.
- Dumps financeiros: revisão proposta após7dias local/30dias remoto, mínimo de2conjuntos de recuperação validados e preservação de casos parciais/falhos/abertos. **Esses prazos são pontos de revisão, não ordens de apagar.** Orçamentos de aviso propostos:10GiB locais/30GiB remotos para essa família; não autorização para reduzir backups.
- Ensaios futuros: UUID e lista exata de outputs, recibo externo ao workspace, recursos encerrados e validação positiva; nenhum DROP genérico.15QA e7clusters atuais permanecem protegidos.
- Reutilizar monitoramento já existente:VPS a cada5min e RunCloud a cada2h, confirmados no crontab. Não criar monitor duplicado nem mudar cadências nesta preparação.75%/85% já são os limiares do monitor local; a proposta acrescenta reserva por host, orçamento por produtor e projeção somente com série sustentada.
-16testes do avaliador puro passaram. Simulação real:86propostas de confirmação,209mídias preservadas e8dumps preservados. Nenhum DELETE, mudança de cron ou envio de alerta de teste.
- Snapshot de avaliação:VPS76,15%,49347518464bytes disponíveis; MatteiInc01 17,09%,1482177421312bytes disponíveis. O warning local de disco é compatível com o monitor existente, sem notification pendente no readback; não é falha do avaliador. Sem série sustentada nesta etapa, não foi inventada taxa de crescimento ou prazo de lotação.

**Aceite atingido:**modelo de decisão e candidato técnico testados. **Não atingido/não autorizado:**implantação no produtor, canário financeiro produtivo, observação de recorrência e limpeza automática. Esses estados não são equivalentes.

## 5. Preservação, falhas preparatórias e governança

Permanecem intactos os47backups remotos+47ciphertexts da aposentadoria anterior, produção+15QA,7clusters locais, perfis/sessões/memória/navegadores/modelos, caches pausados e todos os materiais fora do manifesto. Nenhum novo banco, export de produção, upload ou compartilhamento foi criado.

Três erros locais de preparação foram corrigidos antes do gate:mistura str/bytes na expressão de streaming, ramo de classificação não enumerado e sintaxe de um resumo ad hoc. Nenhum gerou operação produtiva ou exclusão; as coletas/qualificação e testes finais passaram. O pacote inclui aproximadamente45MB de evidência/fixtures criados por esta análise; não são economia preexistente. Os fixtures são sintéticos e permanecem inventariados, sem limpeza implícita.

Artefatos privados em `/root/.hermes/profiles/zeus/artifacts/storage-media-1579499689802338305/`: `review-disposition.json`, `qualification.json`, `media-stream-readback.jsonl`, `media-retirement-manifest.json`, `media-retained-complement.json`, `media-preflight-tests-v2.json`, `prevention-policy-draft.json`, `prevention-simulation-v2.json`, candidato GAM e testes.

Aprendizado persistido na referência `backup-retention-scope-and-redundancy.md` da skill `vps-maintenance-and-backup-governance`:vínculo de fechamento por arquivo, cobertura dos scripts dos perfis, limites da deduplicação de dumps e reuso dos monitores existentes. Inventário/checkpoints/audit/REPORT-INFRA fecham a preparação, sem encerrar a iniciativa-pai.

**Próxima decisão:**confirmar somente o manifesto de86arquivos locais. Não combinar essa resposta com autorização de retenção automática ou deployment do candidato GAM. Nova execução exige readback fresco do arquivo remoto, do alvo e do estado do consumidor; nunca reusar os gates de exclusão de bancos já encerrados.
