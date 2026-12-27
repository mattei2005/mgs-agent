# Automação diária de receita GAM por e-mail

## Autoridade e estado

- Autorização: Rodolfo `1547983130038767755`, thread `1545426987756298340`.
- Caixa corporativa: `gm-reports@matteiservicesinc.com`.
- Acesso: IMAP TLS `mail.matteiservicesinc.com:993`, somente leitura com `BODY.PEEK`; credencial permanece no 1Password.
- Remetentes aceitos por endereço exato: `admanager-noreply@google.com` para a entrega diária direta do Google Ad Manager e `contato@marketingdigitalad.com` para encaminhamentos manuais de recuperação. O nome visual “Google Ad Manager” não é usado como prova de identidade.
- Janela: todos os dias entre 08:00 e 08:30, horário Eastern.
- Agendamento físico: intake às `08:03`, `08:08`, `08:18` e `08:28` Eastern. O primeiro par completo executa imediatamente a sequência receita-analisada → gastos → receita-aplicada. Assim que o dia financeiro anterior estiver integralmente aplicado, os demais slots agendados do mesmo ciclo viram no-op: não procuram nem alertam pelo par da data corrente, que ainda não venceu. O slot de gastos `09:03` e os finalizadores `09:22`, `09:31` e `09:41` permanecem somente como recuperação. A auditoria global de oito dias passou sem colisão operacional; `08:22` foi retirado porque o watchdog Hermes autorizado passou a coincidir nesse minuto.
- Política de partição confirmada, autoridade Rodolfo `1549047147465281658`: uma dúvida de classificação não bloqueia mais as demais linhas. Após os gastos cobrirem a mesma data, as linhas integralmente mapeadas são aplicadas com backup, revisão e readback; somente a partição incerta fica pendente e nunca é tratada como zero. O cutoff do Realizado permanece no dia anterior até a soma aplicada + pendente reconciliar integralmente a fonte e a exceção ser resolvida. **Supersessão de notificações por Rodolfo1553778586807304213:** ao concluir gastos e receita, enviar uma confirmação conjunta por data financeira nesta thread. Erro ou preenchimento parcial também exige mensagem normal explicando o problema, o que já entrou e a decisão que falta. Sem embeds/cartões/blocos de código. A ausência do par da data corrente, ainda não vencido, permanece sem alerta. A política de partição financeira não mudou.
- Estado atual: coletor, parser, runner remoto, sequência direta e fallbacks ativos. A primeira importação, referente a `2026-09-10`, foi reclassificada pela correção de Rodolfo `1548113083774541935`. O ciclo de `2026-09-11` foi concluído sob `1548317688051277918`: 2.480 linhas → 60 grupos, gastos e receita alinhados, Boostingecon `g002-d`/`us-cc-en`, cutoff `2026-09-11`, replay idempotente e states sem falhas. Para 12/09, Rodolfo `1548716825418928213` tornou permanentes Cliquet principal BR → `br-car-br`/`g002-d` e a separação PortalRelevante: domínio principal US → `us-cc-en`/`g001-d`; subdomínio `finanzas.portalrelevante.com` US → `us-cc-es`/`g001-d`.
- Primeiro uso da partição, `2026-09-13`: 2.411/2.412 linhas confirmadas foram aplicadas inicialmente, mantendo apenas `pl_digital-trust_mavroa_us` pendente e o cutoff em 12/09. Após Rodolfo `1549069898674606352` confirmar permanentemente `mavroa.com` / `us-shein-es` com fallback sem gestor `g002-s`, o complemento CAD `0.001441427765333875` foi aplicado sob a mesma identidade de fonte. Estado final: 2.412/2.412 linhas → 54 grupos, USD `6236.244543429341095371`, CAD `21482.90109739138468738523`, zero blockers, revisão 195→196, audit 985, recovery completo bloqueado, replay `already_applied`, cutoff `2026-09-13` e próximo dia esperado `2026-09-14`. API e browser público confirmaram Mavroa, ausência do banner parcial, dia 13 no Realizado, desktop/mobile e zero erro JavaScript.
- Mapeamentos permanentes confirmados por Rodolfo `1549411618570633227` para o fechamento de `2026-09-14`: `openzed.com` BR → `br-car-br`; `ducapes.com` US → `us-cc-es`; `finance.ducapes.com` US → `us-cc-en`; `escalatepower.com` US → `us-cc-en`; `wavesbee.com` US → `us-cc-en`. Os aliases observados `ducapes`, `escalatepower` e `wavesbee` apontam para seus domínios principais. Gestor/operação seguem os cadastros existentes: Openzed `g003-d`, Ducapes `g001-d`, Escalatepower `g002-d` e WavesBee `g003-d`, salvo medium canônico explícito da linha. País novo continua fail-closed.
- Fechamento de `2026-09-14` concluído após essa confirmação: 2.515/2.515 linhas, 59 grupos, CAD `22199.26721940790905194672`, USD `5829.129079952078002026`, zero blockers, revisão 244→245, audit financeiro 1085 e cutoff `2026-09-14`. O primeiro preflight bloqueou corretamente porque o runner remoto ainda não aceitava a nova autoridade; Zeus atualizou somente essa allowlist com backup e hash, repetiu o fluxo e obteve apply/verify completos. Replay seguinte retornou `already_applied`. Readback autenticado desktop 1440/mobile 390 confirmou `Base completa até 14/09`, ausência de banner parcial, fatos dos quatro sites, zero overflow e zero erro JavaScript.
- Mapeamentos permanentes confirmados por Rodolfo `1550483550027911290` para `2026-09-17` e relatórios futuros: `xyvlov.com` US → `us-cc-en`; placement principal `zuout` → `zuout.com` US / `us-cc-en`; o cadastro canônico já existente `finanzas.zuout.com` permanece separado em US / `us-cc-es`; Zyclor usa o identificador operacional `zyclor`, país DE, vertical `de-cc-de` e fallback MGS/ChatPion `g002-d`. **Decisão final de setembro — Rodolfo `1551316692565499956`:** manter Zuout principal e Finanzas conforme a atribuição existente da fonte: G006/Nicolas e G002/MGS, inclusive antes19/09. Essa decisão supersede o corte19/09 proposto em `1551312942182441111`; não reatribuir retroativamente os seis fatos G006 de15–18/09. Preservar dados e importador de setembro, sem criar regra nova para medium ausente. Agosto e seus destinos aprovados continuam inalterados. O literal não cadastrado `finanzas.zuou.com` não foi criado como domínio nem alias.
- Fechamento de `2026-09-17` concluído após esses mapeamentos: 2.951/2.951 linhas, 60 grupos, CAD `28515.64163834952179049939`, USD `5217.760979330298098511`, zero blockers, revisão final 396, audit financeiro 1418 e cutoff `2026-09-17`. Zyclor foi registrado como site inativo/MGS/SB Rede1 de setembro/2026 a dezembro/2027, sem delta de caixa. Dois preflights falharam de forma segura antes de qualquer escrita financeira — primeiro pela allowlist remota da nova autoridade, depois porque Zyclor ainda não existia no catálogo; ambos foram corrigidos com backup/readback e o replay da fonte retornou `already_applied`.

