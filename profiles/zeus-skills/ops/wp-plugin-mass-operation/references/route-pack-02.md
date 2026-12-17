## Acesso RunCloud legado + descoberta live de webapps

### Gates de transporte e paginação RunCloud API

- Use o User-Agent canônico `mgs-agent-runcloud-inventory/1.0` em coletores API. Diante de HTTP403 no transporte genérico, compare a mesma chamadaGET com esse transporte antes de atribuir a falha ao token ou solicitar nova permissão; um200 com a mesma credencial prova que não é necessário rotacioná-la. Reduza erros aos status/códigos, sem expor objeto webapp, pull keys ou headers de autenticação.
- Leia `meta.pagination.total_pages`/`meta.lastPage` e o total declarado, quando presente. Não encerre a enumeração só porque `len(data)` é menor que o `perPage` pedido: o provedor pode aplicar outra paginação. Ausência de hostname só é conclusão após todas as páginas e os domínios dos apps candidatos serem reconciliados.
- Capture HTTP status e `Retry-After` já na primeira resposta 429, sem imprimir headers de autenticação. Suspenda novas consultas API durante o cooldown indicado, inclusive em outros servidores, pois a limitação pode ser compartilhada pela conta; um loop por servidor pode consumir o mesmo limite. Preserve resultados parciais por alvo em vez de deixar uma exceção de `executor.map` descartar as leituras concluídas.
- Para continuar o diagnóstico durante o cooldown, use o inventário apenas como localizador e valide o alvo pelo SSH existente com `wp option get home` e leituras WP-CLI específicas. Esse caminho comprova a instalação e suas configurações, não a criação de webapp, DNS ou SSL pelo painel; qualquer rota de provisionamento alternativa precisa de validação própria antes de ser prometida.


> **Guard de frescor:** o dicionário histórico abaixo não representa o portfólio RunCloud completo atual. Antes de concluir que um domínio não está hospedado ou antes de operar um site ausente da lista, descubra os webapps no servidor em modo read-only e confirme cada alvo com `wp option get home`. Não edite o inventário histórico apenas por suposição.

Descoberta live no MatteiInc01:

```bash
sudo python3 -c 'import glob; print(chr(10).join(glob.glob("/home/runcloud*/webapps/*")))'
```

## Migração PHP de um único webapp RunCloud com componentes congelados

1. Exigir confirmação específica para o runtime e registrar qualquer exclusão do dono (por exemplo, preservar Elementor base/Pro e dependências). Resolver servidor/app por API live e `home` WordPress; enumerar todas as páginas de webapps e congelar o conjunto para comprovar que os demais não mudaram.
2. Obter backup privado atual de banco, webroot e configurações do app. Congelar versões/ativação, mapas arquivo→SHA-256 dos componentes protegidos, dados/conteúdo das páginas e controles MU. Comparar a unidade protegida do clone já aprovado com a produção imediatamente antes do corte; autorização PHP não autoriza corrigir incompatibilidade atualizando o plugin excluído.
3. Usar API v3 documentada `PATCH /servers/{serverId}/webapps/{webappId}/settings/php` com somente `{"phpVersion":"php83rc"}` (ou runtime exato aprovado). Não mudar PHP default do servidor nem operar outros apps. Filtrar os objetos API antes de salvar/imprimir: retornos incluem pull keys.
4. Validar por GET do app, serviço FPM e **worker real do pool do site** após request novo à origem. No `/proc`, exigir título exato `php-fpm: pool <app>` e executable `/RunCloud/Packages/php83rc/sbin/php-fpm`; uma busca de substring no cmdline captura o próprio coletor/sudo, e a versão do WP-CLI padrão não comprova o runtime HTTP.
5. Repetir matriz desktop/mobile, origem/canonical/cache-bypass, menu e guards existentes. Comparar hashes e geometria com a referência anterior, ler apenas o delta dos logs e verificar que a lista de outros apps preservou os campos congelados.
6. Se um gate regredir, voltar pelo mesmo endpoint ao runtime anterior aprovado e validar o rollback público/origem antes de reportar. Não reparar o plugin excluído para forçar a migração. Reportar PHP concluído separadamente de vulnerabilidades comerciais diferidas e de limitações visuais já existentes; avisos de visão devem ser reconciliados com screenshot/DOM anterior antes de chamar regressão.

Documentação: https://runcloud.io/docs/api/v3/api-8617098.

## Renovar o cache inteiro de um WordPress sem apagar arquivos

