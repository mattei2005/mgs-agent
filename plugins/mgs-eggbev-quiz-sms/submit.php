<?php
// Eggbev US/EN standalone intake; SimpleTexting credential never reaches this host.
declare(strict_types=1);
umask(0077);
const STATE = '/var/lib/php/session/mgs-eggbev-quiz-sms';
function reply(int $code, string $status): never {
    http_response_code($code);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: private, no-store, max-age=0');
    header('X-Content-Type-Options: nosniff');
    header('X-Robots-Tag: noindex');
    echo json_encode(['status'=>$status]);
    exit;
}
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') { header('Allow: POST'); reply(405,'method'); }
if (($_SERVER['HTTP_HOST'] ?? '') !== 'eggbev.com' || ($_SERVER['HTTP_ORIGIN'] ?? '') !== 'https://eggbev.com' ||
    ($_SERVER['HTTP_SEC_FETCH_SITE'] ?? 'same-origin') !== 'same-origin') reply(403,'origin');
if (trim(explode(';',$_SERVER['CONTENT_TYPE'] ?? '')[0]) !== 'application/json') reply(415,'format');
try {
    $raw = file_get_contents('php://input',false,null,0,513);
    if (!is_string($raw) || strlen($raw)>512) reply(413,'size');
    $x=json_decode($raw,true,4,JSON_THROW_ON_ERROR);
} catch (JsonException) { reply(400,'format'); }
if (!is_array($x) || !in_array(count($x),[2,3],true) || ($x['consent']??false)!==true || !is_string($p=$x['phone']??null)) reply(400,'consent_required');
$request=$x['request_id']??null;
if (count($x)===3 && (!is_string($request) || !preg_match('/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/D',$request))) reply(400,'request_id');
// Same US numbering snapshot as the visible quiz. Reject fiction-only 555-01xx at the worker, too.
if (!preg_match('/^(?:983[2-57-9]\d{6}|(?:2(?:0[1-35-9]|1[02-9]|2[03-57-9]|3[1459]|4[08]|5[1-46]|6[0279]|7[02469]|8[13])|3(?:0[1-57-9]|1[02-9]|2[013-79]|3[0-24679]|4[167]|5[0-3]|6[01349]|8[056])|4(?:0[124-9]|1[02-579]|2[3-5]|3[0245]|4[023578]|58|6[349]|7[02589]|8[04])|5(?:0[1-57-9]|1[0235-8]|20|3[0149]|4[01]|5[179]|6[1-47]|7[0-5]|8[0256])|6(?:0[1-35-9]|1[024-9]|2[03689]|3[016]|4[0156]|5[01679]|6[0-279]|78|8[0-269])|7(?:0[1-46-8]|1[2-9]|2[04-8]|3[0-2478]|4[0378]|5[47]|6[02359]|7[0-59]|8[156])|8(?:0[1-68]|1[02-8]|2[0168]|3[0-2589]|4[03578]|5[046-9]|6[02-5]|7[028])|9(?:0[1346-9]|1[02-9]|2[0589]|3[0146-8]|4[01357-9]|5[12469]|7[0-3589]|8[04-69]))[2-9]\d{6})$/D',$p)) reply(422,'phone');
try {
    $live=STATE.'/live';
    clearstatcache(); $now=time();
    if (!is_file($live)) reply(503,'unavailable');
    $fallback=basename($_SERVER['SCRIPT_FILENAME']??'')==='receive-article.php';
    if ($fallback && $request===null) reply(400,'request_id');
    $consent=$fallback?'eggbev-repeat-request-v2-recovery':($request===null?'eggbev-single-article-v1':'eggbev-repeat-request-v2');
    $keys=file_get_contents(STATE.'/intake.keys');
    if (!is_string($keys) || strlen($keys)!==64) throw new RuntimeException('keys');
    require_once STATE.'/settings.php';
    $cfg=\MGS\EggbevSmsSettings\config();
    $pub=substr($keys,0,32); $mac=substr($keys,32,32);
    $digest=hash_hmac('sha256','phone:'.$p,$mac); $ip=hash_hmac('sha256','ip:'.($_SERVER['REMOTE_ADDR']??''),$mac);
    $cipher=base64_encode(sodium_crypto_box_seal($p,$pub));
    $db=new PDO('sqlite:'.STATE.'/spool/queue.sqlite',null,null,[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
    $db->exec('PRAGMA busy_timeout=1800');
    $db->exec('BEGIN IMMEDIATE');
    if ($request!==null) {
        $q=$db->prepare('SELECT phone_hash FROM queue WHERE request_id=? LIMIT 1');$q->execute([$request]);$previous=$q->fetchColumn();
        if ($previous!==false) { $db->exec('COMMIT'); if (!hash_equals($previous,$digest)) reply(409,'request_id'); reply(202,'queued'); }
    } else {
        // A browser tab opened before cutover has no intent identifier. Keep its original retry protection.
        $q=$db->prepare("SELECT 1 FROM queue WHERE phone_hash=? AND created>=? AND status NOT IN ('not_sent','expired') LIMIT 1");
        $q->execute([$digest,$now-86400]);
        if ($q->fetchColumn()) { $db->exec('COMMIT'); reply(202,'queued'); }
    }
    $q=$db->prepare('SELECT COUNT(*),COALESCE(SUM(ip_hash=?),0) FROM queue WHERE created>=?');
    $q->execute([$ip,$now-60]); [$total,$same]=$q->fetch(PDO::FETCH_NUM);
    if ($total>=30 || $same>=8) { $db->exec('ROLLBACK'); reply(429,'busy'); }
    $q=$db->prepare("INSERT INTO queue(id,created,phone_hash,ip_hash,cipher,status,consent,request_id,due,template,destination,direct_link) VALUES(?,?,?,?,?,'queued',?,?,?,?,?,1)");
    $q->execute([bin2hex(random_bytes(16)),$now,$digest,$ip,$cipher,$consent,$request,$now+$cfg['delay']*60,$cfg['message'],$cfg['url']]);
    $db->exec('COMMIT');
    reply(202,'queued');
} catch (Throwable) { error_log('Eggbev SMS intake unavailable'); reply(503,'unavailable'); }