## Confirmação de 21/09 — Eggbev BR e CarCreditAd

Autoridade: Rodolfo `1551587001629937686`, thread `1545426987756298340`.

- `eggbev.com` / BR → `br-car-br`, permanente. Preservar as regras existentes de gestor; a linha de 20/09 ficou em `g006-d`/Nicolas.
- Placement `carcreditad` → domínio `carcreditad.com` / US / `us-car-en`, responsável MGS/G002, fallback direto `g002-s`, permanente. A possibilidade de origem orgânica foi levantada por Rodolfo, não comprovada; não converter essa hipótese em classificação comprovada de canal.
- O catálogo já continha `CarCreditAd`, ID `site-carcreditad-principal`, SB Rede2, US e INATIVO. Reutilizado sem duplicação; responsável MGS confirmado nas competências setembro/2026–dezembro/2027. Permanece INATIVO/Não participa do rateio; nenhum lançamento de gasto ou ativação de campanha foi criado. Agosto e histórico preservados.
- Fechamento de 20/09: 2.841/2.841 linhas → 59 grupos; CAD `33353.85505568913596904793`, USD `7125.93845096898306093501`; zero pendências. Foram completadas somente as duas parcelas pendentes: Eggbev CAD `0.4732937456451401` e CarCreditAd USD `0.00007200027000000001`.
- Revisão de setembro 465→466 (cadastro MGS)→467 (complemento GAM), audit financeiro 1629, cutoff `2026-09-20`; replay `already_applied`. API autenticada e browser desktop/mobile confirmaram ausência do aviso parcial, ambos os lançamentos e CarCreditAd inativo/MGS. Evidência: `reports/finance-gam-close-1551587001629937686.md`.

## Confirmação DicasFinancas e conclusão de 21/09

Autoridade permanente: Rodolfo `1551947602562392085`, thread `1545426987756298340`.

- `dicasfinancas` → `dicasfinancas.info`, BR, `br-cc-br`. Medium ausente retorna a G002/MGS, preservando o sufixo de operação da regra existente (`s` como default); medium canônico explícito de outro gestor continua prevalecendo.
- O catálogo financeiro não tinha esse site. Criado como `dicasfinancas.info`, ID `site-dicasfinancas-info`, Rede1/CAD, MGS, nas competências setembro/2026–dezembro/2027. Cadastro sem nova participação no rateio (`INATIVO`/Não participa), para preservar as cotas e valores existentes; isso não afirma que o site web ou campanhas estejam inativos.
- Complemento de21/09: CAD `0.018550884640459408`, `g002-s`. Fonte integral:3035 linhas →59 grupos; CAD `28798.31949953348322594333`, USD `6913.927141529553880181`, zero pendências. Revisão setembro518→519, audit1867, cutoff21/09; replay `already_applied` na mesma revisão.
- A correção de apresentação aprovada na mesma mensagem supersede somente os zeros nas linhas parciais: Despesas Gerais e Funcionários devem aparecer rateados também nessas linhas e compor resultado/ROI. O TOTAL REALIZADO continua limitado aos dias completos; dias futuros sem atividade continuam zerados. Não muda os valores mensais nem a política de completude.
- Ativar regras novas somente depois de o catálogo correspondente e o runner estarem prontos. Dois slots concorrentes falharam no preflight durante a atualização:09:31 detectou hash do runner ainda não publicado;09:41 encontrou o site ainda sem cadastro. Nenhum complemento incorreto foi aplicado. Cadastro concluído, fluxo repetido, flags de falha zerados e recuperação validada.
- Evidência: `reports/finance-session-rateio-dicas-1551947602562392085.md`; apply `private/gam-email-runs/20260922T094347-0400/`; replay `private/gam-email-runs/20260922T095141-0400/`.

## Classificações TopFeed BR / FinanceAdx AR e conclusão de 22/09

Autoridade: Rodolfo `1552302899483254856`, thread `1545426987756298340`.