1. Confirme a instalação e o plugin com `sudo -u <owner> wp --path=<webroot> --skip-plugins --skip-themes option get home` e `wp ... plugin get wp-fastest-cache --fields=name,status,version --format=json`. Inventarie os caches efetivamente ativos. No WP Fastest Cache, confirme separadamente `wp-content/cache/all` e `wp-content/cache/wpfc-minified`: mover só o HTML não renova os assets gerados. Não trate uma rota estática física, `advanced-cache.php`, `.htaccess`, uploads ou um cache compartilhado como cópia descartável.
2. Antes de mover, registre `realpath`, owner, modo, dispositivo, inodes e manifesto das árvores exatas; recuse symlinks e arquivos de terceiros. Registre hashes dos arquivos de controle. Use o usuário do webapp, lock exclusivo e backup privado fora do webroot no mesmo filesystem. Não limpe a árvore genérica `wp-content/cache` nem dispare um comando que apaga arquivos sem a confirmação correspondente.
3. Prepare diretórios vazios com o mesmo owner/modo e teste `renameat2(..., RENAME_EXCHANGE)` em duas pastas privadas no mesmo filesystem. Troque cada árvore gerada por um diretório vazio num rename atômico; o inode antigo deve ir para o backup e o novo ficar no caminho público. Guarde os inodes, a contagem arquivada e quais trocas aconteceram. Se a troca falhar parcialmente, reverta apenas as trocas confirmadas, em ordem inversa e após conferir os inodes. Não faça uma segunda rotação cegamente após um retorno ambíguo.
4. Faça GETs canônicos de home, artigo, sitemap e rota estática de controle; confira que home e artigo regeneram as cópias na origem. Extraia as URLs de CSS/JS do HTML novo e teste cada asset referenciado, não as versões antigas. Se estilos ou rotas regredirem, recupere as duas árvores com a troca inversa, preserve as amostras e valide novamente. Não expire o CDN enquanto a origem estiver inválida.
5. Quando o pedido incluir a borda, execute a purga por hostname pela skill `cloudflare-operations` só depois do canário WordPress. Revalide HTTP, HTML e assets públicos, confirme conteúdo/arquivos de controle intactos e registre cada camada separadamente. Se o problema original estiver em um script hospedado por terceiro, releia a configuração desse fornecedor; a limpeza do site não altera regras publicadas em outro host.

## Migração de SpeedyCache para W3 Total Cache em Nginx

- Trate SpeedyCache + SpeedyCache Pro como uma unidade: faça backup de banco, plugins, `wp-config.php`, `advanced-cache.php`, `wp-content/cache/speedycache` e `wp-content/speedycache-config`; desative Pro antes do base e execute os hooks de desinstalação antes de limpar resíduos.
- Antes de ativar W3 Total Cache em Nginx, grave `config.path` em um `.conf` que o PHP-FPM realmente possa reescrever. Em RunCloud com `open_basedir`, use um diretório oculto dentro do webapp, por exemplo `<webroot>/.mgs-w3tc/spazio-nginx.conf`, pertencente ao usuário da aplicação e com diretório `0700`; não use caminho fora do webapp sem provar acesso pelo PHP-FPM. Exija HTTP `403`/`404` para o arquivo oculto e `404` para `/nginx.conf`.
- Não valide isso apenas por WP-CLI: o CLI pode escrever fora do `open_basedir` do PHP-FPM e esconder um aviso que aparece no painel. Execute `Root_Environment::fix_in_wpadmin()` por um probe HTTP temporário e autenticado por segredo efêmero, remova o probe em `finally` e só então declare o ambiente completo.
- Para canário conservador com Elementor, comece com page cache `file` (Disk Basic) e browser cache ativos; mantenha minify, database cache, object cache, fragment cache, **lazy load**, CDN e Varnish desativados. Defina cada opção explicitamente: configurações históricas do W3TC sobrevivem à inatividade/reinstalação e podem reativar recursos não planejados.
- Valide os assets estáticos do painel do W3TC, especialmente `pub/js/wizard.js`, `pub/css/wizard.css` e `pub/img/w3tc_cube-shadow.png`, tanto por origem quanto publicamente. Se os arquivos existirem e `wp plugin verify-checksums w3-total-cache` passar, mas o Nginx devolver `404`, preserve um manifesto de modes/owners e normalize **somente a árvore do plugin** para diretórios `0755` e arquivos `0644`; nunca aplique `chmod` global ao WordPress. Revalide checksums e todos os arquivos CSS/JS/imagens de `pub/` após a correção.
- Confirme que `wp-login.php` e `/wp-admin/` não recebem script W3TC de lazy load durante o canário. Um `lazyload.enabled=true` herdado combinado com asset inacessível pode esconder CAPTCHA/imagens e impedir login; desative, limpe o cache e valide em navegador sem contornar o CAPTCHA.
- Após o cutover, exija: SpeedyCache ausente da lista de plugins; zero opções, cron hooks, tabelas e paths exclusivos; `advanced-cache.php` identificado como W3TC; `object-cache.php` ausente salvo autorização específica; cache real gerado; home/admin/REST saudáveis; título, canonical e sinais Elementor preservados; `/nginx.conf` público em 404.
- Não use a contagem de `wp search-replace '/~prefix/'` como escopo completo quando Elementor ou RevSlider armazenam URLs em JSON. Slashes escapados e URLs protocol-relative podem ficar fora do dry-run literal. Depois do canário, compare origem e navegador, inventarie `_elementor_data` e campos JSON do RevSlider estruturalmente, separe conteúdo publicado/revisões de logs históricos e faça rollback antes de pedir nova autorização se o volume real ampliar o escopo.
- Para corrigir URLs em `_elementor_data` ou blobs RevSlider, decodifique cada JSON, substitua recursivamente somente strings dentro da estrutura, reencode e grave por chave primária em uma transação InnoDB. Exija contagens separadas de linhas/células e ocorrências, JSON válido antes/depois, zero referências no escopo e hash/contagem inalterados dos logs históricos excluídos; não use SQL textual cego nem inclua tabelas de log só para zerar um dry-run global.
- Ao restaurar CSS/fontes gerados a partir de backup, distinga arquivos totais dos realmente afetados e URLs de fonte totais das afetadas. Preserve byte a byte os CSS não afetados, normalize apenas os afetados e valide: quantidade total, quantidade afetada, substituições, arquivos de fonte existentes, hash origem/público e zero host antigo.
- Uma pasta `.DISABLED` não é órfã só pelo nome. Antes de removê-la, confirme que não aparece em `active_plugins`, não possui referência de filesystem/loader/symlink e não representa a única cópia atual; preserve rollback fora do webroot.

