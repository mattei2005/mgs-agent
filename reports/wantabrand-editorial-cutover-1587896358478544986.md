# Wantabrand — cutover institucional em inglês e rodapé

Origem: thread Discord `1587891198159356095`; ampliação e confirmação de cache `1587896358478544986`, Raquel Oliveira `1496254952501280974`. Complementa `reports/wantabrand-policies-footer-1587891198159356095.md`.

## Alterações e inventário

- Páginas WordPress originalmente publicadas, mesmos IDs: About `4581` `/sobre-nosotros/` → `/about/`; Contact `5276` `/contacto/` → `/contact/`; Cookie Policy `51059` `/politica-de-cookies/` → `/cookie-policy/`; Privacy Policy `4575` `/politica-de-privacidad/` → `/privacy-policy/`; Terms of Service `4578` permanece `/terms-of-service/` com âncora `#disclaimer`. Links do corpo e seis itens do rodapé conferidos.
- Formulário Contact Form 7 `6177`: só rótulos de campos e envio; destinatários/configuração, mensagens em inglês e estrutura protegidos. Não houve envio de dados de teste.
- WordPress: `blogdescription` tem tagline editorial nova. Rodapé Carrino: `theme_mods_carrino.carrino_footer_text` contém assinatura e vínculo institucional apoiado por `context/sites.md`; nenhum número empresarial ou razão social legal não confirmado. CSS no objeto `custom_css` existente `51020`, limitado a `#colophon`. Cor computada igual à do cabeçalho, `#f67280`; texto escuro. Header, idioma global, artigos, acesso e monetização sem alteração solicitada.
- `.htaccess` da própria aplicação: quatro regras GET/HEAD para redirecionamento literal 301 dentro do mesmo domínio. Pré-imagem SHA `76892a7a141ca2e8c6d5b2e3cbafe54d01a1db764b732a6c90f377861e499eda`; pós-imagem SHA `82560b1ede91f651373d315c154b1892b874a8e25e482eb6b67fdacf44e245d3`. Canário temporário exato provou 302 e inversa antes da mudança. Nenhum arquivo de sistema, global ou bloco gerenciado alterado.
- Cache: 4 representações antigas de origem renovadas na lista autorizada (home, Terms, artigo de controle e `page-sitemap.xml`); quatro URLs legadas não precisaram de renovação pois já retornavam 301 correto. Pré-imagens em scratch seguro e cópias movidas para diretório privado do usuário da aplicação. Sem purge global ou de borda.

## Aceite comprovado

5/5 páginas institucionais, HTTP 200 e canônica própria via URL normal, desktop/celular sem overflow. Quatro 301 diretos; mapa público lista as cinco URLs finais e seus lastmods. Home e artigo de controle apresentam o rodapé atualizado. Formulário renderiza em inglês. Nenhuma decisão de operador legal foi inferida a partir do Yolokfx.

Evidências de QA, recibos por operação e backups da intervenção em scratch do perfil Atena, espaço `wantabrand-158789`; readback principal `stage2-final-verification.json`. Qualquer retomada deve partir desse aceite e recertificar estado vivo sem repetir writes.