- `finance.topfeed.fun` / BR → `br-car-br`; placement `pl_digital-trust_topfeed_br`. Preservar o domínio FinanceTopFeed, distinto de TopFeed principal e TopFeed Finanzas, e as regras existentes de gestor. O complemento concreto permanece `g004-d`/Joe, CAD `1.185705108781502`.
- `financeadx.com` / AR → `ar-cc-es`; placement `pl_digital-trust_financeadx_ar`. O complemento permanece `g006-d`/Nicolas, CAD `0.0011544944890569291`.
- Mapeamentos registrados nas regras ativas para reutilização; países diferentes continuam bloqueados até classificação comprovada. Nenhuma moeda, rede, proprietário, status ou rateio alterado.
- Fechamento22/09:3018 linhas→59grupos; CAD `33274.61950929689367271061`, USD `6997.6437650657147014774`; zero blockers; revisão568→569, audit1983, cutoff22/09. As57entradas já importadas foram preservadas; somente duas parcelas completaram a fonte. Replay `already_applied`, mesma revisão/audit.
- Código/regras publicados pelo release guard juntamente com o refinamento visual autorizado1552303522287194132.365testes sem skips; browser autenticado confirmou fatos e ausência do dia parcial; outros cenários preservados. Fonte: `reports/finance-gam-layout-1552302899483254856.md`.

## WavesBee principal e Finanzas — decisão1553019425706217652

- `wavesbeefinanzas` / `pl_digital-trust_wavesbeefinanzas_us` → `finanzas.wavesbee.com`, US, `us-cc-es`, responsável Isliago/G003. O domínio principal `wavesbee.com` permanece US / `us-cc-en`, também Isliago/G003. Gestores canônicos explícitos de outras linhas continuam prevalecendo; nenhuma fusão entre os dois domínios.
- Alias, rótulo e vertical registrados nas regras ativas. Criado cadastro financeiro distinto `site-wavesbee-finanzas` / `WavesBee Finanzas`, Rede1/CAD, setembro2026–dezembro2027. Mantido sem participação nova no rateio; principal preservado.
- Fonte24/09 concluída:3000linhas→58grupos, CAD `33673.06509297804855478367`, USD `8104.3400871613600962897`. Apenas complemento CAD `0.012742353809102358`, `g003-d`; zero blockers, revisão678/audit2192, último dia completo24/09. Replay `already_applied`; 57grupos prévios preservados.
- Release `wavesbee-1553019425706217652`:369testes sem skips, ensaio financeiro, catálogo pronto antes das regras, backup/restore e readback. Evidência consolidada: `reports/finance-wavesbee-expenses-1553019425706217652.md`.

## Growpowerhub DE — decisão1554828914424156170

- Rodolfo1554828011700752445 confirmou `de-cc-de` e G002/MGS;1554828914424156170 confirmou domínio `growpowerhub.com` e repetição automática somente do placement `pl_digital-trust_growpowerhub_de`. O sufixo `_de` identifica as tags alemãs desta operação; não inferir geolocalização do visitante nem aplicar `de-cc-de` universalmente a outros sites.
- Regra ativa: alias `growpowerhub` → `growpowerhub.com`; par domínio/DE → `de-cc-de`; responsável G002/MGS. O mesmo placement em novos relatórios não exige nova pergunta. Outro sufixo/país sem regra confirmada continua isolado e exige decisão de Rodolfo, sem herdar DE. Preservar a precedência normal de medium canônico.
- As10linhas originais de29/09 tinham literal `mg01-d`: gestor não canônico retorna a G002, preservando operação explícita `-d`, portanto `g002-d`. A campanha não substitui o sufixo do placement. Tráfego orgânico é apenas hipótese, não atribuição comprovada.
- Site cadastrado como `site-growpowerhub-com`/Growpowerhub, Rede1/CAD, setembro2026–dezembro2027, INATIVO/Não participa. Nenhuma campanha, gasto, rateio novo ou ativação web foi criada.
- Complemento aplicado: CAD `5.25113531901109983`,10linhas→1grupo. Fonte completa3079linhas→64grupos; CAD `26695.62944211482275458731`, USD `9115.547990376777624485`;63grupos anteriores preservados. Revisão855/audit2565, último dia completo29/09, zero blockers, replay `already_applied`.
-400testes sem skips, ensaio real sem escrita, backup/restore, release guard com catálogo prévio, API16competências e desktop/mobile passaram. Fonte de evidência: `reports/finance-growpowerhub-1554828914424156170.md`.

## Growpowerhub US — decisão1557017566923325465

- Rodolfo confirmou permanentemente Growpowerhub / `Us-shein-en` (chave técnica `us-shein-en`) na mensagem1557017566923325465, thread1545426987756298340.
- `pl_digital-trust_growpowerhub_us` → `growpowerhub.com` / US / `us-shein-en`. Reutilizar automaticamente em novos relatórios; essa combinação US deixa de ser pendência. Outros países ainda sem regra permanecem fail-closed.
- A nova regra US complementa a decisão1554828914424156170; não reclassifica o placement `_de` / `de-cc-de` nem o histórico alemão. Preservar gestor, sufixos de operação, moeda, rede e participação no rateio já existentes; não autoriza ativação de campanhas ou do rateio.
- Estado de publicação e conclusão da parcela05/10: checkpoint `ZEUS-FINANCE-GROWPOWERHUB-US-1557017566923325465`; evidências em `apps/finance-system/private/growpowerhub-us-1557017566923325465/`.

## Seis sites SHEIN US — decisão1557024816031342732

Regra permanente de Rodolfo, mensagem1557024816031342732 na thread1545426987756298340:

- `us-shein-en`: **yolo** (Yolokfx / `yolokfx.com`), `vizioid.com`, `escalatepower.com`, `growpowerhub.com`.
- `us-shein-es`: `mavroa.com`, `boostingecon.com` (identificador financeiro existente `boostingecon`; preservar esse ID, sem duplicar cadastro).

Essa lista confirma as classificações já existentes de Yolokfx, Vizioid, Mavroa e Growpowerhub US. Supersede somente a vertical US anterior `us-cc-en` de Escalatepower (1549411618570633227) e Boostingecon (1548317688051277918), que passam respectivamente a `us-shein-en` e `us-shein-es`. Mantém todas as decisões de gestor, fallback/operação, moeda, rede, status e rateio. Não altera a regra histórica Growpowerhub DE, não reescreve competências fechadas e não reclassifica automaticamente relatórios de dias anteriores.