Alvos validados em produção em 2026-08-19:

```text
vagaaqui.com              /home/runcloud/webapps/vagaaqui                    runcloud
newsfolha.com             /home/runcloud/webapps/newsfolha                   runcloud
jobs.newsfolha.com        /home/runcloud/webapps/newsfolha-jobs              runcloud
financescredit.com        /home/runcloud/webapps/financescredit              runcloud
deolhonoworld.com         /home/runcloud/webapps/deolho                      runcloud
jobs.deolhonoworld.com    /home/runcloud2/webapps/jobs-deolhonoworld-com     runcloud2
noticiainforme.com        /home/runcloud/webapps/noticiainforme              runcloud
esp.noticiainforme.com    /home/runcloud/webapps/esp-noticiainforme          runcloud
scorexboost.com           /home/runcloud/webapps/scorexboost                 runcloud
jobs.scorexboost.com      /home/runcloud/webapps/sscorexboost-jobs           runcloud
```

Para validar um alvo descoberto:

```bash
sudo -u <owner> wp --path=<root_path> option get home --allow-root
```

## Recuperação SSL RunCloud após migração de DNS

Quando um domínio deixa a Cloudflare e passa a usar outro DNS autoritativo, não presuma que o SSL acompanha a migração. O RunCloud pode continuar com `authorizationMethod=dns-01` e `api_id` da integração Cloudflare; o certificado vence porque o TXT é criado no provedor que já não é autoritativo.

Procedimento seguro:

