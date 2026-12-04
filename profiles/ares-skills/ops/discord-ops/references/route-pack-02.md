### Pedidos operacionais ao Zeus e permissões de canais

Quando Rodolfo incumbir o agente atual de acionar Zeus, enviar no canal/thread operacional do Zeus **mencionando explicitamente o bot Zeus (`<@1496296175014252634>`)**. Sem user mention, Zeus pode não ler/agir por causa de `DISCORD_ALLOW_BOTS=mentions`. Se Rodolfo já marcou Zeus diretamente para agir, não duplique a solicitação em nome dele.

Quando o pedido for adicionar pessoas a um canal de logs, primeiro verificar se o bot do perfil atual tem permissão real no canal (`GET /channels/<id>` + permissões computadas, especialmente `MANAGE_ROLES`/`MANAGE_CHANNELS`). Se tiver, aplicar permission overwrite por usuário e validar com novo `GET /channels/<id>` antes de reportar sucesso. Se não tiver, aí sim encaminhar ao Zeus/admin com mention explícita e IDs.

Se Rodolfo corrigir que uma mensagem ao Zeus foi enviada sem mention, reenviar a mensagem corrigida imediatamente com o user mention real do Zeus no início; não tratar como já entregue nem apenas explicar a regra. Para pedidos de permissão/canal (ex.: adicionar usuários ao `logs-aquisicao`), listar IDs em texto normal fora de bloco de código se a mention do Zeus precisa acordar o bot. Antes de concluir que precisa do Zeus, porém, verificar se o bot do agente atual já ganhou permissão no canal: `GET /channels/{channel_id}`, `GET /guilds/{guild_id}/members/{bot_id}`, roles/overwrites e flags efetivas (`MANAGE_ROLES`/`MANAGE_CHANNELS`, `CREATE_PUBLIC_THREADS`, `SEND_MESSAGES_IN_THREADS`). Se a permissão existir, aplicar `PUT /channels/{channel_id}/permissions/{user_id}` para os usuários pedidos e validar os overwrites por GET; só acionar Zeus/admin quando faltar permissão real.

Não enviar tarefa operacional em `#alerts-infra`. `#alerts-infra` é para `[REPORT-INFRA]`, alertas e rastreabilidade de mudanças; abrir tarefa lá polui o canal e cria thread fora do contexto correto.

Fluxo:
1. Tentar enviar no alvo do Zeus (`discord:#zeus` ou canal ID do Zeus disponível no ambiente).
2. Se `send_message` retornar `403 Missing Access`, **não usar `#alerts-infra` como fallback de tarefa**.
3. Reportar o bloqueio ao Rodolfo e pedir/corrigir permissão do bot no canal do Zeus, ou usar outro alvo do Zeus explicitamente autorizado por Rodolfo.
4. Só usar `#alerts-infra` quando a mensagem for realmente um `[REPORT-INFRA]`/alerta de infra, não um pedido operacional.

Verificar acesso ao destino operacional antes do envio; um destino de alertas acessível não substitui a thread de trabalho autorizada.

- No readback HTTP do REPORT-INFRA, reproduzir o `User-Agent` do transporte canônico (`MGS-Zeus/1.0`) junto da mesma identidade autorizada. Um GET `urllib` sem esse header pode retornar 403 mesmo quando o mesmo GET com o header funciona; confirmar com os headers do transporte antes de classificar como `Missing Access` ou pedir mudança de permissão. Validar o ID exato, `content` vazio, embed e ausência de mentions; nunca reenviar um POST apenas porque seu readback falhou.

### Limpeza autorizada e recuperação por falta de permissão