No lote corrente05/10, a regra corrigiu apenas os dois metadados US de Escalatepower e preservou os valores, IDs e atribuição da fonte. Boostingecon não consta nesse lote. Publicação/readback concluídos:6/6regras locais/remotas,468testes sem skips, fonte3373linhas/62grupos, zero pendências, revisão221/audit3215, dia05/10 completo e replay idempotente. API e desktop/mobile validados. Relatório: `reports/finance-shein-us-six-1557024816031342732.md`. Continuidade pelo checkpoint `ZEUS-FINANCE-GROWPOWERHUB-US-1557017566923325465`, com evidência em `apps/finance-system/private/shein-sites-1557024816031342732/`.

## Zytiva Finanzas ES — decisão1559930340628242484

- Rodolfo1559929556691849267 classificou o item e1559930340628242484 confirmou reutilização sempre que chegar o placement literal `pl_digital-trust_zytivafinanzas_es`: domínio `finanzas.zytiva.com`, Espanha/ES, `ES-CC-ES` (chave técnica `es-cc-es`), responsável G003/Isliago.
- Preservar `pl_digital-trust_zytivafinanzas_us` como US/`us-cc-es` e o domínio principal `zytiva.com`; outro sufixo sem regra confirmada continua isolado, sem herdar ES. Gestor da linha pendente é explicitamente `g003-d`; não forçar todos os demais media nem mudar a precedência canônica de atribuição.
- Reutilizar o catálogo existente `site-zytiva-finanzas-principal`/Zytiva Finanzas, Isliago, SB Rede1/CAD, sem alterar status, unidade de rateio ou histórico. A fonte13/10 tem apenas1linha pendente, CAD`0.16972628450920058`; o restante deve ser preservado pelo complemento da mesma identidade de fonte.
- Publicação e fechamento validados:496testes sem skips;3091linhas→64grupos, somente1complemento CAD`0.16972628450920058`;63grupos prévios preservados; zero pendências; revisão556/audit4279; cutoff13/10; replay `already_applied`. API autenticada e desktop/mobile do Relatório Diário/Isliago passaram. Evidência: `reports/finance-zytiva-es-1559930340628242484.md` e `apps/finance-system/private/zytiva-es-1559930340628242484/`; checkpoint `ZEUS-FINANCE-ZYTIVA-ES-1559930340628242484`.

## AutoCreditAdx US — decisão1561373355704320192

- Rodolfo confirmou `autocreditadx.com` / US → `us-car-en`, responsável G002/MGS, na thread1545426987756298340. Regra para o placement `pl_digital-trust_autocreditadx_us`; outros países sem classificação continuam bloqueados.
- Preservar a precedência do medium canônico e a operação existente. Na linha16/10, medium `-` retorna ao fallback direto `g002-s`/`SEM_COMISSAO` (MGS), sem atribuir comissão externa.
- Reutilizar `site-autocreditadx-principal`/AutoCreditAdx, SB Rede1/CAD, INATIVO/Não participa. O responsável não mapeado de outubro foi confirmado como MGS; não alterar rateio, rede, status ou competências fechadas.
- Complemento autorizado16/10: CAD`0.009780046659281841`. Mantidos os74grupos previamente confirmados e a mesma identidade/hash de fonte. Publicação validada com507testes sem skips;16/10 completo em revisão692/audit4587, replay idempotente. Cadeia diária17/10 retomada e validada em revisão693/audit4593, zero pendências, replay idempotente e API/browser desktop/mobile. Evidências: `reports/finance-autocreditadx-1561373355704320192.md`; checkpoint `ZEUS-FINANCE-AUTOCREDITADX-1561373355704320192`.

## Newsoun BR / FinanciamentoAutoAdx BR — decisões1564986937343746150 e1564993480487342243

- Rodolfo confirmou `newsoun.com` / BR → `br-car-br`, responsável Kelly/G005; `pl_digital-trust_financiamentoautoadx_br` → `financiamentoautoadx.com` / BR / `br-car-br`, responsável MGS/G002. Reutilizar os IDs existentes `site-newsoun-principal` e `site-financiamentoautoadx-principal`, sem duplicar cadastro.
- Preservar medium canônico e sufixo de operação; esta decisão não força todos os gestores futuros para o responsável do site. Newsoun US/GB e seus subdomínios permanecem separados; países não confirmados continuam bloqueados.
- **Padrão de permanência — Rodolfo1564993480487342243:** classificações fornecidas para resolver exceções GAM são padrão para a mesma combinação domínio/país/placement, salvo limitação explícita. Não pedir uma segunda confirmação de permanência nem estender para outros países/domínios.
- FinanciamentoAutoAdx: responsável MGS confirmado somente na competência aberta outubro/2026; preservar INATIVO/Não participa, SB Rede1/CAD e histórico fechado. A correção do cadastro não ativa tráfego nem rateio.
- Fonte27/10 concluída:2290linhas/78grupos, zero pendências, revisão1119/audit5356, último dia completo27/10; replay idempotente. Somente2complementos: Newsoun CAD`0.0019335693271958824`/`g005-d` e FinanciamentoAutoAdx CAD`0.0065431806582719135`/`g002-s`;76grupos anteriores preservados.523testes sem skips, API e6checks desktop/mobile validados. Report: `reports/finance-br-car-1564993480487342243.md`; checkpoint `ZEUS-FINANCE-BR-CAR-1564993480487342243`.

## Cephyric US — decisão1566204324680302656

