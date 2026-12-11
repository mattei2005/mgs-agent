# Eggbev G006 US-CC-EN Direto — operação compartilhada, somente plano

**Escopo:** `Eggbev-US-CC-EN-DIRECT` nas três contas e threads de campanha delimitadas em `context/routes.md`. Aprovação: Rodolfo `1581019341489569915`. O cadastro não autoriza campanha, cópia, upload, agendamento ou alteração de permissão. Ares continua único executor de Campaign Ops.

## Seleção e validação

- Use `engine-v3/config.json#/operation_accounts/Eggbev-US-CC-EN-DIRECT`. O ID da conta e o app não identificam a estratégia. Resolva a conta pela thread de campanha vinculada; revalide no Discord o pai e a mensagem humana da origem antes de aceitar o plano. A autoria e a posição da mensagem no Discord não são, por si, aprovação de orçamento/serving. Uma thread de relatórios não dá admissão para campanhas.
- `validate` e `plan` aceitam um draft `WEBSITE`, `from_zero_prestaged`, `PAUSED`, de uma só conta, com `discord_origin = {thread_id, message_id}` e `request_id = eggbev-direct-<message_id>`. Não reserve `pg`, não use runners BOT/SHEIN, não sele para execução. O resultado tem `admission=PLAN_ONLY`, `writes_enabled=false`; a origem é verificada em leitura no Discord, sem chamada Meta nesse plano.
- O binding do Direto seleciona a identidade corporativa já aprovada. A Conta 03 compartilha o app com a identidade BOT, mas não o ator nem o item 1Password. O lookup e a negativa devem considerar a operação antes da conta/app. O BOT mantém bindings, `pg`, quota e locks de sempre; novos planos não criam lane ou lease. Compartilhar credencial com SHEIN não transfere naming, Page, pixel, evento, tracking nem permissões.

## Gate para sair de PLAN_ONLY

Obtenha uma campanha-modelo Direta explicitamente aprovada, com identidade exata da conta, ou a especificação aprovada por conta: Page anunciante autorizada, pixel, evento/otimização, URL do quiz e campos/posição literais de tracking. Confirme a disponibilidade com o ator corporativo em leitura; preserve diferenças por conta, e não converta exemplos históricos de `LANDING_PAGE_VIEWS` sem pixel/evento em modelos de conversão. Verifique também o contrato de naming, o modo de criação/clone e o caminho de readback antes de liberar escrita. Nunca aceite fixture, grant de conta ou `DRY_RUN_OK` como prova de serving.

Até essa validação, `prevalidate`, transporte de escrita e `execute` ficam bloqueados. Não remova o gate para testar; não rode canário Meta no escopo desta manutenção. Se os ativos não puderem ser identificados, solicite apenas a referência aprovada ou os valores faltantes na origem. Reversão desta preparação: retirar somente o binding adicional (preservando alterações concorrentes), depois reverter os trechos do runtime com o snapshot de manutenção, sob comparação do baseline. Nenhuma reversão de campanha ou grant é necessária.
