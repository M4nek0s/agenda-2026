import os
PC = "file://" + os.environ.get("PC_HTML", "/home/claude/agenda-de-atividades.html")
CEL = "file://" + os.environ.get("CEL_HTML", "/home/claude/mobile/site/index.html")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
import json, sys, zipfile, io, re
from playwright.sync_api import sync_playwright

OUT = os.environ.get('OUT', '/tmp/agenda-testes')
import os; os.makedirs(OUT, exist_ok=True)

def brief(nome, spe):
    campos = [{"r": "Nome comercial", "v": nome}]
    if spe is not None: campos.append({"r": "Incorporadora (SPE)", "v": spe})
    return {"secoes": [{"id": "ident", "titulo": "Identificação", "tipo": "campos", "campos": campos}]}

DB = {
  "versao": 1,
  "atividades": [
    {"id": "a1", "titulo": "Renovar LCCA", "data": "2026-12-10", "projeto": "Geral"},
    {"id": "a2", "titulo": "teste", "data": "2026-12-10", "projeto": "TESTE"},
    {"id": "a3", "titulo": "Ante projeto", "data": "2026-12-10", "projeto": "Residencial Alfa"},
    {"id": "a4", "titulo": "x", "data": "2026-12-10", "projeto": "Residencial Beta"},
    {"id": "a5", "titulo": "y", "data": "2026-12-10", "projeto": "Residencial Delta"},
  ],
  "cores": {"Geral": "#9aa4b1", "TESTE": "#ff0000"},
  "config": {"avisoPrazo": 2, "idadeLaranja": 7, "idadeVermelha": 15, "avisoMarco": 10,
             "feriados": [{"d": "09-08", "nome": "Nossa Senhora da Luz"}],
             "etiquetas": {"Geral": {"br": False, "fin": False}, "TESTE": {"br": False, "fin": False}}},
  "briefings": {
    "Residencial Alfa": brief("Residencial Alfa", "Exemplo Incorporadora 3 SPE Ltda"),
    "Residencial Beta": brief("Residencial Beta", "EXEMPLO INCORPORADORA SPE 2 LTDA"),
    "Geral": brief("Geral", None),
  },
  "contratos": {"c1": {"projeto": "Residencial Alfa", "fornecedor": "Fornecedor Exemplo", "valor": 10000,
                       "etapas": [{"id": "e1", "desc": "Entrega do Ante Projeto", "valor": 4000, "previsao": "2026-12-20", "lanc": []}]}},
  "avulsos": {"v1": {"projeto": "Geral", "descricao": "Taxa LCCA", "valor": 350, "data": "2026-12-28"}},
}

