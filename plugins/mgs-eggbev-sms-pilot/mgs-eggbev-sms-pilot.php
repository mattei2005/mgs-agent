<?php
/**
 * Plugin Name: MGS Eggbev — Piloto SMS privado
 * Version: 1.0.0
 * Description: Um único teste privado de SMS, sem alterar a quiz pública.
 */
namespace MGS\EggbevPilot;
if (!defined('ABSPATH')) { exit; }
const KEY='mgs_eggbev_sms_private_pilot_1582419062275973224';
const PAGE='mgs-eggbev-sms-pilot';
const REQ='1582419062275973224';
const ARTICLE='https://eggbev.com/rec-us-cc-bankamericard-card/';
const TEMPLATE='3b226126ce2f32126d82906e664cd2ade0e12f1b5710305b867e45cd510e99b1';
const SMS='Eggbev: Here is the article you requested: https://eggbev.com/rec-us-cc-bankamericard-card/ Reply STOP to opt out or HELP for help.';
function site(): bool { return !is_multisite() && home_url('/') === 'https://eggbev.com/'; }
function owner(): bool { return site() && current_user_can('manage_options') && wp_get_current_user()->user_login === 'rodmaster'; }
function url(): string { return admin_url('admin.php?page='.PAGE); }
function link(string $action): string { return add_query_arg('action', $action, admin_url('admin-post.php')); }
function raw(): ?string {
    global $wpdb;
    $raw=$wpdb->get_var($wpdb->prepare("SELECT option_value FROM {$wpdb->options} WHERE option_name=%s",KEY));
    if ($wpdb->last_error) { throw new \RuntimeException('db_read'); }
    return $raw;
}
function state(?string $txt): array {
    if ($txt===null) { return ['status'=>'disabled']; }
    $s=json_decode($txt,true,10,JSON_THROW_ON_ERROR);
    if (!is_array($s)||($s['request']??null)!==REQ||!is_int($s['deadline']??null)) { throw new \RuntimeException('state_invalid'); }
    return $s;
}
function cas(?string $old,array $s): bool {
    global $wpdb;
    $enc=wp_json_encode($s,JSON_UNESCAPED_SLASHES);
    if ($enc===false) { throw new \RuntimeException('json'); }
    $q=$old===null ? $wpdb->prepare("INSERT IGNORE INTO {$wpdb->options} (option_name,option_value,autoload) VALUES (%s,%s,'no')",KEY,$enc) : $wpdb->prepare("UPDATE {$wpdb->options} SET option_value=%s WHERE option_name=%s AND BINARY option_value=BINARY %s",$enc,KEY,$old);
    $n=$wpdb->query($q);
    if ($n===false) { throw new \RuntimeException('db_write'); }
    return $n===1;
}
function load_open(array $s,int $now): bool { return ($s['status']??'')==='ready' && $now < $s['deadline']; }
function normalize(string $n): string {
    if (strlen($n)>24 || !preg_match('/^\+?[0-9(). \-]+$/D',$n)) { throw new \DomainException('phone'); }
    $digits=preg_replace('/\D/','',$n);
    if (strlen($digits)===11 && $digits[0]==='1') { $digits=substr($digits,1); }
    elseif (str_starts_with($n,'+')) { throw new \DomainException('phone'); }
    if (!preg_match('/^[2-9][0-9]{2}[2-9][0-9]{6}$/D',$digits)) { throw new \DomainException('phone'); }
    return $digits;
}
function submit(array $s,string $phone,bool $affirmed,int $now): array {
    if (!load_open($s,$now) || !$affirmed) { throw new \DomainException('unavailable'); }
    $s['to']=normalize($phone); $s['status']='queued'; $s['consent_at']=$now; $s['consent_version']='private-owner-one-sms-v1';
    return $s;
}
function claim(array $s,int $now): array {
    if ($now >= ($s['deadline']??PHP_INT_MAX) && in_array($s['status'],['queued','ready'],true)) {
        unset($s['to']); $s['status']='expired'; return [$s,[]];
    }
    if ($s['status']!=='queued') { return [$s,[]]; }
    $to=$s['to']??'';
    if (!preg_match('/^[2-9][0-9]{2}[2-9][0-9]{6}$/D',$to)||($s['consent_version']??'')!=='private-owner-one-sms-v1') { throw new \RuntimeException('claim-invalid'); }
    unset($s['to']); $s['status']='claimed'; $s['claim']=bin2hex(random_bytes(16)); $s['claimed_at']=$now;
    return [$s,['lease'=>$s['claim'],'to'=>$to]];
}
function worker(array $args): array {
    if (!defined('WP_CLI')||!WP_CLI||!site()) { throw new \RuntimeException('cli-only'); }
    $src=raw(); $s=state($src); $now=time();
    if (($args['op']??'')==='claim') {
        if (($s['status']??'')==='queued' && get_option('mgs_eggbev_sms_lab_planned_sender_v1','') !== '+16144013508') { throw new \RuntimeException('sender binding mismatch'); }
        [$n,$ticket]=claim($s,$now);
        if ($n!==$s && !cas($src,$n)) { return ['status'=>'race']; }
        return ['status'=>$n['status']]+$ticket;
    }
    if (($args['op']??'')==='finish') {
        $lease=$args['lease']??null; $status=$args['result']??null; $http=$args['http']??0;
        if (!is_string($lease)||!hash_equals($s['claim']??'',$lease)||!in_array($status,['accepted','unknown','rejected','not_sent'],true)||!is_int($http)) { throw new \DomainException('receipt'); }
        if ($s['status']===$status && ($s['http']??null)===$http) { return ['status'=>$status]; }
        if ($s['status']!=='claimed') { throw new \DomainException('not_claimed'); }
        $s['status']=$status; $s['http']=$http; $s['finished_at']=$now;
        if (!cas($src,$s)) { return ['status'=>'race']; }
        return ['status'=>$status];
    }
    return ['status'=>$s['status'],'deadline'=>$s['deadline']??0];
}
function native_form(string $html,string $csrf): string {
    if (hash('sha256',$html)!==TEMPLATE) { throw new \RuntimeException('quiz_drift'); }
    $changes=[
        "form-action 'none'"=>"form-action 'self'",
        'src="eggbev-logo.png"'=>'src="https://eggbev.com/quiz/us/cc-v2-form-preview/eggbev-logo.png"',
        '<form id="contact-preview" class="contact-preview" aria-label="Optional contact form" autocomplete="off" novalidate>'=>'<form id="contact-preview" class="contact-preview" aria-label="Private SMS test form" autocomplete="off" novalidate method="post" action="'.esc_url(admin_url('admin-post.php')).'"><input type="hidden" name="action" value="mgs_eggbev_pilot_submit"><input type="hidden" name="_wpnonce" value="'.esc_attr($csrf).'">',
        '<input id="preview-phone"'=>'<input id="preview-phone" name="pilot_phone"',
        '<input id="preview-terms"'=>'<input id="preview-terms" name="pilot_terms" value="yes"',
        '</form>\n        <div class="options">'=>"</form>\n        <div class=\"options\">",
        'aria-label="Optional contact form"'=>'aria-label="Optional contact form"',
    ];
    unset($changes['</form>\n        <div class="options">'],$changes['aria-label="Optional contact form"']);
    foreach ($changes as $a=>$b) {
        if (substr_count($html,$a)!==1) { throw new \RuntimeException('template_marker'); }
        $html=str_replace($a,$b,$html);
    }
    $note='          <p><label class="consent-line" for="pilot-affirm"><input id="pilot-affirm" name="pilot_affirm" value="yes" type="checkbox"><span>I confirm this is my own number and request one test SMS from Eggbev.</span></label></p>';
    $marker="        </form>\n        <div class=\"options\">";
    if (substr_count($html,$marker)!==1) { throw new \RuntimeException('template_form'); }
    $html=str_replace($marker,$note."\n".$marker,$html);
    $skip="          if (!name.value.trim() && !phone.value.trim() && !terms.checked) return;";
    $reset='          form.reset();';
    if (substr_count($html,$skip)!==1||substr_count($html,$reset)!==1) { throw new \RuntimeException('template_script'); }
    $html=str_replace($skip,"          event.preventDefault();\n          if (!document.getElementById('pilot-affirm').checked) { document.getElementById('pilot-affirm').focus(); return; }",$html);
    return str_replace($reset,"          HTMLFormElement.prototype.submit.call(form);",$html);
}
function private_view(): void {
    if (!owner()||($_SERVER['REQUEST_METHOD']??'')!=='GET') { wp_die('Acesso negado.','',['response'=>403]); }
    if (!load_open(state(raw()),time())) { wp_safe_redirect(url(),303); exit; }
    $html=file_get_contents(ABSPATH.'quiz/us/cc-v2-form-preview/index.html');
    if (!is_string($html)) { wp_die('Quiz indisponível.','',['response'=>503]); }
    try { $html=native_form($html,wp_create_nonce('mgs_eggbev_pilot_submit')); }
    catch (\Throwable $e) { wp_die('A quiz mudou. O teste não foi enviado.','',['response'=>409]); }
    nocache_headers(); header('X-Robots-Tag: noindex, nofollow, noarchive'); header('Referrer-Policy: same-origin'); header("Content-Security-Policy: frame-ancestors 'none'"); header('Content-Type: text/html; charset=UTF-8');
    echo $html; exit;
}
function post(): void {
    if (!owner()||($_SERVER['REQUEST_METHOD']??'')!=='POST') { wp_die('Acesso negado.','',['response'=>403]); }
    check_admin_referer('mgs_eggbev_pilot_submit');
    $phone=$_POST['pilot_phone']??'';
    $ok=($_POST['pilot_terms']??'')==='yes'&&($_POST['pilot_affirm']??'')==='yes';
    try {
        $r=raw(); $n=submit(state($r),is_string($phone)?wp_unslash($phone):'',$ok,time());
        $notice=cas($r,$n)?'queued':'used';
    } catch (\DomainException $e) { $notice='invalid'; }
      catch (\Throwable $e) { $notice='failed'; }
    nocache_headers(); wp_safe_redirect(add_query_arg('pilot_notice',$notice,url()),303); exit;
}
function screen(): void {
    if (!owner()) { wp_die('Acesso negado.','',['response'=>403]); }
    $s=state(raw()); $n=($_GET['pilot_notice']??'');
    $labels=['disabled'=>'Aguardando ativação do teste.','ready'=>'Disponível para um único teste.','queued'=>'Teste recebido. Aguarde o processamento.','claimed'=>'Envio em processamento; não preencha novamente.','accepted'=>'SMS aceito pela SimpleTexting. Confira a entrega no seu celular.','unknown'=>'Resultado do envio não confirmado. Não houve retentativa; confira o Inbox e seu celular.','rejected'=>'A SimpleTexting rejeitou o envio. Nenhuma retentativa foi feita.','not_sent'=>'Não foi possível iniciar o envio. Nenhum SMS foi enviado.','expired'=>'Janela de teste encerrada.'];
    $status=$s['status']; if (in_array($status,['ready','queued'],true)&&time()>=$s['deadline']) { $status='expired'; }
    echo '<div class="wrap"><h1>Piloto privado — SMS da Eggbev</h1><p>Um único SMS em inglês pelo remetente <strong>(614) 401-3508</strong>. Use somente seu próprio celular. A quiz pública não participa deste teste.</p><p><strong>Status:</strong> '.esc_html($labels[$status]??'Indisponível.').'</p>';
    if ($n==='invalid'||$n==='failed'||$n==='used') { echo '<p>O formulário não foi aceito nesta tentativa. Confira o status antes de repetir.</p>'; }
    if ($status==='ready') { echo '<p><a class="button button-primary" href="'.esc_url(link('mgs_eggbev_pilot_view')).'">Abrir formulário de teste</a></p>'; }
    echo '<p><a href="'.esc_url(url()).'">Atualizar status</a></p></div>';
}
if (is_admin()) {
    add_action('admin_menu',static function(){ if (owner()) { add_menu_page('Piloto privado SMS','Piloto privado SMS','manage_options',PAGE,__NAMESPACE__.'\\screen','dashicons-email',59); } });
    add_action('admin_post_mgs_eggbev_pilot_view',__NAMESPACE__.'\\private_view');
    add_action('admin_post_mgs_eggbev_pilot_submit',__NAMESPACE__.'\\post');
}