- Rodolfo respondeu ao item1 do alerta1566063637028671634: `pl_digital-trust_cephyric_us` → Cephyric / US / `us-cc-en`, responsável G002/MGS. Regra padrão para a mesma combinação placement/país; preservar o identificador financeiro existente `cephyric`, sem criar domínio ou cadastro duplicado.
- Preservar Cephyric/FR → `fr-cc-fr`, a precedência de medium canônico e outros países ainda não confirmados em fail-closed. O medium original `-` da fonte30/10 usa o fallback existente `g002-d`/`SEM_COMISSAO`; confirmar G002 não força todos os gestores futuros para MGS.
- Catálogo existente `newsite-mgs-cephyric`, MGS, INATIVO/Não participa, SB Rede1/CAD. Nenhuma ativação de campanha, rede, rateio ou competência fechada alterada.
- Complemento30/10 aplicado e verificado:2411linhas/80grupos, somente CAD`0.3389770709610955`/g002-d adicional;79grupos anteriores preservados. Revisão1249/audit5526, último dia completo30/10, zero pendências, replay `already_applied`;525testes completos, API e4checks desktop/mobile PASS. Report `reports/finance-cephyric-us-1566204324680302656.md`; checkpoint `ZEUS-FINANCE-CEPHYRIC-US-1566204324680302656`. O relatório separa2avisos preexistentes de dependências encontrados na validação; não são pendências financeiras nem foram corrigidos nesta release.

## Eggbev US — histórico: receita sem identificação em BOT em 12–13/12/2026

Autoridade: Rodolfo `1581723327616122921`, thread `1545426987756298340`, em resposta à exceção GAM de 12/12/2026.

**Supersedida para datas financeiras desde 14/12/2026 pela decisão `1582051553483952129` abaixo.** Preservar esta regra e sua aplicação para 12–13/12; “até novo aviso” nesta seção é histórico, não a instrução vigente para novas datas.

- Rodolfo informou que as campanhas de tráfego direto ainda não começaram e que avisará quando começarem. Etiquetas `g006-s` ou `q1-s` no relatório não comprovam lançamento de campanhas; a afirmação anterior do agente sobre operação direta foi imprecisa.
- Para `pl_digital-trust_eggbev_us` / `eggbev.com|us`, receita com medium vazio/`-`, a partir da fonte de **12/12/2026**, usa **BOT/Nicolas (`g006-d`) até novo aviso de Rodolfo**. Não inferir início automaticamente por etiquetas da fonte.
- Escopo: somente a receita sem identificação. Preservar medium explícito, inclusive `g006-s`, `q1-s` e gestor canônico de terceiros; não reclassificar valores já importados, outros países, subdomínios ou competências fechadas. A confirmação responde à exceção, não autoriza remapeamento geral de etiquetas.
- O complemento pendente é CAD `0.001181744782445335`, fonte `2026-12-12`. Deve manter os 50 grupos já importados intactos e entrar como parcela identificada e idempotente do mesmo import; nenhuma duplicação de receita ou alteração da fonte.
- Regra executável: `unidentified_operation_by_domain_country.eggbev.com|us` em `data/finance-gam-revenue-rules.json`. Publicação e aplicação somente após candidato/gates/ensaio/backup; estado real e evidências no checkpoint `ZEUS-FINANCE-EGGBEV-BOT-1581723327616122921`. Nova instrução de início deve preservar a vigência histórica desta decisão, sem reinterpretar imports anteriores.
- Publicação e complemento concluídos:597testes (332Node/265Python), fonte494linhas/51grupos,50grupos anteriores preservados, revisão477/audit9744, último dia completo12/12, zero pendências e replay `already_applied`. API e6checks desktop/mobile passaram; primeira falha de ambiente Python recuperada sem alterar código/testes. Evidência: `reports/finance-eggbev-bot-1581723327616122921.md`.

## Eggbev US — histórico supersedido: override integral direto desde 14/12/2026

Autoridade: Rodolfo `1582051553483952129`, thread `1545426987756298340`; início das campanhas informado em 14/12/2026.

**Interpretação supersedida pelas correções explícitas `1583204018648256614` e `1583204768309055549`.** A descrição abaixo registra o que foi implantado, não a regra vigente. Não converter media `-d` ou vazios para direto. A correção canônica é a seção seguinte; dados já lançados não são automaticamente reprocessados.

- A partir da **data financeira 14/12/2026, inclusive**, toda receita de `eggbev.com` / US / `us-cc-en` entra como **tráfego direto** (`-s`). A regra não depende do dia de chegada do e-mail: relatórios atrasados de 12–13/12 preservam a classificação histórica.
- A instrução abrange receita identificada e sem identificação, inclusive etiquetas antigas de BOT (`-d`). Preservar o medium original na linhagem, mas classificar a operação como direta. Não limitar o novo pedido à antiga exceção de medium vazio.
- Nicolas/G006 continua responsável: receita sem gestor canônico usa `g006-s`; se uma linha trouxer outro gestor canônico explícito, conservar esse gestor e mudar somente a operação para `-s`. Esta decisão não transfere ownership nem comissão entre gestores.
- Escopo somente `eggbev.com|us`; preservar Eggbev BR/GB, `finanzas.eggbev.com`, valores, moedas, rede, cadastro, rateio e todos os lançamentos anteriores a 14/12. Nenhuma campanha, orçamento, credencial ou conta de anúncio é alterada por esta classificação financeira.
- Regra executável: `operation_override_by_domain_country.eggbev.com|us`, com `from_date=2026-12-14`, `suffix=s`, autoridade `1582051553483952129`. Tem precedência de operação sobre etiquetas da fonte e sobre a antiga exceção BOT somente a partir da nova vigência; a regra antiga permanece para reprodução histórica.
- Publicação/validação pertencem ao checkpoint `ZEUS-FINANCE-EGGBEV-DIRECT-1582051553483952129`. Registrar a decisão não significa que a receita do dia corrente já foi recebida ou lançada; o fluxo diário continua usando o dia financeiro completo anterior.
- **Publicação concluída e conferida:** release `eggbev-direct-1582051553483952129`, 600 testes completos (332 Node/268 Python) e 44 regressões de mapeamento no código ativo. Readback local/remoto, fontes reais de 12–13/12 preservadas, ensaio isolado da nova vigência e API/6 checks desktop/mobile passaram. Nenhuma escrita financeira; último dia completo permanece 13/12, revisão507 na conferência. A fonte real de 14/12 ainda não foi importada nesta tarefa. Evidência: `reports/finance-eggbev-direct-1582051553483952129.md`.

