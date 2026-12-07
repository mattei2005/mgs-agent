# Saldo de armazenamento — 62 bancos classificados e arquivo de mídia recertificado

Autoridade de investigação: Rodolfo `344196393512075265`, mensagem `1579292079840825440`, thread `1578246901164150859`; leitura nativa validada. Estado atual: **proteção47/47concluída sob confirmação `1579309749172707339`; fechamento em `reports/storage-db-protection-1579309749172707339.md`**. Não repetir exports/restores. A análise e a proposta abaixo preservam o histórico anterior à confirmação; somente sua pendência de autorização foi supersedida. O novo gate destrutivo está no relatório de fechamento e exige outra confirmação. Lotes anteriores encerrados não foram repetidos. Dono únicoZeus; iniciativa integral aberta.

## 1. Bancos auxiliares — fato, causa e ação

**Fato confirmado:**63identidades nome/OID no MatteiInc01, incluindo `mgs_finance` produtivo e62auxiliares. Todos62foram lidos estruturalmente em7lotes persistidos: tabelas, colunas/tipos, tamanhos, contagens selecionadas e timestamps de eventos; sem retornar valores financeiros, senhas, hashes de login, tokens, MFA ou textos de consultas. As62bases contêm cenários e células-fonte; não são apenas bancos vazios.

**Partição exata:**
- **47 candidatos à aposentadoria, bloqueados na prova de recuperação:**11728914481bytes lógicos (~10,92GiB). Fontes de tarefas/publicações e scripts históricos vinculadas individualmente em `database-disposition-final.json`. Candidato não significa DROP pronto.27dessas bases têm tabelasMFA; várias guardam sessões e estados financeiros históricos.
- **15 preservados por capacidade atual de QA/restore:**2250899169bytes lógicos (~2,10GiB).13são selecionados por testes atuais com nomes fixos,1pela opção `--stage` do runner mensal e1é `mgs_finance_restore`, preservado no contrato de recuperação e helper nativo. Não afirmar que essas cópias terão de existir para sempre; sua substituição exige validar outro caminho de ensaio.
- **Produção `mgs_finance`: fora de qualquer proposta de export/restore/descarte desta etapa.** O conjunto protegido do plano é produção+15auxiliares.

**Dependências:**1041fontes locais de aplicação/scripts/serviços/crons e117fontes remotas revisadas, sem processo selecionando as bases auxiliares nas amostras. Os8nomes presentes em7CLIs remotos são seleção explícita/allowlists de stage, não todos consumidores produtivos. O runner mensal usa `mgs_finance` no agendamento e sua base própria somente com `--stage`; ambos os fatos foram distinguidos. TestesPGcorrentes ficaram protegidos, em vez de confundir sua dependência com menção histórica.

**Atividade:**as amostras anteriores à inspeção individual não mostraram backends auxiliares. Uma base teve+2commits sem avanço de sessões ou tuplas inseridas/alteradas/excluídas; causa não atribuída. Posteriormente, o próprio auditor abriu conexõesSELECT-only nos62candidatos para a inspeção, sob timeout; esses contadores não são tratados como uso empresarial. Não existe prova de desuso permanente só a partir dessa janela.

**Proteção necessária:**o backupDR rotineiro exporta explicitamente a base produtiva, não as62auxiliares. Não foi provada recuperação exata de todos os estados atuais das47candidatas por seus dumps históricos. Aplicar `application-database-retirement-governance`: autorização da etapa reversível de backup/restore antes de qualquer proposta destrutiva. Nenhum novo backup/export/restore foi executado.

## 2. Proposta reversível preparada — não executada

Arquivo privado: `/root/.hermes/profiles/zeus/artifacts/storage-db-1579292079840825440/backup-restore-plan.json`.

SHA256 do plano:
`2e11269cd7a7828a9cec6a36f4f98b3aeb13002dcd77e5692c1406ebd20918b1`

Escopo: somente47fontes com nomes/OIDs exatos,47nomes novos de restore `mgs_finance_retire_1579292079840825440_01` até `_47` explicitamente enumerados, diretório remoto `/home/zeus/mgs-finance-retirement-1579292079840825440` e recovery local privado no pacote. Readback comprovou que os novos nomes/diretórios não existem.

