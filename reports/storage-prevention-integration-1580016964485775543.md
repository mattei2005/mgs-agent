# Prevenção GAM — integração testada, aguardando ativação

## Autoridade e estado exato

Rodolfo344196393512075265,thread1578246901164150859,mensagem1580016964485775543: **Continue**. Identidade/mensagem relidas nativamente. Isso autoriza a integração e validação preparatórias; não confirma a exclusão recorrente que ainda seria apresentada.

**Resultado:** pacote final preparado e testado;nenhuma instalação,alteração de cron,ativação automática,novo apagamento ou importação financeira. Lote47 continua concluído e não foi reaberto.

Fonte executável congelada: `/root/.hermes/profiles/zeus/artifacts/storage-prevention-1580016964485775543/activation-manifest-v2.json`.
SHA256: `aae9822f1f58578dc24056815249205ee29e34f9163d2b786d529e9cf7a370ff`.

O manifesto inicial `activation-manifest.json` e a alternativa de hook interno `candidate/finance_gam_revenue_sync.py` são históricos **supersedidos e excluídos da implantação**. As correções de integração final foram feitas antes de apresentar o gate ao proprietário.

## Implementação final

O código financeiro e a função de criação/transferência de backup permanecem byte-idênticos. A integração usa um **comando auxiliar após a execução nativa**,não um patch no cálculo/importador:

1. Duas entradas existentes de cron passam a chamar o wrapper. Preservam dias,minutos,stagger17s,argumentos e lockexterno;nenhum job novo. Os timeouts2700s/1500s continuam aplicados somente ao processo financeiro;auxiliar separado limitado a210s. O código de saída financeiro é preservado,inclusive erro/timeout.
2. Após retorno0,o auxiliar exige estado financeiro saudável e recibo real deimportação completa. Recebimento jáavaliado e saudável deduplica antes de resolver credenciais;slots adicionais não repetem a coleta porinércia.
3. O auxiliar usa a admissão compartilhada dafinance e olock exclusivo nativoGAM. Rejeita release desconhecido/ocupado sem acionar recovery de release. Não importa ouinvoca mainfinanceiro,caixa postal,SQL,pg_dump ouimportação.
4. Descobre somente `private/gam-email-runs/<run nativo>/mgs_finance-before.dump`. Vincula arquivo,plano,resultado,hash,tamanho,commit/readback e remoto esperado. Preserva symlinks,hardlinks,escopo estranho,arquivo aberto,dependência canônica,falha,parcial ouprova insuficiente.
5. Para elegíveis,prova remotaatual fazsomente stat,SHA256 e `pg_restore --list`. Reconfere alvos e duas recuperaçõesretidas antes de unlinklocal. Journal deintent/removal,readback deausência e reconciliação deinterrupção evitam replaycego. Sem cópia/download integral novo debackup.
6. Watchdogexistente recebe predicadoindependente ealias do wrapper parao mesmo estadofinanceiro. Falha doretentor não vira falsafalha deimportação. Logdiagnóstico separado guarda oúltimo ciclo;estado compacto/histórico limitado e journal deexclusões mantêm rastreabilidade. Não foi presumida rotação inexistente em `/etc`.

**Seis arquivos a instalar/atualizar**,todos enumerados com hashes antes/depois no manifesto:core,entrypoint,wrapper,healthpredicate,watchdogexistente epolítica. Apenaswatchdog jáexiste;importadorfinanceiro nãoé alvo. Recibo deautorização,estado/journal próprios e logúltimociclo serão criados apenasnaativação. Nenhuma credencial,permissão deusuário,gateway,site oubase financeira fazparte da mudança.

## Regra proposta

- Manter todos os backups completos dentro de **7dias**,contados dorecibo original de sucesso posterior aapply/verify,não donome/mtime dapasta.
- Manter pelo menos **duas recuperações completas de conteúdo distinto**. Duasnomes do mesmo dump não bastam.
- Remover apenas cópiaslocais completas antigas fora dessa proteção ecom contraparte remota atual comprovada.
- Preservar parciais,falhas,ambiguidade,dependências,leitores abertos econtraparte ausente. Esses casos podem continuarocupandoespaço;limpeza de emergência não éautorizada.
- Backups remotos,planos,resultados,memória/sessões,caches eoutrasclasses ficamfora.
- Aplicação vale para estoqueatual efuturo que passe nospredicados;hoje não háalvo elegível.

O cacheporhash/hardlinks da experiência anterior não entra:deduplicar bytesiguais não limita versõesdiárias diferentes,eenquanto uma política preserva todoshardlinks,umstore permanente impediria liberar espaço. A solução escolhida éretenção coerente dacópia própria do fluxo,sem mudar backup/finance.

## Provas executadas

**66testes aceitos da versão final**,contados/deduplicados por código:
-43tests core/coletor/escopo/recuperação/monitor;
-7tests estado,histórico,lock real,dedupe eprimeira falha de autorização;
-16tests wrapper,erros/timeouts,cron equivalente,falha silenciosa,readback deestado econcorrência demonitor.

