<?php
declare(strict_types=1);
use MGS\EggbevSmsSettings as SMS;
require $argv[1] ?? dirname(__DIR__).'/plugins/mgs-eggbev-quiz-sms/settings.php';
function check(bool $good,string $case):void { if(!$good) throw new RuntimeException($case); }
$exact='https://card.eggbev.com/Check';
$legacy='https://eggbev.com/rec-us-cc-bankamericard-card/';
$utm='utm_source=sms&utm_medium=sms&utm_campaign=eggbev-quiz';
check(SMS\destination($exact)===$exact,'exact Router URL');
check(SMS\track_destination($exact)===$exact.'?'.$utm,'Router tracking parameters');
check(SMS\track_destination($legacy)===$legacy.'?'.$utm,'existing destinations stable');
check(SMS\track_destination($legacy.'?utm_source=custom#article')===$legacy.'?utm_source=custom&utm_medium=sms&utm_campaign=eggbev-quiz#article','existing presets and fragments stable');
foreach (['http://card.eggbev.com/Check','https://card.eggbev.com/check','https://card.eggbev.com/Check/','https://card.eggbev.com/Other','https://card.eggbev.com/Check?url=elsewhere','https://card.eggbev.com/Check#extra','https://card.eggbev.com.example.invalid/Check','https://card.eggbev.com@elsewhere.invalid/Check','https://eggbev.com/not-an-article/'] as $wrong){
    try { SMS\destination($wrong); throw new RuntimeException('unapproved URL accepted'); }
    catch(DomainException $e){check($e->getMessage()==='invalid_url','unexpected denial');}
}
echo "exact_route_and_legacy_tracking_pass; 9_unapproved_urls_rejected\n";
