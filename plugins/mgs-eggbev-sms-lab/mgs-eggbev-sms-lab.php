<?php
/**
 * Plugin Name: MGS Eggbev — SMS da Quiz (teste)
 * Description: Painel administrativo isolado para simular a entrega de artigos por SMS. Sem remetente, credenciais, coleta ou envio.
 * Version: 1.0.0
 * Requires PHP: 8.1
 */
namespace MGS\EggbevSmsLab;

if (!defined('ABSPATH')) { exit; }

const PAGE = 'mgs-eggbev-sms-lab';
const ACTION = 'mgs_eggbev_sms_lab';
const OPTION = 'mgs_eggbev_sms_lab_v1';
const CAP = 'manage_options';
const LIMIT = 50;
const DEFAULT_URL = 'https://eggbev.com/rec-us-cc-bankamericard-card/';
const SCENARIOS = ['delivery' => 'Entregue', 'failure' => 'Falha de entrega', 'stop' => 'STOP antes do envio', 'no-consent' => 'Sem autorização de SMS'];
const STATUS = ['waiting' => 'Agendado', 'delivered' => 'Entregue (simulado)', 'failed' => 'Falha (simulada)', 'stopped' => 'Cancelado por STOP', 'skipped' => 'Sem autorização'];

function defaults(): array {
    return ['config' => ['message' => 'Eggbev: Here is the article you requested for informational purposes. {link} Reply STOP to opt out or HELP for help.', 'url' => DEFAULT_URL, 'delay' => 5], 'events' => [], 'version' => 0];
}

function home_allowed(): bool {
    return !is_multisite() && strtolower(rtrim(home_url('/'), '/')) === 'https://eggbev.com';
}

function panel_url(): string { return admin_url('admin.php?page=' . PAGE); }
function format_date(int $seconds): string { return wp_date('d/m/Y H:i:s', $seconds, new \DateTimeZone('UTC')) . ' UTC'; }

function clean_destination(string $raw): ?string {
    $p = wp_parse_url($raw);
    if (!$p || ($p['scheme'] ?? '') !== 'https' || ($p['host'] ?? '') !== 'eggbev.com' || count(array_diff(array_keys($p), ['scheme','host','path'])) > 0 || !preg_match('~^/rec-[a-z0-9]+(?:-[a-z0-9]+)*/?$~D', $p['path'] ?? '') || strlen($raw) > 230) {
        return null;
    }
    return 'https://eggbev.com/' . trim($p['path'], '/') . '/';
}

function configuration(string $message, string $url, string $delay): array {
    $message = sanitize_textarea_field($message);
    $url = clean_destination(trim($url));
    if (!$url || !preg_match('/^(?:0|[1-9][0-9]{0,3})$/D', $delay) || (int)$delay > 1440 || !$message || strlen($message) > 480 || substr_count($message, '{link}') !== 1 || preg_match('~https?://~i', $message) || preg_match('/[0-9](?:[ .()\-]*[0-9]){9}/', $message)) {
        throw new \InvalidArgumentException('invalid');
    }
    return ['message' => $message, 'url' => $url, 'delay' => (int)$delay];
}

function tracking_link(string $url): string {
    if (clean_destination($url) !== $url) { throw new \InvalidArgumentException('invalid'); }
    return add_query_arg(['utm_source'=>'sms','utm_medium'=>'simulacao','utm_campaign'=>'eggbev-quiz-teste'], $url);
}

function event_status(array $event, int $now): string {
    if ($event['scenario'] === 'no-consent') { return 'skipped'; }
    if ($event['cancelled'] || $event['scenario'] === 'stop') { return 'stopped'; }
    if ($now < $event['due']) { return 'waiting'; }
    return $event['scenario'] === 'failure' ? 'failed' : 'delivered';
}

function counts(array $events, int $now): array {
    $out = ['tests'=>count($events),'waiting'=>0,'sent'=>0,'delivered'=>0,'failed'=>0,'clicked'=>0,'stopped'=>0,'skipped'=>0];
    foreach ($events as $e) {
        $status = event_status($e,$now);
        $out[$status]++;
        if (in_array($status,['delivered','failed'],true)) { $out['sent']++; }
        if ($e['clicked']) { $out['clicked']++; }
    }
    return $out;
}