1. Resolver o conjunto exato de canais pais e threads, a autorização de exclusão e o executor atual. Inventariar mensagens e autores, congelar os IDs autorizados e preservar evidência local antes de qualquer remoção; não duplicar a limpeza de um executor vivo.
2. Consultar `GET /users/@me`, os canais pais/threads, `GET /guilds/{guild_id}/members/{bot_id}` e `GET /guilds/{guild_id}/roles`. Calcular permissões base de `@everyone` e roles do membro; considerar `ADMINISTRATOR` e aplicar os overwrites na ordem everyone → agregação de roles → membro. Conferir `MANAGE_MESSAGES` para mensagens de outros autores, além de acesso e leitura. Não inferir capacidade administrativa a partir de uma exclusão própria bem-sucedida.
3. Dentro do escopo autorizado, reconciliar cada mensagem antes de excluir e confirmar ausência por GET após a exclusão. Persistir removidas, falhas e remanescentes por thread; validar que threads e respectivos pais continuam existindo. Uma limpeza parcial não pode ser rotulada como integral.
4. Se a permissão não permitir concluir, manter os IDs restantes resumíveis e encaminhar somente esse restante a Zeus/admin na thread operacional autorizada. Informar autorização, conjunto exato, prova da limitação e critério de encerramento; pedir execução pela identidade própria e autorizada do administrador, não fornecer ou usar sua credencial como fallback. Não solicitar grant de role/permissão se a autorização existente é apenas para limpar mensagens.
5. Usar outbox/nonce estáveis para o handoff. No payload, combinar a mention textual com `allowed_mentions={"parse": [], "users": [target_bot_id], "roles": [], "replied_user": false}`; `parse=[]` sem a allowlist `users` pode impedir que o destinatário receba a mention. Depois, fazer GET do ID exato e conferir conteúdo, destino, autor e presença de `target_bot_id` no array `mentions`. Em POST ambíguo, reconciliar pelo ID/nonce antes de qualquer retry.
6. Pedir retorno com evidência verificável e mention ao agente responsável para retomar a validação. Registrar handoff entregue como dependência aberta, não como execução ou limpeza concluída. Após o retorno, conferir os IDs remanescentes e o estado atual das threads, reconciliar o checkpoint do trabalho e somente então liberar o aviso integral; o encaminhamento não elimina o bloqueio sozinho.

### Atualização scoped de channel_prompts

Reconciliar prompts de canal quando a regra canônica mudar; autorização correta no contrato não elimina uma instrução antiga restritiva no prompt. Alterar pelo `hermes --profile <perfil> config set --force discord.channel_prompts.<ID> <valor>` somente no perfil próprio e no recorte autorizado. Validar a coerção do CLI instalado antes de gravar um prompt multilinha: há versões em que `json.dumps(text, ensure_ascii=False)` é persistido literalmente com aspas e `\\n`, enquanto texto bruto com bullets/`:` é recusado como YAML inválido. Se o leaf não aceitar o texto exato, ler o mapa `discord.channel_prompts`, substituir somente os IDs autorizados e passá-lo como objeto JSON ao `hermes --profile <perfil> config set discord.channel_prompts <json-do-mapa>`. Verificar igualdade dos textos, tipo string, ausência de serialização residual e comparação estrutural de toda a configuração restante. Coordenar writer único; uma atualização concorrente exige novo readback e reconciliação, nunca sobrescrita com snapshot antigo. Fazer backup, readback dos IDs exatos e comparação estrutural de todo o restante inalterado. Não reiniciar dentro do turno. O adapter Discord pode conservar `config.extra` em memória: persistência em disco não comprova que o prompt novo foi carregado no processo ativo; validar a resolução runtime ou encaminhar refresh seguro ao responsável, sem declarar reload não realizado. Testar o texto lido como string e os mesmos seis IDs antes de concluir.

### Drift de canais Discord entre `.env` e `config.yaml`

Se um canal consta em `discord.allowed_channels` e `discord.free_response_channels` no `config.yaml`, mas mensagens humanas não geram sequer `inbound message`, confira o ambiente efetivo do processo antes de culpar permissões ou intents. O adaptador Discord preserva precedência legada de `DISCORD_ALLOWED_CHANNELS` sobre `config.extra.allowed_channels`; uma lista antiga na `.env` pode bloquear canais novos antes do processamento, mesmo quando `allow_from`, prompts e permissões Discord estão corretos.

Correção canônica: faça backup protegido da `.env`, remova os overrides comportamentais duplicados `DISCORD_ALLOWED_CHANNELS`/`DISCORD_FREE_RESPONSE_CHANNELS` e mantenha a lista ativa somente no `config.yaml`; não copie settings não secretas de volta para `.env`. A mesma precedência vale para `DISCORD_THREAD_AUTO_ADD_USERS` e `DISCORD_THREAD_AUTO_ADD_USERS_BY_CHANNEL`: um mapa legado sem um canal novo faz a thread cair silenciosamente no grupo global mínimo, mesmo quando o mapa do canal está correto no YAML. Remova também esses dois overrides comportamentais da `.env` e mantenha membros globais/por canal somente em `discord.thread_auto_add_users*` no `config.yaml`. Faça reload seguro somente do gateway afetado. Valide a precedência efetiva (`env` quando presente, senão config), o ambiente do novo processo sem os quatro overrides legados e o mapa YAML por canal; não exija que o processo reexporte os valores YAML como variáveis de ambiente. Depois confirme serviço/Discord, canais por API, membros exatos da thread por `/thread-members` e uma mensagem humana real recuperada ou recebida, com resposta lida no destino.

