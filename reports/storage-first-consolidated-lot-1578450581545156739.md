# Saneamento integral — primeiro lote consolidado preparado

Autoridade preparatória: Rodolfo `1578450581545156739`, thread `1578246901164150859`, direção `context/storage-full-cleanup-daily-prevention-20261204.md`.

**Estado atual:** lote executado e validado sob confirmação `1578484597778292748`; fechamento em `reports/storage-execution-1578484597778292748.md`. Não reaplicar este gate. A iniciativa integral permanece aberta e a prevenção diária não foi ativada.

**Estado histórico desta preparação:** primeiro lote multi-host com gates reais aprovados, antes da confirmação e com zero exclusões naquela etapa. Os testes e hashes abaixo preservam essa preparação; não são uma pendência de execução atual.

Evidências privadas: `/root/.hermes/profiles/zeus/artifacts/storage-qualification-1578450581545156739/`.

## Escopo congelado

Manifesto `package-manifest.json` SHA256 `9834786b1d698cbff2ae986b20451e0f8c1f3d8196101a0c78b8c0251cb5fd49`.
Executor `package.py` SHA256 `25e19c7391a87b36b7be3a04b0eaaccc7c3fbd9cc3830580766580537a79f53f`.
Selo de254helpers/leitores `package-seal.json` SHA256 `4af2b9eb09bb5985b35d0eac14b3ce791e9ee5d9634ef7322e787c769a7d28c0`.
Engine remoto SHA256 `7e052b9e69b3cca32c04358d58bdcbbe375b30e5e4201cce3b2f3f83e025c106`.

### VPS dos agentes

-140cópias JSON já qualificadas, com14primários preservados;
-18diretórios de bancos locais de teste das seis tarefas encerradas floor-brl,usd17k,usd-display,joe-exception,conference-usd,finc-rede2;
-158alvos primários; índice completo19017nós=18531arquivos+486diretórios;
-estimativa inode-aware5423300608bytes, aproximadamente5.05GiB brutos; a preparação nova criou42696704bytes de evidências, resultando em aproximadamente5.01GiB líquidos estimados contra o início desta passagem (não é economia observada);
-zero alvos tracked/symlinks/mounts; arquivos com link único;
-18recibos de testes pass preservados, sem consumidores de código/cron encontrados para esses18clusters; tarefas publicadas e validadas;
-25outros clusters preservados via26110nós de metadados;38arquivos protegidos por hash; perfis/produção/código preservados.

Os18clusters são estado histórico gerado em testes e não duplicatas comprovadas. Sua retirada perde os estados exatos desses testes; relatórios, fontes e testes atuais permanecem. Os140JSON podem ser reconstruídos dos14primários para replay do candidate antigo. Não afirmar restauração integral das bases antigas.

### MatteiInc01 — servidor real da Dash

-68arquivos exatos `mgs_finance-before.dump` de importações históricas GAM encerradas;
-estimativa12104323072bytes, aproximadamente11.27GiB; zero diretórios;
-cada SHA256/tamanho concorda com recibo de importação/rehearsal/apply/readback concluídos; catálogo pg_restore legível;
-preservados o último dumpGAM+51outrosGAM(30parciais/pendentes e21sem vínculo suficiente), todos os outros79dumps e demais classes;
-nenhum DROP, nenhuma alteração de usuário/grant, configuração ou dado de produção;
-Dash/PostgreSQL ativos; nenhum processo consumindo os68arquivos.

Perda: restauração aos estados históricos anteriores àquelas68importações. Preservar os dados de produção, recibos, sidecars, última recuperação e demais backups não equivale a manter esses68estados. `pg_restore --list` é legibilidade do arquivo, não nova restauração materializada.

## Qualificação e testes

-314858fontes da coorte explícita consultadas em lotes persistidos, zero erros registrados. Matcher separa UUID/absoluto de leitor relativo ao dono; negativo stage-db versus stage-db-v7 passou. Não ler páginas PostgreSQL como texto.
-63DBs reais remotos inventariados:principal+62auxiliares.117fontes remotas consultadas;7arquivos atuais contêm allowlists/seletores de DBs de ensaio; três amostras sem conexões nos auxiliares. Isso não autoriza DROP.
-43clusters locais reconciliados;18com factory nova por UUID, recibo positivo e tarefa encerrada entraram;25fora do lote continuam preservados por QA/seletores/linhagem ainda a resolver.
-120dumpsGAM reconciliados com165recibos locais:68encerrados,30parciais/pendentes,21sem vínculo suficiente,1último preservado.
-69arquivos remotos (68alvos+último retido) tiveram hash integral, tamanho, estabilidade e catálogo verificados em três lotes persistidos. O gate remoto repetiu a verificação real.
-Gate local em duas passagens consistentes separadas por intervalo;4negativos de escopo recusados; apply sem confirmação final recusado.
-Ordem de19017unlink/rmdir locais e68unlink remotos exercitada com TODAS as chamadas destrutivas mockadas;140JSON e18árvores reais permaneceram presentes. Não descrever simulação como remoção.
-Executor único, índices exatos, journals com fsync, marcador exclusivo, preservação, pós-check separável e bloqueio de replay. Falha de transporte depois do início exige status/journal, não repetir apply.

## Execução depois da confirmação

Ler pergunta e resposta nativas, verificar autor/thread/hash/ausência de hold. Criar `final-approval.json` com actor_id/thread_id/question_message_id/confirmation_message_id/manifest_sha256/executor_sha256/native_readback_verified/explicit_final_confirmation. Revalidar o selo contra os hashes acima, sem editar gates para obter PASS. Rodar `package.py apply` uma vez em foreground com até600s. O executor realiza preflight remoto e local antes de qualquer remoção; remove nós locais exatos, valida, depois os68remotos. Uma falha parcial mantém responsabilidade aberta; consultar `package.py status` e receipts e retomar somente a etapa autorizada faltante sem replay dos nós já removidos.

Depois: comparar journals/índices por conjuntos/tipos/contagens, ler resultado remoto real, rodar pós-check preservado, medir df por host, inventário/audit/REPORT/readback/Git. Não anunciar5.05GiB/11.27GiB como economia observada antes disso.

## Restante do objetivo — não esconder como concluído

-25clusters locais restantes: diferenciar leituras atuais de QA, snapshots técnicos históricos e fontes familiares; não chamar todos indispensáveis.
-51GAMretidos e79dumps de outras classes: faltam vínculos/encerramento/recovery por conjunto; não descartar por data.
-62DBs auxiliares e stages remotos: resolver seletores/defaults e dono da rotina. Zero conexões e nomes de teste não bastam; DROP tem gate próprio.
-Mídia/evidências, runtimes/alternates, Git e caches: manter as rotas de qualificação previstas. Nada neste lote inclui perfis, acervos ou repos inteiros.
-Prevenção diária: somente depois do saneamento; nenhuma regra/cron foi ativado ou alterado.
