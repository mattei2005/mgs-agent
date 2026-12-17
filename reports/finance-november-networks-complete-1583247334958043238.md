# Novembro/2026 — Rede1/Rede2 e Cliquet concluídos

Autoridade: Rodolfo `1583247334958043238`, thread `1545426987756298340`, confirmou a proposta de alinhar as duas redes à planilha e transferir as três parcelasCliquet deIsliago paraMGS somente emnovembro. Supersede a pendência do relatório `finance-november-networks-review-1583241630234976407.md`; não cria regra de atribuição permanente.

## Resultado

- Rede1: CAD `1235745.90387656287344978926` na soma nativa aplicada, exibido **CAD1.235.745,90**, igual à fonte.
- Rede2: USD `92166.1350777104613081647` na soma nativa aplicada, exibido **USD92.166,14**, igual à fonte.
- Cliquet: CAD `10.39701566771505015` antes emIsliago; três parcelas deGB03/11,US02/11 eUS03/11 destinadas aMGS/G002 conforme fonte. As parcelas anteriores receberam overlayCADzero e os três destinosMGS foram acrescentados, sem somar a origem novamente. Tags/IDs originais permanecem auditáveis; destinosnovos usamG002-d e a mesma vertical/country/data do doador.
- FacebookUSD674318.16 eGoogleBRL65743.57 preservados. Demais redes, SMS, despesas gerais, cotações/taxas, cadastro/rateio, outros meses e ledger de pagamentos preservados. Resultado e remunerações recalculados pelas regras existentes; nenhum pagamento executado.

## Aplicação

Uma transação com admissão exclusiva, locks legados, row/revision guards, recovery bloqueado e audit. Workspace1843→1844; audit10158/`NOVEMBER_REDE1_REDE2_CLOSING_APPLIED`; recovery `recovery-netclose-1583247334958043238`.

Foram acrescentados1606overlays(1383CAD/223USD) e3destinosMGS. Todos os registros originais permaneceram intactos e na mesma ordem. Os overlays incluem diferenças de precisão da representação dos dados da fonte, não apenas as diferenças visíveis aoscentavos. Nenhum ajuste agregado/artificial de1centavo foi criado para compensar arredondamento de exibição.

O snapshot inicial era1842; o ensaio produtivo e o commit usaram1843 como baseline atual. O guard aceitou somente os camposFX já admitidos pelo controlador, com additions e todos os camposnãoFX estritamente iguais. A preservação efetiva foi validada contra o recovery capturado na própria transação, não contra o snapshot anterior ao ensaio.

## Provas

- Fonte integral Rede1/Rede2 relida antes e depois, idêntica ao conjunto aprovado:2439linhas/35sites naRede1 e584linhas/3sites naRede2.
-2019controles de moeda/site/país/gestor/dia da união completa. A leitura independente comDecimal confirmou igualdade nativa exata dos grupos e totais; a projeção dos cartões mantém sua precisão interna de18casas, sem diferença emcentavos.
-Preservação de todos os originais, filtros deescopo, datasreais, estratégia/vertical existentes e transferênciaCliquet exata. Não houve remapeamento por aproximação nem nova receita duplicada.
-Backup privado antes da escrita, ignorado noGit, validado por hash e restore materializado de383cenários. SHA256 `0293b1486d07aecb27ecf2db885fbdaf6122e216bf4a4cc189d870c93f311dff`;294658555bytes. Código/configuração do stage e Node conferidos porhash.
-Ensaio, apply/replay na base restaurada; ensaio produtivo, commit e verificação idempotente aprovados. Replay: `already_applied`, zero writes, mesma revisão1844.
-API/DOM:18checagens(8cartões de rede em4vistasConferência e10vistasgestor),4860células diárias e162rodapés mensais, sem erroJS ouPOSTfinanceiro. ConferênciaRodolfo/Geizian e cinco gestores, desktop/mobile; todos os sites das redes presentes. Sessão temporária encerrada comlogout401.
-Duas falhas apenas no verificadorDOM foram recuperadas sem repetir a transação: locator desanexado por rerender e seleção fixa da primeira coluna lendoCADzero em vez deUSD. Verificador passou a reler elementos vivos e selecionar pela semântica dos cabeçalhos; asserções monetárias mantidas. Logs anteriores preservados.

## Evidência e reversão

`apps/finance-system/private/november-networks-1583247334958043238/`: `plan.json`, `backup-receipt.json`, `stage-verify.json`, `production-apply.json`, `production-verify.json`, `independent-readback.json`, `browser-proof.json` e snapshots imutáveis.

Backup remoto `/home/zeus/mgs-finance-backups/netclose-close-1583247334958043238/finance-before.dump`; local `netclose-before.dump` na pasta privada acima. Rollback deve retirar apenas os overlays/destinos desta autoridade e recalcular sob admissão/revision guard, preservando escritas posteriores; não restaurar banco inteiro sem decisão própria. Backup/baseisolada mantidos, sem exclusão.

Fonte canônica: `docs/finance-monthly-closing-reference-sheets.md`. Checkpoint `ZEUS-FINANCE-NOVEMBER-REDE1-REDE2-1583241630234976407` concluído. Isso encerra as redes e a transferência autorizadas, não afirma fechamento bancário, conferênciaM2/AV ou execução de pagamentos de novembro.
