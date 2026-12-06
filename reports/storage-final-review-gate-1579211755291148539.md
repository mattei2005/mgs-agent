# Continuação da qualificação — 31 backups históricos remotos

Autoridade preparatória: Rodolfo `1579211755291148539`, thread `1578246901164150859`, leitura nativa validada. **Estado atual: lote executado e validado sob confirmação `1579219255298367491`; fechamento em `reports/storage-final-review-execution-1579219255298367491.md`. Não reaplicar. A iniciativa integral permanece aberta.** O restante deste documento preserva a preparação histórica, quando ainda não havia exclusão ou confirmação; não representa pendência atual deste lote. Lotes anteriores encerrados não foram reaplicados.

## Progresso real e causa das classificações anteriores

- Dos 52 dumps GAM antes preservados, 18 têm importação completa com apply/verify positivos e recibos idempotentes `already_applied`. O filtro antigo aceitava apenas `applied`; isso era conservador, mas mantinha esses arquivos pendentes sem necessidade. Foram exigidos plano completo, zero blockers, mesma fonte/bundle, hash/tamanho e todos os recibos da mesma origem; parciais continuam fora.
- A busca ampliada consultou 69360 arquivos de evidência, sem erros, e encontrou vínculos para todos os 21 dumps antes classificados como sem origem. Vários estão sob `gam-email/` porque outros fluxos reutilizaram esse helper, não porque eram importações GAM. Desses, 13 passaram com backup verificado, publicação e browser produtivo positivos e relatório correspondente. Os demais não entram por inferência de nome ou por um `pass` genérico.
- Total qualificado: 31 arquivos `.dump` exatos, todos no MatteiInc01, 4233637888 bytes alocados (~3,94 GiB estimados). Não é economia já realizada nem espaço na VPS dos agentes.
- Permanecem 21 arquivos da coorte de52 fora deste lote; juntamente com27outros backups anteriormente retidos e1recuperação atual adicional, o manifesto protege49dumps. Isso não afirma que49seja o total de backups do servidor.

## Verificação do lote

- 80 arquivos remotos observados em4lotes persistidos:31alvos+49protegidos, SHA256 integral, tamanho e metadados estáveis, catálogos `pg_restore --list` legíveis. Nenhuma nova restauração materializada.
- Recuperação atual preservada: recibo da importação20261206T080318-0500 e dump do dia2026-12-05, fora dos alvos.
- Preflight real passou:193fontes remotas de aplicação/serviços/crons examinadas, zero seletores/consumidores encontrados; arquivos regulares de link único, sem symlink/mount/Git owner.
- 123arquivos locais de prova preservados por hash; nenhuma exclusão local. A cópia local do dump de20261204 ainda existente foi identificada e permanece fora do lote; não creditar sua retirada nem ampliar o manifesto.
- Dash e PostgreSQL ativos; inventário de63bancos, principal+62auxiliares, preservado e pinado por nome/OID. Sem DROP, export/restore, escrita financeira, restart ou alteração de cron.
- 4negativos de escopo recusados;31unlink exercitados somente com chamadas destrutivas mockadas. Entrada real `apply` sem aprovação final recusada antes de qualquer mutação.

## Identidade congelada

Raiz privada: `/root/.hermes/profiles/zeus/artifacts/storage-final-review-1579211755291148539/`.

- Manifesto `manifest.json`: `4f1ea6760859636f306fd880cde9412288d66b79bef0def908546951457be0f4`.
- Executor `package.py`: `c12ac1d5cdceb18b94f3224067f6485da9ba720c09486a2b2d050516560fb687`.
- Selo `seal.json`: `2445d226f25350183be12a687bd75b258dc42b722438d65c4d6e7da7aed74d48`.

Efeito irreversível: perda dos pontos históricos de restauração desses31dumps. Não são todos duplicatas. Produção, registros financeiros atuais, código, sessões, fontes, sidecars, provas e os49dumps protegidos permanecem. Confirmação limitada a arquivos; não autoriza DROP ou limpeza diária.

Após sim nativo à pergunta exata: registrar `final-approval.json` com actor_id/thread_id/question_message_id/confirmation_message_id/manifest_sha256/executor_sha256/native_readback_verified/explicit_final_confirmation. Conferir hashes e gates; rodar `package.py apply` uma única vez. Em falha/timeout, ler `status` e o journal remoto `/home/zeus/mgs-storage-final-review-1579211755291148539/` antes de decidir qualquer retomada. Pós-check independente exige igualdade exata journal↔manifesto, ausência dos31alvos, hashes dos49retidos, nome/OID dos63DBs e serviços/PIDs, espaço observado por host, audit/inventário/checkpoints/REPORT e Git.

## Qualificação restante — sem falsa conclusão integral

- 14clusters locais continuam presentes:12com capacidade de QA/leitores existentes ou armazenamento local padrão e2sync-browser sem recibo de lifecycle individual conclusivo. O teste é factoryfreshUUID, mas o recibo genérico positivo não prova o encerramento de ambas as instâncias. Não interpretar os14como todos dispensáveis ou indispensáveis para sempre.
- 62DBs auxiliares remotos atuais, 13979813650bytes lógicos: zero conexões nas amostras, mesmos OIDs. As8referências em7CLIs são allowlists de argumento de staging, não seleção automática de produção. Isso corrige a interpretação de dependência, mas não autoriza DROP nem resolve por si só cada estado histórico/recuperação.
- 57contadores transacionais ficaram iguais à coleta anterior;5avançaram. O diagnóstico adicional em3amostras não encontrou backends auxiliares e observou2commits em1base sem novas sessões ou alterações de tuplas; não afirmar escrita financeira, atividade humana ou causa específica. Não usar zero conexões instantâneo como prova de desuso permanente.
- 42raízes de trabalho dos agentes existem e foram reconciliadas com checkpoints atuais quando disponíveis. Conteúdo/arquivo remoto por bytes não foi recertificado nesta passagem; nenhuma proposta de apagar esses acervos. Histórico de inventário não é consumidor atual, mas recuperação arquivada também não pode ser presumida.
- A limpeza automática diária não foi ativada. Nenhum backup novo ou writer paralelo foi criado. A iniciativa-pai continua com donoZeus, sem pedir nova autorização genérica de investigação.

## Aprendizado persistido

Skill Zeus `vps-maintenance-and-backup-governance`, referência `full-vps-cleanup-inventory.md`: tratar idempotência comprovada e rastrear backups compartilhados entre tarefas antes de usar rótulos de diretório/status como conclusão. Manifestos históricos preservados; nenhum import/deploy repetido para corrigir classificação.
