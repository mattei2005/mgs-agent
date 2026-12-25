<?php
namespace MGS\EggbevSmsLab;

/** The report is an aggregate view of the existing queue, not a send or delivery surface. */
function sms_report_period(array $input, \DateTimeImmutable $today): array {
    $today = $today->setTime(0, 0);
    $min = $today->modify('-89 days');
    $selection = $input['period'] ?? '90';
    $warning = false;
    if (!is_string($selection) || !in_array($selection, ['7','30','90','custom'], true)) {
        $selection='90';
        $warning=true;
    }
    $from=$min;
    $to=$today;
    if ($selection==='custom') {
        $parse = static function($value) use ($today): ?\DateTimeImmutable {
            if (!is_string($value) || !preg_match('/\A\d{4}-\d{2}-\d{2}\z/D',$value)) return null;
            $day=\DateTimeImmutable::createFromFormat('!Y-m-d',$value,$today->getTimezone());
            return $day && $day->format('Y-m-d')===$value ? $day : null;
        };
        $a=$parse($input['from']??null); $b=$parse($input['to']??null);
        if (!$a || !$b || $a>$b || $a<$min || $b>$today) { $selection='90'; $warning=true; }
        else { $from=$a; $to=$b; }
    } else { $from=$today->modify('-'.((int)$selection-1).' days'); }
    return ['selection'=>$selection,'from'=>$from,'to'=>$to,'min'=>$min,'max'=>$today,'warning'=>$warning];
}

function sms_report_zeros(): array {
    return ['accepted'=>0,'tracked'=>0,'clicks'=>0,'pending'=>0,'rejected'=>0,'failed'=>0,'blocked'=>0,'unknown'=>0];
}

function sms_report_data(array $period, string $path=\MGS\EggbevSmsSettings\STATE.'/spool/queue.sqlite'): array {
    if (!is_file($path) || is_link($path) || !is_readable($path)) throw new \RuntimeException('Report storage unavailable');
    $db = new \PDO('sqlite:'.$path, null, null, [\PDO::ATTR_ERRMODE=>\PDO::ERRMODE_EXCEPTION, \PDO::SQLITE_ATTR_OPEN_FLAGS=>\PDO::SQLITE_OPEN_READONLY]);
    $db->exec('PRAGMA query_only=ON');
    $db->exec('PRAGMA busy_timeout=1000');
    $days=[]; $bounds=[]; $params=[];
    for ($day=$period['from']; $day<=$period['to']; $day=$next) {
        $next=$day->modify('+1 day');
        $days[]=['date'=>$day]+sms_report_zeros();
        $bounds[]='(?,?,?)';
        array_push($params,count($days)-1,$day->getTimestamp(),$next->getTimestamp());
    }
    if (!$days || count($days)>90) throw new \InvalidArgumentException('Report period outside retention window');
    $query=$db->prepare('WITH dates(day,begin_at,end_at) AS (VALUES '.implode(',',$bounds).') '.
        "SELECT d.day,q.status,COUNT(*) AS n,
        SUM(CASE WHEN q.status='accepted' AND q.template IS NOT NULL AND q.direct_link=0 THEN 1 ELSE 0 END) AS tracked,
        SUM(CASE WHEN q.status='accepted' AND q.template IS NOT NULL AND q.direct_link=0 AND q.clicked_at IS NOT NULL THEN 1 ELSE 0 END) AS clicks
        FROM dates d JOIN queue q ON q.created>=d.begin_at AND q.created<d.end_at
        WHERE q.status IN ('accepted','rejected','queued','claimed','expired','not_sent','failed','blocked','unknown')
        GROUP BY d.day,q.status");
    foreach ($params as $i=>$value) $query->bindValue($i+1,$value,\PDO::PARAM_INT);
    $query->execute();
    $totals=sms_report_zeros();
    while ($row=$query->fetch(\PDO::FETCH_ASSOC)) {
        $i=(int)$row['day'];
        $kind=match($row['status']) {'queued','claimed'=>'pending','expired','not_sent'=>'failed',default=>$row['status']};
        foreach ([$kind=>(int)$row['n'],'tracked'=>(int)$row['tracked'],'clicks'=>(int)$row['clicks']] as $key=>$value) {
            $days[$i][$key]+=$value; $totals[$key]+=$value;
        }
    }
    return ['totals'=>$totals,'days'=>$days];
}
