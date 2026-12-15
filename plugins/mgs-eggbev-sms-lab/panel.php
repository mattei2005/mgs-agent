<?php
namespace MGS\EggbevSmsLab;
if (!defined('ABSPATH')) { exit; }

function render(): void {
    if (!home_allowed() || !current_user_can(CAP)) { wp_die('Acesso negado.', '', ['response'=>403]); }
    try { $s = decode_state(raw_state()); }
    catch (\Throwable $e) { echo '<div class="wrap"><h1>SMS da Quiz</h1><div class="notice notice-error"><p>Não foi possível ler a configuração.</p></div></div>'; return; }
    $cfg=$s['config']; $now=time(); $m=counts($s['events'],$now); $shown=array_reverse($s['events'],true);
    $sender=get_option('mgs_eggbev_sms_lab_planned_sender_v1', '');
    $sender_label=is_string($sender) && preg_match('/^\+1([2-9][0-9]{2})([2-9][0-9]{2})([0-9]{4})$/D',$sender,$parts)
        ? sprintf('(%s) %s-%s',$parts[1],$parts[2],$parts[3]) : 'Não definido';
    $notices=['saved'=>'Mensagem e atraso salvos.','queued'=>'Simulação registrada.','existing'=>'Essa simulação já foi registrada.','stopped'=>'Simulação cancelada.','stale'=>'A configuração mudou. Confira os valores e tente novamente.','invalid'=>'Confira o texto, use {link} uma única vez e informe um artigo válido da Eggbev.','limit'=>'Limite de 50 simulações atingido.','missing'=>'Simulação não encontrada.','unavailable'=>'Essa ação não está disponível no estado atual.','busy'=>'Outra ação está em andamento. Recarregue e tente novamente.','storage'=>'Não foi possível salvar. Confira o painel antes de repetir.'];
    $notice=isset($_GET['lab_notice']) && is_string($_GET['lab_notice']) ? sanitize_key(wp_unslash($_GET['lab_notice'])) : '';
    $cards=['tests'=>'Testes','waiting'=>'Agendados','sent'=>'Envios simulados','delivered'=>'Entregues','failed'=>'Falhas','clicked'=>'Cliques únicos','stopped'=>'Cancelados','skipped'=>'Sem autorização'];
    ?>
    <div class="wrap" id="mgs-sms-lab">
    <style>
      #mgs-sms-lab{--ink:#182620;--sub:#445650;--edge:#d8e3df;max-width:1160px;color:var(--ink)}
      #mgs-sms-lab h1{font-size:28px;line-height:1.25;font-weight:700} #mgs-sms-lab h2{font-size:17px;margin:0 0 14px} #mgs-sms-lab p{color:var(--sub)}
      #mgs-sms-lab .lab-tag{background:#d9f3e3;border-radius:999px;color:#14532d;display:inline-block;padding:4px 10px;font-size:11px;vertical-align:middle;letter-spacing:.04em}
      #mgs-sms-lab .lab-stats,#mgs-sms-lab .lab-grid{display:grid;gap:12px;margin:16px 0}
      #mgs-sms-lab .lab-stats{grid-template-columns:repeat(auto-fit,minmax(115px,1fr))} #mgs-sms-lab .lab-grid{grid-template-columns:minmax(0,3fr) minmax(0,2fr)}
      #mgs-sms-lab .lab-grid>*{min-width:0} #mgs-sms-lab .lab-card,#mgs-sms-lab .lab-count{background:#fff;border:1px solid var(--edge);border-radius:12px;padding:16px}
      #mgs-sms-lab .lab-count{padding:12px} #mgs-sms-lab .lab-count strong{font-size:23px;display:block;line-height:1.3} #mgs-sms-lab .lab-count span{color:var(--sub)}
      #mgs-sms-lab label.lab-field{display:block;font-weight:600;margin:12px 0 4px} #mgs-sms-lab textarea,#mgs-sms-lab input[type=url]{width:100%;max-width:100%} #mgs-sms-lab input[type=number]{width:90px}
      #mgs-sms-lab .lab-preview{background:#f0f8f3;border-radius:10px;padding:12px;overflow-wrap:anywhere;white-space:pre-wrap} #mgs-sms-lab .lab-log{display:grid;gap:8px}
      #mgs-sms-lab .lab-row{border:1px solid var(--edge);border-radius:8px;padding:10px 12px;display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center} #mgs-sms-lab .lab-row details{width:100%}
      @media(max-width:780px){#mgs-sms-lab .lab-grid{grid-template-columns:minmax(0,1fr)}}
    </style>
    <h1>SMS da Quiz <span class="lab-tag">MODO TESTE</span></h1>
    <p>Monte a mensagem para compartilhar um artigo informativo da Eggbev. <strong>Este painel não coleta telefones, não está ligado à quiz pública e não envia SMS.</strong></p>
    <p id="lab-planned-sender"><strong>Remetente previsto:</strong> <?php echo esc_html($sender_label); ?> <span>— apenas referência; envio real desativado.</span></p>
    <?php if (isset($notices[$notice])) : ?><div role="status" class="notice <?php echo in_array($notice,['saved','queued','existing','stopped'],true) ? 'notice-success' : 'notice-warning'; ?>"><p><?php echo esc_html($notices[$notice]); ?></p></div><?php endif; ?>
    <section aria-label="Métricas de simulação" class="lab-stats">
    <?php foreach ($cards as $k=>$label) : ?><div class="lab-count" data-metric="<?php echo esc_attr($k); ?>"><strong><?php echo (int)$m[$k]; ?></strong><span><?php echo esc_html($label); ?></span></div><?php endforeach; ?>
    </section>
    <div class="lab-grid">
      <section class="lab-card" aria-labelledby="lab-settings"><h2 id="lab-settings">Mensagem e agendamento</h2>
        <?php open_form('save'); ?>
        <input type="hidden" name="revision" value="<?php echo (int)$s['version']; ?>">
        <label for="lab-message" class="lab-field">Mensagem</label>
        <textarea id="lab-message" name="message" rows="4" maxlength="480" required aria-describedby="lab-link-help"><?php echo esc_textarea($cfg['message']); ?></textarea>
        <p class="description" id="lab-link-help">Use <code>{link}</code> onde o endereço do artigo deve aparecer. Não inclua telefones nem dados reais.</p>
        <label for="lab-url" class="lab-field">Link do artigo</label>
        <input type="url" id="lab-url" name="link" maxlength="230" required value="<?php echo esc_attr($cfg['url']); ?>">
        <label for="lab-delay" class="lab-field">Enviar após (minutos)</label>
        <input id="lab-delay" type="number" name="delay" required min="0" max="1440" step="1" value="<?php echo (int)$cfg['delay']; ?>">
        <p class="description">Use 0 para testar imediatamente. Alterações valem para os próximos testes.</p>
        <p><button class="button button-primary" type="submit">Salvar mensagem</button></p></form>
        <h3>Prévia do SMS</h3><div class="lab-preview"><?php echo esc_html(str_replace('{link}',tracking_link($cfg['url']),$cfg['message'])); ?></div>
      </section>
      <section class="lab-card" aria-labelledby="lab-simulate"><h2 id="lab-simulate">Simular preenchimento</h2>
        <p>O destinatário é fictício. A caixa abaixo simula a autorização específica de SMS.</p>
        <?php open_form('enqueue',bin2hex(random_bytes(12))); ?>
        <input type="hidden" name="revision" value="<?php echo (int)$s['version']; ?>">
        <p><label><input type="checkbox" name="consent" value="yes"> Simular autorização de SMS</label></p>
        <label for="lab-scenario" class="lab-field">Cenário</label>
        <select id="lab-scenario" name="scenario">
        <?php foreach (SCENARIOS as $k=>$label) : if ($k==='no-consent') { continue; } ?><option value="<?php echo esc_attr($k); ?>"><?php echo esc_html($label); ?></option><?php endforeach; ?>
        </select>
        <p><button class="button button-primary" type="submit">Criar teste</button></p></form>
        <p>Sem autorização, não há envio simulado. Ao chegar o horário, o resultado aparece na próxima atualização do painel.</p>
      </section>
    </div>
    <section class="lab-card" aria-labelledby="lab-queue"><h2 id="lab-queue">Histórico de simulações</h2>
      <p><a class="button" href="<?php echo esc_url(panel_url()); ?>">Atualizar resultados</a></p>
      <?php if (!$shown) : ?><p id="lab-empty">Nenhuma simulação ainda.</p><?php endif; ?>
      <div class="lab-log">
      <?php foreach ($shown as $id=>$event) : $status=event_status($event,$now); ?>
        <article class="lab-row" data-simulation-status="<?php echo esc_attr($status); ?>">
          <strong><?php echo esc_html(STATUS[$status]); ?></strong>
          <span>Teste <?php echo esc_html(substr($id,0,8)); ?></span>
          <span>Criado: <?php echo esc_html(format_date($event['created'])); ?></span>
          <?php if (!in_array($status,['skipped','stopped'],true)) : ?><span>Programado para: <?php echo esc_html(format_date($event['due'])); ?></span><?php endif; ?>
          <?php if ($event['clicked']) : ?><span>Link clicado</span><?php endif; ?>
          <?php if ($status==='waiting') : open_form('stop',$id); ?><button class="button" type="submit">Simular STOP</button></form><?php endif; ?>
          <?php if ($status==='delivered') : open_form('click',$id); ?><button class="button" type="submit">Abrir link e registrar clique</button></form><?php endif; ?>
          <?php if ($status!=='skipped') : ?><details><summary>Ver mensagem do teste</summary><div class="lab-preview"><?php echo esc_html(str_replace('{link}',tracking_link($event['config']['url']),$event['config']['message'])); ?></div></details><?php endif; ?>
        </article>
      <?php endforeach; ?>
      </div>
    </section></div>
    <?php
}
