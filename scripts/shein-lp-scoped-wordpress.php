<?php
// WP-CLI-only body. The worker prepends $mgs_request using a JSON literal.
if (!defined('WP_CLI') || !WP_CLI || !is_array($mgs_request)) { throw new RuntimeException('cli_only'); }
function mgs_clone_stop($code) { WP_CLI::error($code); }
function mgs_clone_flush($key) {
    wp_cache_delete($key, 'options'); wp_cache_delete('alloptions', 'options'); wp_cache_delete('notoptions', 'options');
}
$req = $mgs_request;
$overrides = [];
if (array_key_exists('copy', $req)) {
    $overrides = $req['copy'];
    if (!is_array($overrides) || count($overrides) !== 2 || !isset($overrides['title'], $overrides['question']) || !preg_match('/^sh[123]-[1-9][0-9]{0,2}-g[0-9]{3,6}$/D', $req['destination'])) { mgs_clone_stop('invalid_copy_scope'); }
    foreach ($overrides as $line) {
        if (!is_string($line) || $line === '' || strlen($line) > 600 || preg_match('/[\p{C}\p{Zl}\p{Zp}<>]|&(?:#\w+|[a-z][a-z0-9]+);|https?:\/\//iu', $line) !== 0 || sanitize_text_field($line) !== $line) { mgs_clone_stop('invalid_copy_text'); }
    }
}
function mgs_clone_copy_body($html, $model, $expected) {
    $patterns = [
        ['title', '~(<title>)([^<]*)(</title>)~'],
        ['question', '~(<meta name="description" content=")([^"]*)(">)~'],
        ['title', '~(<h1 id="mgs-dq-title">)([^<]*)(</h1>)~'],
    ];
    if ((string)$model !== '3') { $patterns[] = ['question', '~(<p class="mgs-dq-question">)([^<]*)(</p>)~']; }
    foreach ($patterns as [$key, $pattern]) {
        if (preg_match_all($pattern, $html, $matches) !== 1 || ($expected !== [] && html_entity_decode($matches[2][0], ENT_QUOTES | ENT_HTML5, 'UTF-8') !== $expected[$key])) {
            throw new RuntimeException('copy_rendered_fields_mismatch');
        }
        $html = preg_replace($pattern, '$1$3', $html);
    }
    return trim(preg_replace('~<!-- MGS Direct Quiz static;[^>]+ -->~', '', str_replace("\r\n", "\n", $html), 1));
}
if (get_option('home') !== 'https://' . $req['host'] || is_multisite()) { mgs_clone_stop('wordpress_identity_conflict'); }
$key = 'mgs_direct_quiz_landings';
global $wpdb;
$query = $wpdb->prepare("SELECT option_value FROM {$wpdb->options} WHERE option_name=%s", $key);
$raw = $wpdb->get_var($query);
$items = is_string($raw) ? maybe_unserialize($raw) : null;
if (!is_array($items) || array_values($items) !== $items) { mgs_clone_stop('quiz_option_invalid'); }
$source = null; $destination = null;
foreach ($items as $row) {
    if (!is_array($row)) { mgs_clone_stop('quiz_record_invalid'); }
    if (($row['country'] ?? '') !== $req['country']) { continue; }
    $slug = $row['slug'] ?? '';
    if ($slug === $req['source']) { if ($source !== null) { mgs_clone_stop('duplicate_source'); } $source = $row; }
    if ($slug === $req['destination']) { if ($destination !== null) { mgs_clone_stop('duplicate_destination'); } $destination = $row; }
}
$path = ABSPATH . 'quiz/' . $req['country'] . '/';
$source_dir = $path . $req['source']; $target_dir = $path . $req['destination'];
$source_path = $source_dir . '/index.html'; $target_path = $target_dir . '/index.html';
if (!is_array($source) || empty($source['active']) || !is_file($source_path) || is_link($source_path) || realpath($source_dir) !== rtrim($source_dir, '/') || strpos((string)file_get_contents($source_path, false, null, 0, 512), 'MGS Direct Quiz static') === false) { mgs_clone_stop('source_not_active_static_quiz'); }
if (($source['layout_template'] ?? '') !== 'lp' . $req['model'] || strtoupper((string)($source['manager_code'] ?? '')) !== strtoupper($req['manager'])) { mgs_clone_stop('source_model_or_manager_mismatch'); }
$source_hash = hash_file('sha256', $source_path);
$source_config = hash('sha256', serialize($source));
if ($destination !== null) {
    if (($destination['mgs_clone_request'] ?? '') !== $req['request_id'] || empty($destination['active']) || !is_file($target_path) || is_link($target_path) || realpath($target_dir) !== $target_dir) { mgs_clone_stop('destination_owned_by_another_operation'); }
    foreach ($source as $k => $v) {
        if (in_array($k, ['id','slug','name','created_at','updated_at','mgs_clone_request','mgs_clone_source_id'], true)) { continue; }
        if (!array_key_exists($k, $destination) || $destination[$k] !== ($overrides[$k] ?? $v)) { mgs_clone_stop('existing_clone_needs_reconciliation'); }
    }
    if ($overrides !== []) {
        if (($destination['title'] ?? null) !== $overrides['title'] || ($destination['question'] ?? null) !== $overrides['question'] ||
            mgs_clone_copy_body((string)file_get_contents($source_path), $req['model'], []) !== mgs_clone_copy_body((string)file_get_contents($target_path), $req['model'], $overrides)) { mgs_clone_stop('existing_clone_copy_needs_reconciliation'); }
    }
    echo wp_json_encode(['state'=>'already_published','source_sha256'=>$source_hash,'destination_sha256'=>hash_file('sha256',$target_path),'id'=>$destination['id']]);
    return;
}
if (file_exists($target_dir) || is_link($target_dir)) { mgs_clone_stop('destination_filesystem_exists'); }
if (!$req['apply'] && $overrides === []) {
    echo wp_json_encode(['state'=>'ready','source_sha256'=>$source_hash,'source_config_sha256'=>$source_config,'rows'=>count($items)]);
    return;
}
$plugin = WP_PLUGIN_DIR . '/mgs-direct-quiz/mgs-direct-quiz.php';
if (class_exists('MGS_Direct_Quiz', false)) { mgs_clone_stop('expected_plugin_skip_not_applied'); }
require $plugin;
if (!defined('MGS_DQ_VERSION') || MGS_DQ_VERSION !== $req['version']) { mgs_clone_stop('plugin_version_mismatch'); }
$copy = $source;
$copy['id'] = wp_generate_uuid4();
$copy['slug'] = $req['destination'];
$copy['name'] = trim((string)($source['name'] ?? 'SHEIN')) . ' — ' . $req['destination'];
$copy['created_at'] = $copy['updated_at'] = current_time('mysql', true);
$copy['mgs_clone_request'] = $req['request_id'];
$copy['mgs_clone_source_id'] = (string)$source['id'];
foreach ($overrides as $field => $value) { $copy[$field] = $value; }
$preview = null;
if ($overrides !== []) {
    $render = new ReflectionMethod(MGS_Direct_Quiz::class, 'render_static_html');
    $preview = $render->invoke(null, $copy);
    if (!is_string($preview) || mgs_clone_copy_body((string)file_get_contents($source_path), $req['model'], []) !== mgs_clone_copy_body($preview, $req['model'], $overrides)) { mgs_clone_stop('variant_preview_parity_failed'); }
}
if (!$req['apply']) {
    echo wp_json_encode(['state'=>'ready','source_sha256'=>$source_hash,'source_config_sha256'=>$source_config,'rows'=>count($items),'copy_preview_verified'=>true]);
    return;
}
if (MGS_Direct_Quiz::static_index_path($copy) !== $target_path) { mgs_clone_stop('native_route_rejected'); }
if (!mkdir($target_dir, 0755)) { mgs_clone_stop('exclusive_destination_reservation_failed'); }
$new = serialize(array_merge($items, [$copy]));
try {
    $out = MGS_Direct_Quiz::publish_static_item($copy);
    if (is_wp_error($out) || !is_file($target_path) || is_link($target_path) || realpath($target_dir) !== $target_dir) { throw new RuntimeException('native_publish_failed'); }
    if ($preview !== null && file_get_contents($target_path) !== $preview) { throw new RuntimeException('copy_static_readback_mismatch'); }
    if (!hash_equals($source_hash, hash_file('sha256', $source_path))) { throw new RuntimeException('source_changed_during_publish'); }
    $affected = $wpdb->query($wpdb->prepare("UPDATE {$wpdb->options} SET option_value=%s WHERE option_name=%s AND BINARY option_value=BINARY %s", $new, $key, $raw));
    if ($affected !== 1) { throw new RuntimeException('option_concurrent_change'); }
} catch (Throwable $e) {
    // Reverse only the exclusively reserved, newly generated destination. No deletion or source write.
    $archive = $path . '.' . $req['destination'] . '.mgs-clone-hold-' . $req['request_id'];
    if (file_exists($archive) || !rename($target_dir, $archive)) { mgs_clone_stop('partial_destination_rollback_required'); }
    mgs_clone_stop($e->getMessage());
}
mgs_clone_flush($key);
if ($wpdb->get_var($query) !== $new || !hash_equals($source_hash, hash_file('sha256', $source_path))) { mgs_clone_stop('commit_needs_readback_no_replay'); }
echo wp_json_encode(['state'=>'published','source_sha256'=>$source_hash,'destination_sha256'=>hash_file('sha256',$target_path),'id'=>$copy['id'],'rows_before'=>count($items),'rows_after'=>count($items)+1]);