Ação proposta:
1. Revalidar identidades/dependências/saúde e capacidade; um executor, canário primeiro, depois sequência unitária.
2. Exportar cada base auxiliar para custom dump com acesso privado; transferir e comparar SHA256 real.
3. Gerar cópia criptografada com a chaveDR existente; validar decifragem/hash pela recuperação canônica, sem criar/alterar credenciais.
4. Restaurar somente nos novos nomes isolados; comparar schema, contagens e hashes por linha/documento com agregação de hashes curtos, jamais JSONB gigante.
5. Preservar originais, dumps e restores; nenhum DROP, exclusão de arquivo, novo usuário/grant, endpointHTTP, restart ou cron. A retirada dos originais e dos artefatos de ensaio exige outro manifesto/confirmacão exatos após a prova.

**Impacto:**o armazenamento aumenta temporariamente;10,92GiB é o tamanho lógico das fontes, não uma economia obtida nem previsão do tamanho dos dumps. Modelo por fases inclui dumps remotos+restores e cópias locais plaintext+criptografadas+decifradas. Limites de parada escolhidos:até64GiB adicionais remotos com100GiB de reserva;até24GiB locais com20GiB de reserva. Esses tetos não são estimativas de consumo; os tamanhos reais serão medidos por unidade, sem limpar nada para forçar espaço. Preflight de capacidade passou. Host remoto tinha1475221884928bytes livres; PG18.6 e ferramentas existentes disponíveis.

Restauração é isolada por **banco/dados**, não por processo/recursos: compartilha PostgreSQL com produção, MemoryMax3GiB observado. Por isso, uma unidade por vez, hashes limitados e parada por saúde/pressão de memória; não alterar limites de serviço. HBA atual permite `mgsfinance` somente em `mgs_finance`/`mgs_finance_restore`, rejeita os demais usuários e TCP; os nomes novos usam administração existente `mgs_pg`, sem ampliar grants/HBA. Autorização de backup/restore não autoriza exclusão.

Plano validado com8negativos de escopo (redução, produção, OID, colisão de restore, diretório, paralelismo, liberação deDROP e host). Trata-se de validação de proposta, **não teste de execução de um export/restore**.

## 3. Acervos — avanço independente real

-295arquivos locais foram novamente lidos por SHA256 e vinculados aos bytes esperados.
-247IDs lógicos/247provedores únicos passaram pelo resolvedor nativo de arquivo, mantendo guardas deACK/owner/ancestralidade/stock, mais download integral em streaming e SHA256/tamanho iguais. Identidade exclusivamenteSA canônica `mgsagent@mgs-core-prod.iam.gserviceaccount.com`; somenteGET, zero escrita/movimentação noDrive.
-Todos295arquivos locais permanecem. A lacuna de integridade/recuperação remota dessa coorte foi resolvida; **isso não conclui o encerramento individual das tarefas ou a eliminação de consumidores locais**. Nenhuma mídia foi promovida a lote destrutivo apenas pelo hash remoto. As42raízes do levantamento continuam delimitadas; não é prova do arquivo de todos os demais arquivos nelas.

## 4. Saldo local e prevenção

Os cinco conjuntos de QA locais e os dois sync-browser sem recibo individual permanecem fora de exclusão. O teste de sync geraUUID, mas sua saída positiva não registra o caminho/UUID do banco; não inventar correspondência entre um recibo genérico e ambas as instâncias. Melhorar identificação de outputs pertence à futura prevenção, não a um rewrite incidental do teste atual.

Rotina diária não ativada. Zero bancos criados/removidos, zero exports/restores, zero exclusões locais/remotas, zero escrita financeira ou mudança produtiva neste pedido. Este resultado não encerra o saneamento integral.

## 5. Recuperação e aprendizado

A comparação inicial de OID falhou porque `row_to_json(oid)` produziu string e o inventário anterior usava inteiro. Raw preservado; conversão validada mostrou63identidades iguais, sem recriação de banco. Nenhuma ação corretiva de produção foi feita. Skill Zeus `application-database-retirement-governance` atualizada: normalizar tipo deOID, persistir observação antes deassert, capturar estatísticas antes das conexões do auditor e não imprimir trechos amplos com literais de credencial. Readback/mirror devem compor o fechamento. Fontes e resultados privados ficam foraGit; relatório, contexto e registros canônicos seguem auto-versionamento.
