/* ---------- estado de la app: ¿todo funciona? ---------- */
async function openStatus() {
  const body = el('div', {}, el('h3', { text: tr('Estado de la app') }), el('p', { class: 'small muted', text: tr('Cargando…') }));
  openSheet(body);
  let st = null;
  try { const r = await sb.rpc('app_status'); st = r.data; } catch (_) {}
  let ver = '—'; try { const ks = await caches.keys(); ver = (ks.find(k => /^hogar-v/.test(k)) || '—').replace('hogar-', ''); } catch (_) {}
  if (!st) { body.replaceChildren(el('h3', { text: tr('Estado de la app') }), el('p', { text: tr('No he podido consultar el estado ahora.') }), el('button', { style: 'width:100%', text: tr('Cerrar'), onclick: closeSheet })); return; }
  const days = d => d ? Math.floor((Date.now() - new Date(d).getTime()) / 864e5) : null;
  const mins = d => d ? Math.round((Date.now() - new Date(d).getTime()) / 60000) : null;
  const row = (ok, title, detail) => el('div', { class: 'adm-row' }, el('div', { style: 'font-size:20px;flex:none', text: ok ? '✅' : '⚠️' }),
    el('div', { class: 'cn' }, el('div', { class: 'ct', text: title }), detail ? el('div', { class: 'small muted', text: detail }) : null));
  const bd = days(st.last_backup);
  const JOBS = { 'eventos-aviso': [tr('Recordatorios de eventos'), 15], 'copia-mensual': [tr('Copia mensual'), 45 * 1440], 'menu-hoy': [tr('Aviso del menú'), 4 * 1440], 'menu-falta': [tr('Aviso de menú que falta'), 40 * 1440],
    'tareas-hoy': [tr('Resumen de tareas'), 2 * 1440], 'resumen-dia': [tr('Buenos días'), 2 * 1440] };
  const jobs = (st.jobs || []).filter(j => JOBS[j.name]).map(j => {
    const age = mins(j.last_run), max = JOBS[j.name][1];
    const ok = j.status === 'succeeded' && age != null && age <= max;
    return row(ok, JOBS[j.name][0], j.last_run ? tr('Última vez: ') + fmtDT(j.last_run) + (j.status && j.status !== 'succeeded' ? ' · ' + j.status : '') : tr('Aún no se ha ejecutado'));
  });
  body.replaceChildren(el('h3', { text: tr('Estado de la app') }),
    row(true, tr('Versión de la app'), ver),
    row(bd != null && bd <= 40, tr('Copia de seguridad'), st.last_backup ? tr('Última: ') + fmtDT(st.last_backup) + ' · ' + st.backups + ' ' + tr('guardadas') : tr('Todavía no hay ninguna')),
    row(st.devices_mine > 0, tr('Avisos en este móvil'), st.devices_mine > 0 ? tr('Activados') : tr('No están activados en este móvil')) ,
    row(st.devices_all > 0, tr('Móviles con avisos en casa'), String(st.devices_all)),
    row(st.gemini_ready, 'AngIA', st.gemini_ready ? tr('Preguntas de hoy: ') + st.angia_used_today + ' / 40' : tr('Sin clave de Gemini')),
    el('label', { class: 'f', text: tr('Tareas programadas') }), ...jobs,
    el('button', { style: 'width:100%;margin-top:12px', text: tr('Cerrar'), onclick: closeSheet }));
}