Recibos: `core-activation-tests.json`, `state-tests-final.json`, `wrapper-release-tests.json`. Testes de candidatos supersedidos não foram somados. As exclusões positivas foram simuladas comcallback,sem unlinkreal de fixtures ou dados produtivos.

O **entrypoint candidato real** foi executado nointerpretador agendado `/usr/bin/python3`,sobre os arquivos reais,comlease/lock nativos,em `--preview`:
-9dumps locais,2067927040bytes únicos alocados;
-9preservados,0candidatos,0apagamentos;
-3parciais,2semcontraparte atual,2dentro de7dias,2últimasrecuperações distintas;
-6contrapartes completas examinadas:4comhash/tamanho/catálogo confirmados,2ausentes járeconciliadas com limpezas autorizadas anteriores. As3parciais ficamprotegidas antes da consulta remota;os7catálogos da rodadaanterior eramoutro recorte e não foram reutilizados comoprovaatual;
-importador,estados financeiros ecrontab preservados porcomparação;zero writes financeiros/remotos/scheduler;
-umaexecução completa do primeiroprobe integrado levou8,38s;amostra,não SLA.

Recibos reais `real-preview.json` e `frozen-entrypoint-preview.json`. Oúltimo confirma a versão core final;posteriores ajustes do wrapper/alias/log/timeouts foram cobertos pelostestes finais enão mudam core ouentrypoint depreview.

`check_activation.py` passou:6targets nãoimplantados oubaselineintacta,2linhascronoriginais,importadorinalterado,e rejeição da autorização antiga47/deContinue/ausência deaprovação. Todos os receipts privados ficam no pacote,sem anexos ouuploads.

## Monitoramento e limites

Reaproveita watchdog15min e seutransporte/outbox/dedupe existentes,semnovo cron oubootstrap de1Password paraalertas. Oauxiliar usaapenas o1Password canônico paraSSH e deduplica orecibo antes disso.

- Falha deexecução/prova/autorização geraestadofailed;primeira observação do watchdog seguearecuperação operacional existente.
- Recibo financeiro concluído semresultado correspondente daretensão édetectado apósgrace limitada5min;não basta logfinanceiroverde. Contenção de lock tem deferral explícito,sem inventar cobertura;persistência éescalada.
- Semciclo validado em36h:stale. Cincofalhas impedem tentativascegas;pendência não émarcada comorecuperada.
- Reserva local20GiB checada aovivo pelo watchdog;exceçõesGAM protegidas acima de2GiB pedemrevisão. Previsão de esgotamentousa crescimento observado com pelo menos12h entre amostras,limite14amostras;primeira amostra não inventataxa. Previsão inferior72h geraaviso.

Isso limita oprodutorGAM saudável,não garante que umaVPS finita nuncaencharque poroutrosprodutores. Osoutrosacervos e5cachespausados nãoforam reabertos.

## Ativação e rollback — pendentes de confirmação própria

Pergunta deve autorizar a política recorrente exatamente acima,seisarquivos e ajuste dos corpos dasduasentradas existentes,semnovoshorários ou alteraçõesfinanceiras. **Não usar oSimdolote47 nemContinuecomoconfirmação.**

Após autorização nativa:relerquestion/reply;vincularmanifesto ehashes;revalidarbaseline epreview. Adquirirlocks externos dojobGAM ewatchdog,guardarbackupprivadodocrontab,instalar somente osseisarquivos congelados ereciboativo;executar umcanário doauxiliar sobseuslocks semrodarimportação;validarestado/preservação eentãosubstituir apenas asduaslinhas confirmadas,conservandooutrosjobsconcorrentes. Executarwatchdogdry-run evalidarreadback;REPORT/registry/checkpoints antesdefechar. A retirada real continuará dependendo dos critériosdinâmicos;não alegar teste deunlinkprodutivo quandocanário temzeroalvos.

Rollback:reverter somenteasduaslinhasporCAS,restaurarwatchdogexato,desabilitaressapolítica e manterhelper/estado/journalinertes. Nãoreiniciar gateway,nãoapagararquivos extras,nãoreaplicarretirada nem recriardadosfinanceiros. Falhacomremoçãoparcial exige reconciliarjournal eprovedores,reportandooresultadoexato.

## Correções durante a preparação

- Baselinecopiada com1newline amenos:diagnosticada porcomparação bytea byte;somente acópia corrigida,probe real repetido comsucesso. Nãofoidriftdeprodução.
- Testes dehorário deprova tinham criado timestamp posterior aoseupróprio relógio congelado. Corrigido ofixture;nãorelaxadooguard contrafuturo.
- Revisão do wrapper corrigiu timeout compartilhado,alias deestadodowatchdog e misturadelogs antes decongelaropacote final. Manifestoinicialsupersedido;nenhumcandidatoantigo implantado.
- Referênciadeskill atingiuolimite100k;operação abortousemgravaçãoparcial. Aprendizados foramseparados em `references/producer-retention-sidecar.md`,linkados pelaskill eespelhados comigualdadedeconteúdo validada.
