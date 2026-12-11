import os
PC = "file://" + os.environ.get("PC_HTML", "/home/claude/agenda-de-atividades.html")
CEL = "file://" + os.environ.get("CEL_HTML", "/home/claude/mobile/site/index.html")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
import sys, os
from playwright.sync_api import sync_playwright

OUT = os.environ.get('OUT', '/tmp/agenda-testes'); os.makedirs(OUT, exist_ok=True)
K = "Residencial Alfa"
falhas = []
def ok(c, m):
    print(("  OK  " if c else "  FALHOU  ") + m)
    if not c: falhas.append(m)

MONTA = """k => {
  const sec = BR_MODELO.map(s => s.tipo === "tabela" ? { id: s.id, titulo: s.titulo, tipo: s.tipo, colunas: [...s.colunas], linhas: (s.linhas || []).map(l => [...l]) }
    : s.tipo === "campos" ? { id: s.id, titulo: s.titulo, tipo: s.tipo, campos: s.campos.map(r => ({ r, v: "" })) } : { id: s.id, titulo: s.titulo, tipo: s.tipo, linhas: [] });
  const b = brGarantirIds({ secoes: sec });
  brSecao(b, "aprovacoes").linhas.push(["TESTE", "", "", "", ""]);
  brSecao(b, "seguros").linhas.push(["Seguro de obra X", "", "", "", "", "", ""]);
  db = normalizeDb({ versao: 1, atividades: [{ id: "a0", titulo: "x", data: iso(today0()), projeto: k }], briefings: { [k]: b } });
  render(); document.getElementById("overlay").hidden = true;
}"""

