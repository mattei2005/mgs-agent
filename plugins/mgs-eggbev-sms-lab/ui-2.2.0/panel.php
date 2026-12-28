<?php
namespace MGS\EggbevSmsLab;
use MGS\EggbevSmsSettings as SMS;
if (!defined('ABSPATH')) exit;
require_once __DIR__.'/report.php';

function render(): void {
    if (!home_allowed() || !current_user_can(CAP)) wp_die('Acesso negado.','',['response'=>403]);
    $tab=($_GET['tab']??null)==='relatorios'?'relatorios':'config';
    $base=panel_url();
    $reportUrl=add_query_arg('tab','relatorios',$base);
    ?>
    <div class="wrap egg-sms">
      <header class="eg-head">
        <div><p class="eg-brand"><span>EG</span> EGGBEV <b></b> SMS</p><h1>SMS da Quiz</h1><p>Edite a mensagem do artigo e acompanhe o que acontece depois do envio.</p></div>
        <aside class="eg-sender"><span>REMETENTE</span><strong>(614) 401-3508</strong><small>SimpleTexting</small></aside>
      </header>
      <nav class="eg-tabs" aria-label="SMS da Quiz">
        <a href="<?php echo esc_url($base); ?>" <?php if($tab==='config')echo 'aria-current="page"'; ?>>Configuração</a>
        <a href="<?php echo esc_url($reportUrl); ?>" <?php if($tab==='relatorios')echo 'aria-current="page"'; ?>>Relatórios</a>
      </nav>
      <main class="eg-body">
        <?php if ($tab==='config') render_editor(); else render_report(); ?>
      </main>
    </div>
    <?php
}

function render_editor(): void {
    try {$cfg=SMS\config();} catch(\Throwable $e){echo '<p class="eg-alert" role="alert">Não foi possível carregar a configuração. Recarregue a página para tentar novamente.</p>';return;}
    $notices=['saved'=>'Configurações salvas para novas solicitações.','invalid'=>'Confira o tempo e use Eggbev:, {link} e Reply STOP. A mensagem com a URL do artigo deve caber em um SMS.','invalid_url'=>'Use uma URL HTTPS de artigo da Eggbev ou a rota https://card.eggbev.com/Check.','stale'=>'A configuração mudou. Confira a versão atual antes de salvar.','storage'=>'Não foi possível confirmar a gravação. Confira a versão atual.'];
    $notice=isset($_GET['sms_notice'])&&is_string($_GET['sms_notice'])?sanitize_key(wp_unslash($_GET['sms_notice'])):'';
    $preview=str_replace('{link}',$cfg['url'],$cfg['message']);
    ?>
    <?php if (isset($notices[$notice])): ?><p class="eg-alert<?php if($notice==='saved')echo ' eg-success'; ?>" role="status"><?php echo esc_html($notices[$notice]); ?></p><?php endif; ?>
    <div class="eg-edit">
      <section class="eg-box" aria-labelledby="eg-edit-heading">
        <header class="eg-section-head"><h2 id="eg-edit-heading">Mensagem e envio</h2><p>Configuração para quem pede o link do artigo na quiz.</p></header>
        <form id="eg-edit-form" class="eg-form" method="post" action="<?php echo esc_url(admin_url('admin-post.php')); ?>">
          <input type="hidden" name="action" value="<?php echo esc_attr(ACTION); ?>">
          <input type="hidden" name="revision" value="<?php echo esc_attr(SMS\revision($cfg)); ?>">
          <?php wp_nonce_field(ACTION,'_wpnonce',false); ?>
          <div><label for="eggbev-sms-message">Mensagem</label>
            <textarea id="eggbev-sms-message" name="message" rows="4" maxlength="160" required aria-describedby="eg-message-help"><?php echo esc_textarea($cfg['message']); ?></textarea>
            <p class="eg-help" id="eg-message-help"><code>{link}</code> insere a URL do campo abaixo, sem substituí-la por um link rastreável. Mantenha <code>Eggbev:</code> e <code>Reply STOP</code>.</p>
          </div>
          <div><label for="eggbev-sms-url">URL do artigo no SMS</label>
            <input id="eggbev-sms-url" name="url" type="url" maxlength="1000" required value="<?php echo esc_attr($cfg['url']); ?>">
          </div>
          <div><label for="eggbev-sms-delay">Atraso do envio</label>
            <div class="eg-unit"><input id="eggbev-sms-delay" name="delay" type="number" min="0" max="1440" step="1" required aria-describedby="eg-delay-help" value="<?php echo (int)$cfg['delay']; ?>"><span>minutos</span></div>
            <p class="eg-help" id="eg-delay-help">A partir do envio do formulário com consentimento. 0 = sem atraso.</p>
          </div>
          <footer class="eg-save"><button class="eg-button" type="submit">Salvar configurações</button><p>Salvar não envia SMS nem altera mensagens já agendadas.</p></footer>
        </form>
      </section>
      <section class="eg-box eg-preview" aria-labelledby="eg-preview-heading">
        <header class="eg-section-head"><h2 id="eg-preview-heading">Prévia no celular</h2><p>Atualiza enquanto você edita, sem salvar.</p></header>
        <div class="eg-phone">
          <div class="eg-phone-top"><i></i></div>
          <div class="eg-phone-person"><span aria-hidden="true">E</span><strong>Eggbev</strong></div>
          <div class="eg-phone-body"><p>Mensagem de texto</p><div id="eggbev-sms-current" class="eg-bubble" dir="auto"><?php echo esc_html($preview); ?></div></div>
          <div class="eg-phone-foot" aria-hidden="true"></div>
        </div>
        <p class="eg-help eg-preview-foot">A prévia mostra o mesmo endereço que será enviado no SMS.</p>
      </section>
    </div>
    <?php
}

