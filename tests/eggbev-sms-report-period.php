<?php
// Read-only regression for the report filter; no WordPress login or SMS involved.
require $argv[1] ?? __DIR__.'/../plugins/mgs-eggbev-sms-lab/ui-2.2.0/report.php';
use function MGS\EggbevSmsLab\sms_report_period;
function check_period(array $input, DateTimeImmutable $now, array $expected): array {
    $got = sms_report_period($input, $now);
    $actual = [$got['selection'], $got['from']->format('Y-m-d H:i'), $got['to']->format('Y-m-d H:i'), $got['warning']];
    if ($actual !== $expected) throw new RuntimeException('Unexpected period: '.json_encode($actual).' expected: '.json_encode($expected));
    return $got;
}
$now = new DateTimeImmutable('2026-12-28 17:24:00', new DateTimeZone('UTC'));
$today = ['1','2026-12-28 00:00','2026-12-28 00:00',false];
check_period([], $now, $today);
check_period(['period'=>'1'], $now, $today);
check_period(['period'=>'yesterday'], $now, ['yesterday','2026-12-27 00:00','2026-12-27 00:00',false]);
check_period(['period'=>'yesterday'], new DateTimeImmutable('2027-01-01 00:01:00', new DateTimeZone('UTC')), ['yesterday','2026-12-31 00:00','2026-12-31 00:00',false]);
$tomorrow = $now->modify('+1 day');
check_period([], $tomorrow, ['1','2026-12-29 00:00','2026-12-29 00:00',false]);
foreach ([7=>'2026-12-22',30=>'2026-11-29',90=>'2026-09-30'] as $key=>$from) {
    check_period(['period'=>(string)$key], $now, [(string)$key,$from.' 00:00','2026-12-28 00:00',false]);
}
check_period(['period'=>'custom','from'=>'2026-12-20','to'=>'2026-12-25'], $now, ['custom','2026-12-20 00:00','2026-12-25 00:00',false]);
foreach ([['period'=>['1']], ['period'=>'custom','from'=>'2026-09-29','to'=>'2026-12-28'], ['period'=>'custom','from'=>'2026-12-29','to'=>'2026-12-29']] as $bad) {
    check_period($bad, $now, ['90','2026-09-30 00:00','2026-12-28 00:00',true]);
}
$dst = check_period([], new DateTimeImmutable('2026-03-08 12:30:00', new DateTimeZone('America/New_York')), ['1','2026-03-08 00:00','2026-03-08 00:00',false]);
if ($dst['to']->modify('+1 day')->getTimestamp()-$dst['from']->getTimestamp() !== 82800) throw new RuntimeException('Wrong day bounds at DST');
$prior = check_period(['period'=>'yesterday'], new DateTimeImmutable('2026-03-09 00:30:00', new DateTimeZone('America/New_York')), ['yesterday','2026-03-08 00:00','2026-03-08 00:00',false]);
if ($prior['to']->modify('+1 day')->getTimestamp()-$prior['from']->getTimestamp() !== 82800) throw new RuntimeException('Wrong yesterday bounds at DST');
echo "Period regression: default Hoje, Ontem only, rollover, 7/30/90, custom, invalid and DST verified\n";
