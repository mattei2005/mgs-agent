# Financeiro — auditoria de acúmulo e prevenção

## Autoridade, estado e fonte

Rodolfo `344196393512075265`, thread `1577695660730486892`, mensagens `1578231254954934377` e `1578231331949912107`: medir backups e Financeiro remanescentes, explicar crescimento e auditar os produtores para preparar limpeza automática. Esta autorização cobre auditoria/preparação; não aprova excluir novos alvos, alterar dados financeiros nem ativar política destrutiva recorrente.

Diagnóstico local de 2026-12-03 21:10 EST concluído. Fonte compacta: `data/finance-storage-audit-1578231331949912107.json`. Censo de metadados sem seguir links, por inode e dispositivo, sem erros nas sete raízes registradas. Não é novo censo de todo o host nem validação de descarte/integridade de todos os backups. Nenhuma exclusão ou alteração de produção/scheduler nesta auditoria.

## Ocupação atual, não soma de lotes apagados

- Financeiro local: 36,95 GiB; 58 clusters PostgreSQL/PGlite isolados somam 11,882 GiB. A existência de PG_VERSION/base/global identifica clusters, não 58 bancos de produção nem 58 alvos dispensáveis.
- SQL/archives Financeiro: 9,234 GiB, incluindo 69 dumps (6,779 GiB), 13 tar (2,340 GiB) e outras classes pequenas. Os 231 arquivos SQL ocupam aproximadamente 0,001 GiB e incluem código de schema, não são 231 backups.
- Demais evidências: 15,677 GiB, principalmente 44.883 JSON/JSONL (14,543 GiB), mais código/evidência auxiliar e metadados. Classificação por extensão não é prova de duplicação.
- Código/dependências, inclusive as cópias encontradas: aproximadamente 0,158 GiB. Identificados 45 diretórios candidate/stage; são uma vista sobre os grupos acima, não bytes extras.
- Raiz secure-backups: 9,630 GiB; inclui recuperação Hermes 6,137 GiB, dos quais 5,439 GiB pertencem ao conjunto da última atualização. O resto inclui cápsulas históricas e evidências, não necessariamente backups redundantes.
- Raiz mgs-agent/backups: 5,003 GiB, com safety e backups operacionais; o principal safety compactado mede 2,297 GiB. Essas classes não receberam autorização latest-one por implicação.
- Pacote DR local retido: 1,992 GiB, dentro de tmp (2,055 GiB total). Não somar pacote e diretório.
- Relatórios locais: 9,695 GiB, dos quais pagamentos Meta ocupam 8,861 GiB. Não são o banco do dashboard.
- Perfis/agentes não estão cobertos pela soma das sete raízes; medições du de descoberta são não aditivas em relação a outros scans/hardlinks.

## Crescimento histórico demonstrado

Baseline pós-limpeza de 17/11/2026 às 19:53 EST: 121,97 GiB usados, 63,30%, mesmo filesystem de 206.900.281.344 bytes. Antes da limpeza de 03/12: aproximadamente 91,60%; aumento líquido de 54,519 GiB em 16 dias. Não tratar 60% arredondado como baseline exato.

A comparação dos censos por mesmas categorias, anterior à limpeza final de 17/11, atribuiu: Financeiro +16,097 GiB; backup update Hermes +10,827 GiB; relatórios de pagamentos +4,923 GiB; tmp MGS +3,983 GiB; dados operacionais +3,517 GiB; scratch Zeus +3,400 GiB; checkouts Hermes +2,846 GiB; perfis +1,892 GiB; demais diferenças constam da fonte. A ponte entre o censo histórico e o pós-limpeza equivale a 2,549 GiB e permanece separada; não somar essas quatro categorias como explicação integral dos 54,519 GiB. Fonte: scratch/vps-growth-evidence-1578110170385350747.json e context/storage-consolidated-pass-20261117.md.

## Causas confirmadas no código atual