1. Confirme NS, A/AAAA/CNAME, CAA, HTTP e o certificado público com `dig`, `curl` e `openssl s_client`. Consulte `GET /servers/{serverId}/webapps/{webappId}/log`; a evidência canônica observada foi `domain is not found in the selected DNS provider`.
2. Resolva servidor, webapp e domínio pela API v3 usando o item `RunCloud API - MGS`. Nunca imprima o objeto bruto do webapp: ele inclui `pullKey1` e `pullKey2`. Reduza a saída aos IDs, nomes e campos SSL necessários.
3. Leia `GET .../ssl/advanced` antes de escolher a rota. Com `advancedSSL=true`, opere `.../domains/{domainId}/ssl/{sslId}`; o endpoint básico `.../ssl` pode retornar `200` e criar um objeto transitório sem substituir o certificado Advanced SSL ativo.
4. Se `www=1` mas o hostname `www.<domínio>` não resolve e não faz parte do escopo público real, altere apenas `www=false` por `PATCH .../domains/{domainId}/meta`, preservando `type` e `redirection`, e valide por GET. Não amplie DNS silenciosamente.
5. Troque a autorização do SSL existente para HTTP-01 por `PATCH .../domains/{domainId}/ssl/{sslId}` com `authorizationMethod=http-01`, preservando `enableHttp`, `enableHsts` e `sslProtocolId`; faça readback. Embora a documentação do PATCH destaque apenas flags de HTTP/HSTS/protocolo, a API v3 aceita e persiste `authorizationMethod`.
6. O `PUT` de redeploy pode responder `200` antes de a emissão assíncrona terminar. Continue validando API, activity log e TLS público. Uma leitura ainda antiga imediatamente após o PUT não prova falha; uma nova validade/serial posterior prova recuperação.
7. Excluir o SSL instalado é Critical Subset. Após a confirmação e imediatamente antes do DELETE, releia `validUntil`, `renewalDate`, `authorizationMethod`, ID e o certificado público (serial/validade). Compare com o snapshot mostrado na confirmação e **aborte se qualquer campo material mudou**. Uma renovação assíncrona pode concluir entre a confirmação e a execução; nunca delete um certificado que já se recuperou só porque o ID permaneceu igual.
8. Somente se o estado continuar expirado e a exclusão estiver confirmada: DELETE exato, GET provando ausência, POST Advanced SSL com `provider=letsencrypt`, `authorizationMethod=http-01`, `environment=live` e flags preservadas, depois GET provando novo ID e validade.
9. Feche apenas após HTTPS `200`, HTTP→HTTPS esperado, cadeia confiável, SAN exato, validade nova, configuração RunCloud em HTTP-01 sem `api_id` ativo no novo objeto e activity log sem erro novo.

Se uma tentativa intermediária falhar, reconcilie o estado real antes de qualquer retry. Em especial, um POST básico `200`, um PUT assíncrono ou um mtime de certificado não autorizam repetir/deletar cegamente.

### Certificado público Cloudflare ≠ certificado de origem RunCloud

Antes de chamar um certificado público de “certificado RunCloud a vencer”, determine quem termina o TLS:

1. Compare `validUntil` no RunCloud com o `notAfter` servido por `openssl s_client`. Se as datas, serial ou emissor divergirem e o hostname resolver para IPs Cloudflare, o navegador está vendo o **Edge Certificate da Cloudflare**, não o certificado de origem do RunCloud.
2. Um redeploy Let’s Encrypt no RunCloud renova apenas o certificado entre Cloudflare e a origem. Ele não renova nem antecipa a renovação do Universal SSL público; executar esse redeploy para corrigir a validade vista pelo navegador é uma ação sem efeito sobre o alvo real.
3. Para zonas Cloudflare, consulte `GET /zones/{zone_id}/ssl/certificate_packs?status=all`. Reduza a saída a `type`, `status`, `hosts`, `validity_days`, `issuer`, `expires_on` e `validation_errors`; nunca imprima token ou IDs sensíveis desnecessários.
4. Universal SSL é gerenciado automaticamente pela Cloudflare, normalmente por 90 dias, e entra na janela automática de renovação 30 dias antes do vencimento. `type=universal`, `status=active`, zona ativa e ausência de `validation_errors` não exigem intervenção antes dessa janela; `backup_issued` é evidência adicional de continuidade quando presente.
5. Não desligue/religue Universal SSL, não exclua certificate pack e não force troca de CA para “renovar agora”. Essas ações podem retirar cobertura pública, ampliam o escopo e exigem autorização específica. Se a API não tiver permissão para listar packs, reporte a lacuna e use como evidência complementar apenas zona ativa, NS Cloudflare, IPs edge, cadeia pública válida e documentação oficial de auto-renovação.

Regra de reporte: se a primeira análise atribuiu incorretamente o vencimento público ao RunCloud, corrija a afirmação antes de executar. Uma autorização dada com base nessa premissa não autoriza trocar o alvo para Cloudflare; mudança de escopo exige nova autorização.

## Alterar rodapé pelo ajuste nativo do tema