## Eggbev US — regra vigente por `utm_medium`

Autoridade: Rodolfo `1583204018648256614` (sufixos) e `1583204768309055549` (vazio), thread `1545426987756298340`.

- Escopo: domínio principal `eggbev.com` / US / `us-cc-en`. Corrige a interpretação da decisão de 14/12; não altera outros países, subdomínios, redes, moedas ou gestores explícitos.
- `utm_medium` terminado em **`-d` = BOT**; terminado em **`-s` = tráfego direto**. Não inferir a operação apenas pela data de início das campanhas.
- **Medium vazio/ausente usa `g006-d` = Nicolas/BOT**, inclusive se o relatório também contiver linhas de tráfego direto. O marcador de ausência `-` segue o mesmo tratamento existente.
- Preservar gestor canônico explícito e medium bruto na linhagem. Medium não canônico com sufixo explícito usa o responsável já cadastrado, Nicolas/G006; ex.: `q1-s` → `g006-s`, `q1-d` → `g006-d`. Valor não vazio sem sufixo reconhecido não é sinônimo de ausência e mantém os gates existentes.
- Executável publicado: retirado somente `operation_override_by_domain_country.eggbev.com|us`; mantidos o fallback BOT de ausência e a identidade histórica de suas parcelas. `source_medium_by_domain_country.eggbev.com|us` registra a autoridade corretiva para relatórios desde `2026-12-14`, sem o override integral. O fallback de 12–13/12 permanece reproduzível.
- **Separar regra de lançamentos:** esta entrega publica a classificação para o processamento subsequente, sem reimportar nem reclassificar automaticamente fatos já gravados de 14–16/12. Uma revisão histórica deve ter escopo e evidências próprios; nenhuma perda/duplicação de receita é autorizada.
- Publicação pelo controlador canônico concluída e conferida: release `eggbev-suffix-1583204768309055549`; 603 testes completos (332 Node/271 Python), 47 regressões no runtime, ensaio isolado, hashes local/remoto e readback financeiro aprovados. Revisão668 durante a janela de publicação, cutoff16/12 e todos os lançamentos preservados; zero escrita financeira. API e seis verificações desktop/mobile passaram; sessão temporária encerrada e logout401 confirmado. Evidência: `reports/finance-eggbev-suffix-1583204768309055549.md`; checkpoint `ZEUS-FINANCE-EGGBEV-SUFFIX-1583204768309055549`. Fonte do dia corrente não foi antecipada.

- **Execução retroativa posterior, autorizada por Rodolfo `1583223720795709662`:** em 17/12, as fontes originais de 14–16/12 foram revisadas e corrigidas somente em Eggbev/US/us-cc-en. CAD `27.430671637183965284` passaram de direto para BOT/Nicolas; totais nativos, câmbio/taxas, demais fatos, catálogo e cutoff16/12 foram preservados. Transação revisão670→671, audit10133, recovery `recovery-eggbev-retro-1583223720795709662`; replay da migração e do intake16/12 sem duplicação. API e seis checks desktop/mobile passaram. Evidência: `reports/finance-eggbev-retro-1583223720795709662.md`. Supersede somente a pendência de revisão14–16 indicada acima; a política por sufixo permanece a mesma.

## Eggbev GB — receita sem identificação em BOT desde 20/12/2026

Autoridade: Rodolfo `1584946603188424796`, thread `1545426987756298340`, em resposta à linha pendente de 20/12.

- Para `pl_digital-trust_eggbev_gb` / `eggbev.com|gb`, medium vazio/`-` usa **BOT/Nicolas (`g006-d`)** desde a data financeira `2026-12-20`. Regra permanente para essa mesma combinação, conforme a política `1564993480487342243`; não exige nova confirmação em relatórios futuros.
- Preservar media explícitos, inclusive `-s`, outros gestores canônicos, Eggbev US/BR, subdomínios, valores/moedas, vertical existente `gb-cc-en`, rede, catálogo, rateio e histórico anterior. Não alterar tracking ou campanhas na origem.
- Complemento autorizado: uma linha de 20/12, CAD `0.6399883879470376`, medium e campaign brutos `-`. Conservar os grupos já aplicados e usar parcela complementar determinística sob a mesma identidade da fonte, sem sobrescrever um grupo anterior.
- Regra executável publicada: `unidentified_operation_by_domain_country.eggbev.com|gb`. Release `eggbev-gb-bot-1584946603188424796`, 610 testes completos (333 Node/277 Python), ensaio real, backup e hashes local/remoto validados. Complemento de20/12 aplicado:457linhas/49grupos,48grupos anteriores preservados, revisão812/audit10478, zero pendências e replay idempotente.
- Cadeia diária retomada para21/12:445linhas/52grupos, revisão814/audit10482, zero pendências; novo replay sem duplicação. Gastos e receita completos até21/12, próxima data22/12 ainda corrente. API e seis checks desktop/mobile passaram em cada data; sessões temporárias encerradas. Fonte: `reports/finance-eggbev-gb-bot-1584946603188424796.md`; checkpoint `ZEUS-FINANCE-EGGBEV-GB-BOT-1584946603188424796`.

