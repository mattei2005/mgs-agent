# Modelo LLM operacional MGS — GPT-6.2 Sol

Status: ativo, validado em execução nos três gateways; fechamento de reporting registrado no inventário da operação.

## Autoridade e escopo

- Rodolfo, Discord `1577719710949179433`, thread `1577695660730486892`: primeiro migrar tudo para 6.2 Sol; depois apresentar o plano controlado Hermes.
- Perfis operacionais: Zeus, Atena e Ares. Modelo LLM: `gpt-6.2-sol`, provider `openai-codex`, assinatura ChatGPT.
- Abrange principal, todas as rotas auxiliares LLM, delegação, override GPT de canal e os dois pins explícitos de cron encontrados (um já desabilitado, preservado assim).
- Não abrange motores especializados de TTS, imagem ou vídeo. Não muda agenda, runner, destinatário, estado habilitado de cron, credenciais, billing ou estratégia.
- Esta decisão supersede o modelo principal anterior `gpt-6.1-sol` e os seletores auxiliares/pins anteriores `gpt-5.6-sol`, `gpt-5.6-sol-900k`, `gpt-5.5` e o override de canal `gpt-6-astra-900k`, somente nos seletores inventariados desta operação. Históricos de sessão e uso permanecem intactos.

## Aceite demonstrado

- Catálogo Codex por perfil: HTTP 200, slug exato presente.
- Inferência nativa real: 3/3 no modelo exato.
- Sessões novas executadas pelos gateways vivos, sem `--model`: 3/3 respostas exatas, modelo persistido `gpt-6.2-sol` e nenhuma ferramenta executada.
- Auxiliares reais: visão com PNG sintético, texto/compactação e chamada de ferramenta diagnóstica não executada: 9/9 no modelo exato.
- Configurações vivas e mirrors equivalentes; todos os seletores LLM do escopo apontam para 6.2 Sol.
- Contexto resolvido pelo runtime para esta rota Codex: 500.000 tokens; catálogo informa máximo de 872.000. Não confundir com janela da API pública nem transportar o antigo sufixo `-900k` sem compatibilidade.
- Preservados: reasoning configurado, compactação em 90%, Honcho, curator desligado, gateways standalone e poda automática de sessões desligada.
- Adoção por configuração entre turnos validada: PIDs Zeus 1504, Atena 1829, Ares 751, todos active/running. Não houve restart. O turno original em andamento pode terminar no modelo anterior.
- Runtime Hermes permanece em `afbd6248003ab1364b27bedd9275e13eeca3aac5`; não houve instalação/update de Hermes.

## Fontes e recuperação

- Configuração ativa: `/root/.hermes/profiles/{zeus,atena,ares}/config.yaml`.
- Mirrors: `/root/mgs-agent/profiles/{zeus,atena,ares}-config.yaml`.
- Aceites: `configuration-result.json`, `live-canaries-result.json`, `auxiliary-canaries-result.json` neste diretório.
- Backup protegido das configurações e jobs anteriores: `/root/.hermes/secure-backups/model-rollout-1577719710949179433/`; sem cópia ou substituição de OAuth.
- Rollback: restaurar somente os seletores alterados a partir do backup, preservando escritas concorrentes, estado de execução dos crons, histórico e autenticação; repetir os canários por gateway. Não restaurar bancos ou auth indiscriminadamente.

## Passo 2 — plano, ainda sem autorização de execução

Usar o fluxo canônico de `hermes-agent-operations` e sua regra de update controlado. Auditoria atual: `hermes-plan-observation.json`. Fazer inventário integral de patches e modificações, alvo main coerente, candidato inativo, snapshot nativo de recuperação, port/testes, gates de configuração/auth/Honcho/Discord/crons, ativação externa sequencial com Zeus por último, rollback e reporting. Não iniciar staging, trocar launcher, reiniciar ou apagar nesta fase de apresentação do plano.
