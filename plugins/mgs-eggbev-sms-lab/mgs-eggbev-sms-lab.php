<?php
/**
 * Plugin Name: MGS Eggbev — SMS da Quiz
 * Description: Mensagem, agendamento e resultados da quiz Eggbev.
 * Version: 2.2.0
 * Requires PHP: 8.1
 */
namespace MGS\EggbevSmsLab;
if (!defined('ABSPATH')) { exit; }
const PAGE='mgs-eggbev-sms-lab';
const ACTION='mgs_eggbev_sms_live_save';
const CAP='mgs_eggbev_access_sms_panel';
const OPERATOR_CAP='mgs_eggbev_operate_sms_panel';
const OPERATOR_ROLE='mgs_eggbev_sms_operator';
const OPERATOR_ID=18;
const OPERATOR_LOGIN='nicolas';
if (is_admin() || (defined('WP_CLI') && WP_CLI)) {
    require_once '/var/lib/php/session/mgs-eggbev-quiz-sms/settings.php';
    require_once __DIR__.'/ui-2.2.0/panel.php';
}
function home_allowed(): bool { return !is_multisite() && rtrim(home_url('/'),'/')==='https://eggbev.com'; }
function panel_url(): string {return admin_url('admin.php?page='.PAGE);}
function scoped_operator($user): bool {
    return $user instanceof \WP_User && (int)$user->ID===OPERATOR_ID && $user->user_login===OPERATOR_LOGIN
        && $user->roles===[OPERATOR_ROLE];
}
function map_panel_cap(array $caps,string $cap,int $id): array {
    if($cap!==CAP)return $caps;
    if(!home_allowed())return ['do_not_allow'];
    return scoped_operator(get_userdata($id))?[OPERATOR_CAP]:['manage_options'];
}
function admin_route(string $screen,string $page,string $action,string $method): string {
    if($screen==='index.php' && $page==='' && $action==='' && in_array($method,['GET','HEAD'],true))return 'panel_redirect';
    if($screen==='admin.php' && $page===PAGE && $action==='' && in_array($method,['GET','HEAD'],true))return 'allow';
    if($screen==='admin-post.php' && $page==='' && $action===ACTION && $method==='POST')return 'allow';
    // Keep native self-service and the existing WP 2FA policy/nonce checks.
    if($screen==='profile.php' && $page==='' && ($action==='' || ($action==='update' && $method==='POST')))return 'allow';
    if($screen==='admin-ajax.php' && $page==='' && in_array($action,[
        'send_authentication_setup_email','send_backup_codes_email','regenerate_authentication_key',
        'wp2fa_run_ajax_generate_json','wp2fa_profile_enable_key','wp2fa_profile_register',
        'wp2fa_profile_response','wp2fa_profile_revoke_key','wp2fa_user_passkey_rename',
        'wp2fa_logout_account','custom_ajax_logout','wp2fa_dismiss_required_intro',
    ],true))return 'allow';
    return 'deny';
}
function restrict_operator_admin(): void {
    if(!home_allowed() || !scoped_operator(wp_get_current_user()))return;
    global $pagenow;
    $page=$_GET['page']??'';$action=$_REQUEST['action']??'';
    $route=admin_route((string)$pagenow,is_string($page)?$page:'!',is_string($action)?$action:'!',$_SERVER['REQUEST_METHOD']??'');
    if($route==='allow')return;
    if($route==='panel_redirect'){wp_safe_redirect(panel_url(),303);exit;}
    wp_die('Acesso restrito ao painel SMS da Quiz.','',['response'=>403]);
}
function render_operator_menu_only(): void {
    if(!home_allowed() || !scoped_operator(wp_get_current_user()))return;
    global $menu, $submenu;
    foreach((array)$menu as $item) if(isset($item[2]) && $item[2]!==PAGE) remove_menu_page($item[2]);
    foreach(array_keys((array)$submenu) as $parent) if($parent!==PAGE)unset($submenu[$parent]);
}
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
add_filter('map_meta_cap',__NAMESPACE__.'\\map_panel_cap',10,3);
if(is_admin()){
    add_action('admin_enqueue_scripts',static function(string $hook):void{
        if($hook!=='toplevel_page_'.PAGE || !home_allowed() || !current_user_can(CAP))return;
        wp_register_style('mgs-eggbev-sms-ui',false,[],'2.2.0');
        wp_enqueue_style('mgs-eggbev-sms-ui');
        wp_add_inline_style('mgs-eggbev-sms-ui',file_get_contents(__DIR__.'/ui-2.2.0/panel.css'));
        wp_register_script('mgs-eggbev-sms-ui',false,[],'2.2.0',true);
        wp_enqueue_script('mgs-eggbev-sms-ui');
        wp_add_inline_script('mgs-eggbev-sms-ui',file_get_contents(__DIR__.'/ui-2.2.0/panel.js'));
    });
    add_action('admin_init',__NAMESPACE__.'\\restrict_operator_admin',0);
    add_action('admin_menu',static function():void{
        if(home_allowed())add_menu_page('SMS da Quiz','SMS da Quiz',CAP,PAGE,__NAMESPACE__.'\\render','dashicons-email-alt',58);
    });
    add_action('admin_menu',__NAMESPACE__.'\\render_operator_menu_only',PHP_INT_MAX);
    add_action('admin_post_'.ACTION,__NAMESPACE__.'\\handle');
}