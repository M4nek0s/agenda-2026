import os, sys
PC = "file://" + os.environ.get("PC_HTML", "/home/claude/agenda-de-atividades.html")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
from playwright.sync_api import sync_playwright
OUT = os.environ.get('OUT', '/tmp/agenda-testes'); os.makedirs(OUT, exist_ok=True)
falhas = []
def ok(c, m):
    print(("  OK  " if c else "  FALHOU  ") + m)
    if not c: falhas.append(m)
A, B, G = "Residencial Alfa", "Residencial Beta", "Residencial Gama"
def w(i, t, pj, d, ate, q="PREFEITURA"): return {"id": i, "titulo": t, "projeto": pj, "data": d, "aguardando": {"quem": q, "desde": d, "ate": ate}}
DB = {"versao": 1, "atividades": [
  w("a1", "Retorno da vistoria", G, "2026-12-10", "2026-12-18"),
  w("a2", "Minuta do contrato", B, "2026-12-09", "2026-12-11"),
  w("a3", "Análise do projeto legal", A, "2026-12-02", "2026-12-05"),
  w("a4", "Protocolo na prefeitura", A, "2026-12-03", "2026-12-09"),
  w("a5", "Certidão de ônus", A, "2026-12-08", "2026-12-16"),
  w("a6", "Pedido sem etiqueta", "", "2026-12-08", "2026-12-20"),
  {"id": "f1", "titulo": "Atividade comum", "projeto": A, "data": "2026-12-11"}],
  "cores": {A: "#4b7fd1", B: "#c98420", G: "#3d9b59"},
  "config": {"etiquetas": {A: {"br": True, "fin": True, "sigla": "ALFA"}}}}
CLOCK = """(() => { const R = Date; const f = new R('2026-12-11T10:00:00').getTime();
  class D extends R { constructor(...a) { if (!a.length) super(f); else super(...a); } static now() { return f; } } window.Date = D; })()"""
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    ctx = br.new_context(viewport={"width": 1366, "height": 768}); ctx.add_init_script(CLOCK)
    pg = ctx.new_page(); erros = []
    pg.on("pageerror", lambda e: erros.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(PC); pg.wait_for_timeout(600)
    pg.evaluate("d => { db = normalizeDb(d); rollover(); document.getElementById('overlay').hidden = true; resetUndo(); render(); }", DB)
    ok(pg.evaluate("APP_VERSAO") == "V1.00.37", "PC mostra V1.00.37")
    pg.click("#toggleSide"); pg.wait_for_timeout(200)
    ok(pg.evaluate("document.body.classList.contains('aguard-on')"), "Botão ⏳ abre a janela")
    grp = pg.evaluate("[...document.querySelectorAll('#waitBox .grp-h')].map(h => h.textContent.trim())")
    print("  grupos:", grp)
    ok(len(grp) == 4, "4 grupos (Alfa, Beta, Gama e sem empreendimento)")
    ok(grp[0].startswith("ALFA · Residencial Alfa") and "(3)" in grp[0] and "2 atrasados" in grp[0], "Alfa primeiro (pedido mais urgente), com 3 pedidos e 2 atrasados")
    ok(grp[1].startswith("Residencial Beta") and grp[2].startswith("Residencial Gama") and grp[3].startswith("Sem empreendimento"), "Depois Beta (prazo hoje), Gama e sem empreendimento")
    seq = pg.evaluate("[...document.querySelectorAll('#waitBox .items > li')].map(li => li.classList.contains('grp-h') ? '#' : findTask(li.dataset.id).titulo)")
    ok(seq[:4] == ["#", "Análise do projeto legal", "Protocolo na prefeitura", "Certidão de ônus"], f"Dentro do grupo, pelo prazo da resposta {seq[:4]}")
    ok(pg.evaluate("document.querySelectorAll('#waitBox .item .proj').length") == 0, "Etiqueta não se repete em cada linha")
    ok(pg.evaluate("document.querySelectorAll('#agCol .item .proj').length") == 5, "Coluna da esquerda continua com etiquetas, por prazo")
    pg.screenshot(path=f"{OUT}/v137_aguardando_1366.png")
    alvo = pg.evaluate("db.atividades.find(a => a.titulo === 'Minuta do contrato' && a.aguardando && !a.feita).id")
    pg.click(f"#waitBox .item[data-id='{alvo}'] .check"); pg.wait_for_timeout(200)
    ok(pg.evaluate(f"findTask('{alvo}').feita"), "Concluir dentro da janela funciona")
    grp = pg.evaluate("[...document.querySelectorAll('#waitBox .grp-h')].map(h => h.textContent.trim())")
    ok(not any(g.startswith("Residencial Beta") for g in grp), "Grupo vazio some")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(100)
    ok(not pg.evaluate("document.body.classList.contains('aguard-on')"), "Esc fecha a janela")
    ok(not erros, "Sem erros de JavaScript " + str(erros[:2]))
    br.close()
print("\nRESULTADO: " + ("TUDO OK" if not falhas else f"{len(falhas)} FALHA(S): {falhas}"))
sys.exit(1 if falhas else 0)
