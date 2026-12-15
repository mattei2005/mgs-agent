<?php
/**
 * Plugin Name: MGS Eggbev — SMS da Quiz
 * Description: Mensagem, agendamento e resultados da quiz Eggbev.
 * Version: 2.1.1
 * Requires PHP: 8.1
 */
namespace MGS\EggbevSmsLab;
if (!defined('ABSPATH')) { exit; }
const PAGE='mgs-eggbev-sms-lab';
const ACTION='mgs_eggbev_sms_live_save';
const CAP='manage_options';
if (is_admin() || (defined('WP_CLI') && WP_CLI)) {
    require_once '/var/lib/php/session/mgs-eggbev-quiz-sms/settings.php';
    require_once __DIR__.'/panel.php';
}
function home_allowed(): bool { return !is_multisite() && rtrim(home_url('/'),'/')==='https://eggbev.com'; }
function panel_url(): string {return admin_url('admin.php?page='.PAGE);}
function handle(): void {
    if (!home_allowed() || !current_user_can(CAP) || ($_SERVER['REQUEST_METHOD']??'')!=='POST') wp_die('Acesso negado.','',['response'=>403]);
    check_admin_referer(ACTION);
    try {
        $msg=$_POST['message']??null;$delay=$_POST['delay']??null;$url=$_POST['url']??null;$rev=$_POST['revision']??null;
        if(!is_string($msg)||!is_string($delay)||!is_string($url)||!is_string($rev))throw new \DomainException('invalid');
        \MGS\EggbevSmsSettings\save(wp_unslash($msg),wp_unslash($delay),wp_unslash($url),wp_unslash($rev));$status='saved';
    } catch(\DomainException $e){$status=match($e->getMessage()){'stale'=>'stale','invalid_url'=>'invalid_url',default=>'invalid'};}
      catch(\Throwable $e){$status='storage';}
    nocache_headers(); wp_safe_redirect(add_query_arg('sms_notice',$status,panel_url()),303); exit;
}
if(is_admin()){
    add_action('admin_menu',static function():void{
        if(home_allowed())add_menu_page('SMS da Quiz','SMS da Quiz',CAP,PAGE,__NAMESPACE__.'\\render','dashicons-email-alt',58);
    });
    add_action('admin_post_'.ACTION,__NAMESPACE__.'\\handle');
}