function render_report(): void {
    $zone=wp_timezone(); $today=new \DateTimeImmutable('now',$zone);
    $period=sms_report_period($_GET,$today);
    $label=$period['from']->format('d/m/Y').' – '.$period['to']->format('d/m/Y');
    $zoneLabel=in_array($zone->getName(),['+00:00','UTC'],true)?'UTC':$zone->getName();
    ?>
    <section class="eg-report-head" aria-labelledby="eg-report-heading">
      <div><h2 id="eg-report-heading">Desempenho dos SMS</h2><p><strong><?php echo esc_html($label); ?></strong> · Datas em <?php echo esc_html($zoneLabel); ?></p></div>
      <form id="eg-period" method="get" action="<?php echo esc_url(admin_url('admin.php')); ?>">
        <input type="hidden" name="page" value="<?php echo esc_attr(PAGE); ?>"><input type="hidden" name="tab" value="relatorios">
        <div class="eg-period-field"><label for="eg-period-select">Período</label><select id="eg-period-select" name="period">
          <?php foreach(['1'=>'Hoje','yesterday'=>'Ontem','7'=>'Últimos 7 dias','30'=>'Últimos 30 dias','90'=>'Últimos 90 dias','custom'=>'Personalizado'] as $key=>$option): ?>
            <option value="<?php echo esc_attr($key); ?>" <?php selected((string)$key,$period['selection']); ?>><?php echo esc_html($option); ?></option>
          <?php endforeach; ?>
        </select></div>
        <div class="eg-period-dates" id="eg-period-dates">
          <?php foreach(['from'=>'De','to'=>'Até'] as $key=>$title): ?>
            <div class="eg-period-field"><label for="eg-date-<?php echo esc_attr($key); ?>"><?php echo esc_html($title); ?></label>
              <input id="eg-date-<?php echo esc_attr($key); ?>" type="date" name="<?php echo esc_attr($key); ?>" min="<?php echo esc_attr($period['min']->format('Y-m-d')); ?>" max="<?php echo esc_attr($period['max']->format('Y-m-d')); ?>" value="<?php echo esc_attr($period[$key]->format('Y-m-d')); ?>"></div>
          <?php endforeach; ?>
        </div>
        <button class="eg-button eg-secondary" type="submit">Aplicar</button>
      </form>
    </section>
    <?php if ($period['warning']): ?><p class="eg-alert" role="status">Período inválido. Mostrando os últimos 90 dias. Escolha duas datas em ordem dentro desse intervalo.</p><?php endif;
    try {$report=sms_report_data($period);} catch(\Throwable $e){echo '<p class="eg-alert" role="alert">Não foi possível carregar o relatório agora. Recarregue para tentar novamente.</p>';return;}
    $m=$report['totals'];
    $ctr=$m['tracked'] ? number_format_i18n(100*$m['clicks']/$m['tracked'], ($m['clicks']===0 || $m['clicks']===$m['tracked']) ? 0 : 1).'%' : 'Sem base';
    $countLabel=sprintf('%s %s em %s %s',number_format_i18n($m['clicks']),$m['clicks']===1?'clique':'cliques',number_format_i18n($m['tracked']),$m['tracked']===1?'SMS rastreável':'SMS rastreáveis');
    ?>
    <div class="eg-kpis" aria-label="Indicadores do período">
      <article class="eg-kpi" data-metric="accepted"><h3>Aceitos pela SimpleTexting</h3><strong><?php echo esc_html(number_format_i18n($m['accepted'])); ?></strong><p>Aceite não confirma entrega no celular.</p></article>
      <article class="eg-kpi" data-metric="clicks"><h3>Cliques únicos</h3><strong><?php echo esc_html(number_format_i18n($m['clicks'])); ?></strong><p>Um clique contabilizado por SMS rastreável.</p></article>
      <article class="eg-kpi eg-kpi-accent" data-metric="ctr"><h3>Taxa de clique</h3><strong><?php echo esc_html($ctr); ?></strong><p><?php echo esc_html($m['tracked']?$countLabel:'Nenhum SMS aceito com link rastreável no período.'); ?></p></article>
    </div>
    <section class="eg-box eg-diagnostics" aria-label="Registro e recuperação dos pedidos de SMS">
      <h3>Registro e recuperação</h3>
      <dl><?php foreach(['requests'=>'Pedidos registrados','backup_capture'=>'Salvos pelo caminho de reserva','retry_pending'=>'Aguardando nova tentativa','recovered'=>'Recuperados e aceitos'] as $key=>$text): ?>
        <div><dt><?php echo esc_html($text); ?></dt><dd><?php echo esc_html(number_format_i18n($m[$key])); ?></dd></div>
      <?php endforeach; ?>
        <div><dt>Tempo médio até o aceite</dt><dd><?php echo esc_html($m['timed_accepts']?number_format_i18n($m['accept_seconds']/$m['timed_accepts'],1).' s':'Sem base'); ?></dd></div>
      </dl>
      <p class="eg-help">O relógio começa quando o pedido entra na fila e termina no aceite da SimpleTexting. Não mede a entrega no celular. Tentativas que não chegaram a nenhum caminho de captura não são pedidos registrados.</p>
    </section>
    <?php render_daily($report['days'],$m);
    $hasDiagnostic=($m['pending']+$m['rejected']+$m['failed']+$m['blocked']+$m['unknown'])>0; ?>
    <details class="eg-box eg-diagnostics" <?php if($hasDiagnostic)echo 'open'; ?>>
      <summary>Diagnóstico do período <span><?php echo $hasDiagnostic?'Ver status':'Sem pendências ou falhas'; ?></span></summary>
      <dl><?php foreach(['pending'=>'Pendentes','rejected'=>'Rejeitados pelo provedor','failed'=>'Falhas antes do envio','blocked'=>'Bloqueados por opt-out ou status','unknown'=>'Resultado não confirmado'] as $key=>$text): ?>
        <div><dt><?php echo esc_html($text); ?></dt><dd><?php echo esc_html(number_format_i18n($m[$key])); ?></dd></div>
      <?php endforeach; ?></dl>
    </details>
    <p class="eg-help eg-retention">Histórico disponível: últimos 90 dias. Apenas SMS antigos com link rastreável entram nos números de cliques únicos e taxa de clique. Cliques de prévias automáticas não identificadas podem entrar na contagem.</p>
    <?php
}

