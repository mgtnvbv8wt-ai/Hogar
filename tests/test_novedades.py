# Aviso de una semana, días sin cole, orden de pasillos y pantalla de estado
import os
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.environ.get('HOGAR_URL', 'http://localhost:8765/index.html')
MOCK = open(os.path.join(HERE, 'mock-supabase.js'), encoding='utf-8').read()
fails = []
def check(name, cond, extra=''):
    print(('OK   ' if cond else 'FALLA'), name, '' if cond else extra)
    if not cond: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(service_workers='block', viewport={'width': 390, 'height': 844}, locale='es-ES', timezone_id='Europe/Madrid')
    ctx.route('**/supabase-js*/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body=MOCK))
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    pg.goto(BASE); pg.wait_for_selector('#app:not([hidden])'); pg.wait_for_timeout(300)

    # --- aviso de una semana antes ---
    pg.evaluate("openTab('cal')"); pg.click('#calSeg button[data-m=list]'); pg.click('#addEv'); pg.wait_for_timeout(300)
    opts = pg.evaluate("[...document.querySelectorAll('#sheet select')].map(s => [...s.options].map(o => o.value + '|' + o.text))")
    remind = [o for o in opts if any(x.startswith('1440|') for x in o)][0]
    check('con hora hay «1 semana antes» (10080)', any(x.startswith('10080|') for x in remind), str(remind))
    pg.check('#sheet input[type=checkbox]'); pg.wait_for_timeout(200)
    opts = pg.evaluate("[...document.querySelectorAll('#sheet select')].map(s => [...s.options].map(o => o.value + '|' + o.text))")
    remind2 = [o for o in opts if any(x.startswith('9600|') for x in o)]
    check('todo el día: «Una semana antes, a las 8:00» (9600)', bool(remind2), str(opts))
    pg.click('#sheet button:has-text("Cancelar")')

    # --- días sin cole: lunes a domingo, el fin de semana se salta ---
    pg.evaluate("openTab('menu')"); pg.wait_for_timeout(200)
    check('hay botón de días sin cole', pg.is_visible('button:has-text("Marcar días sin cole")'))
    pg.click('button:has-text("Marcar días sin cole")'); pg.wait_for_timeout(200)
    mon = pg.evaluate("(() => { const d = new Date(); d.setDate(d.getDate() + ((8 - d.getDay()) % 7 || 7)); return ymd(d); })()")
    sun = pg.evaluate("(m => addDaysYmd(m, 6))", mon)
    pg.fill('#sheet input[type=date] >> nth=0', mon); pg.fill('#sheet input[type=date] >> nth=1', sun)
    pg.fill('#sheet input[placeholder^="Motivo"]', 'Vacaciones de prueba'); pg.click('#sheet button:has-text("Guardar")'); pg.wait_for_timeout(400)
    rows = pg.evaluate("window.__db.menu_days.filter(r => r.meals[0] && r.meals[0].label === 'Sin cole')")
    check('se guardan 5 días (sin sábado ni domingo)', len(rows) == 5, str(len(rows)))
    check('con el motivo escrito', all(r['meals'][0]['text'] == 'Vacaciones de prueba' for r in rows))
    pg.evaluate("openTab('cal')"); pg.click('#calSeg button[data-m=month]'); pg.wait_for_timeout(200)
    pg.evaluate("(k) => { state.sel = keyDate(k); state.month = new Date(state.sel.getFullYear(), state.sel.getMonth(), 1); render(); }", mon); pg.wait_for_timeout(200)
    check('el día aparece en el calendario como sin cole', 'Vacaciones de prueba' in pg.inner_text('#dayList'))
    check('la casilla del día se marca', pg.locator('#days .day.closed').count() >= 1)
    pg.click('#calSeg button[data-m=week]'); pg.wait_for_timeout(200)
    check('también en la vista de semana', 'Vacaciones de prueba' in pg.inner_text('#weekDays'))

    # --- orden de los pasillos ---
    pg.evaluate("openTab('shop')"); pg.wait_for_timeout(200)
    pg.evaluate("""() => { const H = state.household.id; ['leche', 'manzanas', 'jabón'].forEach((n, i) => state.items.push({ id: 'x' + i, household_id: H, name: n, done: false, added_by: state.user.id,
      category: ['lacteos', 'frutas', 'limpieza'][i], place: state.place, created_at: new Date().toISOString() })); render(); }""")
    titles = lambda: [t.strip().lower() for t in pg.locator('#shopList .group-title').all_inner_texts()]
    t0 = titles()
    check('orden inicial: fruta, lácteos, limpieza', [i for i, t in enumerate(t0) if 'fruta' in t or 'lácteos' in t or 'limpieza' in t] == [0, 1, 2], str(t0))
    pg.click('button:has-text("Orden de los pasillos")'); pg.wait_for_timeout(200)
    # sube «Limpieza» hasta arriba
    for _ in range(10):
        up = pg.locator('#sheet .adm-row', has_text='Limpieza').locator('button:has-text("↑")')
        if not up.is_enabled(): break
        up.click(); pg.wait_for_timeout(30)
    pg.click('#sheet button:has-text("Cerrar")'); pg.wait_for_timeout(200)
    t1 = titles()
    check('limpieza pasa a ser la primera', 'limpieza' in t1[0], str(t1))
    check('el orden se guarda en el móvil', 'limpieza' in pg.evaluate("localStorage.getItem('hogar-catorder')").split(',')[0])
    pg.click('button:has-text("Orden de los pasillos")'); pg.click('#sheet button:has-text("Orden original")'); pg.click('#sheet button:has-text("Cerrar")'); pg.wait_for_timeout(200)
    check('«Orden original» lo restablece', 'fruta' in titles()[0], str(titles()))

    # --- estado de la app ---
    pg.click('#btnSettings'); pg.wait_for_timeout(300)
    pg.click('button:has-text("Estado de la app")'); pg.wait_for_timeout(400)
    txt = pg.inner_text('#sheet')
    check('el estado muestra la copia, AngIA y las tareas', 'Copia de seguridad' in txt and 'AngIA' in txt and 'Recordatorios de eventos' in txt, txt[:300])
    check('AngIA muestra las preguntas de hoy', '4 / 40' in txt)
    check('una tarea fallida sale con aviso', pg.locator('#sheet .adm-row', has_text='Aviso del menú').inner_text().startswith('⚠️'))
    check('una tarea correcta sale en verde', pg.locator('#sheet .adm-row', has_text='Recordatorios de eventos').inner_text().startswith('✅'))
    check('sin errores de JS', not errs, str(errs))
    b.close()
print('fallos:', len(fails)); raise SystemExit(1 if fails else 0)