function transition(array $s, string $op, array $input, int $now): array {
    if ($op === 'save') {
        if ((string)$s['version'] !== ($input['revision'] ?? '')) { throw new \DomainException('stale'); }
        $s['config'] = configuration($input['message'] ?? '', $input['link'] ?? '', $input['delay'] ?? '');
        $s['version']++;
        return [$s, 'saved', ''];
    }
    $id = $input['test_id'] ?? '';
    if (!is_string($id) || !preg_match('/^[a-f0-9]{24}$/D', $id)) { throw new \InvalidArgumentException('invalid'); }
    if ($op === 'enqueue') {
        if (isset($s['events'][$id])) { return [$s, 'existing', '']; }
        if (count($s['events']) >= LIMIT) { throw new \DomainException('limit'); }
        $scenario = ($input['consent'] ?? '') === 'yes' ? ($input['scenario'] ?? '') : 'no-consent';
        if (!array_key_exists($scenario, SCENARIOS) || (string)$s['version'] !== ($input['revision'] ?? '')) { throw new \InvalidArgumentException('stale'); }
        $s['events'][$id] = ['scenario'=>$scenario, 'created'=>$now, 'due'=>$now + $s['config']['delay'] * 60, 'config'=>$s['config'], 'clicked'=>false, 'cancelled'=>false];
        return [$s, 'queued', ''];
    }
    if (!isset($s['events'][$id])) { throw new \DomainException('missing'); }
    $status = event_status($s['events'][$id], $now);
    if ($op === 'stop' && $status === 'waiting') {
        $s['events'][$id]['cancelled'] = true;
        return [$s, 'stopped', ''];
    }
    if ($op === 'click' && $status === 'delivered') {
        $s['events'][$id]['clicked'] = true;
        return [$s, 'clicked', tracking_link($s['events'][$id]['config']['url'])];
    }
    throw new \DomainException('unavailable');
}

// The plugin is the only reader/writer of this one non-autoloaded JSON row.
// Compare the exact stored bytes so concurrent actions cannot clobber one another.
function raw_state(): ?string {
    global $wpdb;
    $raw = $wpdb->get_var($wpdb->prepare("SELECT option_value FROM {$wpdb->options} WHERE option_name = %s",OPTION));
    if ($wpdb->last_error) { throw new \RuntimeException('storage'); }
    return $raw;
}
function decode_state(?string $raw): array {
    if ($raw === null) { return defaults(); }
    $s = json_decode($raw,true,16,JSON_THROW_ON_ERROR);
    if (!is_array($s) || !is_array($s['config'] ?? null) || !is_array($s['events'] ?? null) || !is_int($s['version'] ?? null)) { throw new \RuntimeException('storage'); }
    return $s;
}
function apply_operation(string $op, array $input, ?int $now = null): array {
    global $wpdb;
    $now ??= time();
    for ($attempt=0; $attempt<5; $attempt++) {
        $raw = raw_state(); $s = decode_state($raw);
        [$next,$notice,$url] = transition($s,$op,$input,$now);
        if ($next === $s) { return [$notice,$url]; }
        $json = wp_json_encode($next,JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
        if (!$json) { throw new \RuntimeException('storage'); }
        if ($raw === null) {
            $n = $wpdb->query($wpdb->prepare("INSERT IGNORE INTO {$wpdb->options} (option_name,option_value,autoload) VALUES (%s,%s,'no')",OPTION,$json));
        } else {
            $n = $wpdb->query($wpdb->prepare("UPDATE {$wpdb->options} SET option_value=%s WHERE option_name=%s AND BINARY option_value=BINARY %s",$json,OPTION,$raw));
        }
        if ($n === 1) { return [$notice,$url]; }
        if ($n === false) { throw new \RuntimeException('storage'); }
    }
    throw new \RuntimeException('busy');
}

function handle(): void {
    if (!home_allowed() || !current_user_can(CAP) || ($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') { wp_die('Acesso negado.', '', ['response'=>403]); }
    $post = [];
    foreach (['op','message','link','delay','revision','test_id','scenario','consent'] as $field) {
        if (isset($_POST[$field]) && is_string($_POST[$field])) { $post[$field] = wp_unslash($_POST[$field]); }
    }
    $op = $post['op'] ?? '';
    if (!in_array($op,['save','enqueue','stop','click'],true)) { wp_die('Ação inválida.', '', ['response'=>400]); }
    $bound = $op . (in_array($op,['enqueue','stop','click'],true) ? ':' . ($post['test_id'] ?? '') : '');
    check_admin_referer(ACTION . ':' . $bound);
    try { [$notice,$url] = apply_operation($op,$post); }
    catch (\Throwable $e) {
        $notice = in_array($e->getMessage(),['invalid','stale','limit','missing','unavailable','busy'],true) ? $e->getMessage() : 'storage';
        $url = '';
    }
    nocache_headers();
    wp_safe_redirect($url ?: add_query_arg('lab_notice',$notice,panel_url()),303);
    exit;
}

function open_form(string $op, string $id = ''): void {
    echo '<form method="post" action="'.esc_url(admin_url('admin-post.php')).'">';
    echo '<input type="hidden" name="action" value="'.esc_attr(ACTION).'"><input type="hidden" name="op" value="'.esc_attr($op).'">';
    if ($id !== '') { echo '<input type="hidden" name="test_id" value="'.esc_attr($id).'">'; }
    wp_nonce_field(ACTION . ':' . $op . ($id === '' ? '' : ':' . $id),'_wpnonce',false);
}

// No public endpoints, schedules, provider configuration, or HTTP client.
if (is_admin() || (defined('WP_CLI') && WP_CLI)) { require_once __DIR__.'/panel.php'; }
if (is_admin()) {
    add_action('admin_menu', static function (): void {
        if (home_allowed()) { add_menu_page('SMS da Quiz', 'SMS da Quiz', CAP, PAGE, __NAMESPACE__.'\\render','dashicons-email-alt',58); }
    });
    add_action('admin_post_' . ACTION, __NAMESPACE__.'\\handle');
}