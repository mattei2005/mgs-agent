<?php
use const MGS\EggbevSmsLab\{PAGE,CAP,ACTION,OPERATOR_ID};
use function MGS\EggbevSmsLab\{sms_report_period,sms_report_data,render};
use MGS\EggbevSmsSettings as SMS;
if(!defined('WP_CLI')||!WP_CLI)exit;
if(getenv('EGGBEV_SMS_UI_STAGE')==='1')require __DIR__.'/mgs-eggbev-sms-lab.php';
function ui_gate(bool $good,string $msg):void{if(!$good)throw new RuntimeException('SMS report QA: '.$msg);}
function ui_capture(array $get):string{
    $_GET=$get;ob_start();render();$html=ob_get_clean();
    return preg_replace('/(name="_wpnonce" value=")[^"]+/','$1local-fixture',$html);
}
$mode=$args[0]??'verify'; $admin=get_current_user_id();
if(!current_user_can('manage_options'))throw new RuntimeException('Expected a native QA administrator');
ui_gate(home_url()==='https://eggbev.com','wrong site');
$now=new DateTimeImmutable('now',wp_timezone());
$period=sms_report_period(['period'=>'90'], $now);$report=sms_report_data($period);
$today=sms_report_period([], $now);
ui_gate($today['selection']==='1'&&$today['from']==$now->setTime(0,0)&&$today['from']==$today['to']&&!$today['warning'],'default is not today');
$main=$report['totals'];
foreach($report['days'] as $date)ui_gate($date['clicks']<=$date['tracked']&&$date['tracked']<=$date['accepted'],'invalid daily denominator');
foreach($main as $k=>$v)ui_gate(array_sum(array_column($report['days'],$k))===$v,'totals and daily diverge');
// Independently count the same cohort with a different query.
$db=new PDO('sqlite:'.SMS\STATE.'/spool/queue.sqlite',null,null,[PDO::SQLITE_ATTR_OPEN_FLAGS=>PDO::SQLITE_OPEN_READONLY,PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
$q=$db->prepare("SELECT COUNT(*) AS accepted,COUNT(CASE WHEN direct_link=0 THEN template END) AS tracked,COUNT(CASE WHEN direct_link=0 AND template IS NOT NULL THEN clicked_at END) AS clicks FROM queue WHERE status='accepted' AND created>=? AND created<?");
$q->execute([$period['from']->getTimestamp(),$period['to']->modify('+1 day')->getTimestamp()]);
foreach($q->fetch(PDO::FETCH_ASSOC) as $k=>$v)ui_gate($main[$k]===(int)$v,'independent count mismatch: '.$k);
wp_set_current_user(OPERATOR_ID);
ui_gate(current_user_can(CAP)&&!current_user_can('manage_options')&&!current_user_can('edit_posts'),'operator capability changed');
ui_gate(in_array('nicolas',(array)WP2FA\WP2FA::get_wp2fa_setting('excluded_users'),true),'2FA exception changed');
$cfg=ui_capture([]);
$default=ui_capture(['tab'=>'relatorios']);
ui_gate((bool)preg_match('/<option value="1"\s+selected=[\'"]selected[\'"]>Hoje<\/option>/',$default),'today not selected on initial report load');
$rep=ui_capture(['tab'=>'relatorios','period'=>'90']);
foreach(['Configuração','Relatórios','Prévia no celular','id="eggbev-sms-current"','name="message"','name="url"','name="delay"','name="revision"','value="local-fixture"'] as $text)ui_gate(str_contains($cfg,$text),'config markup missing '.$text);
foreach(['Aceitos pela SimpleTexting','Cliques únicos','Taxa de clique','Registro e recuperação','Salvos pelo caminho de reserva','Tempo médio até o aceite','Atividade diária','Diagnóstico do período','name="period"','name="from"','name="to"'] as $text)ui_gate(str_contains($rep,$text),'report markup missing '.$text);
ui_gate(!str_contains($rep,'name="message"')&&!str_contains($cfg,'data-metric="accepted"'),'tabs not separated');
foreach(['accepted','clicks'] as $metric)ui_gate(preg_match('/data-metric="'.$metric.'"[^>]*>.*?<strong>'.preg_quote(esc_html(number_format_i18n($main[$metric])),'/').'<\/strong>/s',$rep)===1,'rendered KPI mismatch');
do_action('admin_enqueue_scripts','toplevel_page_'.PAGE);
ui_gate(wp_style_is('mgs-eggbev-sms-ui','enqueued')&&wp_script_is('mgs-eggbev-sms-ui','enqueued'),'assets not enqueued');
ob_start();wp_styles()->do_items(['mgs-eggbev-sms-ui']);wp_scripts()->do_items(['mgs-eggbev-sms-ui'],1);$assets=ob_get_clean();
ui_gate(str_contains($assets,'.eg-chart')&&str_contains($assets,'bubble.textContent'),'WordPress did not print both inline assets');
$short=sms_report_period(['period'=>'7'],$now);ui_gate(count(sms_report_data($short)['days'])===7,'rolling days');
$invalid=sms_report_period(['period'=>'custom','from'=>'2026-02-31','to'=>'2026-12-24'],$now);ui_gate($invalid['warning']&&$invalid['selection']==='90','invalid dates not rejected');
$emptyDay=null;foreach($report['days'] as $day)if(!$day['accepted']&&!$day['clicks']){$emptyDay=$day['date']->format('Y-m-d');break;}
if($mode==='fixture'){
    if($emptyDay===null)throw new RuntimeException('No empty cohort in this snapshot');
    echo wp_json_encode(['config'=>$cfg,'reports'=>$rep,'assets'=>$assets,'seven'=>ui_capture(['tab'=>'relatorios','period'=>'7']),
        'empty'=>ui_capture(['tab'=>'relatorios','period'=>'custom','from'=>$emptyDay,'to'=>$emptyDay]),'empty_day'=>$emptyDay,
        'invalid'=>ui_capture(['tab'=>'relatorios','period'=>'custom','from'=>'2026-02-31','to'=>'2026-12-24']),
        'counts'=>array_intersect_key($main,array_flip(['accepted','clicks','tracked']))]);return;
}
if($mode==='sql_fixture'){
    $zone=new DateTimeZone('America/New_York');$day=new DateTimeImmutable('2026-03-08 00:00:00',$zone);
    $path=__DIR__.'/qa-aggregate-fixture.sqlite';
    ui_gate(!file_exists($path),'fixture already present; use verify instead of re-creating');
    $test=new PDO('sqlite:'.$path,null,null,[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
    $test->exec('CREATE TABLE queue (created INTEGER,status TEXT,template TEXT,clicked_at INTEGER,direct_link INTEGER NOT NULL DEFAULT 0); CREATE INDEX by_time ON queue(created)');
    $add=$test->prepare('INSERT INTO queue VALUES(?,?,?,?,?)');
    $start=$day->getTimestamp();$end=$day->modify('+1 day')->getTimestamp();
    foreach([[$start-1,'accepted','previous',$end,0],[$start,'accepted','tracked',$end,0],[$start+1,'accepted',null,null,0],[$start+2,'accepted','direct',$end,1],[$end-1,'queued','queued',null,0],[$end-1,'not_sent','failed',null,0],[$end-1,'fixture','fixture',null,0],[$end,'accepted','next',$end+1,0]] as $row)$add->execute($row);
    $add=null;$test=null;
    $dst=sms_report_period(['period'=>'custom','from'=>'2026-03-08','to'=>'2026-03-08'], $day->modify('+1 day'));
    $got=sms_report_data($dst,$path);
    ui_gate($end-$start===82800&&count($got['days'])===1,'DST half-open window broken');
    ui_gate($got['totals']===['accepted'=>3,'tracked'=>1,'clicks'=>1,'pending'=>1,'rejected'=>0,'failed'=>1,'blocked'=>0,'unknown'=>0,'requests'=>5,'backup_capture'=>0,'retry_pending'=>0,'recovered'=>0,'accept_seconds'=>0,'timed_accepts'=>0],'cohort/DST/fixture/untracked exclusion failure');
    echo "synthetic_sql_cohort_dst=verified\n";return;
}
wp_set_current_user($admin);
ui_gate(current_user_can(CAP),'admin cannot open report');
$ed=get_users(['role'=>'editor','fields'=>'ID','number'=>1]);ui_gate(count($ed)===1,'other editor control missing');wp_set_current_user((int)$ed[0]);
ui_gate(!current_user_can(CAP),'other editor gained access');
echo wp_json_encode(['native_panel'=>true,'operator_and_admin'=>true,'other_editor_denied'=>true,'rolling_period_and_aggregation'=>true,'kpis'=>$main,'assets'=>true]).PHP_EOL;
