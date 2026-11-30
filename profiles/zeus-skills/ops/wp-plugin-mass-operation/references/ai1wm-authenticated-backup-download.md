# All-in-One: download autenticado com diretório público bloqueado

## Diagnóstico e autoridade

- Confirme webapp por `wp option get home`, plugin ativo, arquivo existente e HTTP Range anônimo. Uma regra Nginx `block-backup-download.conf` pode bloquear tanto `ai1wm-backups` quanto `.wpress`; estar logado no WordPress não autentica uma URL estática do Nginx.
- Consulte `data/authorized-users.json` → `backup_download_delegation` antes de pedir confirmação adicional. A decisão Rodolfo `1576985637008048240` cobre pedidos equivalentes controlados do dev em infra-dev/threads, inclusive o recorte Nginx. Nunca amplie isso a backups públicos, credenciais, permissões ou firewall global.
- Quando o operador confirmar download logado, uma ponte limitada ao painel pode evitar qualquer alteração Nginx. Não confunda backend encontrado com download completo validado.

## Implementação validada

Fonte exercitada: `/root/mgs-agent/artifacts/ai1wm-auth-download-1577013477409824970/mgs-ai1wm-auth-download.php`. Esse artefato tem hosts/expiração históricos e não deve ser redeployado sem adaptação explícita.

- No All-in-One 7.113, a tela Backups usa links estáticos quando `ai1wm_direct_download_supported()` é true. O AJAX nativo `ai1wm_backup_download_backup` tem gate de capacidade + segredo, mas a UI fallback baixa o arquivo inteiro para um Blob. Para arquivos maiores que 1 GB, prefira stream de navegador em vez de alocar o arquivo inteiro na memória JS.
- Preserve o plugin original e Nginx; use MU adapter pequeno, com janela fixa aprovada pelo operador. Intercepte apenas o clique dos links `[download]` `.wpress` dentro de `#ai1wm-backups-list` e direcione para um `admin-post` autenticado.
- Exija sessão + `manage_options` + capacidade de migração existente + nonce; rejeite guest e não-admin. Não crie usuário, não conceda papel e não altere senha/2FA para testar.
- Valide basename `.wpress`, realpath imediatamente dentro de `AI1WM_BACKUPS_PATH`, existência/leitura e ausência de symlink. Nunca aceite path arbitrário, traversal ou archive não-string.
- Responda attachment/octet-stream, no-store e noindex; suporte HEAD e Range simples (206/416) e stream por chunks, sem carregar o backup inteiro em memória. Verifique expiração em cada request no servidor: não dependa apenas de JS ou cron. Após expirar, responda 410 para o download autenticado e mantenha estáticos anônimos em 403. Adapter expirado pode permanecer inerte; remoção posterior é operação separada.
- Backup deve registrar target preexistente/ausente, hashes Nginx e plugin nativo; congele fonte/expiração. Faça canário em um site antes do segundo. Rollback não destrutivo: renomear somente o MU adapter para extensão não-PHP, preservando prova; não apague arquivos.

## Aceitação

1. Login real com credencial existente pelo wrapper canônico; sem exibir senha, cookie ou nonce. Browser exige vault; se vault do navegador estiver indisponível, o transporte HTTP interno já autorizado pode resolver a credencial 1Password em memória, sem digitação pelo browser ou criação de sessão por impersonação.
2. Página real contém UI bridge; teste do handler JS confirma clique → endpoint e bloqueio após expiração.
3. Admin Range 206 e HEAD 200 com tamanho; guest 403; nonce ausente/inválido 403; traversal 404; Range inválido 416; não-admin negado.
4. Baixe o arquivo completo por HTTP autenticado em stream, descarte o conteúdo após atualizar hash e compare tamanho/SHA-256 com o arquivo remoto original. Um teste de 1 KB sozinho não prova download de 1 GB.
5. Confirme home 200, URL estática do mesmo backup 403, fonte MU idêntica, Nginx e plugin nativo inalterados.
6. Exercite expiração em harness isolado, nunca mudando o relógio ou a expiração da produção. Ao concatenar arquivos PHP no harness, respeite o estado aberto/fechado das tags; parse error do harness não é regressão da produção e não autoriza redeploy.
7. Registre inventário, audit, checkpoint e REPORT-INFRA com readback da mensagem exata. Informe ao operador o caminho do painel e o prazo com fuso; não envie links públicos de backup nem prometa que dois usuários específicos são os únicos admitidos se o gate real permite todos os administradores existentes.
