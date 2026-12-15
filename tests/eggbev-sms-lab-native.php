<?php
/** WP-CLI acceptance: real WordPress auth/nonces/DB in a rolled-back QA transaction. */
use function MGS\EggbevSmsLab\{defaults, raw_state, decode_state, apply_operation, event_status, counts, handle, render};
use const MGS\EggbevSmsLab\{OPTION, DEFAULT_URL, ACTION};

if (!defined('WP_CLI') || !WP_CLI) { exit; }
global $wpdb;
function lab_check($result,$message) { if (!$result) { throw new RuntimeException('Acceptance: '.$message); } }
class LabRedirect extends RuntimeException {}
class LabDenied extends RuntimeException {}
$online = 0;
add_filter('pre_http_request',static function ($pre) use (&$online) {$online++; return new WP_Error('qa_no_network');});
add_filter('wp_redirect', static function ($location,$status) { throw new LabRedirect($location,(int)$status); }, 99,2);
add_filter('wp_die_handler',static fn()=>static function($message,$title,$args) { throw new LabDenied('WP denied', (int)($args['response'] ?? 0)); });
add_filter('wp_die_ajax_handler',static fn()=>static function($message,$title,$args) { throw new LabDenied('WP denied', (int)($args['response'] ?? 0)); });
$admin=get_users(['role'=>'administrator','fields'=>'ID','number'=>1]); lab_check(count($admin)===1,'administrator role exists');
function lab_request(string $op,array $fields,int $user,bool $nonce=true): string {
    wp_set_current_user($user);
    $_SERVER['REQUEST_METHOD']='POST';
    $_POST=['op'=>$op]+$fields;
    $_POST['_wpnonce']=$nonce ? wp_create_nonce(ACTION.':'.$op.(isset($fields['test_id']) ? ':'.$fields['test_id'] : '')) : 'invalid';
    $_REQUEST=$_POST;
    try { handle(); }
    catch (LabRedirect $r) { lab_check($r->getCode()===303,'303 redirect'); return $r->getMessage(); }
    throw new RuntimeException('Handler did not produce redirect');
}
$cfg=['message'=>'Eggbev: Learn how credit cards work. {link} Reply STOP to opt out.','link'=>DEFAULT_URL,'delay'=>'5','revision'=>'0'];
$st=null;$empty=null;$snapshot=null;$denied=0;
lab_check(raw_state()===null,'first launch baseline has no saved data');
lab_check(strtoupper((string)$wpdb->get_var($wpdb->prepare('SELECT ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s',$wpdb->options)))==='INNODB','transactional option table');
lab_check($wpdb->query('START TRANSACTION')===0,'begin test transaction');
try {
    wp_set_current_user((int)$admin[0]);
    lab_check(current_user_can('manage_options'),'actual admin capability');
    ob_start(); render(); $empty=ob_get_clean();
    lab_check(str_contains($empty,'Nenhuma simulação ainda.'),'initial UI');
    try {lab_request('save',$cfg,0); } catch (LabDenied $e) {lab_check($e->getCode()===403,'anonymous denied'); $denied++;}
    try {lab_request('save',$cfg,(int)$admin[0],false); } catch (LabDenied $e) {lab_check($e->getCode()===403,'CSRF denied'); $denied++;}
    lab_check($denied===2 && raw_state()===null,'both guards before write');
    $invalid=$cfg; $invalid['link']='https://eggbev.com.other.example/rec-a/';
    lab_check(str_contains(lab_request('save',$invalid,(int)$admin[0]),'lab_notice=invalid') && raw_state()===null,'external links denied');
    lab_check(str_contains(lab_request('save',$cfg,(int)$admin[0]),'lab_notice=saved'),'save via authenticated handler');
    $s=decode_state(raw_state()); lab_check($s['version']===1 && $s['config']['delay']===5 && $s['config']['message']===$cfg['message'],'save readback');
    lab_check(str_contains(lab_request('save',$cfg,(int)$admin[0]),'lab_notice=stale'),'lost update blocked');
    $now=time(); $mk=static fn($id,$scenario)=>['test_id'=>str_repeat($id,24),'scenario'=>$scenario,'revision'=>'1','consent'=>'yes'];
    $first=$mk('a','delivery');
    lab_check(str_contains(lab_request('enqueue',$first,(int)$admin[0]),'lab_notice=queued'),'enqueue handler');
    lab_check(str_contains(lab_request('enqueue',$first,(int)$admin[0]),'lab_notice=existing'),'duplicate prevented');
    $e=decode_state(raw_state())['events'][$first['test_id']];
    lab_check($e['due']-$e['created']===300 && event_status($e,$e['due']-1)==='waiting' && event_status($e,$e['due'])==='delivered','exact due boundary');
    lab_check(str_contains(lab_request('stop',['test_id'=>$first['test_id']],(int)$admin[0]),'lab_notice=stopped'),'STOP before due');
    apply_operation('enqueue',$mk('b','failure'),$now-301);
    apply_operation('enqueue',$mk('c','delivery'),$now-301);
    $no=$mk('d','delivery'); unset($no['consent']); $no['phone']='(201) 555-0123';
    lab_check(str_contains(lab_request('enqueue',$no,(int)$admin[0]),'lab_notice=queued'),'no consent recorded as skip');
    apply_operation('enqueue',$mk('e','delivery'),$now);
    $out=lab_request('click',['test_id'=>str_repeat('c',24)],(int)$admin[0]);
    lab_check(str_starts_with($out,DEFAULT_URL.'?utm_source=sms&') && str_contains($out,'utm_medium=simulacao'),'click location and tracking');
    lab_request('click',['test_id'=>str_repeat('c',24)],(int)$admin[0]);
    $state=decode_state(raw_state()); $st=counts($state['events'],$now);
    lab_check($st===['tests'=>5,'waiting'=>1,'sent'=>2,'delivered'=>1,'failed'=>1,'clicked'=>1,'stopped'=>1,'skipped'=>1],'exact metrics');
    lab_check(!str_contains(raw_state(),'555-0123') && $online===0,'no recipient storage or provider network');
    ob_start(); render(); $snapshot=ob_get_clean();
    lab_check(str_contains($snapshot,'Abrir link e registrar clique') && str_contains($snapshot,'Cancelar')===false && str_contains($snapshot,'Cancelado por STOP'),'populated UI');
} finally { $wpdb->query('ROLLBACK'); }
lab_check(raw_state()===null,'database baseline restored');
$filtered = static fn($html)=>preg_replace('/(<input[^>]+name="_wpnonce"[^>]+value=")[^"]+/', '$1fixture', $html);
echo wp_json_encode(['checks'=>'authorization, nonce, save, URL validation, delay, idempotency, STOP, delivery, failure, skip, click, isolation and rollback','expected_counts'=>$st,'network_requests'=>$online,'option_retained'=>false,'empty_html'=>$filtered($empty),'populated_html'=>$filtered($snapshot)],JSON_UNESCAPED_SLASHES|JSON_UNESCAPED_UNICODE);
