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

OBS = "Contato: Fulano (CAIXA) — 41 9999-0000\nProcesso 123/2026\n" + "\n".join(f"linha {i} de observação" for i in range(1, 16))
DB = {"versao": 1, "atividades": [
    {"id": "a1", "titulo": "Acompanhar Ateste de CONTRATOS", "projeto": "Residencial Epsilon", "data": "2026-12-11", "obs": OBS,
     "check": [{"t": f"Item {i}", "ok": i < 3} for i in range(1, 9)], "prazo": "2026-12-20"},
    {"id": "m1", "titulo": "Entrega das chaves", "projeto": "Residencial Epsilon", "tipo": "marco", "data": "2027-02-10", "aviso": 30},
], "cores": {"Residencial Epsilon": "#f39a2e"}}

with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    for (w, h) in [(1366, 768), (1920, 1080)]:
        ctx = br.new_context(viewport={"width": w, "height": h})
        ctx.add_init_script("""(() => { const R = Date; const f = new R('2026-12-11T09:30:00').getTime();
          class D extends R { constructor(...a) { if (!a.length) super(f); else super(...a); } static now() { return f; } } window.Date = D; })()""")
        pg = ctx.new_page(); erros = []; dialogos = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        def dlg(d): dialogos.append(d.message); d.accept() if "Descartar" in d.message and resposta[0] else d.dismiss()
        resposta = [False]
        pg.on("dialog", dlg)
        pg.goto(PC); pg.wait_for_timeout(600)
        pg.evaluate("d => { db = normalizeDb(d); rollover(); document.getElementById('overlay').hidden = true; render(); }", DB)
        print(f"--- tela {w}x{h}")
        if w == 1366: ok(pg.evaluate("APP_VERSAO") == "V1.00.32", "PC mostra V1.00.32")
        abrir = lambda: pg.evaluate("() => openDetails(document.querySelector('.day.today .item[data-id=a1]') || document.body, findTask('a1'))")
        abrir(); pg.wait_for_timeout(250)
        bx = pg.locator(".det-modal").bounding_box()
        print("  janela:", {k: round(v) for k, v in bx.items()})
        ok(abs((bx["x"] + bx["width"] / 2) - w / 2) < 3 and abs((bx["y"] + bx["height"] / 2) - h / 2) < 3, "Janela centralizada")
        ok(bx["width"] >= min(1000, w * .9) and bx["height"] <= h * .9, "Janela grande, sem passar da tela")
        sv = pg.locator("#dSave").bounding_box()
        ok(sv["y"] + sv["height"] <= h, "Botão Salvar visível sem rolar")
        ok(pg.locator(".det-bg").count() == 1, "Fundo escurecido presente")
        pg.screenshot(path=f"{OUT}/janela_{w}.png")
        # clicar fora não fecha
        pg.mouse.click(15, h - 15); pg.wait_for_timeout(100)
        ok(pg.locator(".det-modal").count() == 1, "Clique fora NÃO fecha")
        # Esc sem mudança fecha; com mudança pergunta
        pg.keyboard.press("Escape"); pg.wait_for_timeout(100)
        ok(pg.locator(".det-modal").count() == 0 and pg.locator(".det-bg").count() == 0, "Esc sem alterações fecha (e tira o fundo)")
        abrir(); pg.fill("#dObs", "mudei"); pg.keyboard.press("Escape"); pg.wait_for_timeout(100)
        ok(pg.locator(".det-modal").count() == 1 and any("Descartar" in d for d in dialogos), "Esc com alteração pergunta antes (e não fecha se responder Não)")
        # ✕ fecha sem salvar
        pg.click("#dX"); pg.wait_for_timeout(100)
        ok(pg.locator(".det-modal").count() == 0 and pg.evaluate("findTask('a1').obs").startswith("Contato"), "✕ fecha sem salvar")
        # Cancelar
        abrir(); pg.fill("#dObs", "outra"); pg.click("#dCancel")
        ok(pg.evaluate("findTask('a1').obs").startswith("Contato"), "Cancelar não salva")
        # Salvar: obs, prazo, checklist novo
        abrir(); pg.fill("#dObs", "Observação nova"); pg.fill("#dPrazo", "2026-12-31")
        pg.fill("#ckAdd", "Item novo"); pg.press("#ckAdd", "Enter")
        pg.locator("#ckList input").nth(3).check()
        pg.click("#dSave"); pg.wait_for_timeout(150)
        a = pg.evaluate("findTask('a1')")
        ok(pg.locator(".det-modal").count() == 0, "Salvar fecha")
        ok(a["obs"] == "Observação nova" and a["prazo"] == "2026-12-31" and len(a["check"]) == 9 and a["check"][3]["ok"], "Salvar grava observação, prazo e checklist")
        # Ctrl+Enter
        abrir(); pg.fill("#dObs", "via atalho"); pg.press("#dObs", "Control+Enter"); pg.wait_for_timeout(100)
        ok(pg.evaluate("findTask('a1').obs") == "via atalho", "Ctrl+Enter salva")
        # repetição semanal continua funcionando
        abrir(); pg.select_option("#dRep", "semanal"); pg.wait_for_timeout(50)
        ok(pg.is_visible("#dSem"), "Repetir: dias da semana aparecem")
        pg.click("#dSave"); pg.wait_for_timeout(100)
        ok(pg.evaluate("(db.recorrencias||[]).length") == 1, "Repetição semanal criada")
        # Ctrl+Z não age por trás da janela
        abrir(); pg.locator(".dm-h .ttl").click(); n0 = pg.evaluate("db.atividades.length")
        pg.keyboard.press("Control+z"); pg.wait_for_timeout(100)
        ok(pg.locator(".det-modal").count() == 1, "Ctrl+Z com a janela aberta não fecha nem desfaz por trás")
        pg.click("#dCancel")
        # marco
        pg.evaluate("() => openDetails(document.body, findTask('m1'))"); pg.wait_for_timeout(150)
        ok(pg.locator("#mData").count() == 1 and pg.locator("#dRep").count() == 0, "Marco abre com data e aviso (sem repetir)")
        pg.fill("#mAviso", "45"); pg.click("#dSave")
        ok(pg.evaluate("findTask('m1').aviso") == 45, "Marco: aviso salvo")
        # balão do ⏳ continua balão e fecha clicando fora
        pg.evaluate("() => openWait(document.querySelector('.day.today .item[data-id=a1]'), findTask('a1'))"); pg.wait_for_timeout(100)
        ok(pg.locator(".pop").count() == 1 and pg.locator(".det-bg").count() == 0, "Balão ⏳ continua pequeno, sem fundo")
        pg.mouse.click(15, h - 15); pg.wait_for_timeout(100)
        ok(pg.locator(".pop").count() == 0, "Balão ⏳ fecha clicando fora (como antes)")
        # aberta pela lista de Marcos (por cima de outra janela)
        pg.evaluate("openMarcos()"); pg.wait_for_timeout(150)
        pg.locator("#mkBody li[data-id]").first.click(); pg.wait_for_timeout(150)
        z = pg.evaluate("[getComputedStyle(document.querySelector('.det-modal')).zIndex, getComputedStyle(document.getElementById('mkOv')).zIndex]")
        ok(int(z[0]) > int(z[1]), "Aberta pelos Marcos, fica por cima")
        pg.keyboard.press("Escape"); pg.wait_for_timeout(100)
        ok(pg.locator(".det-modal").count() == 0 and not pg.evaluate("document.getElementById('mkOv').hidden"), "Esc fecha só a janela 📝 (Marcos continua aberto)")
        ok(not erros, "Sem erros de JavaScript " + str(erros))
        ctx.close()
    br.close()
print("\nRESULTADO:", "TUDO OK" if not falhas else f"{len(falhas)} FALHA(S)")
sys.exit(1 if falhas else 0)
