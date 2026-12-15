<?php
namespace MGS\EggbevSmsLab;
if (!defined('ABSPATH')) { exit; }
function render(): void {
    if (!home_allowed() || !current_user_can(CAP)) wp_die('Acesso negado.','',['response'=>403]);
    try { $template=current_template(); $text=compose($template); }
    catch (\Throwable $e) { echo '<div class="wrap"><h1>SMS da Quiz</h1><p>Não foi possível carregar a mensagem.</p></div>'; return; }
    $notices=['saved'=>'Mensagem salva. Ela vale para os próximos envios da quiz.','invalid'=>'Use Eggbev: no início, {link} uma vez e Reply STOP. A mensagem com o link deve caber em um SMS.','stale'=>'A mensagem mudou. Confira a versão atual antes de salvar novamente.','storage'=>'Não foi possível confirmar a gravação. Confira a mensagem atual.'];
    $notice=isset($_GET['sms_notice']) && is_string($_GET['sms_notice']) ? sanitize_key(wp_unslash($_GET['sms_notice'])) : '';
    ?>
    <div class="wrap" style="max-width:680px">
      <h1>SMS da Quiz</h1>
      <p>Mensagem enviada pela SimpleTexting para quem solicita o artigo na quiz da Eggbev.</p>
      <?php if (isset($notices[$notice])) : ?><div class="notice <?php echo $notice==='saved'?'notice-success':'notice-warning'; ?>" role="status"><p><?php echo esc_html($notices[$notice]); ?></p></div><?php endif; ?>
      <form method="post" action="<?php echo esc_url(admin_url('admin-post.php')); ?>">
        <input type="hidden" name="action" value="<?php echo esc_attr(ACTION); ?>">
        <input type="hidden" name="revision" value="<?php echo esc_attr(hash('sha256',$template)); ?>">
        <?php wp_nonce_field(ACTION,'_wpnonce',false); ?>
        <p><label for="eggbev-sms-message"><strong>Mensagem</strong></label></p>
        <textarea class="large-text" id="eggbev-sms-message" name="message" rows="4" maxlength="160" required aria-describedby="eggbev-sms-help"><?php echo esc_textarea($template); ?></textarea>
        <p id="eggbev-sms-help" class="description"><code>{link}</code> insere o endereço do artigo. Mantenha <code>Eggbev:</code> e <code>Reply STOP</code>. Nenhum SMS é disparado ao salvar.</p>
        <p><button class="button button-primary" type="submit">Salvar mensagem</button></p>
      </form>
      <h2>Mensagem atual com o link</h2>
      <p id="eggbev-sms-current" style="overflow-wrap:anywhere"><?php echo esc_html($text); ?></p>
    </div>
    <?php
}