## Eggbev US — medium literal `sms` em direto desde 25/12/2026

Autoridade: Rodolfo `1586594687479709779`, thread `1545426987756298340`, resposta à exceção de 25/12: `g006-s` / `us-cc-en`.

- A linha pendente tem placement `pl_digital-trust_eggbev_us`, medium literal **`sms`**, campanha `eggbev-quiz`, CAD `0.047300218355273364`. Não é medium vazio: o alerta resumido não expôs esse detalhe da fonte.
- Classificar esse medium exato em `eggbev.com|us` como Nicolas/tráfego direto, `g006-s`, vertical existente `us-cc-en`, desde a data financeira 25/12/2026. Regra permanente para a mesma combinação domínio/país/medium; preservar o medium bruto na linhagem.
- Não mudar a regra de vazio/`-` (`g006-d`), media explícitos `-d`/`-s`, gestores canônicos, outras strings desconhecidas, países/subdomínios ou lançamentos anteriores. A confirmação não autoriza todo Eggbev em direto, mudança no tracking ou nova campanha.
- Complemento concluído pela mesma identidade de fonte:461linhas/48grupos,47grupos anteriores preservados, somente CAD`0.047300218355273364` adicional; zero pendências, revisão933/audit10722, último dia completo25/12. Replay `already_applied` preservou revisão/audit.
- Regra ativa `exact_medium_tag_by_domain_country.eggbev.com|us.sms`, release `eggbev-sms-1586594687479709779`:615testes completos (335Node/280Python),54regressões no runtime publicado, ensaio sem escrita, backups e hashes local/remoto conferidos. API e seis checks desktop/mobile passaram; sessões temporárias revogadas. Próximo dia26/12 ainda corrente, sem antecipação. Evidência: `reports/finance-eggbev-sms-1586594687479709779.md`; checkpoint `ZEUS-FINANCE-EGGBEV-SMS-1586594687479709779`.

## Fontes obrigatórias

O par diário é completo somente com:

1. Rede2/USD: assunto `Report: Report Digital Trust (adx 2) ...`, anexo `Report Digital Trust (adx 2).xlsx`, rede `All Digital Marketing`.
2. Rede1/CAD: assunto `Relatório: Digital Trust ...`, anexo `Digital Trust.xlsx`, rede `00-JBF Digital Server`.

A data vem das linhas do arquivo e deve coincidir nos dois relatórios. Assunto, horário do e-mail e nome repetido do anexo não definem a data financeira. Falta de uma fonte nunca vira receita zero.

## Pipeline ativo

1. Entrar por IMAP read-only e manter as mensagens não lidas.
2. Filtrar remetente + família exata de assunto.
3. Validar nome, MIME, duas abas, cabeçalhos, moeda, rede, timezone `America/Sao_Paulo` e uma única data nas linhas.
4. Preservar cada anexo com SHA-256 e deduplicar por `Message-ID + hash`.
5. Exigir o par da mesma data e ordem diária sem lacunas.
6. Mapear placement, país, vertical e gestor pelas regras canônicas. País novo, domínio novo, medium ambíguo ou revisão conflitante são isolados na partição pendente; não inventar classificação nem contaminar as linhas confirmadas.
7. Consolidar com `Decimal`, preservando CAD e USD; exigir igualdade exata `total confirmado + total pendente = total da fonte` em cada moeda.
8. No primeiro intake que congelar um plano válido, chamar imediatamente o sincronizador Meta/Google para a data exata do relatório.
9. Exigir `finance-media-spend-state.last_until` e `media-spend-YYYY-MM.result.summary.until` cobrindo a mesma data; se a sequência não concluir, usar `09:03` e `09:22/09:31/09:41` apenas como fallbacks.
10. Repetir o cálculo produtivo sem escrita, criar `pg_dump` validado e cópia local de mesmo hash, e congelar recovery da revisão corrente dentro da transação.
11. Aplicar por revision guard com IDs determinísticos. Se houver exceção, gravar somente os grupos confirmados e manter o cutoff anterior; após a decisão, completar o mesmo import por identidade e avançar o cutoff somente quando receita integral e gastos do mesmo dia estiverem completos.
12. Ler novamente PostgreSQL e o resultado calculado. Reexecução do mesmo par deve ser no-op; fonte revisada para data já importada bloqueia.
13. Notificar a conclusão conjunta de gastos e receita, uma vez por data/fonte, somente após conferência dos dois fluxos (Rodolfo1553778586807304213, supersede sucesso silencioso1549047147465281658). Reexecuções sem novidade não repetem a mensagem; falha de entrega permanece pendente e não muda sucesso financeiro nem provoca nova importação. Quando houver classificação pendente, notificar esta thread uma vez em mensagem normal e compacta: numerar cada exceção, explicar em uma frase o que foi identificado e o que falta, e pedir somente a classificação ausente. Conforme Rodolfo1564993480487342243, essa classificação é padrão para o mesmo domínio/país/placement salvo exceção explícita; não solicitar confirmação adicional de permanência. **Formato de transporte confirmado por Rodolfo1552296415269617685:** usar `content` com `embeds=[]`, sem cartão/bloco de código; separar parágrafos e substituir jargão de cutoff/readback por último dia completo/conferência. Conteúdo acima do limite é dividido sem truncar exceções, com nonce estável por parte e mention somente na primeira. Readback obrigatório verifica o texto exato e ausência de embeds. Esta regra supersede o transporte anterior em embed; não altera o REPORT-INFRA de #alerts-infra. Não repetir blocos `Fato/Diagnóstico/Lacuna/Recomendação/Pergunta` por item. Confirmar que o restante já foi aplicado. Bloqueio técnico persistente continua sendo reportado após investigação/retry. Zeus permanece responsável por aplicar somente a decisão autorizada e validar o complemento e o cutoff.
14. Quando o par chegou depois do último slot ou um falso negativo já foi corrigido, `--manual-intake` executa imediatamente a mesma cadeia intake → gastos → receita. Ele ignora somente o relógio do cron; remetente, anexos, data, mapeamento, backup, revision guard e readback permanecem obrigatórios.

