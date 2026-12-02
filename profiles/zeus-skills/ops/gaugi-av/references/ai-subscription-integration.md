# IA do Gaudi: API BYOK versus plano ChatGPT/Codex

## Procedimento de avaliação

1. Separar três credenciais/produtos: chave OpenAI Platform para inferência, OAuth ChatGPT para uso elegível do plano e chave Gaudi Developers API para escrever no CMS. Nenhuma substitui as outras por simples colagem no campo API key.
2. Conferir a tela e o contrato do Gaudi. A imagem fornecida na mensagem Discord 1577711770116558898 mostra AI Settings BYOK, provedor OpenAI, seletor de modelo e chave mascarada. Não comprova OAuth, endpoint/base URL customizado ou provedor Codex. A referência Public API consolidada documenta conteúdo, não configuração dos provedores de IA. Não anunciar ausência absoluta de recurso sem acesso à configuração completa/fornecedor.
3. Revalidar os documentos oficiais OpenAI antes de recomendar cobrança ou integração: benefícios, elegibilidade e disponibilidade mudam. Cobrança separada de ChatGPT/API não significa necessariamente ausência de créditos API oferecidos como benefício do plano.
4. Primeiro verificar o benefício API do ChatGPT Pro/Business no billing da conta e sua organização OpenAI Platform. O guia consultado descreve US$200 por ciclo mensal completo para Pro US$200, ativação explícita, mesma conta/email e ownership da organização, assinatura paga ativa há pelo menos sete dias, primeiro crédito proporcional e expiração ao fim do ciclo sem rollover. Isso é crédito API separado, não consumo da franquia Codex; não confirmar elegibilidade/saldo do usuário sem leitura da conta. Os créditos descritos não aumentam limites ChatGPT/Codex. IMPORTANTE: o modal de confirmação fornecido por Rodolfo na mensagem 1577716841030095032 informa consequência mais forte que mera exclusão da cobertura: resgatar o benefício DESATIVA acesso Codex pelas API keys da organização selecionada, inclusive com créditos comprados. Restaurar esse acesso exige cancelar o benefício. Codex pela assinatura e uso regular da API não são afetados. Explicar esse impacto organizacional antes de recomendar confirmação; não presumir que nenhuma outra integração usa Codex por API key. Diferenciar preview de crédito de resgate concluído e verificar saldo após confirmação autorizada. Não ativar benefício, billing, recarga ou vincular organização sem o gate vigente.
5. Para o botão nativo do Gaudi usar a franquia ChatGPT, exigir implementação do fornecedor: Sign in with ChatGPT, consentimento específico de ChatGPT plan usage, renovação/armazenamento seguro de OAuth e adaptação das chamadas. Login de identidade sozinho não habilita inferência. A documentação consultada limita apps comerciais/remotamente hospedados a acesso selecionado/solicitação; não presumir aprovação do Gaudi nem sugerir contorno via proxy de tokens.
6. Diferenciar integração nativa de fluxo externo: cliente privado Codex/SDK gera conteúdo, valida o JSON Schema do catálogo e envia rascunho pela Gaudi Public API. A escrita draft Monteralis já possui evidência em draft-write-validation.md, mas isso não prova pipeline Codex–Gaudi end-to-end, escrita Belverica ou publicação. Verificar autenticação, elegibilidade, limites e autoridade editorial antes de construir/executar. Não expor execução Codex a ambiente público/não confiável.
7. Se houver interesse em endpoint OpenAI-compatible/proxy, validar suporte real a base URL e contrato no Gaudi antes de propor. Não reutilizar/exportar auth do Hermes ou colar token OAuth em campo BYOK como se fosse chave estática.
8. Entregar distinção entre confirmado documentalmente, hipótese de arquitetura e teste real. Pesquisa não autoriza mudanças no painel, geração de conteúdo ou publicação. Uso incluído não é ilimitado: preservar pausa/fila quando houver limites, sem fallback pago automático.

## Fontes oficiais consultadas

- https://developers.openai.com/api/docs/guides/chatgpt-api-credits.md — benefício API, elegibilidade, ativação, cobertura e expiração.
- https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform — separação de billing e ressalva dos benefícios API.
- https://developers.openai.com/siwc/quickstart.md — disponibilidade, identidade versus permissão de uso do plano.
- https://developers.openai.com/siwc/token-sharing-open-source.md — integração OSS/local e host VM; apps pagos/remotamente hospedados exigem solicitação de acesso.
- https://developers.openai.com/cookbook/articles/sign-in-with-chatgpt — exemplo oficial de reescrita de texto, não restrito a programação.
- https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server — OAuth autorizado com app-server; catálogo de modelos não prova entitlement.
- https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations.md — restrições da rota SIWC: store:false, stream:true, campos/ferramentas não suportados; não é API BYOK drop-in.
- https://learn.chatgpt.com/docs/non-interactive-mode — codex exec, autenticação reutilizada, saídas estruturadas e automação privada confiável.
- https://learn.chatgpt.com/docs/codex-sdk — SDKs para integração programática; não presume que app terceiro já os implemente.

## Limites da pesquisa de origem

Documentação Gaudi previamente consolidada e screenshot do usuário foram examinados; nenhum login ao painel, chamada de geração, teste OAuth/Codex, resgate de benefício ou escrita Gaudi foi executado. Busca web foi atendida pelo failover Exa após indisponibilidade do backend ddgs; extração das fontes oficiais funcionou. Os valores do benefício são evidência documental, não saldo/eligibilidade comprovados da conta de Rodolfo.