1. Abra a URL canônica sem query e identifique o bloco de copyright, seu texto e os links atuais. No RunCloud, confirme `wp --path="$webroot" option get home`, `option get stylesheet` e `option get template` como dono do webapp. Entre no webroot já sob essa identidade se a conta SSH não puder atravessá-lo. Leia o template ativo para provar o vínculo com o ajuste; compare com a chave exata na saída de `wp --path="$webroot" --skip-plugins --skip-themes theme mod list --format=json` e não exiba os demais valores. Não substitua texto no banco inteiro nem edite o PHP quando o tema oferece o campo certo.
2. Salve `wp --path="$webroot" option get "theme_mods_$stylesheet" --format=json` em backup privado fora do webroot. Releia o valor antigo imediatamente antes de escrever. Quando o ajuste for um theme mod, use `wp --path="$webroot" --skip-plugins --skip-themes theme mod set "$key" "$value"` se a leitura tiver confirmado que o ajuste nativo funciona sem esses componentes. Em nova invocação, verifique que só as chaves autorizadas mudaram. Prepare o inverso com os valores originais.
3. Se apenas o texto mudou e o WP Fastest Cache entrega HTML antigo, catalogue somente `wp-content/cache/all/**/index.html` comprovadamente gerados pelo plugin e que contenham o texto antigo **no bloco do rodapé**. Registre caminho, inode e hash; valide caminho, dono e ausência de symlinks. Com executor único, confira a identidade dos arquivos imediatamente antes de movê-los para backup privado no mesmo filesystem. Preserve `index.xml`, `wpfc-minified`, rotas estáticas, uploads e arquivos de controle: o novo texto não invalida esses arquivos. Reenumere as cópias obsoletas; não faça purga ampla para compensar uma falha de validação.
4. Faça GETs canônicos sem query na origem e no endereço público, amostrando home, artigo, categoria e uma página legal que use o mesmo rodapé. Para testar uma origem confirmada, use `curl --resolve "$host:443:$origin_ip" "https://$host$path"`, preservando Host, SNI e validação TLS. Exija HTTP 200, um único bloco de copyright, as linhas novas exatas e o texto antigo ausente **nesse bloco**. Confirme no navegador o texto visível, as quebras de linha e os links preservados. Se houver regressão, confira se o valor atual ainda é o desta operação antes de restaurar o mod e reconciliar apenas os HTMLs afetados, sem sobrescrever arquivos concorrentes. Se apenas a borda continuar antiga, investigue a camada e use a invalidação autorizada mais estreita depois que a origem passar.

### Ajustes por tema

- **JBF (`jbf-wp-theme-main`):** quando `footer.php` confirmar `get_theme_mod('copyrights', ...)` dentro de `.copyright`, grave o bloco completo em `copyrights`; use `<br>` para separar linhas solicitadas. Não altere o nome global do site para mudar essa assinatura.
- **CompanyBRS (`companybrs-theme`):** preserve `companybrs_footer_name`/nome do site, pois o tema renderiza `© {year} {tenantName}.` por conta própria. Grave só a cauda em `companybrs_footer_copy` (ou em `companybrs_footer_copy_<lang>` se o idioma ativo exigir). Se o parágrafo do operador anterior também estiver em `companybrs_disclaimer_text` e estiver no escopo, remova só esse `<p>` e preserve os demais avisos. Não grave o parágrafo completo nos dois blocos: duplica o copyright. Valor vazio também não desliga o copyright, pois a função aplica o default.

Se o pedido também incluir adicionar uma linha a `ads.txt`, preserve as linhas existentes, faça append somente se a linha exata estiver ausente e exija contagem pública igual a 1.

## Dicionário histórico de 27 sites

```python
SITES_RUNCLOUD = {
    "162.55.28.178": {  # MatteiInc01
        "op_item": "Runcloud Server 01 - 162.55.28.178- zeus Acesso",
        "sites": [
            ("/home/runcloud/webapps/eggbev", "eggbev.com", "runcloud"),
            ("/home/runcloud/webapps/finance-wantabrand", "finance.wantabrand.com", "runcloud"),
            ("/home/runcloud/webapps/finanzas-eggbev", "finanzas.eggbev.com", "runcloud"),
            ("/home/runcloud/webapps/finanzas-lyzmo", "finanzas.lyzmo.com", "runcloud"),
            ("/home/runcloud/webapps/lyzmo", "lyzmo.com", "runcloud"),
            ("/home/runcloud/webapps/newsoun", "newsoun.com", "runcloud"),
            ("/home/runcloud/webapps/newsoun-de", "de.newsoun.com", "runcloud"),
            ("/home/runcloud/webapps/newsoun-finanzas", "finanzas.newsoun.com", "runcloud"),
            ("/home/runcloud/webapps/seuprimeiroempleo", "empleo.seuprimeiroempregoam.com", "runcloud"),
            ("/home/runcloud/webapps/seuprimeiroempregoam", "seuprimeiroempregoam.com", "runcloud"),
            ("/home/runcloud/webapps/topfeedfinance", "finance.topfeed.fun", "runcloud"),
            ("/home/runcloud/webapps/topfeedfinance-finanzas", "finanzas.topfeed.fun", "runcloud"),
            ("/home/runcloud2/webapps/wantabrand", "wantabrand.com", "runcloud2"),  # runcloud2!
            ("/home/runcloud/webapps/zuout", "zuout.com", "runcloud"),
            ("/home/runcloud/webapps/zuout-finanzas", "finanzas.zuout.com", "runcloud"),
            ("/home/runcloud/webapps/zytiva", "zytiva.com", "runcloud"),
            ("/home/runcloud/webapps/zytiva-finanzas", "finanzas.zytiva.com", "runcloud"),
        ]
    },
    "162.55.28.179": {  # MatteiInc02
        "op_item": "Runcloud Server 02 - 162.55.28.179- zeus Acesso",
        "sites": [
            ("/home/runcloud2/webapps/creditoparaveiculo", "creditoparaveiculo.com", "runcloud2"),  # runcloud2!
            ("/home/runcloud2/webapps/gamezonead", "gamezonead.com", "runcloud2"),  # runcloud2!
        ]
    },
    "46.4.95.117": {  # MatteiInc03JBF
        "op_item": "Runcloud Server 03 - 46.4.95.117- zeus Acesso",
        "sites": [
            ("/home/runcloud/webapps/ducapes", "ducapes.com", "runcloud"),
            ("/home/runcloud/webapps/ducapes-finance", "finance.ducapes.com", "runcloud"),
            ("/home/runcloud/webapps/FinanceADX", "financeadx.com", "runcloud"),
            ("/home/runcloud/webapps/helixenit", "helixenit.net", "runcloud"),
            ("/home/runcloud/webapps/infinitynexx", "infinitynexx.com", "runcloud"),
            ("/home/runcloud/webapps/marevelx", "marevelx.com", "runcloud"),
            ("/home/runcloud/webapps/vizioid", "vizioid.com", "runcloud"),
            ("/home/runcloud/webapps/xyvlov", "xyvlov.com", "runcloud"),
        ]
    }
}
```

