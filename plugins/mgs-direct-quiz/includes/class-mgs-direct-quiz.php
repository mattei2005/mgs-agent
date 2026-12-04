<?php
if ( ! defined( 'ABSPATH' ) ) {
    exit;
}

final class MGS_Direct_Quiz {
    const OPTION = 'mgs_direct_quiz_landings';
    const STATIC_VERSION_OPTION = 'mgs_direct_quiz_static_version';
    const STATIC_MARKER = 'MGS Direct Quiz static';

    public static function boot() {
        add_action( 'init', array( __CLASS__, 'register_rewrite' ) );
        add_action( 'init', array( __CLASS__, 'maybe_sync_static_pages' ), 20 );
        add_filter( 'query_vars', array( __CLASS__, 'query_vars' ) );
        add_action( 'template_redirect', array( __CLASS__, 'maybe_render' ), 0 );
        add_action( 'admin_menu', array( __CLASS__, 'admin_menu' ) );
        add_action( 'admin_enqueue_scripts', array( __CLASS__, 'admin_assets' ) );
        add_action( 'admin_post_mgs_dq_save', array( __CLASS__, 'handle_save' ) );
        add_action( 'admin_post_mgs_dq_duplicate', array( __CLASS__, 'handle_duplicate' ) );
    }

    public static function activate() {
        self::register_rewrite();
        $result = self::sync_static_pages();
        if ( is_wp_error( $result ) ) {
            wp_die( esc_html( $result->get_error_message() ) );
        }
        flush_rewrite_rules();
    }

    public static function deactivate() {
        $result = self::unpublish_all_static();
        if ( is_wp_error( $result ) ) {
            wp_die( esc_html( $result->get_error_message() ) );
        }
        update_option( self::STATIC_VERSION_OPTION, '', false );
        flush_rewrite_rules();
    }

    public static function register_rewrite() {
        add_rewrite_rule(
            '^quiz/([a-z]{2})/(sh[123]-g[0-9]{3,})/?$',
            'index.php?mgs_dq_country=$matches[1]&mgs_dq_slug=$matches[2]',
            'top'
        );
    }

    public static function query_vars( $vars ) {
        $vars[] = 'mgs_dq_country';
        $vars[] = 'mgs_dq_slug';
        return $vars;
    }

    public static function items() {
        $items = get_option( self::OPTION, array() );
        return is_array( $items ) ? array_values( array_filter( $items, 'is_array' ) ) : array();
    }

    public static function save_items( $items ) {
        return update_option( self::OPTION, array_values( $items ), false );
    }

    private static function static_route( $item ) {
        $country = strtolower( sanitize_key( (string) ( $item['country'] ?? '' ) ) );
        $slug    = sanitize_title( (string) ( $item['slug'] ?? '' ) );
        // MGS audited clone metadata. Native administrative write capability is unchanged.
        $mgs_variant = isset( $item['mgs_clone_source_id'], $item['mgs_clone_request'] )
            && (string) $item['mgs_clone_source_id'] !== ''
            && preg_match( '/^[0-9a-f]{24}$/D', (string) $item['mgs_clone_request'] )
            && preg_match( '/^sh[123]-[1-9][0-9]{0,2}-g[0-9]{3,6}$/D', $slug );
        if ( ! preg_match( '/^[a-z]{2}$/', $country ) || ( ! $mgs_variant && ! preg_match( '/^sh[123]-g[0-9]{3,}$/', $slug ) ) ) {
            return new WP_Error( 'mgs_dq_static_route', 'Rota estática inválida.' );
        }
        return array(
            'country' => $country,
            'slug'    => $slug,
            'dir'     => trailingslashit( ABSPATH ) . 'quiz/' . $country . '/' . $slug,
        );
    }

    public static function static_index_path( $item ) {
        $route = self::static_route( $item );
        return is_wp_error( $route ) ? $route : trailingslashit( $route['dir'] ) . 'index.html';
    }

    private static function render_static_html( $item ) {
        $mgs_dq_item          = $item;
        $mgs_dq_static_render = true;
        ob_start();
        include MGS_DQ_PATH . 'templates/landing.php';
        $html = (string) ob_get_clean();
        if ( false === stripos( $html, '<!doctype html>' ) ) {
            return new WP_Error( 'mgs_dq_static_render', 'O template não gerou um documento HTML completo.' );
        }
        $config_hash = hash( 'sha256', wp_json_encode( $item, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES ) );
        $marker      = '<!-- ' . self::STATIC_MARKER . '; plugin=' . MGS_DQ_VERSION . '; config_sha256=' . $config_hash . ' -->';
        return preg_replace( '/(<\!doctype html>)/i', '$1' . "\n" . $marker, $html, 1 );
    }

