<?php
use const MGS\EggbevSmsLab\{CAP, OPERATOR_CAP, OPERATOR_ROLE, OPERATOR_ID, OPERATOR_LOGIN, PAGE, ACTION};
use function MGS\EggbevSmsLab\{admin_route, render, handle, restrict_operator_admin};
if(!defined('WP_CLI')||!WP_CLI)exit;
// All canaries use native identities without issuing real sessions, changing SMS settings or submitting a lead.
$dir=dirname(__FILE__);
$stage=getenv('MGS_EGGBEV_ACL_STAGE')==='1';
if($stage)require $dir.'/mgs-eggbev-sms-lab.php';
function acl_assert(bool $ok,string $label): void {if(!$ok)throw new RuntimeException($label);}
class AclDenied extends RuntimeException {}
class AclRedirect extends RuntimeException {}
add_filter('wp_die_handler',static fn()=>static function($message,$title,$args){throw new AclDenied('denied',(int)($args['response']??0));});
add_filter('wp_redirect',static function($url,$status){throw new AclRedirect($url,(int)$status);},-100,2);
add_filter('pre_http_request',static function(){throw new RuntimeException('Unexpected external HTTP');},PHP_INT_MAX);
acl_assert(home_url()==='https://eggbev.com' && OPERATOR_ID===18 && OPERATOR_LOGIN==='nicolas' && !is_multisite(),'Wrong target');
acl_assert((get_option('wp_2fa_policy',[])['enforcement-policy']??'')==='all-users','2FA policy changed');
$identity=get_user_by('login',OPERATOR_LOGIN);
acl_assert($identity && (int)$identity->ID===OPERATOR_ID,'Identity mismatch');
if($stage){
    acl_assert($identity->caps===['editor'=>true] && get_role(OPERATOR_ROLE)===null,'Preflight role mismatch');
    wp_roles()->use_db=false;
    add_role(OPERATOR_ROLE,'SMS da Quiz',['read'=>true,OPERATOR_CAP=>true]);
    add_filter('get_user_metadata',static function($value,$id,$key,$single){
        if((int)$id!==OPERATOR_ID || $key!==$GLOBALS['wpdb']->get_blog_prefix().'capabilities')return $value;
        return [[OPERATOR_ROLE=>true]];
    },10,4);
}
$editors=get_users(['role'=>'editor','exclude'=>[OPERATOR_ID],'fields'=>'ID','number'=>1]);
$admins=get_users(['role'=>'administrator','fields'=>'ID','number'=>1]);
acl_assert(count($editors)===1 && count($admins)===1,'Missing controls');
require_once ABSPATH.'wp-admin/includes/plugin.php';
wp_set_current_user((int)$admins[0]);
acl_assert(current_user_can(CAP)&&current_user_can('manage_options'),'Admin access broken');
wp_set_current_user((int)$editors[0]);
acl_assert(!current_user_can(CAP)&&current_user_can('edit_others_posts'),'Other Editor scope changed');
try{render();throw new RuntimeException('Other Editor view allowed');}catch(AclDenied $e){acl_assert($e->getCode()===403,'Other Editor forbidden status');}
$_SERVER['REQUEST_METHOD']='POST';
$_POST=['_wpnonce'=>wp_create_nonce(ACTION)]; $_REQUEST=$_POST;
try{handle();throw new RuntimeException('Other Editor write allowed');}catch(AclDenied $e){acl_assert($e->getCode()===403,'Other Editor save forbidden status');}
wp_set_current_user(0);
acl_assert(!current_user_can(CAP),'Anonymous access');
wp_set_current_user(OPERATOR_ID);
$target=wp_get_current_user();
acl_assert($target->caps===[OPERATOR_ROLE=>true] && $target->roles===[OPERATOR_ROLE],'Role readback');
acl_assert(get_role(OPERATOR_ROLE)->capabilities===['read'=>true,OPERATOR_CAP=>true],'Role capability readback');
acl_assert(current_user_can(CAP) && current_user_can('read'),'Operator denied');
foreach(['manage_options','edit_posts','edit_others_posts','edit_pages','edit_others_pages','publish_posts','publish_pages','delete_posts','upload_files','moderate_comments','list_users','create_users','edit_users','promote_users','activate_plugins','install_plugins','edit_theme_options'] as $cap)acl_assert(!current_user_can($cap),'Excess permission '.$cap);
foreach(['post','page'] as $type){
    $ids=get_posts(['post_type'=>$type,'post_status'=>'publish','numberposts'=>1,'fields'=>'ids']);
    acl_assert(count($ids)===1 && !current_user_can('edit_post',$ids[0]),'Published object writable: '.$type);
}
acl_assert(!current_user_can('edit_user',(int)$admins[0]),'Operator can edit another user');
acl_assert(current_user_can('edit_user',OPERATOR_ID),'Own profile not available for 2FA');
$GLOBALS['menu']=[["Posts","edit_posts","edit.php"],["Profile","read","profile.php"]];
$GLOBALS['submenu']=['edit.php'=>[['Posts','edit_posts','edit.php']]];
do_action('admin_menu','');
$slugs=array_values(array_column($GLOBALS['menu'],2));
acl_assert($slugs===[PAGE],'Menu is not exclusive');
ob_start(); render(); $html=ob_get_clean();
foreach(['SMS da Quiz','Salvar configurações','Prévia no celular','name="_wpnonce"','name="url"'] as $text)acl_assert(str_contains($html,$text),'Panel control missing');
$before=MGS\EggbevSmsSettings\config();
$_SERVER['REQUEST_METHOD']='POST';$_POST=['_wpnonce'=>'invalid'];$_REQUEST=$_POST;
try{handle();throw new RuntimeException('Missing CSRF block');}catch(AclDenied $e){acl_assert($e->getCode()===403,'Nonce forbidden status');}
$_POST=['_wpnonce'=>wp_create_nonce(ACTION),'message'=>$before['message'],'delay'=>(string)$before['delay'],'url'=>$before['url'],'revision'=>str_repeat('0',64)];$_REQUEST=$_POST;
acl_assert($_POST['revision']!==MGS\EggbevSmsSettings\revision($before),'Unsafe canary revision');
try{handle();throw new RuntimeException('No stale revision redirect');}catch(AclRedirect $e){acl_assert($e->getCode()===303&&str_contains($e->getMessage(),'sms_notice=stale'),'Save handler is not reaching the stale guard');}
acl_assert($before===MGS\EggbevSmsSettings\config(),'Settings changed during the canary');
foreach([
    ['index.php','','','GET','panel_redirect'],['admin.php',PAGE,'','GET','allow'],['admin-post.php','',ACTION,'POST','allow'],
    ['profile.php','','','GET','allow'],['profile.php','','update','POST','allow'],['admin-ajax.php','','send_authentication_setup_email','POST','allow'],
    ['edit.php','','','GET','deny'],['post.php','','edit','GET','deny'],['upload.php','','','GET','deny'],['users.php','','','GET','deny'],
    ['plugins.php','','','GET','deny'],['options-general.php','','','GET','deny'],['admin.php','mgs-eggbev-sms-pilot','','GET','deny'],
    ['admin.php',PAGE,'else','GET','deny'],['admin-ajax.php','','unlock_account','POST','deny'],['admin-post.php','',ACTION,'GET','deny'],
] as [$screen,$page,$action,$method,$expected])acl_assert(admin_route($screen,$page,$action,$method)===$expected,'Route '.$screen.' '.$action);
$GLOBALS['pagenow']='edit.php';$_GET=[];$_REQUEST=[];$_SERVER['REQUEST_METHOD']='GET';
try{restrict_operator_admin();throw new RuntimeException('Direct route not denied');}catch(AclDenied $e){acl_assert($e->getCode()===403,'Direct route forbidden status');}
$GLOBALS['pagenow']='index.php';
try{restrict_operator_admin();throw new RuntimeException('Dashboard not redirected');}catch(AclRedirect $e){acl_assert($e->getCode()===303&&str_contains($e->getMessage(),'page='.PAGE),'Dashboard redirect');}
echo wp_json_encode(['mode'=>$stage?'canary':'live','target_id'=>OPERATOR_ID,'role'=>OPERATOR_ROLE,'menu'=>$slugs,'operator_render'=>true,'save_nonce_required'=>true,'save_stale_protected'=>true,'other_editor_denied'=>true,'admin_preserved'=>true,'unrelated_routes_denied'=>true,'two_factor_policy_preserved'=>true,'settings_unchanged'=>true]).PHP_EOL;