with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    ctx = br.new_context(viewport={"width": 1400, "height": 1000})
    pg = ctx.new_page(); erros = []
    pg.on("pageerror", lambda e: erros.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(PC); pg.wait_for_timeout(700)
    ok(pg.evaluate("APP_VERSAO") == "V1.00.32", "PC mostra V1.00.32")
    pg.evaluate(MONTA, K)
    BRIEF = pg.evaluate("JSON.parse(JSON.stringify(db.briefings))")
    pg.evaluate("k => abrirBriefing(k)", K); pg.wait_for_timeout(300)
    vincs = pg.eval_on_selector_all("#brMain .br-vb", "e => e.map(x => x.dataset.vinc)")
    print("  botões:", vincs)
    ok("alvara" in vincs and "cno" in vincs, "Linhas da lista fixa continuam com o botão de sempre")
    ok("doc:TESTE" in vincs, "Linha nova TESTE (Aprovações) ganhou ➕ atividade")
    ok("seg:Seguro de obra X" in vincs, "Linha nova de Seguros ganhou ➕ atividade")
    linha = pg.locator("#brMain tr", has_text="TESTE").first
    linha.scroll_into_view_if_needed(); pg.locator("#brMain table", has_text="TESTE").first.screenshot(path=f"{OUT}/aprovacoes_antes.png")

    # cria a atividade pela linha TESTE
    pg.locator('#brMain .br-vb[data-vinc="doc:TESTE"]').click(); pg.wait_for_timeout(300)
    a = pg.evaluate("db.atividades.find(a => a.brVinc && a.brVinc.v === 'doc:TESTE')")
    ok(a and a["titulo"] == "Providenciar: TESTE" and a["projeto"] == K, "Atividade 'Providenciar: TESTE' criada e vinculada")
    pg.evaluate("k => abrirBriefing(k)", K); pg.wait_for_timeout(200)
    st = pg.locator("#brMain tr", has_text="TESTE").first.inner_text()
    ok("em andamento" in st, "Briefing mostra '🔗 em andamento' na linha TESTE")
    pg.locator("#brMain table", has_text="TESTE").first.screenshot(path=f"{OUT}/aprovacoes_depois.png")
    ok(pg.evaluate("vincDef('doc:TESTE').tipo") == "doc", "Fiz o pedido ⏳ reconhece como documento (pede protocolo)")

    # conclui: janela pergunta número, data, validade
    pg.evaluate("id => { const x = findTask(id); x.feita = true; x.feitaEm = iso(today0()); vincAoConcluir(x); }", a["id"]); pg.wait_for_timeout(200)
    ok(pg.evaluate("!document.getElementById('vcOv').hidden"), "Ao concluir, abre a janela do briefing")
    pg.locator("#vcOv").screenshot(path=f"{OUT}/concluir_teste.png")
    pg.fill("#vcNum", "123/2026"); pg.fill("#vcVal", "31/12/2027"); pg.click("#vcOk"); pg.wait_for_timeout(200)
    l = pg.evaluate("k => brLinhas(brSecao(db.briefings[k], 'aprovacoes'), 'TESTE')[0].l", K)
    print("  linha TESTE:", l)
    ok(l[1] == "123/2026" and l[3] == "31/12/2027" and l[4] == "Emitido / concluído" and l[2], "Linha TESTE preenchida (número, data, validade, situação)")
    marcos = pg.evaluate("db.atividades.filter(a => a.brMarco).map(a => [a.titulo, a.data])")
    print("  marcos:", marcos)
    ok(any("TESTE" in m[0] and m[1] == "2027-12-31" for m in marcos), "Validade virou marco de vencimento")
    n_linhas = pg.evaluate("k => brSecao(db.briefings[k], 'aprovacoes').linhas.length", K)

    # linha renomeada/apagada: não cria linha nova, avisa
    pg.evaluate("k => { db.atividades.push({ id: 'zz', titulo: 'Providenciar: SUMIU', projeto: k, data: iso(today0()), feita: true, brVinc: { k, v: 'doc:SUMIU' } }); vincAoConcluir(findTask('zz')); }", K)
    pg.wait_for_timeout(200)
    ok(pg.evaluate("document.getElementById('vcOv').hidden"), "Linha que não existe mais: não abre janela")
    ok(pg.evaluate("k => brSecao(db.briefings[k], 'aprovacoes').linhas.length", K) == n_linhas, "…e não cria linha nova no briefing")
    ok("não existe mais" in pg.evaluate("document.body.innerText"), "…e avisa na tela")

    # seguro genérico
    pg.evaluate("k => abrirBriefing(k)", K); pg.wait_for_timeout(200)
    pg.locator('#brMain .br-vb[data-vinc="seg:Seguro de obra X"]').click(); pg.wait_for_timeout(200)
    s = pg.evaluate("db.atividades.find(a => a.brVinc && a.brVinc.v === 'seg:Seguro de obra X')")
    ok(s and s["titulo"] == "Contratar o seguro: Seguro de obra X", "Atividade do seguro novo criada")
    pg.evaluate("id => { const x = findTask(id); x.feita = true; vincAoConcluir(x); }", s["id"]); pg.wait_for_timeout(200)
    pg.fill("#vcNum", "AP-999"); pg.fill("#vcSeg", "Seguradora Y"); pg.fill("#vcVig", "01/01/2027 a 01/01/2029"); pg.click("#vcOk"); pg.wait_for_timeout(200)
    ls = pg.evaluate("k => brLinhas(brSecao(db.briefings[k], 'seguros'), 'Seguro de obra X').map(x => x.l)", K)
    ok(len(ls) == 1 and ls[0][1] == "AP-999" and ls[0][2] == "Seguradora Y", "Seguro novo preenchido na própria linha (sem duplicar)")

    # o Alvará (lista fixa) continua igual
    pg.evaluate("k => abrirBriefing(k)", K); pg.wait_for_timeout(200)
    pg.locator('#brMain .br-vb[data-vinc="alvara"]').click(); pg.wait_for_timeout(200)
    al = pg.evaluate("db.atividades.find(a => a.brVinc && a.brVinc.v === 'alvara')")
    ok(al and al["titulo"] == "Tirar o Alvará de Construção", "Alvará continua com o título de sempre")
    ok(pg.evaluate("sugerirVinculo({ titulo: 'Pedir viabilidade da Copel', projeto: '%s' }).v" % K) == "copel", "Sugestão por palavra-chave continua funcionando")
    ok(not erros, "PC sem erros de JavaScript " + str(erros))

    # celular
    c = ctx.new_page(); errc = []
    c.on("pageerror", lambda e: errc.append(str(e)))
    c.route("**/config.js", lambda r: r.fulfill(body="", content_type="application/javascript"))
    c.goto(CEL); c.wait_for_timeout(700)
    ok(c.evaluate("APP_VERSAO") == "V1.00.23", "Celular mostra V1.00.23")
    c.evaluate("bs => { db = normalizeDb({ versao: 1, atividades: [], briefings: bs }); }", BRIEF)
    ok(c.evaluate("vincDef('doc:TESTE').titulo") == "Providenciar: TESTE", "Celular entende o vínculo genérico")
    c.evaluate("k => { db.atividades.push({ id: 'c1', titulo: 'x', projeto: k, data: iso(today0()), feita: true, brVinc: { k, v: 'doc:TESTE' } }); vincAoConcluirCel(findTask('c1')); }", K)
    c.wait_for_timeout(200)
    ok(c.locator("#vcNum").count() == 1, "Celular: ao concluir, pergunta os dados da linha TESTE")
    c.screenshot(path=f"{OUT}/celular_concluir.png")
    ok(c.evaluate("vincLinhaExiste('%s', vincDef('doc:SUMIU'))" % K) is False, "Celular: detecta linha que não existe mais")
    ok(not errc, "Celular sem erros de JavaScript " + str(errc))
    br.close()

print("\nRESULTADO:", "TUDO OK" if not falhas else f"{len(falhas)} FALHA(S)")
sys.exit(1 if falhas else 0)
