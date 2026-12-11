import os
PC = "file://" + os.environ.get("PC_HTML", "/home/claude/agenda-de-atividades.html")
CEL = "file://" + os.environ.get("CEL_HTML", "/home/claude/mobile/site/index.html")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
import sys, os
from playwright.sync_api import sync_playwright

OUT = os.environ.get('OUT', '/tmp/agenda-testes'); os.makedirs(OUT, exist_ok=True)
falhas = []
def ok(c, m):
    print(("  OK  " if c else "  FALHOU  ") + m)
    if not c: falhas.append(m)

A, B = "Residencial Alfa – Torre Norte", "Residencial Beta"
DB = {"versao": 1, "atividades": [
    {"id": "a1", "titulo": "Protocolar alvará", "projeto": A, "data": "2026-12-11"},
    {"id": "a2", "titulo": "Conferir matrícula", "projeto": B, "data": "2026-12-11"},
    {"id": "a3", "titulo": "Revisar memorial", "projeto": A, "data": "2026-12-11"},
    {"id": "a4", "titulo": "Ligar para o cartório", "projeto": "Geral", "data": "2026-12-11"},
    {"id": "a5", "titulo": "Sem etiqueta", "data": "2026-12-11"},
], "cores": {A: "#e8618c", B: "#3fb6a8", "Geral": "#9aa4b1"},
   "config": {"feriados": [{"d": "09-08", "nome": "Padroeira"}]}}
CLOCK = """(() => { const R = Date; const f = new R('2026-12-11T10:00:00').getTime();
  class D extends R { constructor(...a) { if (!a.length) super(f); else super(...a); } static now() { return f; } } window.Date = D; })()"""
FAKE = """() => { window.__w = null; window.__mod = 1;
  fileHandle = { name: "atividades.json",
    getFile: async () => ({ lastModified: window.__mod, text: async () => window.__w || "" }),
    createWritable: async () => ({ write: async t => { window.__w = t; }, close: async () => {} }) };
  fileLastModified = 1; }"""

