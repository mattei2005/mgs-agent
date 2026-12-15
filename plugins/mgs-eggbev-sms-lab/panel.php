<?php
namespace MGS\EggbevSmsLab;
use MGS\EggbevSmsSettings as SMS;
if (!defined('ABSPATH')) { exit; }
function render(): void {
    if (!home_allowed() || !current_user_can(CAP)) wp_die('Acesso negado.','',['response'=>403]);
    try { $cfg=SMS\config(); $text=str_replace('{link}',$cfg['url'],$cfg['message']); }
    catch (\Throwable $e) {echo '<div class="wrap"><h1>SMS da Quiz</h1><p>Não foi possível carregar a mensagem.</p></div>';return;}
    try {$m=SMS\analytics();}catch(\Throwable $e){$m=null;}
    $notices=['saved'=>'Configurações salvas para novas solicitações.','invalid'=>'Confira o tempo e use Eggbev:, {link} e Reply STOP. A mensagem com o link rastreável deve caber em um SMS.','invalid_url'=>'Use a URL HTTPS de um artigo da Eggbev, começando com https://eggbev.com/rec-.','stale'=>'A configuração mudou. Confira a versão atual antes de salvar.','storage'=>'Não foi possível confirmar a gravação. Confira a versão atual.'];
    $notice=isset($_GET['sms_notice'])&&is_string($_GET['sms_notice'])?sanitize_key(wp_unslash($_GET['sms_notice'])):'';
    ?>
    <div class="wrap" style="max-width:820px">
      <h1>SMS da Quiz</h1>
      <p><strong>Remetente:</strong> (614) 401-3508 · SimpleTexting</p>
      <?php if (isset($notices[$notice])) : ?><div class="notice <?php echo $notice==='saved'?'notice-success':'notice-warning'; ?>" role="status"><p><?php echo esc_html($notices[$notice]); ?></p></div><?php endif; ?>
      <form method="post" action="<?php echo esc_url(admin_url('admin-post.php')); ?>">
        <input type="hidden" name="action" value="<?php echo esc_attr(ACTION); ?>">
        <input type="hidden" name="revision" value="<?php echo esc_attr(SMS\revision($cfg)); ?>">
        <?php wp_nonce_field(ACTION,'_wpnonce',false); ?>
        <p><label for="eggbev-sms-message"><strong>Mensagem</strong></label></p>
        <textarea class="large-text" id="eggbev-sms-message" name="message" rows="4" maxlength="160" required aria-describedby="eggbev-sms-help"><?php echo esc_textarea($cfg['message']); ?></textarea>
        <p id="eggbev-sms-help" class="description"><code>{link}</code> insere o link rastreável do artigo. Mantenha <code>Eggbev:</code> e <code>Reply STOP</code>.</p>
        <p><label for="eggbev-sms-url"><strong>URL do artigo no SMS</strong></label></p>
        <p><input class="large-text" id="eggbev-sms-url" name="url" type="url" maxlength="1000" required value="<?php echo esc_attr($cfg['url']); ?>"></p>
        <p><label for="eggbev-sms-delay"><strong>Enviar após (minutos)</strong></label> <input class="small-text" id="eggbev-sms-delay" type="number" name="delay" min="0" max="1440" step="1" required value="<?php echo (int)$cfg['delay']; ?>"></p>
        <p class="description">Contado a partir do envio do formulário com autorização. 0 = sem atraso. Salvar não dispara SMS nem altera mensagens já agendadas.</p>
        <p><button class="button button-primary" type="submit">Salvar configurações</button></p>
      </form>
      <h2>Prévia da mensagem</h2>
      <p id="eggbev-sms-current" style="overflow-wrap:anywhere"><?php echo esc_html($text); ?></p>
      <hr><h2>Analytics</h2>
      <?php if ($m===null): ?><p>Não foi possível consultar os dados agora.</p><?php else: ?>
        <dl style="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px">
        <?php foreach(['accepted'=>'Enviadas / aceitas pela API','pending'=>'Pendentes','rejected'=>'Rejeitadas pela API','failed'=>'Falhas antes do envio','blocked'=>'Bloqueadas por opt-out/status','unknown'=>'Resultado não confirmado','tracked'=>'Aceitas com link rastreável','clicks'=>'Links com clique (únicos)'] as $k=>$label): ?>
          <div style="background:white;border:1px solid #ddd;padding:10px"><dt><?php echo esc_html($label); ?></dt><dd style="margin:0;font-size:20px"><?php echo esc_html(number_format_i18n($m[$k])); ?></dd></div>
        <?php endforeach; ?>
          <div style="background:white;border:1px solid #ddd;padding:10px"><dt>CTR dos SMS rastreáveis</dt><dd style="margin:0;font-size:20px"><?php echo $m['tracked'] ? esc_html(number_format_i18n(100*$m['clicks']/$m['tracked'],2).'%') : '—'; ?></dd></div>
        </dl>
        <p>Registros disponíveis dos últimos 90 dias. Aceite da API não confirma entrega no celular. O CTR usa cliques únicos ÷ SMS aceitos com link rastreável; prévias automáticas não identificadas podem contar.</p>
      <?php endif; ?>
    </div>
    <?php
}