function render_daily(array $days,array $totals): void {
    $count=count($days); $max=max(array_column($days,'accepted')); $ceil=max(2,(int)ceil($max/2)*2);
    $labelIndexes=array_unique([0,(int)floor(($count-1)/3),(int)floor(2*($count-1)/3),$count-1]);
    if ($count<4) $labelIndexes=array_unique([0,$count-1]);
    ?>
    <section class="eg-box eg-chart" aria-labelledby="eg-chart-heading">
      <div class="eg-chart-head"><header class="eg-section-head"><h2 id="eg-chart-heading">Atividade diária</h2><p>Por data da solicitação. Um clique posterior conta no dia da solicitação original.</p></header>
        <div class="eg-legend" aria-hidden="true"><span><i></i> Aceitos</span><span><i></i> Cliques</span></div>
      </div>
      <?php if (!$totals['accepted'] && !$totals['clicks']): ?>
        <p class="eg-empty">Nenhum aceite ou clique registrado no período selecionado.</p>
      <?php else: ?>
      <div class="eg-plot" aria-hidden="true">
        <div class="eg-y"><span><?php echo esc_html(number_format_i18n($ceil)); ?></span><span><?php echo esc_html(number_format_i18n((int)($ceil/2))); ?></span><span>0</span></div>
        <div class="eg-plot-main">
          <div class="eg-bars" style="--days:<?php echo $count; ?>">
            <?php foreach($days as $day): ?>
              <div class="eg-bar-pair" title="<?php echo esc_attr($day['date']->format('d/m/Y').': '.$day['accepted'].' aceitos, '.$day['clicks'].' cliques'); ?>">
                <i style="--bar:<?php echo (int)round(100*$day['accepted']/$ceil); ?>%" <?php if($day['accepted']===0)echo 'hidden'; ?>></i>
                <i style="--bar:<?php echo (int)round(100*$day['clicks']/$ceil); ?>%" <?php if($day['clicks']===0)echo 'hidden'; ?>></i>
              </div>
            <?php endforeach; ?>
          </div>
          <div class="eg-x"><?php foreach($labelIndexes as $i): ?><span><?php echo esc_html($days[$i]['date']->format('d/m')); ?></span><?php endforeach; ?></div>
        </div>
      </div>
      <details class="eg-daily">
        <summary>Ver números por dia</summary>
        <table><caption class="screen-reader-text">Atividade acumulada por data da solicitação</caption><thead><tr><th scope="col">Data</th><th scope="col">Aceitos</th><th scope="col">Rastreáveis</th><th scope="col">Cliques</th></tr></thead>
        <tbody><?php foreach(array_reverse($days) as $day): if(!$day['accepted']&&!$day['clicks'])continue; ?>
          <tr><th scope="row"><?php echo esc_html($day['date']->format('d/m/Y')); ?></th><td><?php echo esc_html(number_format_i18n($day['accepted'])); ?></td><td><?php echo esc_html(number_format_i18n($day['tracked'])); ?></td><td><?php echo esc_html(number_format_i18n($day['clicks'])); ?></td></tr>
        <?php endforeach; ?></tbody></table>
      </details>
      <?php endif; ?>
    </section>
    <?php
}