    public static function publish_static_item( $item ) {
        if ( empty( $item['active'] ) ) {
            return new WP_Error( 'mgs_dq_static_inactive', 'Uma landing inativa não pode ser publicada.' );
        }
        $index = self::static_index_path( $item );
        if ( is_wp_error( $index ) ) {
            return $index;
        }
        $html = self::render_static_html( $item );
        if ( is_wp_error( $html ) ) {
            return $html;
        }
        $dir = dirname( $index );
        if ( ! is_dir( $dir ) && ! wp_mkdir_p( $dir ) ) {
            return new WP_Error( 'mgs_dq_static_mkdir', 'Não foi possível criar o diretório da landing estática.' );
        }
        if ( ! is_writable( $dir ) ) {
            return new WP_Error( 'mgs_dq_static_permissions', 'O diretório da landing estática não permite escrita.' );
        }
        $temp    = trailingslashit( $dir ) . '.index-' . wp_generate_uuid4() . '.tmp';
        $written = file_put_contents( $temp, $html, LOCK_EX ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_system_operations_file_put_contents
        if ( false === $written || $written !== strlen( $html ) ) {
            return new WP_Error( 'mgs_dq_static_write', 'Não foi possível gravar o HTML estático completo.' );
        }
        chmod( $temp, 0644 ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_system_operations_chmod
        if ( ! rename( $temp, $index ) ) { // phpcs:ignore WordPress.WP.AlternativeFunctions.rename_rename
            return new WP_Error( 'mgs_dq_static_publish', 'Não foi possível publicar o HTML estático de forma atômica.' );
        }
        clearstatcache( true, $index );
        $readback = file_get_contents( $index ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_get_contents_file_get_contents
        if ( $readback !== $html || false === strpos( $readback, self::STATIC_MARKER ) ) {
            return new WP_Error( 'mgs_dq_static_readback', 'O readback do HTML estático não corresponde ao conteúdo gerado.' );
        }
        return array(
            'path'   => $index,
            'bytes'  => strlen( $html ),
            'sha256' => hash( 'sha256', $html ),
        );
    }

    public static function unpublish_static_item( $item ) {
        $route = self::static_route( $item );
        if ( is_wp_error( $route ) ) {
            return $route;
        }
        $dir   = $route['dir'];
        $index = trailingslashit( $dir ) . 'index.html';
        if ( ! is_dir( $dir ) ) {
            return true;
        }
        if ( ! is_file( $index ) ) {
            return new WP_Error( 'mgs_dq_static_foreign_dir', 'A rota física existe, mas não contém o index.html gerado pelo plugin.' );
        }
        $head = file_get_contents( $index, false, null, 0, 512 ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_get_contents_file_get_contents
        if ( false === $head || false === strpos( $head, self::STATIC_MARKER ) ) {
            return new WP_Error( 'mgs_dq_static_foreign_index', 'A rota física contém um index.html que não pertence ao plugin.' );
        }
        $disabled = dirname( $dir ) . '/.' . basename( $dir ) . '.mgs-disabled-' . gmdate( 'YmdHis' ) . '-' . substr( wp_generate_uuid4(), 0, 8 );
        if ( ! rename( $dir, $disabled ) ) { // phpcs:ignore WordPress.WP.AlternativeFunctions.rename_rename
            return new WP_Error( 'mgs_dq_static_unpublish', 'Não foi possível retirar a landing estática da rota pública.' );
        }
        return array( 'archived_path' => $disabled );
    }

    public static function sync_static_pages() {
        $published = array();
        foreach ( self::items() as $item ) {
            if ( empty( $item['active'] ) ) {
                continue;
            }
            $result = self::publish_static_item( $item );
            if ( is_wp_error( $result ) ) {
                return $result;
            }
            $published[] = $result;
        }
        update_option( self::STATIC_VERSION_OPTION, MGS_DQ_VERSION, false );
        return $published;
    }

    public static function maybe_sync_static_pages() {
        if ( get_option( self::STATIC_VERSION_OPTION, '' ) === MGS_DQ_VERSION ) {
            return;
        }
        self::sync_static_pages();
    }

    public static function unpublish_all_static() {
        $archived = array();
        foreach ( self::items() as $item ) {
            if ( empty( $item['active'] ) ) {
                continue;
            }
            $result = self::unpublish_static_item( $item );
            if ( is_wp_error( $result ) ) {
                return $result;
            }
            $archived[] = $result;
        }
        return $archived;
    }

    public static function sync_static_transition( $before, $after ) {
        $before_active = is_array( $before ) && ! empty( $before['active'] );
        $after_active  = is_array( $after ) && ! empty( $after['active'] );

        if ( $before_active && $after_active ) {
            $before_path = self::static_index_path( $before );
            $after_path  = self::static_index_path( $after );
            if ( is_wp_error( $before_path ) ) {
                return $before_path;
            }
            if ( is_wp_error( $after_path ) ) {
                return $after_path;
            }
            if ( $before_path !== $after_path ) {
                return new WP_Error( 'mgs_dq_static_route_change', 'Desative a landing antes de trocar gestor, país, modelo ou slug.' );
            }
            return self::publish_static_item( $after );
        }
        if ( $before_active && ! $after_active ) {
            return self::unpublish_static_item( $before );
        }
        if ( ! $before_active && $after_active ) {
            return self::publish_static_item( $after );
        }
        return true;
    }

    public static function find_by_id( $id ) {
        foreach ( self::items() as $item ) {
            if ( isset( $item['id'] ) && hash_equals( (string) $item['id'], (string) $id ) ) {
                return $item;
            }
        }
        return null;
    }

    public static function find_by_route( $country, $slug ) {
        foreach ( self::items() as $item ) {
            if ( empty( $item['active'] ) ) {
                continue;
            }
            if ( strtolower( (string) ( $item['country'] ?? '' ) ) === strtolower( $country )
                && (string) ( $item['slug'] ?? '' ) === $slug ) {
                return $item;
            }
        }
        return null;
    }

    public static function maybe_render() {
        $country = sanitize_key( (string) get_query_var( 'mgs_dq_country' ) );
        $slug    = sanitize_title( (string) get_query_var( 'mgs_dq_slug' ) );
        if ( ! $country || ! $slug ) {
            return;
        }

        $item = self::find_by_route( $country, $slug );
        if ( ! $item ) {
            global $wp_query;
            if ( is_object( $wp_query ) && method_exists( $wp_query, 'set_404' ) ) {
                $wp_query->set_404();
            }
            status_header( 404 );
            nocache_headers();
            $template = get_404_template();
            if ( $template ) {
                include $template;
            }
            exit;
        }

        status_header( 200 );
        if ( ! empty( $item['noindex'] ) && ! headers_sent() ) {
            header( 'X-Robots-Tag: noindex, nofollow', true );
        }
        $mgs_dq_item = $item;
        include MGS_DQ_PATH . 'templates/landing.php';
        exit;
    }

    public static function merge_query_params( $base ) {
        $base = esc_url_raw( $base );
        if ( ! $base ) {
            return '';
        }

        $existing = array();
        $parts    = wp_parse_url( $base );
        if ( ! empty( $parts['query'] ) ) {
            parse_str( $parts['query'], $existing );
        }

        $excluded = array( 'page_id', 'p', 'mgs_dq_country', 'mgs_dq_slug' );
        $add      = array();
        foreach ( $_GET as $key => $value ) {
            $key = sanitize_key( wp_unslash( $key ) );
            if ( ! $key || in_array( $key, $excluded, true ) || array_key_exists( $key, $existing ) || is_array( $value ) ) {
                continue;
            }
            $add[ $key ] = sanitize_text_field( wp_unslash( $value ) );
        }
        return $add ? add_query_arg( $add, $base ) : $base;
    }

    public static function admin_menu() {
        add_menu_page(
            'Landing Pages SHEIN',
            'Landing SHEIN',
            'manage_options',
            'mgs-direct-quiz',
            array( __CLASS__, 'render_list' ),
            'dashicons-store',
            31
        );
        add_submenu_page(
            'mgs-direct-quiz',
            'Landing Pages SHEIN',
            'Todas as landings',
            'manage_options',
            'mgs-direct-quiz',
            array( __CLASS__, 'render_list' )
        );
        add_submenu_page(
            'mgs-direct-quiz',
            'Nova landing SHEIN',
            'Nova landing',
            'manage_options',
            'mgs-direct-quiz-edit',
            array( __CLASS__, 'render_edit' )
        );
    }

    public static function admin_assets() {
        $page = sanitize_key( wp_unslash( $_GET['page'] ?? '' ) );
        if ( ! in_array( $page, array( 'mgs-direct-quiz', 'mgs-direct-quiz-edit' ), true ) ) {
            return;
        }
        wp_enqueue_media();
        wp_enqueue_style( 'mgs-dq-admin', MGS_DQ_URL . 'assets/admin.css', array(), MGS_DQ_VERSION );
        wp_enqueue_script( 'mgs-dq-admin', MGS_DQ_URL . 'assets/admin.js', array(), MGS_DQ_VERSION, true );
    }

    private static function admin_fail( $id, $code ) {
        $url = admin_url( 'admin.php?page=mgs-direct-quiz-edit' );
        if ( $id ) {
            $url = add_query_arg( 'id', rawurlencode( $id ), $url );
        }
        wp_safe_redirect( add_query_arg( 'error', rawurlencode( $code ), $url ) );
        exit;
    }

    private static function https_url( $value, $required = false ) {
        $url = esc_url_raw( trim( (string) $value ) );
        if ( ! $url ) {
            return $required ? false : '';
        }
        $parts = wp_parse_url( $url );
        return ( is_array( $parts ) && 'https' === strtolower( (string) ( $parts['scheme'] ?? '' ) ) && ! empty( $parts['host'] ) ) ? $url : false;
    }

    public static function handle_save() {
        if ( ! current_user_can( 'manage_options' ) ) {
            wp_die( 'Sem permissão.' );
        }
        check_admin_referer( 'mgs_dq_save' );

        $id      = sanitize_text_field( wp_unslash( $_POST['id'] ?? '' ) );
        $country = strtolower( sanitize_key( wp_unslash( $_POST['country'] ?? '' ) ) );
        $manager = strtoupper( sanitize_text_field( wp_unslash( $_POST['manager_code'] ?? '' ) ) );
        $slug    = sanitize_title( wp_unslash( $_POST['slug'] ?? '' ) );
        $layout  = sanitize_key( wp_unslash( $_POST['layout_template'] ?? 'lp1' ) );
        $language = sanitize_key( wp_unslash( $_POST['language'] ?? 'en' ) );

        if ( ! preg_match( '/^[a-z]{2}$/', $country ) ) {
            self::admin_fail( $id, 'country' );
        }
        if ( ! preg_match( '/^G[0-9]{3,}$/', $manager ) ) {
            self::admin_fail( $id, 'manager' );
        }
        if ( ! in_array( $layout, array( 'lp1', 'lp2', 'lp3' ), true ) ) {
            self::admin_fail( $id, 'layout' );
        }
        if ( ! in_array( $language, array( 'en', 'es' ), true ) ) {
            self::admin_fail( $id, 'language' );
        }
        $expected_slug = 'sh' . substr( $layout, 2 ) . '-' . strtolower( $manager );
        if ( ! preg_match( '/^sh[123]-g[0-9]{3,}$/', $slug ) || $expected_slug !== $slug ) {
            self::admin_fail( $id, 'slug' );
        }

        $destination_a = self::https_url( wp_unslash( $_POST['destination_a_url'] ?? '' ), true );
        $destination_b = self::https_url( wp_unslash( $_POST['destination_b_url'] ?? '' ) );
        $logo          = self::https_url( wp_unslash( $_POST['logo_url'] ?? '' ) );
        $privacy      = self::https_url( wp_unslash( $_POST['privacy_url'] ?? '' ) );
        $terms         = self::https_url( wp_unslash( $_POST['terms_url'] ?? '' ) );
        $disclaimer    = self::https_url( wp_unslash( $_POST['disclaimer_url'] ?? '' ) );
        if ( false === $destination_a || false === $destination_b || false === $logo || false === $privacy || false === $terms || false === $disclaimer ) {
            self::admin_fail( $id, 'url' );
        }
        if ( ! $destination_b ) {
            $destination_b = $destination_a;
        }

        $categories = array();
        for ( $category_index = 1; $category_index <= 6; $category_index++ ) {
            $category_image = self::https_url( wp_unslash( $_POST[ 'category_' . $category_index . '_image_url' ] ?? '' ) );
            if ( false === $category_image ) {
                self::admin_fail( $id, 'url' );
            }
            $categories[] = array(
                'text'      => sanitize_text_field( wp_unslash( $_POST[ 'category_' . $category_index . '_text' ] ?? '' ) ),
                'image_url' => $category_image,
            );
        }

        $items    = self::items();
        $existing = null;
        $index    = null;
        foreach ( $items as $i => $item ) {
            if ( (string) ( $item['id'] ?? '' ) === $id ) {
                $existing = $item;
                $index    = $i;
                continue;
            }
            if ( strtolower( (string) ( $item['country'] ?? '' ) ) === $country && (string) ( $item['slug'] ?? '' ) === $slug ) {
                self::admin_fail( $id, 'duplicate' );
            }
        }

        if ( ! $id ) {
            $id = wp_generate_uuid4();
        }
        $now  = current_time( 'mysql', true );
        $data = array(
            'id'                => $id,
            'name'              => sanitize_text_field( wp_unslash( $_POST['name'] ?? '' ) ),
            'country'           => $country,
            'language'          => $language,
            'manager_code'      => $manager,
            'slug'              => $slug,
            'layout_template'   => $layout,
            'logo_url'          => $logo,
            'title'             => sanitize_text_field( wp_unslash( $_POST['title'] ?? '' ) ),
            'question'          => sanitize_text_field( wp_unslash( $_POST['question'] ?? '' ) ),
            'option_a_text'     => sanitize_text_field( wp_unslash( $_POST['option_a_text'] ?? '' ) ),
            'option_a_icon'     => sanitize_text_field( wp_unslash( $_POST['option_a_icon'] ?? '' ) ),
            'option_b_text'     => sanitize_text_field( wp_unslash( $_POST['option_b_text'] ?? '' ) ),
            'option_b_icon'     => sanitize_text_field( wp_unslash( $_POST['option_b_icon'] ?? '' ) ),
            'urgency_text'       => sanitize_text_field( wp_unslash( $_POST['urgency_text'] ?? '' ) ),
            'eyebrow_text'       => sanitize_text_field( wp_unslash( $_POST['eyebrow_text'] ?? '' ) ),
            'cta_text'           => sanitize_text_field( wp_unslash( $_POST['cta_text'] ?? '' ) ),
            'micro_text'         => sanitize_text_field( wp_unslash( $_POST['micro_text'] ?? '' ) ),
            'disclaimer_text'    => sanitize_textarea_field( wp_unslash( $_POST['disclaimer_text'] ?? '' ) ),
            'categories'         => $categories,
            'destination_a_url' => $destination_a,
            'destination_b_url' => $destination_b,
            'privacy_url'       => $privacy,
            'terms_url'         => $terms,
            'disclaimer_url'    => $disclaimer,
            'noindex'           => empty( $_POST['noindex'] ) ? 0 : 1,
            'active'            => empty( $_POST['active'] ) ? 0 : 1,
            'created_at'        => $existing['created_at'] ?? $now,
            'updated_at'        => $now,
        );

        if ( $existing && ! empty( $existing['active'] ) && ! empty( $data['active'] ) ) {
            $old_path = self::static_index_path( $existing );
            $new_path = self::static_index_path( $data );
            if ( is_wp_error( $old_path ) || is_wp_error( $new_path ) || $old_path !== $new_path ) {
                self::admin_fail( $id, 'deactivate_first' );
            }
        }

        $before_items = $items;
        if ( null === $index ) {
            $items[] = $data;
        } else {
            $items[ $index ] = $data;
        }
        if ( ! self::save_items( $items ) ) {
            self::admin_fail( $id, 'database' );
        }
        $static_result = self::sync_static_transition( $existing, $data );
        if ( is_wp_error( $static_result ) ) {
            self::save_items( $before_items );
            if ( $existing && ! empty( $existing['active'] ) ) {
                self::publish_static_item( $existing );
            }
            self::admin_fail( $id, 'static' );
        }
        update_option( self::STATIC_VERSION_OPTION, MGS_DQ_VERSION, false );
        wp_safe_redirect( add_query_arg( array( 'page' => 'mgs-direct-quiz-edit', 'id' => rawurlencode( $id ), 'saved' => 1 ), admin_url( 'admin.php' ) ) );
        exit;
    }

    public static function handle_duplicate() {
        if ( ! current_user_can( 'manage_options' ) ) {
            wp_die( 'Sem permissão.' );
        }
        $id = sanitize_text_field( wp_unslash( $_GET['id'] ?? '' ) );
        check_admin_referer( 'mgs_dq_duplicate_' . $id );
        $source = self::find_by_id( $id );
        if ( ! $source ) {
            wp_die( 'Landing não encontrada.' );
        }

        $copy                 = $source;
        $copy['id']           = wp_generate_uuid4();
        $copy['name']         = trim( (string) ( $source['name'] ?? '' ) ) . ' — cópia';
        $copy['manager_code'] = '';
        $copy['slug']         = '';
        $copy['active']       = 0;
        $copy['created_at']   = current_time( 'mysql', true );
        $copy['updated_at']   = $copy['created_at'];
        $items                = self::items();
        $items[]              = $copy;
        self::save_items( $items );

        wp_safe_redirect( add_query_arg( array( 'page' => 'mgs-direct-quiz-edit', 'id' => rawurlencode( $copy['id'] ), 'duplicated' => 1 ), admin_url( 'admin.php' ) ) );
        exit;
    }

    private static function field( $item, $key, $default = '' ) {
        return isset( $item[ $key ] ) ? $item[ $key ] : $default;
    }

    public static function render_list() {
        if ( ! current_user_can( 'manage_options' ) ) {
            return;
        }
        $items        = self::items();
        $active_count = count( array_filter( $items, static function ( $item ) { return ! empty( $item['active'] ); } ) );
        $models       = array_unique( array_filter( array_map( static function ( $item ) { return $item['layout_template'] ?? ''; }, $items ) ) );
        ?>
        <div class="wrap mgs-dq-admin">
          <section class="mgs-dq-hero">
            <div class="mgs-dq-hero-icon"><span class="dashicons dashicons-store"></span></div>
            <div class="mgs-dq-hero-copy">
              <span class="mgs-dq-eyebrow">Tráfego direto</span>
              <h1>Landing Pages SHEIN</h1>
              <p>Crie e duplique páginas por gestor. Sem lead, SMS ou configuração de campanhas.</p>
            </div>
            <a class="mgs-dq-button mgs-dq-button-primary" href="<?php echo esc_url( admin_url( 'admin.php?page=mgs-direct-quiz-edit' ) ); ?>"><span class="dashicons dashicons-plus-alt2"></span> Nova landing</a>
          </section>

          <section class="mgs-dq-stats" aria-label="Resumo das landings">
            <article class="mgs-dq-stat"><span class="mgs-dq-stat-icon mgs-dq-stat-icon-purple"><span class="dashicons dashicons-admin-page"></span></span><div><strong><?php echo esc_html( count( $items ) ); ?></strong><span>Total de landings</span></div></article>
            <article class="mgs-dq-stat"><span class="mgs-dq-stat-icon mgs-dq-stat-icon-green"><span class="dashicons dashicons-yes-alt"></span></span><div><strong><?php echo esc_html( $active_count ); ?></strong><span>Landings ativas</span></div></article>
            <article class="mgs-dq-stat"><span class="mgs-dq-stat-icon mgs-dq-stat-icon-blue"><span class="dashicons dashicons-layout"></span></span><div><strong><?php echo esc_html( count( $models ) ); ?></strong><span>Modelos em uso</span></div></article>
          </section>

          <section class="mgs-dq-panel">
            <header class="mgs-dq-panel-header">
              <div><h2>Suas landings</h2><p>Gerencie o visual, os destinos e a publicação de cada gestor.</p></div>
            </header>
            <?php if ( ! $items ) : ?>
              <div class="mgs-dq-empty"><span class="dashicons dashicons-admin-page"></span><h3>Nenhuma landing criada</h3><p>Comece com uma landing e depois duplique para os outros gestores.</p><a class="mgs-dq-button mgs-dq-button-primary" href="<?php echo esc_url( admin_url( 'admin.php?page=mgs-direct-quiz-edit' ) ); ?>">Criar primeira landing</a></div>
            <?php else : ?>
              <div class="mgs-dq-table-wrap">
                <table class="mgs-dq-table">
                  <thead><tr><th>Landing</th><th>Gestor</th><th>Modelo</th><th>Status</th><th class="mgs-dq-actions-col">Ações</th></tr></thead>
                  <tbody>
                  <?php foreach ( $items as $item ) :
                      $id      = (string) ( $item['id'] ?? '' );
                      $url     = ( ! empty( $item['country'] ) && ! empty( $item['slug'] ) ) ? home_url( '/quiz/' . $item['country'] . '/' . $item['slug'] . '/' ) : '';
                      $dup     = wp_nonce_url( admin_url( 'admin-post.php?action=mgs_dq_duplicate&id=' . rawurlencode( $id ) ), 'mgs_dq_duplicate_' . $id );
                      $active  = ! empty( $item['active'] );
                      $manager = self::field( $item, 'manager_code', '' );
                      $model = 'V' . substr( self::field( $item, 'layout_template', 'lp1' ), 2 );
                  ?>
                    <tr>
                      <td>
                        <div class="mgs-dq-landing-cell"><span class="mgs-dq-landing-icon"><span class="dashicons dashicons-admin-page"></span></span><div><strong><?php echo esc_html( self::field( $item, 'name', 'Sem nome' ) ); ?></strong><?php if ( $url ) : ?><a href="<?php echo esc_url( $url ); ?>" target="_blank" rel="noopener"><span><?php echo esc_html( wp_parse_url( $url, PHP_URL_PATH ) ); ?></span><span class="dashicons dashicons-external"></span></a><?php else : ?><span class="mgs-dq-muted">URL pendente</span><?php endif; ?></div></div>
                      </td>
                      <td><span class="mgs-dq-badge mgs-dq-badge-manager"><?php echo esc_html( $manager ?: 'Pendente' ); ?></span></td>
                      <td><span class="mgs-dq-badge mgs-dq-badge-model"><?php echo esc_html( $model ); ?></span></td>
                      <td><span class="mgs-dq-badge <?php echo $active ? 'mgs-dq-badge-active' : 'mgs-dq-badge-inactive'; ?>"><span class="mgs-dq-status-dot"></span><?php echo $active ? 'Ativa' : 'Inativa'; ?></span></td>
                      <td>
                        <div class="mgs-dq-actions">
                          <?php if ( $url && $active ) : ?><a class="mgs-dq-icon-button" href="<?php echo esc_url( $url ); ?>" target="_blank" rel="noopener" aria-label="Visualizar landing" title="Visualizar"><span class="dashicons dashicons-visibility"></span></a><?php endif; ?>
                          <a class="mgs-dq-button mgs-dq-button-secondary" href="<?php echo esc_url( admin_url( 'admin.php?page=mgs-direct-quiz-edit&id=' . rawurlencode( $id ) ) ); ?>"><span class="dashicons dashicons-edit"></span> Editar</a>
                          <a class="mgs-dq-button mgs-dq-button-ghost" href="<?php echo esc_url( $dup ); ?>"><span class="dashicons dashicons-admin-page"></span> Duplicar</a>
                        </div>
                      </td>
                    </tr>
                  <?php endforeach; ?>
                  </tbody>
                </table>
              </div>
            <?php endif; ?>
          </section>
        </div>
        <?php
    }

    public static function render_edit() {
        if ( ! current_user_can( 'manage_options' ) ) {
            return;
        }
        $id   = sanitize_text_field( wp_unslash( $_GET['id'] ?? '' ) );
        $item = $id ? self::find_by_id( $id ) : null;
        $item = $item ?: array(
            'id' => '', 'name' => '', 'country' => 'us', 'manager_code' => '', 'slug' => '',
            'layout_template' => 'lp1', 'logo_url' => '',
            'title' => 'Get Free Products Delivered to Your Home',
            'question' => 'Would you like to get free products?',
            'option_a_text' => 'Yes', 'option_a_icon' => '', 'option_b_text' => 'No', 'option_b_icon' => '',
            'urgency_text' => "Today's offer ends in",
            'eyebrow_text' => 'FREE ITEMS · SEE HOW TO GET',
            'cta_text' => "SEE TODAY'S BEST DEALS",
            'micro_text' => "You'll stay on this site",
            'disclaimer_text' => '',
            'categories' => array(
                array( 'text' => 'Women', 'image_url' => '' ),
                array( 'text' => 'Men', 'image_url' => '' ),
                array( 'text' => 'Kids', 'image_url' => '' ),
                array( 'text' => 'Shoes', 'image_url' => '' ),
                array( 'text' => 'Phones', 'image_url' => '' ),
                array( 'text' => 'Accessories', 'image_url' => '' ),
            ),
            'destination_a_url' => '', 'destination_b_url' => '',
            'privacy_url' => home_url( '/privacy-policy/' ),
            'terms_url' => home_url( '/terms-of-service/' ),
            'disclaimer_url' => home_url( '/disclaimer/' ),
            'noindex' => 1, 'active' => 0,
        );
        $category_defaults = array( 'Women', 'Men', 'Kids', 'Shoes', 'Phones', 'Accessories' );
        $categories = isset( $item['categories'] ) && is_array( $item['categories'] ) ? array_values( $item['categories'] ) : array();
        for ( $category_index = 0; $category_index < 6; $category_index++ ) {
            if ( ! isset( $categories[ $category_index ] ) || ! is_array( $categories[ $category_index ] ) ) {
                $categories[ $category_index ] = array();
            }
            $categories[ $category_index ] = array(
                'text'      => (string) ( $categories[ $category_index ]['text'] ?? $category_defaults[ $category_index ] ),
                'image_url' => (string) ( $categories[ $category_index ]['image_url'] ?? '' ),
            );
        }
        $public_url = ( ! empty( $item['country'] ) && ! empty( $item['slug'] ) ) ? home_url( '/quiz/' . $item['country'] . '/' . $item['slug'] . '/' ) : '';
        ?>
        <div class="wrap mgs-dq-admin mgs-dq-admin-edit">
          <section class="mgs-dq-hero mgs-dq-hero-compact">
            <a class="mgs-dq-back" href="<?php echo esc_url( admin_url( 'admin.php?page=mgs-direct-quiz' ) ); ?>"><span class="dashicons dashicons-arrow-left-alt2"></span> Voltar para landings</a>
            <div class="mgs-dq-hero-copy">
              <span class="mgs-dq-eyebrow">Landing SHEIN</span>
              <h1><?php echo $id ? 'Editar landing' : 'Nova landing'; ?></h1>
              <p><?php echo $id ? 'Atualize o visual e o destino desta página.' : 'Configure uma nova página para um gestor.'; ?></p>
            </div>
            <?php if ( $id ) : ?><span class="mgs-dq-badge <?php echo ! empty( $item['active'] ) ? 'mgs-dq-badge-active' : 'mgs-dq-badge-inactive'; ?>"><span class="mgs-dq-status-dot"></span><?php echo ! empty( $item['active'] ) ? 'Ativa' : 'Inativa'; ?></span><?php endif; ?>
          </section>

          <?php if ( isset( $_GET['saved'] ) ) : ?><div class="notice notice-success is-dismissible mgs-dq-notice"><p><strong>Landing salva.</strong> O index.html foi sincronizado e validado.</p></div><?php endif; ?>
          <?php if ( isset( $_GET['duplicated'] ) ) : ?><div class="notice notice-info mgs-dq-notice"><p><strong>Cópia criada inativa.</strong> Defina o novo gestor e slug antes de ativar.</p></div><?php endif; ?>
          <?php if ( isset( $_GET['error'] ) ) : ?>
            <?php $error_code = sanitize_key( wp_unslash( $_GET['error'] ) ); ?>
            <div class="notice notice-error mgs-dq-notice"><p><strong>Não foi possível salvar.</strong> <?php echo 'deactivate_first' === $error_code ? 'Desative a landing antes de trocar gestor, país, modelo ou slug.' : ( 'static' === $error_code ? 'O index.html não pôde ser sincronizado; a configuração anterior foi restaurada.' : 'Revise os campos obrigatórios e as URLs HTTPS.' ); ?></p></div>
          <?php endif; ?>

          <form method="post" action="<?php echo esc_url( admin_url( 'admin-post.php' ) ); ?>">
            <input type="hidden" name="action" value="mgs_dq_save">
            <input type="hidden" name="id" value="<?php echo esc_attr( self::field( $item, 'id' ) ); ?>">
            <?php wp_nonce_field( 'mgs_dq_save' ); ?>

            <div class="mgs-dq-form-grid">
              <main class="mgs-dq-form-main">
                <section class="mgs-dq-form-card">
                  <header><span class="mgs-dq-card-icon"><span class="dashicons dashicons-admin-settings"></span></span><div><h2>Identificação</h2><p>Defina o gestor, a URL e o modelo visual.</p></div></header>
                  <div class="mgs-dq-fields mgs-dq-fields-2">
                    <label class="mgs-dq-field mgs-dq-field-full"><span>Nome interno</span><input id="mgsdq-name" name="name" required value="<?php echo esc_attr( self::field( $item, 'name' ) ); ?>" placeholder="Ex.: SHEIN US — G002"></label>
                    <label class="mgs-dq-field"><span>País</span><input id="mgsdq-country" name="country" required pattern="[a-zA-Z]{2}" maxlength="2" value="<?php echo esc_attr( self::field( $item, 'country', 'us' ) ); ?>" placeholder="us"><small>Código de duas letras.</small></label>
                    <label class="mgs-dq-field"><span>Idioma público</span><select name="language"><option value="en" <?php selected( self::field( $item, 'language', 'en' ), 'en' ); ?>>English</option><option value="es" <?php selected( self::field( $item, 'language', 'en' ), 'es' ); ?>>Español</option></select><small>Traduz os rótulos fixos e o idioma do HTML.</small></label>
                    <label class="mgs-dq-field"><span>Gestor</span><input id="mgsdq-manager" name="manager_code" required pattern="G[0-9]{3,}" value="<?php echo esc_attr( self::field( $item, 'manager_code' ) ); ?>" placeholder="G002"><small>Use o padrão G + número.</small></label>
                    <label class="mgs-dq-field"><span>Slug</span><div class="mgs-dq-input-prefix"><span>quiz/país/</span><input id="mgsdq-slug" name="slug" required value="<?php echo esc_attr( self::field( $item, 'slug' ) ); ?>" placeholder="sh3-g002, sh2-g002 ou sh1-g002"></div><small>O modelo define a slug: V3 usa sh3-g002, V2 usa sh2-g002 e V1 usa sh1-g002.</small></label>
                    <label class="mgs-dq-field"><span>Modelo visual</span><select id="mgsdq-layout" name="layout_template"><option value="lp1" <?php selected( self::field( $item, 'layout_template' ), 'lp1' ); ?>>V1 — Minimal escura</option><option value="lp2" <?php selected( self::field( $item, 'layout_template' ), 'lp2' ); ?>>V2 — Branded verde</option><option value="lp3" <?php selected( self::field( $item, 'layout_template' ), 'lp3' ); ?>>V3 — Categorias mobile</option></select><small>Em landing ativa, desative antes de trocar modelo e slug.</small></label>
                  </div>
                </section>

                <section class="mgs-dq-form-card">
                  <header><span class="mgs-dq-card-icon mgs-dq-card-icon-green"><span class="dashicons dashicons-format-image"></span></span><div><h2>Marca e conteúdo</h2><p>Escolha o logo e personalize o texto da landing.</p></div></header>
                  <div class="mgs-dq-logo-picker">
                    <div class="mgs-dq-logo-preview <?php echo self::field( $item, 'logo_url' ) ? 'has-image' : ''; ?>" id="mgs-dq-logo-preview">
                      <?php if ( self::field( $item, 'logo_url' ) ) : ?><img src="<?php echo esc_url( self::field( $item, 'logo_url' ) ); ?>" alt="Logo selecionado"><?php else : ?><span class="dashicons dashicons-format-image"></span><span>Nenhum logo selecionado</span><?php endif; ?>
                    </div>
                    <div class="mgs-dq-logo-controls">
                      <label class="mgs-dq-field"><span>Logo do site</span><input type="url" id="mgsdq-logo" name="logo_url" value="<?php echo esc_attr( self::field( $item, 'logo_url' ) ); ?>" placeholder="https://..."></label>
                      <div class="mgs-dq-inline-actions"><button type="button" class="mgs-dq-button mgs-dq-button-secondary" id="mgs-dq-select-logo"><span class="dashicons dashicons-images-alt2"></span> Escolher na Biblioteca de Mídia</button><button type="button" class="mgs-dq-button mgs-dq-button-ghost" id="mgs-dq-remove-logo" <?php echo self::field( $item, 'logo_url' ) ? '' : 'hidden'; ?>>Remover logo</button></div>
                      <small>Usado no V2. No V1 o logo pode ficar vazio.</small>
                    </div>
                  </div>
                  <div class="mgs-dq-fields">
                    <label class="mgs-dq-field"><span>Título</span><input id="mgsdq-title" name="title" required value="<?php echo esc_attr( self::field( $item, 'title' ) ); ?>"></label>
                    <label class="mgs-dq-field"><span>Pergunta</span><input id="mgsdq-question" name="question" required value="<?php echo esc_attr( self::field( $item, 'question' ) ); ?>"></label>
                    <div class="mgs-dq-fields mgs-dq-fields-2 mgs-dq-option-grid">
                      <label class="mgs-dq-field"><span>Opção 1</span><div class="mgs-dq-option-input"><input class="mgs-dq-icon-input" name="option_a_icon" value="<?php echo esc_attr( self::field( $item, 'option_a_icon' ) ); ?>" placeholder="Ícone"><input name="option_a_text" required value="<?php echo esc_attr( self::field( $item, 'option_a_text', 'Yes' ) ); ?>" placeholder="Texto"></div></label>
                      <label class="mgs-dq-field"><span>Opção 2</span><div class="mgs-dq-option-input"><input class="mgs-dq-icon-input" name="option_b_icon" value="<?php echo esc_attr( self::field( $item, 'option_b_icon' ) ); ?>" placeholder="Ícone"><input name="option_b_text" required value="<?php echo esc_attr( self::field( $item, 'option_b_text', 'No' ) ); ?>" placeholder="Texto"></div></label>
                    </div>
                  </div>
                </section>

                <section class="mgs-dq-form-card mgs-dq-v3-fields" data-mgs-dq-model-fields="lp3">
                  <header><span class="mgs-dq-card-icon mgs-dq-card-icon-red"><span class="dashicons dashicons-grid-view"></span></span><div><h2>Conteúdo do modelo V3</h2><p>Contador, seis categorias, CTA e disclaimer da landing mobile.</p></div></header>
                  <div class="mgs-dq-fields mgs-dq-fields-2">
                    <label class="mgs-dq-field"><span>Texto do contador</span><input name="urgency_text" value="<?php echo esc_attr( self::field( $item, 'urgency_text', "Today's offer ends in" ) ); ?>"></label>
                    <label class="mgs-dq-field"><span>Chamada superior</span><input name="eyebrow_text" value="<?php echo esc_attr( self::field( $item, 'eyebrow_text', 'FREE ITEMS · SEE HOW TO GET' ) ); ?>"></label>
                    <label class="mgs-dq-field"><span>CTA principal</span><input name="cta_text" value="<?php echo esc_attr( self::field( $item, 'cta_text', "SEE TODAY'S BEST DEALS" ) ); ?>"></label>
                    <label class="mgs-dq-field"><span>Microtexto do CTA</span><input name="micro_text" value="<?php echo esc_attr( self::field( $item, 'micro_text', "You'll stay on this site" ) ); ?>"></label>
                    <label class="mgs-dq-field mgs-dq-field-full"><span>Texto do disclaimer</span><textarea name="disclaimer_text" rows="5" placeholder="Se ficar vazio, o plugin usa o disclaimer padrão do domínio."><?php echo esc_textarea( self::field( $item, 'disclaimer_text', '' ) ); ?></textarea></label>
                  </div>
                  <div class="mgs-dq-category-admin-grid">
                    <?php foreach ( $categories as $category_index => $category ) : $category_number = $category_index + 1; ?>
                      <article class="mgs-dq-category-admin-row">
                        <span class="mgs-dq-category-number"><?php echo esc_html( $category_number ); ?></span>
                        <label class="mgs-dq-field"><span>Nome</span><input name="category_<?php echo esc_attr( $category_number ); ?>_text" value="<?php echo esc_attr( $category['text'] ); ?>"></label>
                        <label class="mgs-dq-field"><span>Imagem</span><input type="url" id="mgsdq-category-<?php echo esc_attr( $category_number ); ?>-image" name="category_<?php echo esc_attr( $category_number ); ?>_image_url" value="<?php echo esc_attr( $category['image_url'] ); ?>" placeholder="Padrão do plugin"></label>
                        <button type="button" class="mgs-dq-button mgs-dq-button-secondary mgs-dq-select-category-image" data-target="mgsdq-category-<?php echo esc_attr( $category_number ); ?>-image">Biblioteca</button>
                      </article>
                    <?php endforeach; ?>
                  </div>
                </section>

                <section class="mgs-dq-form-card">
                  <header><span class="mgs-dq-card-icon mgs-dq-card-icon-blue"><span class="dashicons dashicons-admin-links"></span></span><div><h2>Destinos dos botões</h2><p>Os parâmetros recebidos na landing serão preservados automaticamente.</p></div></header>
                  <div class="mgs-dq-fields">
                    <label class="mgs-dq-field"><span>Destino da opção 1</span><input type="url" id="mgsdq-desta" name="destination_a_url" required value="<?php echo esc_attr( self::field( $item, 'destination_a_url' ) ); ?>" placeholder="https://site.com/artigo/"></label>
                    <label class="mgs-dq-field"><span>Destino da opção 2</span><input type="url" id="mgsdq-destb" name="destination_b_url" value="<?php echo esc_attr( self::field( $item, 'destination_b_url' ) ); ?>" placeholder="Deixe vazio para usar o destino da opção 1"><small>Se ficar vazio, usa automaticamente o mesmo destino da opção 1.</small></label>
                  </div>
                </section>

                <section class="mgs-dq-form-card">
                  <header><span class="mgs-dq-card-icon mgs-dq-card-icon-amber"><span class="dashicons dashicons-privacy"></span></span><div><h2>Links jurídicos</h2><p>Rodapé legal exibido na landing.</p></div></header>
                  <div class="mgs-dq-fields">
                    <label class="mgs-dq-field"><span>Privacy Policy</span><input type="url" name="privacy_url" value="<?php echo esc_attr( self::field( $item, 'privacy_url' ) ); ?>"></label>
                    <label class="mgs-dq-field"><span>Terms of Service</span><input type="url" name="terms_url" value="<?php echo esc_attr( self::field( $item, 'terms_url' ) ); ?>"></label>
                    <label class="mgs-dq-field"><span>Disclaimer</span><input type="url" name="disclaimer_url" value="<?php echo esc_attr( self::field( $item, 'disclaimer_url' ) ); ?>"></label>
                  </div>
                </section>
              </main>

              <aside class="mgs-dq-form-sidebar">
                <section class="mgs-dq-form-card mgs-dq-publish-card">
                  <header><div><h2>Publicação</h2><p>O painel gera e atualiza o index.html automaticamente.</p></div></header>
                  <label class="mgs-dq-toggle-row"><span><strong>Landing ativa</strong><small>Publica a URL para receber tráfego.</small></span><span class="mgs-dq-switch"><input type="checkbox" name="active" value="1" <?php checked( ! empty( $item['active'] ) ); ?>><span></span></span></label>
                  <label class="mgs-dq-toggle-row"><span><strong>Bloquear indexação</strong><small>Aplica noindex e nofollow.</small></span><span class="mgs-dq-switch"><input type="checkbox" name="noindex" value="1" <?php checked( ! empty( $item['noindex'] ) ); ?>><span></span></span></label>
                  <?php if ( $public_url ) : ?><div class="mgs-dq-public-url"><span>URL pública</span><a href="<?php echo esc_url( $public_url ); ?>" target="_blank" rel="noopener"><?php echo esc_html( $public_url ); ?><span class="dashicons dashicons-external"></span></a></div><?php endif; ?>
                  <div class="mgs-dq-save-area"><?php submit_button( $id ? 'Salvar alterações' : 'Criar landing', 'primary mgs-dq-save-button', 'submit', false ); ?><a href="<?php echo esc_url( admin_url( 'admin.php?page=mgs-direct-quiz' ) ); ?>">Cancelar</a></div>
                </section>
                <section class="mgs-dq-help-card"><span class="dashicons dashicons-lightbulb"></span><div><strong>Dica</strong><p>Para outro gestor, salve esta landing e use <b>Duplicar</b> na listagem. A cópia nasce inativa.</p></div></section>
              </aside>
            </div>
          </form>
        </div>
        <?php
    }
}