---

## Padrão de execução em massa via WP-CLI

```python
from hermes_tools import terminal

def run_wpcli_all_servers(wp_command_template):
    """
    wp_command_template: string com {path} e {user} como placeholders
    Ex: "sudo -u {user} wp --path={path} plugin activate imagify --allow-root"
    """
    for ip, config in SITES_RUNCLOUD.items():
        # Montar script remoto sem credenciais.
        lines = "#!/bin/bash\n"
        for path, domain, user in config['sites']:
            cmd = wp_command_template.format(path=path, user=user)
            lines += f'echo "=== {domain} ==="\n{cmd} 2>&1 | tail -3\n'

        script_path = f"/tmp/wpcli_{ip.replace('.', '_')}.sh"
        with open(script_path, 'w') as f:
            f.write(lines)

        # Resolver a senha dentro do shell, redirecionar para arquivo 600 e usar
        # sshpass -f. O valor não entra em argv, stdout nem no contexto do agente.
        shell = f'''set -euo pipefail
set -a
source /root/mgs-agent/.env
set +a
pw_file=$(mktemp)
chmod 600 "$pw_file"
trap 'rm -f "$pw_file"' EXIT
op item get "{config["op_item"]}" --vault "MGS Conteúdo" --fields label=password --reveal > "$pw_file"
sshpass -f "$pw_file" ssh -o PreferredAuthentications=password \\
  -o PubkeyAuthentication=no -o StrictHostKeyChecking=accept-new \\
  -o UserKnownHostsFile=/root/.ssh/known_hosts_mgs \\
  zeus@{ip} 'bash -s' < {script_path}
'''
        result = terminal(shell, timeout=600)
        print(f"\n=== SERVER {ip} ===")
        print(result['output'])
```

### Exemplos de uso

```python
# Instalar + ativar plugin
run_wpcli_all_servers("sudo -u {user} wp --path={path} plugin install imagify --activate --allow-root")

# Disparar bulk operation de plugin
run_wpcli_all_servers("sudo -u {user} wp --path={path} imagify bulk-optimize library --allow-root")

# Verificar se plugin está ativo
run_wpcli_all_servers("sudo -u {user} wp --path={path} plugin list --allow-root 2>&1 | grep -i imagify || echo 'NAO ENCONTRADO'")

# Desativar plugin
run_wpcli_all_servers("sudo -u {user} wp --path={path} plugin deactivate PLUGIN_SLUG --allow-root")
```

---

## Validação real pós-operação

Não confiar apenas no output do WP-CLI. Validar via banco de dados:

- Se `wp_update_post(..., true)` retornar `Invalid page template`, não conclua que a gravação foi abortada: o conteúdo e as datas podem já ter sido persistidos antes da validação tardia do template. Releia o post completo e os hashes de conteúdo/metadados contra o backup antes de retry; conclua somente a representação ainda pendente. Preserve o template existente e não ative Elementor nem altere `_wp_page_template` apenas para corrigir um link. Quando o link também existir em `_elementor_data`, decodifique o JSON e substitua somente a URL exata; preserve emails ou outros valores que apenas compartilhem o domínio.