falhas = []
def ok(cond, msg):
    print(("  OK  " if cond else "  FALHOU  ") + msg)
    if not cond: falhas.append(msg)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    ctx = b.new_context(accept_downloads=True, viewport={"width": 1400, "height": 900})
    pg = ctx.new_page(); erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    pg.goto(PC); pg.wait_for_timeout(800)
    ok(pg.evaluate("APP_VERSAO") == "V1.00.36", "PC mostra V1.00.36")
    pg.evaluate("d => { db = normalizeDb(d); render(); document.getElementById('overlay').hidden = true; }", DB)

    # 1) planilha: SPE, filtros
    r = pg.evaluate("(() => { const x = finResumo(); return { linhas: x.linhas.map(l => [l.spe, l.nome, l.obs, l.total]), forcados: x.forcados }; })()")
    nomes = [l[1] for l in r["linhas"]]
    print("  linhas:", r["linhas"])
    ok("TESTE" not in nomes, "TESTE (💰 desmarcado, sem valor) fora da planilha")
    ok("Geral" in nomes and r["forcados"] == ["Geral"], "Geral (💰 desmarcado, COM valor) continua na planilha e gera aviso")
    alfa = [l for l in r["linhas"] if l[1] == "Residencial Alfa"][0]
    ok(alfa[0] == "Exemplo Incorporadora 3 SPE Ltda", "SPE do Alfa vem do briefing")
    delta = [l for l in r["linhas"] if l[1] == "Residencial Delta"][0]
    ok(delta[0] == "N/A", "Sem briefing → SPE N/A")

    # 2) lista de briefings
    lst = pg.evaluate("brLista()")
    ok("Geral" not in lst and "TESTE" not in lst and "Residencial Alfa" in lst, "Lista de briefings sem Geral/TESTE")
    ok("Geral" in pg.evaluate("Object.keys(db.briefings)"), "Briefing de Geral não foi apagado")

    # 3) listas do Financeiro (contratos)
    opts = pg.evaluate("projOpts('')")
    ok("TESTE" not in opts and "Residencial Delta" in opts, "Escolha de empreendimento do contrato sem TESTE")

    # 4) Excel
    pg.evaluate("document.getElementById('finBtn') && 0")
    with pg.expect_download() as dl:
        pg.evaluate("exportarFinanceiroXlsx()")
    caminho = f"{OUT}/planilha.xlsx"; dl.value.save_as(caminho)
    import openpyxl
    wb = openpyxl.load_workbook(caminho); ws = wb["Resumo"]
    cab = [c.value for c in ws[4]]
    print("  cabeçalho Excel:", cab)
    ok(cab[1:5] == ["Seq.", "Incorporadora (SPE)", "Projeto", "Observação"], "Excel: colunas Seq | SPE | Projeto | Observação")
    linhas = [[c.value for c in row] for row in ws.iter_rows(min_row=5)]
    for l in linhas: print("   ", l)
    tot = linhas[-1]
    ok(tot[4] == "TOTAL" and all(isinstance(v, (int, float)) or (isinstance(v, str) and v.startswith("=SUM")) for v in tot[5:] if v is not None), "Excel: linha TOTAL com SUM nas colunas de valor")
    ok(any(isinstance(v, str) and v.startswith("=SUM(F") for v in tot), "Excel: SUM começa na coluna F (valores deslocaram certo)")
    ok(sum(l[-1] or 0 for l in linhas[:-1] if isinstance(l[-1], (int, float))) == 4350, "Excel: total por linha soma 4.350,00")

    # 5) PDF
    pg.evaluate("window.__open = window.open; window.open = () => ({ document: { open(){}, write(h){ window.__pdf = h; }, close(){} }, focus(){} })")
    pg.evaluate("financeiroPdf()")
    html = pg.evaluate("window.__pdf").replace("window.print();", "")
    pg.evaluate("window.open = window.__open")
    pdfp = ctx.new_page(); pdfp.set_content(html); pdfp.wait_for_timeout(500)
    pdfp.pdf(path=f"{OUT}/previsao.pdf", prefer_css_page_size=True, print_background=True)
    pdfp.screenshot(path=f"{OUT}/previsao_pdf.png", full_page=True)
    ths = pdfp.eval_on_selector_all("table.tb:first-of-type thead th", "e => e.map(x => x.textContent)")
    ok(ths[:4] == ["Seq.", "Incorporadora (SPE)", "Projeto", "Observação"], "PDF: colunas na ordem certa")
    pdfp.close()

    # 6) Ajustes: tela, marcar/desmarcar, renomear mantendo a escolha
    pg.evaluate("openAjustes('sEmp')"); pg.wait_for_timeout(300)
    pg.locator("#ajOv .aj-box, #ajOv > div").first.screenshot(path=f"{OUT}/ajustes.png")
    est = pg.evaluate("[...document.querySelectorAll('#mgTable tr')].map(tr => [tr.querySelector('input[type=text]').value, tr.querySelector('.mgBr').checked, tr.querySelector('.mgFin').checked])")
    print("  ajustes:", est)
    ok(["Geral", False, False] in est and ["Residencial Delta", True, True] in est, "Ajustes mostram as caixinhas com o estado gravado")
    # TESTE: liga briefing e renomeia para TESTE 2
    tr = pg.locator("#mgTable tr", has=pg.locator("input[value='TESTE']"))
    tr.locator(".mgBr").check()
    tr.locator("input.mgNome").fill("TESTE 2")
    # Residencial Delta: desliga financeiro
    pg.locator("#mgTable tr", has=pg.locator("input[value='Residencial Delta']")).locator(".mgFin").uncheck()
    pg.click("#ajOk"); pg.wait_for_timeout(300)
    cf = pg.evaluate("db.config")
    print("  config:", json.dumps(cf, ensure_ascii=False))
    ok(cf["etiquetas"].get("TESTE 2") == {"br": True, "fin": False}, "Renomear mantém a escolha (TESTE 2: briefing sim, financeiro não)")
    ok(cf["etiquetas"].get("Residencial Delta") == {"br": True, "fin": False}, "Desmarcar 💰 grava a exceção")
    ok("TESTE" not in cf["etiquetas"], "Nome antigo removido")
    ok(cf.get("feriados") == [{"d": "09-08", "nome": "Nossa Senhora da Luz"}], "Feriados preservados")
    ok("Residencial Delta" not in [l["nome"] for l in pg.evaluate("finResumo().linhas")], "Residencial Delta sai da planilha")
    # reabrir: estado volta igual
    pg.evaluate("openAjustes('sEmp')"); pg.wait_for_timeout(200)
    est2 = pg.evaluate("[...document.querySelectorAll('#mgTable tr')].map(tr => [tr.querySelector('input[type=text]').value, tr.querySelector('.mgBr').checked, tr.querySelector('.mgFin').checked])")
    ok(["TESTE 2", True, False] in est2, "Reabrindo Ajustes, a escolha continua")
    pg.locator("#ajOv .aj-box, #ajOv > div").first.screenshot(path=f"{OUT}/ajustes2.png")
    pg.click("#ajCancel")
    # tudo marcado de novo → nada gravado
    pg.evaluate("openAjustes('sEmp')")
    pg.evaluate("document.querySelectorAll('#mgTable .mgBr, #mgTable .mgFin').forEach(c => { if (!c.checked) c.click(); })")
    pg.click("#ajOk"); pg.wait_for_timeout(200)
    ok("etiquetas" not in pg.evaluate("db.config"), "Tudo marcado → nada a gravar (arquivo fica como antes)")

    # 7) sincronização: celular (sem saber da novidade) não apaga a escolha
    m = pg.evaluate("""d => { const base = JSON.parse(JSON.stringify(d)); const remoto = JSON.parse(JSON.stringify(d));
        remoto.atividades.push({ id: 'cel1', titulo: 'do celular', data: '2026-12-11' });
        const local = JSON.parse(JSON.stringify(d)); local.atividades[0].feita = true;
        return mergeDb(base, local, remoto); }""", DB)
    ok(m["config"]["etiquetas"]["Geral"] == {"br": False, "fin": False} and len(m["atividades"]) == 6, "Merge preserva as escolhas e junta as atividades")
    ok(not erros, "PC sem erros de JavaScript " + str(erros))

    # 8) celular
    c = ctx.new_page(); errc = []
    c.on("pageerror", lambda e: errc.append(str(e)))
    c.route("**/config.js", lambda r: r.fulfill(body="", content_type="application/javascript"))
    c.goto(CEL); c.wait_for_timeout(800)
    ok(c.evaluate("APP_VERSAO") == "V1.00.23", "Celular mostra V1.00.23")
    c.evaluate("d => { db = normalizeDb(d); }", DB)
    c.evaluate("abrirBriefings()"); c.wait_for_timeout(200)
    itens = c.eval_on_selector_all(".brl [data-k]", "e => e.map(x => x.dataset.k)")
    ok("Geral" not in itens and "Residencial Alfa" in itens, "Celular: lista de briefings sem Geral")
    txt_cel = open(CEL.replace("file://", ""), encoding="utf-8").read()
    ok("BR_SEMENTES" not in txt_cel and "_LOGO" not in txt_cel, "Celular sem dados de exemplo nem logo")
    ok(not errc, "Celular sem erros de JavaScript " + str(errc))
    b.close()

print("\nRESULTADO:", "TUDO OK" if not falhas else f"{len(falhas)} FALHA(S)")
sys.exit(1 if falhas else 0)
