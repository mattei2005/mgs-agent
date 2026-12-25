<?php
namespace MGS\EggbevSmsSettings;
const STATE='/var/lib/php/session/mgs-eggbev-quiz-sms';
const ARTICLE='https://eggbev.com/rec-us-cc-bankamericard-card/';
const ARTICLE_ROUTER='https://card.eggbev.com/Check';
const TRACK_PREFIX='https://eggbev.com/s.php?k=';
const DEFAULT_DELAY=0;
const MAX_DELAY=1440;
function destination(string $url): string {
    $url=trim($url);
    // A single owner-approved MGS Router path; do not allow the host as a wildcard.
    if ($url===ARTICLE_ROUTER) return $url;
    if (strlen($url)>1000 || !preg_match('!\Ahttps://eggbev\.com/rec-[a-z0-9]+(?:-[a-z0-9]+)*/?(?:\?utm_[a-z0-9_]+=[A-Za-z0-9._~%+\-]*(?:&utm_[a-z0-9_]+=[A-Za-z0-9._~%+\-]*)*)?(?:\#[A-Za-z0-9_-]+)?\z!D',$url)) throw new \DomainException('invalid_url');
    return $url;
}
function track_destination(string $url): string {
    $url=destination($url);
    [$head,$hash]=array_pad(explode('#',$url,2),2,'');
    $query=parse_url($head,PHP_URL_QUERY)?:'';
    $preset=[];foreach(explode('&',$query) as $p){$preset[explode('=',$p,2)[0]]=true;}
    $append=http_build_query(array_diff_key(['utm_source'=>'sms','utm_medium'=>'sms','utm_campaign'=>'eggbev-quiz'],$preset),'','&',PHP_QUERY_RFC3986);
    return $head.($append===''?'':($query===''?'?':'&').$append).($hash===''?'':'#'.$hash);
}
function compose(string $template,string $link): string {
    if (strlen($template)>160 || substr_count($template,'{link}')!==1 || !str_starts_with($template,'Eggbev: ') ||
        !preg_match('/\bReply STOP\b/i',$template) || preg_match('~(?:https?://|www\.|[^\x20-\x7e]|`)~i',$template)) throw new \DomainException('invalid');
    $text=str_replace('{link}',$link,$template);
    if (strlen($text)+preg_match_all('/[\[\]{}^~|\\\\]/',$text)>160) throw new \DomainException('invalid');
    return $text;
}
function config(string $spool=STATE.'/spool'): array {
    $path=$spool.'/settings.json';
    if (!is_file($path)) {
        $message=file_get_contents($spool.'/template.txt',false,null,0,161);
        if (!is_string($message)) throw new \RuntimeException('storage');
        $cfg=['message'=>$message,'delay'=>DEFAULT_DELAY];
    } else {
        if (is_link($path)) throw new \RuntimeException('storage');
        $cfg=json_decode(file_get_contents($path,false,null,0,1024),true,5,JSON_THROW_ON_ERROR);
    }
    if (!is_array($cfg) || !is_string($cfg['message']??null) || !is_int($cfg['delay']??null) || $cfg['delay']<0 || $cfg['delay']>MAX_DELAY) throw new \RuntimeException('storage');
    $url=destination($cfg['url']??ARTICLE);
    compose($cfg['message'],$url);
    return ['message'=>$cfg['message'],'delay'=>$cfg['delay'],'url'=>$url];
}
function revision(array $cfg): string {return hash('sha256',json_encode($cfg,JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR));}
function save(string $template,string $delay,string $url,string $rev,string $spool=STATE.'/spool'): void {
    $template=trim($template); $url=destination($url); compose($template,$url);
    if (!preg_match('/^(0|[1-9][0-9]{0,3})$/D',$delay) || (int)$delay>MAX_DELAY) throw new \DomainException('invalid');
    $next=['message'=>$template,'delay'=>(int)$delay,'url'=>$url]; $path=$spool.'/settings.json';
    $lock=fopen($path.'.lock','c');if (!$lock) throw new \RuntimeException('storage');$tmp=null;
    try {
        if (!flock($lock,LOCK_EX|LOCK_NB)) throw new \RuntimeException('busy');
        $active=config($spool);
        if (!hash_equals(revision($active),$rev)) throw new \DomainException('stale');
        if ($active===$next) return;
        $raw=json_encode($next,JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR);
        $tmp=$path.'.'.bin2hex(random_bytes(8)).'.tmp';$f=fopen($tmp,'x');if(!$f) throw new \RuntimeException('storage');
        try { if(!chmod($tmp,0600)||fwrite($f,$raw)!==strlen($raw)||!fflush($f)||!fsync($f))throw new \RuntimeException('storage'); }
        finally { fclose($f); }
        if(!rename($tmp,$path))throw new \RuntimeException('storage');$tmp=null;clearstatcache(true,$path);
        if(config($spool)!==$next)throw new \RuntimeException('storage');
    } finally { if($tmp!==null && is_file($tmp))unlink($tmp);fclose($lock); }
}
function analytics(string $spool=STATE.'/spool'): array {
    $db=new \PDO('sqlite:'.$spool.'/queue.sqlite',null,null,[\PDO::ATTR_ERRMODE=>\PDO::ERRMODE_EXCEPTION]);
    $db->exec('PRAGMA query_only=ON');$db->exec('PRAGMA busy_timeout=1000');
    $r=$db->query("SELECT status, COUNT(*) AS n, COALESCE(SUM(CASE WHEN status='accepted' AND template IS NOT NULL AND direct_link=0 THEN 1 ELSE 0 END),0) AS tracked, COALESCE(SUM(CASE WHEN status='accepted' AND template IS NOT NULL AND direct_link=0 AND clicked_at IS NOT NULL THEN 1 ELSE 0 END),0) AS clicks FROM queue WHERE status<>'fixture' GROUP BY status")->fetchAll(\PDO::FETCH_ASSOC);
    $out=['accepted'=>0,'rejected'=>0,'pending'=>0,'failed'=>0,'unknown'=>0,'blocked'=>0,'tracked'=>0,'clicks'=>0];
    foreach($r as $row){$k=match($row['status']){'queued','claimed'=>'pending','expired','not_sent'=>'failed',default=>$row['status']};if(array_key_exists($k,$out))$out[$k]+=(int)$row['n'];$out['tracked']+=(int)$row['tracked'];$out['clicks']+=(int)$row['clicks'];}
    return $out;
}
