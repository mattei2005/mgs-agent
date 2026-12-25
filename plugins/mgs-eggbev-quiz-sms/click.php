<?php
// Fixed article redirect. Never accepts a user-supplied destination or exposes recipient data.
declare(strict_types=1);
header('Cache-Control: private, no-store, max-age=0');
header('Referrer-Policy: no-referrer');
header('X-Robots-Tag: noindex, nofollow');
header('X-Content-Type-Options: nosniff');
$method=$_SERVER['REQUEST_METHOD']??'';
if (!in_array($method,['GET','HEAD'],true)) { header('Allow: GET, HEAD');http_response_code(405);exit; }
$k=$_GET['k']??null;
$intent=strtolower(($_SERVER['HTTP_SEC_PURPOSE']??'').' '.($_SERVER['HTTP_PURPOSE']??''));
$target='https://eggbev.com/rec-us-cc-bankamericard-card/?utm_source=sms&utm_medium=sms&utm_campaign=eggbev-quiz';
if (is_string($k) && preg_match('/^[0-9a-f]{32}$/D',$k)) {
    try {
        $p='/var/lib/php/session/mgs-eggbev-quiz-sms/spool/queue.sqlite';
        require_once '/var/lib/php/session/mgs-eggbev-quiz-sms/settings.php';
        $db=new PDO('sqlite:'.$p,null,null,[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
        $db->exec('PRAGMA busy_timeout=800');
        $q=$db->prepare("SELECT destination FROM queue WHERE id=? AND template IS NOT NULL AND direct_link=0 AND status IN ('claimed','accepted','unknown')");
        $q->execute([$k]);$stored=$q->fetchColumn();
        if (is_string($stored)) $target=\MGS\EggbevSmsSettings\track_destination($stored);
        if ($method==='GET' && !str_contains($intent,'prefetch') && !str_contains($intent,'preview') && $stored!==false) {
            $q=$db->prepare("UPDATE queue SET clicked_at=? WHERE id=? AND template IS NOT NULL AND direct_link=0 AND status IN ('claimed','accepted','unknown') AND clicked_at IS NULL");
            $q->execute([time(),$k]);
        }
    } catch (Throwable) { error_log('Eggbev SMS click metric unavailable'); }
}
header('Location: '.$target,true,303);