1. `tests/api.test.mjs:10,35-38`, `tests/catalog.test.mjs:5,18-19` e `tests/workspace.test.mjs:84-85`: criam banco em caminho novo por execução, a API também cria tar de restauração; finalmente fecham recursos, mas não removem o material. Os recibos históricos em caminhos fixos não são um inventário completo de todas as execuções antigas.
2. `finance_gam_revenue_sync.py:360-384,657-670`: pode reutilizar dump remoto, mas baixa novamente uma cópia completa local em cada execução que chega ao backup; o fluxo aplica, verifica e registra resultado sem política de retirada de predecessores.
3. Preparações/publicações conservam snapshots e cópias privadas locais. Exemplo inspecionado: `private/floor-brl-1577519937667342488/backup.py` gera um dump remoto, baixa para finance-before.dump e mantém backup-proof.json. Evidências JSON integrais ocupam muito mais do que apenas os recibos finais.
4. `scripts/housekeeping-bak-cleanup.sh`: limpeza genérica por marcadores .bak/.backup/.old/.orig, além da família hermes-profiles-backup*.tar.gz sob reports/hermes-updates. Não cobre os principais nomes de clusters, dumps e evidências privados do Financeiro. Cron presente não resolve essa lacuna.

## Plano de integração automática — preparado, ainda não ativado

1. **Testes futuros, prioridade:** integrar o adaptador já ensaiado aos produtores API/catálogo/workspace, sem mudar asserts financeiros ou contratos dos consumidores legados. Registrar por execução banco/tar e recibo externo; só limpar os artefatos dessa execução após todos os testes e teardown passarem. Falha, ausência de recibo, link, drift ou recurso aberto => preservar. O canário de dois alvos já concluído prova somente aquela exclusão isolada, não a ativação recorrente nem todos os testes futuros.
2. **Preparação de versões:** impedir cópia ampla da árvore private em novos candidates; fontes/fixtures entram por lista explícita e hashes. Manter uma fonte primária por conteúdo para JSON volumoso somente quando os leitores forem compatíveis e a reconstrução estiver comprovada. Guardar fontes, resultado final, hashes e proveniência; não apagar JSON indiscriminadamente ou reescrever recibos antigos. Estoque histórico precisa de manifesto separado.
3. **GAM:** manter o último fallback local totalmente aplicado/verificado. Predecessor só torna-se elegível após leitura de conclusão integral e verificação da cópia remota exata, sem consumidores. Parcial/falha/bloqueio permanece preservado. Censo atual: quatro dumps locais (0,690 GiB), sendo três resultados partial_applied com bloqueios e um applied integral. Resultado: nenhum desses quatro é novo candidato automático segundo a política proposta. Não reduzir o lote ao mais recente ignorando os parciais.
4. **Backups de alterações do Financeiro:** distinguir dump pré-mudança de teste efêmero. Exigir fechamento da publicação, manutenção do rollback necessário e prova de recuperação externa antes de retirar cópia local. Não inferir redundância do nome finance-before.dump.
5. **Controle de capacidade:** medir bytes por produtor e por execução; orçamento antes de testes grandes e alerta em 80%/85% conforme proposta anterior. Não interromper importação ou alterar finanças; primeiro release em observação, sem remoção, e uma confirmação consolidada para o pacote destrutivo recorrente exato após sua regressão.

## Preservação e conclusão

Não apagar meses fechados, tabelas, documentos importados originais, histórico auditável, credenciais, perfis, mídias, fontes ou recovery sem prova. O peso local medido não representa o tamanho do banco de produção remoto. Os 39 alvos antigos e o canário aprovado de dois itens permanecem lotes concluídos, não novas economias propostas.

Auditoria de causas/ocupação concluída; implementação de prevenção e revisão de estoque não concluídas. Não apresentar todos os 36,95 GiB como apagáveis. Dono da implementação: Zeus. Próximo resultado exigido: pacote de prevenção testado nos produtores reais, escopo/desenho de rollback congelados e uma decisão de ativação, sem pedidos de continue entre verificações técnicas.