- Ao atualizar `post_content` por `wp eval-file`/`wp_update_post()`, trate conteúdo Gutenberg/LazyBlock serializado como bytes sensíveis a escape. Passe o conteúdo por `wp_slash()` antes de `wp_update_post()`, porque o fluxo interno aplica `wp_unslash()`; sem isso, barras invertidas de atributos JSON podem ser removidas mesmo quando a troca de URL parece correta. Congele hash e contagens antes, faça readback em processo novo e exija que o resultado seja exatamente `conteúdo_original` com somente as substituições autorizadas. Se o comando mutante sair com erro, reconcilie o post e as revisões antes de repetir; nunca reaplique a troca cegamente.

```python
# Exemplo: confirmar imagens Imagify otimizadas
run_wpcli_all_servers(
    "sudo -u {user} wp --path={path} db query "
    "\"SELECT COUNT(*) FROM wp_postmeta WHERE meta_key='_imagify_data' AND meta_value LIKE '%optimized%';\" "
    "--allow-root 2>&1 | tail -1"
)
```

---

## Sites AWS/Bitnami — browser automation

Para estes 4 sites, o padrão é:
1. Login em `SITE/rodloguda` com credenciais do 1Password (item `SITE wordpress zeus`, campo `username` + `password`)
2. Navegar para a página do plugin
3. Interagir via `mcp_browser_console` com `document.getElementById('ID_DO_BOTAO').click()`

**Credenciais AWS sites — títulos canônicos no 1Password:**
| Site | Item 1Password |
|---|---|
| finanzas.openzed.com | `Wordpress - finanzas.openzed.com` |
| openzed.com | `Wordpress - openzed.com` |
| finanzas.cliquet.com | `Wordpress - finanzas.cliquet.com` |
| cliquet.com | `Wordpress - cliquet.com` |

Nunca registrar ou repetir senha de login/application password nesta skill. Resolver os campos no 1Password em runtime e manter os valores fora de argv/stdout. Para REST autenticado, os itens atuais expõem `api_auth_user` + `api_application_password`; `cliquet.com` usa `username` + `wp_app_password`. Se houver títulos duplicados, localizar por `op item list`, selecionar o UUID validado e fazer smoke read-only por post ID; sucesso só após HTTP 200 sem imprimir credenciais.

---

## Alinhar o PHP do WP-CLI ao pool RunCloud

- Se o `wp` padrão falhar no Composer por versão de PHP, confirme o pool do webapp com o título exato `php-fpm: pool <app>` em `/proc/<pid>/cmdline` e resolva `/proc/<pid>/exe`. Use o `bin/php` do mesmo pacote RunCloud para invocar o PHAR `/RunCloud/Packages/RunCloudAgent/bin/wp-cli`, como usuário dono do webapp. Valide primeiro `wp option get home` e um readback nativo. Isso corrige o transporte CLI sem trocar o PHP do site ou esconder um plugin incompatível.
- Para editar páginas WordPress pontuais com WP Fastest Cache, confira antes os callbacks instalados, inclusive `transition_post_status`. Se carregar o plugin no processo de atualização puder limpar o site inteiro, omita só esse plugin naquela invocação WP-CLI e arquive apenas os arquivos HTML regeneráveis das rotas editadas; preserve configurações, outros caches e arquivos publicados. Confira a origem com GET do caminho canônico antes de purgar os URLs exatos no CDN. REST novo e URL canônica antiga podem coexistir com cache de página e de borda.

## Alteração idêntica em um conjunto delimitado de páginas