## Artefatos

- Orquestrador: `apps/finance-system/finance_gam_revenue_sync.py`
- Parser: `apps/finance-system/gam_revenue.py`
- Runner: `apps/finance-system/gam-revenue-core.mjs`, `apps/finance-system/gam-revenue-cli.mjs`
- Regras: `data/finance-gam-revenue-rules.json`
- Contrato: `data/finance-gam-revenue-contract.json`
- Estado: `data/finance-gam-revenue-state.json`
- Evidência/bootstrap: `apps/finance-system/private/gam-automation-1547983130038767755/`
- Runs imutáveis: `apps/finance-system/private/gam-email-runs/`
- Log: `logs/finance-gam-revenue.log`

## GamingAdx e GameZoneAd — sempre tráfego direto

Autoridade: Rodolfo `1582762028031021087`, thread `1545426987756298340`, reafirmando verticais em `1582761402001784893`.

- `gamingadx.com` é jogos/EUA/inglês; `gamezonead.com` é jogos/Brasil/português. Os códigos financeiros existentes `us-game-en` e `br-game-br` permanecem; os literais informais do usuário `game-us-en` e `game-br-br` não são renomeação do catálogo.
- Os dois **sempre foram tráfego direto e nunca operaram BOT**. Uma etiqueta `-d` nesses domínios é classificação incorreta de tracking, não evidência de BOT. Toda receita, inclusive sem medium ou com etiqueta BOT, deve entrar em direto (`-s`). Esta decisão supersede a inferência de operação mista/BOT de GamingAdx; não é início de tráfego direto em 16/12.
- Preservar vertical, país, moeda, rede, dinheiro nativo, rateio e responsável MGS/G002. GamingAdx preserva gestor explícito canônico, mudando apenas a operação; GameZoneAd mantém a exceção vigente que força `g002-s`. Não ampliar para outros países/domínios/subdomínios nem alterar campanhas/UTMs na origem.
- Corrigir a classificação já importada dos alvos com backup e validação; preservar o medium original na linhagem e a classificação anterior na trilha de correção. A regra de ingestão nativa cobre o horizonte financeiro desde setembro/2026; isso não autoriza recriar meses históricos de planilha nem modificar valores liquidados.
- Estado de publicação, complemento de 15/12 e correções históricas: checkpoint `ZEUS-FINANCE-GAMES-DIRECT-1582762028031021087`. Aprovação desta regra não é evidência de implantação; consultar o checkpoint e recibos reais.

## Primeiro par — 10/09/2026

Leitura real: 3.058 linhas; CAD `28042.38632477471319015898`; USD `6303.6497353978632530296`. Após Rodolfo `1548001704119762945`, as regras efetivas ficaram:

1. `finanzas.topfeed.fun`, source placement ES → destino `US`, vertical `us-cc-es`; gestor válido da fonte preservado.
2. `gamezonead.com`, source placement MX → destino `BR`, vertical `br-game-br`; qualquer medium histórico do domínio é forçado para `g002-s`. Rodolfo `1548133712795795506` confirmou que nenhum gestor opera o site e que o `g001-s` veio de uma UTM configurada incorretamente no início.
3. Fora da exceção GameZoneAd, medium válido `g001`–`g006` com `-s/-d` sempre vence, inclusive quando um gestor roda no site de outro. Quando o medium não identifica um gestor, a linha retorna ao gestor responsável pelo site e mantém a operação: ChatPion `-d`, tráfego direto `-s`. Somente `fincgriffin.com`, `creditoparaveiculo.com` e `yolokfx.com` retornam para MGS/G002; Openzed retorna para Isliago, preservando linhas válidas de Ícaro. Operação mista sem identificação inequívoca bloqueia antes da escrita.
4. Boostingecon pode receber receita orgânica residual quando fora de operação. `pl_digital-trust_boostingecon_us` é Boostingecon / US / `us-cc-en`, sempre `g002-d`; o site não participa do rateio das Despesas Gerais desde setembro/2026. Autoridade: Rodolfo `1548317688051277918`.
5. Cliquet principal em BR é permanentemente `br-car-br` e usa o fallback existente MGS/bot `g002-d` quando o medium não identifica gestor. PortalRelevante principal em US é `us-cc-en` e retorna a Ícaro/bot `g001-d`; somente o subdomínio `finanzas.portalrelevante.com` em US é `us-cc-es`, também Ícaro/bot. O token de placement `portalrelevante` é alias do domínio principal; `portalrelevantefinanzas` é alias do subdomínio. Autoridade: Rodolfo `1548716825418928213`.

Produção final corrigida e validada: 3.058/3.058 linhas → 58 grupos; totais CAD `28042.38632477471319015898` e USD `6303.6497353978632530296` preservados; revisão 138→139; cutoff mantido em 10/09; audit financeiro 686 e confirmação de regra 693; recovery bloqueado `recovery-gam-reclassify-2026-09-10-0c26d8afe327`; repetição no-op em revisão 139. GameZoneAd ficou integralmente em `g002-s`, USD `584.6281651473980147396`. A seção Contas de Anúncio exibe a regra e os responsáveis de setembro/2026 a dezembro/2027. `autolendpro.com` foi confirmado como domínio MGS. Relatório Diário e Cadastro de Domínios têm 44/44 sites iguais em todas as 16 competências. Browser owner/partner desktop/mobile passou sem overflow e sem erro JavaScript.
