# Remuneração do gestor — piso em reais no destaque

## Autoridade e escopo

Rodolfo Mattei344196393512075265, thread1545426987756298340: pedido1577519337898778727, proposta1577519591448649809 e aprovação1577519937667342488. Mensagens e identidade verificadas peloDiscord.

Desde novembro2026, somente no cartão **Remuneração atual** da visão individual do gestor:

- Quando a regra ativa indicar piso (`status=floor`), mostrar o devido BRL nativo no destaque: atualmente **R$3.000,00**, com **Piso mensal aplicado** e **A comissão calculada ainda não supera o mínimo garantido.**
- Quando prevalecer comissão7%/10%, manter o devido emUSD no destaque e identificar a comissão aplicada.
- Não calcular folha no navegador, não fixar3000 artificialmente, não somar piso e comissão. Consumir o estado e o devido já calculados pelaAPI; valor ausente permanece indisponível.
- Projeções7%/10%, detalhes, resultados e demais telas continuam emUSD conforme contrato desde novembro. Pagamentos permanece inalterado. Inativo não ganha piso.
- Remuneração ativa dos períodos nativos ainda sujeitos ao fechamento mostra **Provisório — sujeito ao fechamento.** Não apresentar como valor pago; não inferir fechamento pelo último dia do calendário ou cutoff completo. O fluxo nativo atual não contém fechamento definitivo nessaAPI; um futuro fechamento deve fornecer estado canônico próprio antes de retirar o aviso.
- Agosto–outubro2026 preservam exatamente a apresentação anterior, inclusive complemento pessoal de setembro e exceçãoJoe/outubro. FaixaUSD17000, arredondamentos, valores, câmbios, fontes, histórico, saldos, pagamentos, permissões e autenticação não mudam.

Esta decisão supersede a apresentação exclusivamenteUSD em `docs/finance-november-display-currencies.md` **apenas no destaque do cartão quando o piso se aplica**. Preserva as outras exceções previamente aprovadas. A regra financeira continua em `docs/finance-payroll-usd17000-november.md`.

## Execução

Checkpoint: `ZEUS-FINANCE-FLOOR-BRL-1577519937667342488`.
Pacote: `apps/finance-system/private/floor-brl-1577519937667342488/`.
Estado: publicado e validado. Release`floor-brl-1577519937667342488`committed;589testes completos,50vistas isoladas,50vistas públicas emstage e50emprodução,20conferênciasPagamentos porfase e6controles deperfil.341cenários,40linhas históricas eledger preservados soblocks;zeroescrita financeira. Readback detalhado e governança: `reports/finance-floor-brl-1577519937667342488.md`.