1. Resolva `home` e monte o manifesto por ID, slug, permalink e status esperado. Para alvos de uma captura do admin, compare os títulos nativos decodificados com os títulos da captura; exija exatamente uma página `publish` por alvo. Separe URLs que servem HTML físico no webroot, pois a alteração de `post_content` não as alcança. Preserve snapshots privados do conteúdo bruto e do cache exato. Não recompile o corpo para acrescentar uma linha: anexe só o bloco compatível com o editor, por exemplo um `<!-- wp:paragraph -->` válido no Gutenberg, e confirme que retirar o novo bloco recupera o original byte a byte.
2. Use WP-CLI sem contexto administrativo para inventário, `option get home` e `plugin get`. Reserve `--context=admin --user=<ID autorizado>` para `wp eval` de menu, render, nonce ou capacidade; o bootstrap do menu pode falhar fora desse uso, sem indicar indisponibilidade do site.
3. Para um lote que compartilha tabela InnoDB e precisa ser atômico, passe o plano JSON pela entrada padrão do `wp eval`, filtre hooks com efeitos não transacionais e revalide os hashes por ID sob `SELECT … FOR UPDATE` em ordem estável. Use `wp_update_post(wp_slash(['ID' => $id, 'post_content' => $body]), true)`, compare o conteúdo gravado antes de `COMMIT` e faça `ROLLBACK` na primeira divergência. Guarde também o inverso com hashes esperados. Uma transação SQL não cobre o HTML físico, o cache, nem efeitos externos de hooks: aplique e valide essas camadas separadamente, e reverta só as alterações comprovadamente aplicadas.
4. Faça readback em um novo processo e confirme URL, status e conteúdo exato de cada ID. Arquive apenas o HTML de cache regenerável das rotas da lista, fora do webroot; valide os URLs canônicos na origem antes de purgar a lista literal no CDN. Abra os mesmos URLs públicos sem cache-buster e conte a ocorrência visível em cada página, não apenas em uma amostra. Restaure pelo manifesto verificado se uma camada falhar.

## WP-CLI e prompts com segredo

- Trate `wp config create --prompt=dbpass` e `wp core install --prompt=admin_password` como operações com stdout sensível: o WP-CLI pode ecoar a linha reconstruída com o valor digitado. Passe os segredos somente por stdin, capture stdout/stderr em memória e nunca imprima o retorno bruto, nem em sucesso nem em exceções. Emita apenas status booleano/exit code e faça readback por campos sem segredo. `--prompt` evita o segredo no argv, mas não garante redaction do output.
- Se uma operação já reexibiu credenciais, interrompa a etapa afetada, registre a exposição sem os valores e obtenha a confirmação crítica para renová-las; não rotacione credenciais automaticamente sob a autorização genérica de recovery. Preserve IDs e a instalação já criada.
- Não suponha que `--prompt=value` preencha um argumento posicional de `wp config set`; confira o contrato do comando antes de depender dele num corte de senha de banco. Para a atualização autorizada de `DB_PASSWORD`, um helper que recebe JSON por stdin, modifica somente essa constante e faz escrita temporária + rename é uma alternativa exercitada; preservar backup privado, owner e mode, e nunca colocar o valor no argv.
- Na renovação confirmada de um site recém-criado, atualizar o mesmo item1Password e registrar etapas separadas para a senha do banco, `wp-config.php` e administrador. Se o banco já mudou e a atualização da config falhou, recuperar somente a config; não gerar outra senha nem repetir `CREATE USER`/`CREATE DATABASE`. A config precisa voltar a autenticar antes das operações WordPress dependentes do banco.
- Para renovar o administrador sem eco de prompt, usar `wp eval` com código não sensível que lê o novo valor de `STDIN`, resolve o login/ID exatos, chama `wp_set_password` e valida com `wp_check_password`. Emitir somente resultado booleano. Verificar a autenticação do banco, o login administrativo real e o readback do mesmo item1Password antes de encerrar a recuperação.

## ⚠️ Pitfalls

1. **`sudo -u runcloud` falha em sites do runcloud2** — wantabrand (Inc01), creditoparaveiculo e gamezonead (Inc02) estão em `/home/runcloud2/` e pertencem ao usuário `runcloud2`. Usar `sudo -u runcloud2`. Verificar com `ls -la /home/runcloud2/webapps/`.

2. **Plugin instalado mas inativo** — WP-CLI retorna `'X' is not a registered wp command` se plugin está instalado mas inativo. Sempre rodar `plugin install SLUG --activate` (o `--activate` é ignorado se já estiver ativo, mas ativa se estiver inativo).

3. **Ambiente do 1Password em subprocessos** — prefira o wrapper canônico `mgs-op-with-service-account.sh`; nos fluxos legados que carregam `.env`, use `set -a; source /root/mgs-agent/.env; set +a` antes de iniciar Python para exportar o ambiente aos subprocessos `op`. Resolva o segredo em memória e imprima somente status/projeções não sensíveis. Uma falha de herança de ambiente não demonstra que Python não pode executar `op` nem exige outra credencial.

4. **Warning "Permission denied" em mu-plugins** — alguns sites (lyzmo.com) mostram warning de permissão ao rodar WP-CLI. Não bloqueia a operação — ignorar.

5. **`wp imagify info` não tem output útil** — usar query no banco `_imagify_data` para validação real.

6. **`apiDown: true` no browser Imagify** — a API do Imagify é externa. Se o servidor AWS/Bitnami não tiver saída para `api.imagify.io`, o bulk não dispara pelo browser. Verificar `window.imagifyBulk.apiDown` no console.

---

