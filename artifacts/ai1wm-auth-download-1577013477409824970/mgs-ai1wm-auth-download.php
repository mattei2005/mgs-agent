<?php
/**
 * Plugin Name: MGS — temporary authenticated All-in-One backup download
 * Description: Admin-only streaming download; does not expose backup directories.
 * Version: 1.0.0
 * Authority: 1576985637008048240; authenticated workflow: 1577013477409824970.
 */
if (!defined('ABSPATH')) { exit; }
// Deployment replaces this literal with the frozen 36-hour expiry.
define('MGS_AI1WM_DOWNLOAD_EXPIRES', 1796189507);

function mgs_ai1wm_download_allowed() {
    return is_user_logged_in() && current_user_can('manage_options')
        && (current_user_can('ai1wm_export_site') || current_user_can('ai1wm_import_site'));
}

function mgs_ai1wm_download_path($archive) {
    if (!defined('AI1WM_BACKUPS_PATH') || !is_string($archive)
        || !preg_match('/\A[A-Za-z0-9_.-]+\.wpress\z/D', $archive)
        || basename($archive) !== $archive) { return false; }
    $base = realpath(AI1WM_BACKUPS_PATH);
    if ($base === false) { return false; }
    $candidate = $base . DIRECTORY_SEPARATOR . $archive;
    $file = realpath($candidate);
    if ($file === false || is_link($candidate) || !is_file($file) || !is_readable($file)
        || dirname($file) !== $base) { return false; }
    return $file;
}

function mgs_ai1wm_download_stream() {
    if (!mgs_ai1wm_download_allowed()) {
        wp_die('Acesso administrativo autenticado necessário.', '', array('response' => 403));
    }
    if (time() >= MGS_AI1WM_DOWNLOAD_EXPIRES) {
        wp_die('Janela de download encerrada.', '', array('response' => 410));
    }
    check_admin_referer('mgs_ai1wm_download');
    $archive = isset($_GET['archive']) && is_string($_GET['archive']) ? wp_unslash($_GET['archive']) : '';
    $file = mgs_ai1wm_download_path($archive);
    if ($file === false) { wp_die('Backup não encontrado.', '', array('response' => 404)); }
    $method = isset($_SERVER['REQUEST_METHOD']) ? $_SERVER['REQUEST_METHOD'] : 'GET';
    if ($method !== 'GET' && $method !== 'HEAD') {
        header('Allow: GET, HEAD');
        wp_die('Método não permitido.', '', array('response' => 405));
    }
    $size = filesize($file);
    $start = 0;
    $end = $size - 1;
    $partial = false;
    if (isset($_SERVER['HTTP_RANGE'])) {
        $range = $_SERVER['HTTP_RANGE'];
        if (!preg_match('/\Abytes=(\d*)-(\d*)\z/D', $range, $matches)
            || ($matches[1] === '' && $matches[2] === '')) {
            header('Content-Range: bytes */' . $size); status_header(416); exit;
        }
        if ($matches[1] === '') {
            $suffix = (int) $matches[2];
            if ($suffix < 1) { header('Content-Range: bytes */' . $size); status_header(416); exit; }
            $start = max(0, $size - $suffix);
        } else {
            $start = (int) $matches[1];
            if ($matches[2] !== '') { $end = min($end, (int) $matches[2]); }
        }
        if ($start >= $size || $end < $start) {
            header('Content-Range: bytes */' . $size); status_header(416); exit;
        }
        $partial = true;
    }
    $handle = fopen($file, 'rb');
    if ($handle === false || fseek($handle, $start) !== 0) {
        if (is_resource($handle)) { fclose($handle); }
        wp_die('Não foi possível ler o backup.', '', array('response' => 500));
    }
    if (function_exists('session_status') && session_status() === PHP_SESSION_ACTIVE) { session_write_close(); }
    @set_time_limit(0);
    @ini_set('zlib.output_compression', '0');
    while (ob_get_level()) { if (!@ob_end_clean()) { break; } }
    nocache_headers();
    header('Cache-Control: private, no-store, no-cache, must-revalidate, max-age=0');
    header('Content-Type: application/octet-stream');
    header('Content-Disposition: attachment; filename="' . $archive . '"');
    header('X-Content-Type-Options: nosniff');
    header('X-Robots-Tag: noindex, nofollow, noarchive');
    header('Accept-Ranges: bytes');
    header('X-Accel-Buffering: no');
    status_header($partial ? 206 : 200);
    if ($partial) { header('Content-Range: bytes ' . $start . '-' . $end . '/' . $size); }
    $remaining = $end - $start + 1;
    header('Content-Length: ' . $remaining);
    if ($method === 'HEAD') { fclose($handle); exit; }
    while ($remaining > 0 && !feof($handle) && !connection_aborted()) {
        $chunk = fread($handle, min(1048576, $remaining));
        if ($chunk === false || $chunk === '') { break; }
        echo $chunk;
        $remaining -= strlen($chunk);
        flush();
    }
    fclose($handle);
    exit;
}
add_action('admin_post_mgs_ai1wm_download', 'mgs_ai1wm_download_stream');
add_action('admin_post_nopriv_mgs_ai1wm_download', function () {
    wp_die('Acesso administrativo autenticado necessário.', '', array('response' => 403));
});

add_action('admin_footer', function () {
    if (!isset($_GET['page']) || $_GET['page'] !== 'ai1wm_backups' || !mgs_ai1wm_download_allowed()) { return; }
    $config = array(
        'url' => admin_url('admin-post.php'),
        'nonce' => wp_create_nonce('mgs_ai1wm_download'),
        'expires' => MGS_AI1WM_DOWNLOAD_EXPIRES,
    );
    ?>
    <script id="mgs-ai1wm-auth-download-js">
    (function (config) {
        document.addEventListener('click', function (event) {
            var link = event.target.closest && event.target.closest('#ai1wm-backups-list a[download]');
            if (!link || !/^[A-Za-z0-9_.-]+\.wpress$/.test(link.getAttribute('download') || '')) { return; }
            event.preventDefault();
            event.stopImmediatePropagation();
            if (Date.now() >= config.expires * 1000) {
                alert('Janela de download encerrada.');
                return;
            }
            var url = new URL(config.url);
            url.searchParams.set('action', 'mgs_ai1wm_download');
            url.searchParams.set('archive', link.getAttribute('download'));
            url.searchParams.set('_wpnonce', config.nonce);
            window.location.assign(url.toString());
        }, true);
    })(<?php echo wp_json_encode($config, JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT); ?>);
    </script>
    <?php
});