### Enviando mensagem Zeus → Atena em outro canal

Para comunicação **cross-channel** Zeus → Atena, incluir `<@BOT_ID>` porque Atena usa `DISCORD_ALLOW_BOTS=mentions`:

```python
send_message(
    message="<@1496306920494202950> Atena, aqui é o Zeus. [pergunta]",
    target="discord:1496267571543019653"
)
```

Sem o user mention do bot Atena, Atena ignora silenciosamente.

Em thread compartilhada, não usar esse padrão automaticamente; só acionar Atena com mention se Rodolfo pedir explicitamente.

### Verificando que Atena recebeu

```bash
tail -20 /root/.hermes/profiles/atena/logs/agent.log
# Esperar: inbound message: platform=discord user=Zeus ...
```

### Lendo a resposta da Atena

```bash
ls -t /root/.hermes/profiles/atena/sessions/session_*.json | head -1
python3 -c "
import json
with open('/root/.hermes/profiles/atena/sessions/session_XXXXXXXX.json') as f:
    s = json.load(f)
for m in s.get('messages', []):
    if m.get('role') == 'assistant':
        content = m.get('content','')
        if isinstance(content, list):
            for c in content:
                if isinstance(c, dict) and c.get('type') == 'text':
                    print(c['text'])
        elif content:
            print(content)
"
```

### Formato REPORT-INFRA (Atena/Ares → Zeus)

REPORT-INFRA usa somente Discord Embed pelo helper canônico `/root/mgs-agent/scripts/send-report-infra-embed.sh`: `content` vazio, sem mentions, sem thread e sem segunda cópia em texto. O adaptador `/root/mgs-agent/scripts/ares-report-infra.sh` permanece compatível com payloads legados, mas os converte para o mesmo embed. Não usar `send_message` nem `ares-discord-post-with-thread.py` para REPORT-INFRA. Validar sem sujar o canal com `ares-report-infra.sh --dry-run`.

Zeus responde com máximo 2 linhas:
- `✅ Registrado.`
- `✅ Registrado. Inventário atualizado (commit XXXX).`
- `❌ Erro ao processar: {motivo}`

#### Fallback quando `send_message` retorna Missing Access

Se o webhook do `#alerts-infra` funciona mas `send_message` direto do agente retorna `403 Missing Access`, corrigir permissões do bot no canal em vez de depender apenas do webhook, quando Rodolfo autorizar:

```text
Passo | Ação
------|------------------------------------------------------------
1     | Validar o token do bot alvo com GET /users/@me sem imprimir token
2     | Validar que um bot admin/Zeus consegue GET /channels/<alerts-infra>
3     | Confirmar que o bot alvo é membro do guild
4     | Aplicar permission overwrite no canal para o user ID do bot alvo
5     | Liberar: VIEW_CHANNEL, SEND_MESSAGES, READ_MESSAGE_HISTORY, EMBED_LINKS, ATTACH_FILES
6     | Validar GET /channels pelo bot alvo
7     | Fazer um `send_message` real no #alerts-infra com REPORT-INFRA
```

Pitfall: uma URL de webhook pode ser válida mesmo quando `send_message` do bot falha por falta de acesso ao canal. Trate webhook e bot permissions como caminhos separados; validar ambos quando o usuário quiser fallback direto.

### Convenção de canal Discord por tipo de alerta

| Tipo | Canal | Webhook 1Password |
|---|---|---|
| Infra crítica (auto-push, deploy) | `#mgs-alerts` (1498132022634483894) | `Discord Webhook - Alerts Infra Channel` |
| Saúde Yoast/Readability | `#alerts-yoast` (1498193722871910550) | `Discord Webhook - Alerts Yoast Channel` |
| REPORT-INFRA / alertas infra | `#alerts-infra` (1498132022634483894) | `Discord Webhook - Alerts Infra Channel` |

**NÃO usar** o webhook `#zeus-admin-agent` para alertas automáticos de cron/monitor. Reservado para conversa operacional Rodolfo↔Zeus e commits interativos; `[REPORT-INFRA]` de agentes deve ir para `#alerts-infra` (1498132022634483894).

### Layout de alertas automáticos via webhook

Quando ajustar ou criar alertas nos canais `#mgs-alerts` / `#alerts-yoast`, evitar mensagens longas em texto corrido. Rodolfo considera esse formato poluído e difícil de entender.

