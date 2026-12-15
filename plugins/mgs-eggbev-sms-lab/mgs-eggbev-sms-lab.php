<?php
/**
 * Plugin Name: MGS Eggbev — SMS da Quiz
 * Description: Editor administrativo da mensagem real da quiz Eggbev.
 * Version: 2.0.0
 * Requires PHP: 8.1
 */
namespace MGS\EggbevSmsLab;
if (!defined('ABSPATH')) { exit; }
const PAGE = 'mgs-eggbev-sms-lab';
const ACTION = 'mgs_eggbev_sms_live_save';
const CAP = 'manage_options';
const STORE = '/var/lib/php/session/mgs-eggbev-quiz-sms/spool/template.txt';
const LINK = 'https://eggbev.com/rec-us-cc-bankamericard-card/';
function home_allowed(): bool { return !is_multisite() && rtrim(home_url('/'), '/') === 'https://eggbev.com'; }
function panel_url(): string { return admin_url('admin.php?page='.PAGE); }
function compose(string $template): string {
    if (strlen($template)>160 || substr_count($template,'{link}')!==1 || !str_starts_with($template,'Eggbev: ') ||
        !preg_match('/\bReply STOP\b/i',$template) || preg_match('~(?:https?://|www\.|[^\x20-\x7e]|`)~i',$template)) throw new \DomainException('invalid');
    $text=str_replace('{link}',LINK,$template);
    if (strlen($text)+preg_match_all('/[\[\]{}^~|\\\\]/',$text)>160) throw new \DomainException('invalid');
    return $text;
}
function current_template(string $path=STORE): string {
    if (!is_file($path) || is_link($path)) throw new \RuntimeException('storage');
    $template=file_get_contents($path,false,null,0,161);
    if (!is_string($template)) throw new \RuntimeException('storage');
    compose($template); return $template;
}
function save_template(string $template,string $revision,string $path=STORE): void {
    $template=trim($template); compose($template);
    $lock=fopen($path.'.lock','c');
    if (!$lock) throw new \RuntimeException('storage');
    $tmp=null;
    try {
        if (!flock($lock,LOCK_EX|LOCK_NB)) throw new \RuntimeException('busy');
        $active=current_template($path);
        if (!hash_equals(hash('sha256',$active),$revision)) throw new \DomainException('stale');
        if ($active===$template) return;
        $tmp=$path.'.'.bin2hex(random_bytes(12)).'.tmp';
        $f=fopen($tmp,'x'); if (!$f) throw new \RuntimeException('storage');
        try {
            if (!chmod($tmp,0600) || fwrite($f,$template)!==strlen($template) || !fflush($f) || !fsync($f)) throw new \RuntimeException('storage');
        } finally { fclose($f); }
        if (!rename($tmp,$path)) throw new \RuntimeException('storage');
        $tmp=null; clearstatcache(true,$path);
        if (current_template($path)!==$template) throw new \RuntimeException('storage');
    } finally { if ($tmp!==null && is_file($tmp)) unlink($tmp); fclose($lock); }
}
function handle(): void {
    if (!home_allowed() || !current_user_can(CAP) || ($_SERVER['REQUEST_METHOD']??'')!=='POST') wp_die('Acesso negado.','',['response'=>403]);
    check_admin_referer(ACTION);
    $message=$_POST['message']??null; $revision=$_POST['revision']??null;
    try {
        if (!is_string($message) || !is_string($revision)) throw new \DomainException('invalid');
        save_template(wp_unslash($message),wp_unslash($revision)); $status='saved';
    } catch (\DomainException $e) { $status=$e->getMessage()==='stale'?'stale':'invalid'; }
      catch (\Throwable $e) { $status='storage'; }
    nocache_headers(); wp_safe_redirect(add_query_arg('sms_notice',$status,panel_url()),303); exit;
}
if (is_admin() || (defined('WP_CLI') && WP_CLI)) require_once __DIR__.'/panel.php';
if (is_admin()) {
    add_action('admin_menu',static function (): void {
        if (home_allowed()) add_menu_page('SMS da Quiz','SMS da Quiz',CAP,PAGE,__NAMESPACE__.'\\render','dashicons-email-alt',58);
    });
    add_action('admin_post_'.ACTION,__NAMESPACE__.'\\handle');
}