with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    ctx = br.new_context(viewport={"width": 1366, "height": 768}); ctx.add_init_script(CLOCK)
    pg = ctx.new_page(); erros = []
    pg.on("pageerror", lambda e: erros.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(PC); pg.wait_for_timeout(600)
    pg.evaluate("d => { db = normalizeDb(d); rollover(); document.getElementById('overlay').hidden = true; resetUndo(); render(); }", DB)
    ok(pg.evaluate("APP_VERSAO") == "V1.00.35", "PC mostra V1.00.35")

    print("--- 1. eficiência")
    pg.evaluate(FAKE)
    pg.evaluate("async () => { for (let i = 0; i < 25; i++) { db.atividades.push({ id: 'x' + i, titulo: 'nova ' + i, data: '2026-12-11' }); persist(); } await writeChain; }")
    ok(pg.evaluate("undoStack.length") == 20, "Desfazer guarda no máximo 20 passos")
    ok(pg.evaluate("undoStack.every(u => u.length < 20000 && JSON.parse(u).length === 3)"), "Cada passo guarda só atividades/repetições/cores")
    pg.evaluate("async () => { db.config.avisoPrazo = 9; persist(); await writeChain; }")
    pg.evaluate("async () => { undo(); await writeChain; }")
    ok(pg.evaluate("db.atividades.length") == 5 + 24, "Ctrl+Z desfaz a última atividade criada")
    ok(pg.evaluate("db.config.avisoPrazo") == 9 and pg.evaluate("db.config.feriados.length") == 1, "Ctrl+Z não mexe nos Ajustes (antes voltava a config antiga)")
    w = pg.evaluate("window.__w")
    ok(w and "\n" not in w and w.startswith("{"), "Arquivo gravado compacto (sem quebras de linha)")
    import json; ok(json.loads(w)["config"]["avisoPrazo"] == 9, "Arquivo compacto é JSON válido e completo")
    pg.wait_for_timeout(1200)
    c = pg.evaluate("async () => { const t = await idbGet('cacheDb'); return [typeof t, t ? JSON.parse(t).atividades.length : 0, localStorage.getItem(CACHE_KEY)]; }")
    ok(c[0] == "string" and c[1] == 29 and c[2] is None, "Cópia de emergência no IndexedDB (e a antiga do localStorage foi liberada)")
    ok(pg.evaluate("async () => (await cacheLer()).atividades.length") == 29, "Cópia de emergência pode ser lida de volta")
    pg.evaluate("() => { localStorage.setItem(CACHE_KEY, JSON.stringify({ versao: 1, atividades: [{ id: 'velha', titulo: 'v' }] })); }")
    pg.evaluate("async () => { const d = await idb(); await new Promise(r => { const t = d.transaction('kv', 'readwrite'); t.objectStore('kv').delete('cacheDb'); t.oncomplete = r; }); }")
    ok(pg.evaluate("async () => (await cacheLer()).atividades[0].id") == "velha", "Quem atualizar da V1.00.30 ainda acha a cópia antiga")
    pg.evaluate("() => { window.__r = 0; const r0 = render; window.render = render = function () { window.__r++; return r0.apply(this, arguments); }; }")
    pg.evaluate("async () => { await checkExternalChange(); await checkExternalChange(); }")
    ok(pg.evaluate("window.__r") == 0, "Conferência de 20 s sem mudança: não redesenha a tela")
    pg.evaluate("async () => { window.__mod = 2; await checkExternalChange(); }")
    ok(pg.evaluate("window.__r") == 1, "Arquivo mudou (ex.: celular): redesenha")
    pg.evaluate("async () => { diaDesenhado = '2026-12-10'; await checkExternalChange(); }")
    ok(pg.evaluate("window.__r") == 2, "Dia virou: redesenha")

    print("--- 2. tela")
    pg.evaluate("d => { db = normalizeDb(d); fileHandle = null; resetUndo(); render(); }", DB)
    largura = pg.evaluate("Math.max(...[...document.querySelectorAll('.topbar > *')].filter(e => e.offsetParent).map(e => e.getBoundingClientRect().right))")
    ok(largura <= 1366, f"Barra do topo cabe na tela do notebook (vai até {largura:.0f}px de 1366)")
    ok(not pg.is_visible("#backupBtn"), "🛡 some da barra quando está tudo bem")
    pg.evaluate("setBackupBtn('auth', 'x')")
    ok(pg.is_visible("#backupBtn"), "🛡 aparece na barra quando precisa autorizar")
    pg.evaluate("setBackupBtn('off', 'x')")
    pg.click("#menuBtn"); pg.wait_for_timeout(100)
    ok(pg.is_visible("#menuDd") and "Relatórios" in pg.inner_text("#menuDd"), "☰ abre o menu com Relatórios")
    pg.screenshot(path=f"{OUT}/v131_menu.png")
    pg.keyboard.press("Escape")
    ok(not pg.is_visible("#menuDd"), "Esc fecha o menu")
    pg.click("#menuBtn"); pg.click("#tabRel"); pg.wait_for_timeout(150)
    ok(pg.evaluate("view.aba") == "rel" and not pg.is_visible("#menuDd"), "Relatórios abre pelo menu")
    pg.click("#tabAgenda"); pg.wait_for_timeout(100)
    pg.click("#menuBtn"); pg.click("#menuHelp"); pg.wait_for_timeout(100)
    ok(pg.is_visible("#helpOv") and "Como usar" in pg.inner_text("#helpOv"), "Ajuda do rodapé agora está na janela ❔")
    pg.keyboard.press("Escape")
    ok(not pg.is_visible(".hint"), "Rodapé de ajuda escondido")
    pg.click("#menuBtn"); pg.click("#ajBtn"); pg.wait_for_timeout(200)
    ok(pg.is_visible("#ajOv"), "Ajustes abre pelo menu")

    # siglas
    linha = lambda n: pg.locator("#mgTable tr", has=pg.locator(f"input.mgNome[value='{n}']"))
    linha(A).locator(".mgSig").fill("alfa1")
    ok(linha(A).locator(".mgSig").input_value() == "ALFA", "Sigla vira maiúscula e para em 4 caracteres")
    linha(B).locator(".mgSig").fill("ALFA"); pg.click("#ajOk"); pg.wait_for_timeout(100)
    ok("repetida" in pg.inner_text("#ajMsg") or "está em" in pg.inner_text("#ajMsg"), "Sigla repetida é recusada")
    linha(B).locator(".mgSig").fill("B"); pg.click("#ajOk"); pg.wait_for_timeout(100)
    ok("2 a 4" in pg.inner_text("#ajMsg"), "Sigla de 1 letra é recusada")
    linha(B).locator(".mgSig").fill("BETA")
    pg.check("#cfGrp"); pg.click("#ajOk"); pg.wait_for_timeout(200)
    cf = pg.evaluate("db.config")
    ok(cf["etiquetas"][A] == {"br": True, "fin": True, "sigla": "ALFA"} and cf["etiquetas"][B]["sigla"] == "BETA", "Siglas gravadas")
    ok(cf.get("feriados") == [{"d": "09-08", "nome": "Padroeira"}], "Feriados preservados")
    # agenda
    pg.evaluate("view.agruparHoje = false; render()")
    tags = pg.eval_on_selector_all(".day.today .item .proj", "e => e.map(x => [x.textContent, x.title])")
    print("  etiquetas:", tags)
    ok(["ALFA", A] in tags and ["BETA", B] in tags, "Agenda mostra a sigla, com o nome completo ao passar o mouse")
    ok(["Geral", ""] in tags, "Etiqueta sem sigla continua com o nome inteiro")
    pg.screenshot(path=f"{OUT}/v131_siglas.png")
    pg.evaluate("view.agruparHoje = true; render()")
    hs = pg.eval_on_selector_all(".day.today .grp-h", "e => e.map(x => x.textContent.trim())")
    print("  grupos:", hs)
    ok(len(hs) == 4 and hs[0].startswith("ALFA · " + A) and "(2)" in hs[0], "Hoje agrupado por empreendimento, com contagem")
    ok(pg.locator(".day.today .item .proj").count() == 0, "Dentro do grupo a etiqueta não se repete")
    n0 = pg.locator(".day.today .item").count()
    pg.locator(".day.today .grp-h").first.click(); pg.wait_for_timeout(100)
    ok(pg.locator(".day.today textarea").count() == 0, "Clicar no título do grupo não cria atividade")
    pg.screenshot(path=f"{OUT}/v131_agrupado.png")
    ok(not erros, "PC sem erros de JavaScript " + str(erros))

    print("--- celular")
    cel = ctx.new_page(); ec = []
    cel.on("pageerror", lambda e: ec.append(str(e)))
    cel.route("**/config.js", lambda r: r.fulfill(body="", content_type="application/javascript"))
    cel.goto(CEL); cel.wait_for_timeout(700)
    ok(cel.evaluate("APP_VERSAO") == "V1.00.23", "Celular mostra V1.00.23")
    cel.evaluate("c => { db = normalizeDb({ versao: 1, atividades: [], config: c, cores: {} }); }", cf)
    ok(cel.evaluate(f"tagHtml({json.dumps(A)})").endswith(">ALFA</span>"), "Celular: etiqueta com sigla")
    ok(cel.evaluate("tagHtml('Geral')").endswith(">Geral</span>"), "Celular: sem sigla mostra o nome")
    ok(not ec, "Celular sem erros de JavaScript " + str(ec))
    br.close()
print("\nRESULTADO:", "TUDO OK" if not falhas else f"{len(falhas)} FALHA(S)")
sys.exit(1 if falhas else 0)
