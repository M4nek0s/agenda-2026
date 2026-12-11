import os, sys, json, datetime, subprocess, shutil
from playwright.sync_api import sync_playwright
import openpyxl

PC = "file://" + os.environ.get("PC_HTML", "/home/claude/agenda-de-atividades.html")
CEL = "file://" + os.environ.get("CEL_HTML", "/home/claude/mobile/site/index.html")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
OUT = os.environ.get("OUT", "/tmp/agenda-testes"); os.makedirs(OUT, exist_ok=True)
falhas = []
def ok(c, m):
    print(("  OK  " if c else "  FALHOU  ") + m)
    if not c: falhas.append(m)

A, B = "Residencial Alfa", "Residencial Beta"
DB = {"versao": 1, "atividades": [{"id": "t0", "titulo": "x", "data": "2026-12-11", "projeto": A}],
  "cores": {A: "#e8618c", B: "#3fb6a8", "Geral": "#9aa4b1"},
  "config": {"etiquetas": {A: {"br": True, "fin": True, "sigla": "ALFA"}, "Geral": {"br": False, "fin": False}}},
  "contratos": {
    "c1": {"projeto": A, "fornecedor": "Arquitetura Exemplo", "descricao": "Projeto legal", "valor": 100000, "reajuste": "INCC", "obs": "obs 1", "criadoEm": "2026-01-01",
           "etapas": [{"id": "e1", "desc": "Entrada", "pct": 10, "valor": 10000, "previsao": "2026-11-01", "lanc": [{"id": "l1", "valor": 10000, "reaj": 0, "data": "2026-11-05", "pago": True, "pagoEm": "2026-11-10"}]},
                      {"id": "e2", "desc": "Estudo preliminar", "pct": 40, "valor": 40000, "previsao": "", "apos": {"de": "e1", "dias": 30}, "agenda": True, "lembrete": "2026-12-20", "lanc": [{"id": "l2", "valor": 20000, "reaj": 150.5, "data": "2026-12-15", "pago": False}]},
                      {"id": "e3", "desc": "Executivo", "pct": 50, "valor": 50000, "previsao": "2027-03-01", "lanc": []}]},
    "c2": {"projeto": B, "fornecedor": "Topografia Exemplo", "descricao": "Levantamento", "valor": 8000, "codigo": "BETA-07", "criadoEm": "2026-02-01",
           "etapas": [{"id": "f1", "desc": "Única", "pct": None, "valor": 8000, "previsao": "2026-12-28", "lanc": []}]}},
  "avulsos": {"v1": {"projeto": B, "descricao": "Certidões", "valor": 350, "data": "2026-12-20", "pago": False},
              "v2": {"projeto": A, "descricao": "Matrícula", "valor": 80, "data": "2026-11-20", "pago": True, "pagoEm": "2026-11-21"}}}
CLOCK = """(() => { const R = Date; const f = new R('2026-12-11T10:00:00').getTime();
  class D extends R { constructor(...a) { if (!a.length) super(f); else super(...a); } static now() { return f; } } window.Date = D; })()"""

def baixar(pg, nome):
    with pg.expect_download() as d: pg.evaluate("fxBaixar()")
    cam = f"{OUT}/{nome}"; d.value.save_as(cam); return cam

def importar(pg, cam):
    pg.evaluate("abrirFinExcel()"); pg.wait_for_timeout(150)
    pg.set_input_files("#fxArq", cam); pg.wait_for_timeout(500)

with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    ctx = br.new_context(viewport={"width": 1366, "height": 768}, accept_downloads=True); ctx.add_init_script(CLOCK)
    pg = ctx.new_page(); erros = []; dlg = []
    pg.on("pageerror", lambda e: erros.append(str(e))); pg.on("dialog", lambda d: (dlg.append(d.message), d.accept()))
    pg.goto(PC); pg.wait_for_timeout(600)
    pg.evaluate("d => { db = normalizeDb(d); rollover(); document.getElementById('overlay').hidden = true; resetUndo(); view.aba = 'gas'; render(); }", DB)
    ok(pg.evaluate("APP_VERSAO") == "V1.00.34", "PC mostra V1.00.34")
    pg.click("#gExcel"); pg.wait_for_timeout(150)
    ok(pg.is_visible("#fxBaixar") and pg.is_visible("#fxImportar"), "Botão 🔁 Excel abre a janela com Baixar e Importar")
    pg.screenshot(path=f"{OUT}/v132_janela.png")

    print("--- baixar")
    cam = baixar(pg, "fin.xlsx")
    wb = openpyxl.load_workbook(cam)
    ok(wb.sheetnames == ["Contratos e etapas", "Pagamentos", "Gastos avulsos", "Instruções", "Listas"], "Abas: " + ", ".join(wb.sheetnames))
    ok(wb["Listas"].sheet_state == "hidden", "Aba Listas escondida")
    ce = wb["Contratos e etapas"]
    cab = [c.value for c in ce[3]]
    ok(cab[0] == "ID (não alterar)" and cab[1] == "Código do contrato" and cab[-1] == "Situação (só informação)", "Cabeçalho da aba Contratos e etapas")
    linhas = [[c.value for c in r] for r in ce.iter_rows(min_row=4) if any(c.value for c in r)]
    for l in linhas: print("   ", l[:16])
    ok(len(linhas) == 4, "4 etapas exportadas")
    ok(linhas[0][1] == "ALFA-01" and linhas[3][1] == "BETA-07", "Códigos: gerado pela sigla (ALFA-01) e o já gravado (BETA-07)")
    ok(linhas[1][12] == 30 or linhas[1][12] == "30", "Etapa 'após': dias = 30")
    ok(str(linhas[1][13]) == "1" and linhas[1][14] == "S", "Etapa 'após a etapa nº 1', cobrar = S")
    ok(linhas[0][9] == "10%" and linhas[0][5] == 100000, "% como texto (10%) e valor do contrato como número")
    ok(len(ce.data_validations.dataValidation) == 2, "Listas suspensas (empreendimento e S/N)")
    pgs = [[c.value for c in r] for r in wb["Pagamentos"].iter_rows(min_row=4) if any(c.value for c in r)]
    ok(len(pgs) == 2 and pgs[0][7] == "S" and pgs[1][6] == 150.5, "Pagamentos exportados (pago S, reajuste)")
    avs = [[c.value for c in r] for r in wb["Gastos avulsos"].iter_rows(min_row=4) if any(c.value for c in r)]
    ok(len(avs) == 2, "Gastos avulsos exportados")
    lst = [c.value for c in wb["Listas"]["A"] if c.value]
    ok(A in lst and B in lst and "Geral" not in lst, "Lista de empreendimentos respeita 💰 (Geral fora)")
    # abre no LibreOffice (confere que o arquivo é válido para um programa de planilha)
    if shutil.which("soffice"):
        r = subprocess.run(["soffice", "--headless", "--convert-to", "csv", "--outdir", OUT, cam], capture_output=True, text=True, timeout=120)
        ok(os.path.exists(f"{OUT}/fin.csv"), "LibreOffice abre e converte a planilha")

    print("--- importar sem mudar nada")
    importar(pg, cam)
    txt = pg.inner_text("#ctBody")
    ok("Nada a importar" in txt and pg.locator("#fxOk").count() == 0, "Planilha igual ao app: nada a importar")

    print("--- importar com mudanças")
    antes = pg.evaluate("JSON.stringify([db.contratos, db.avulsos])")
    n_ativ = pg.evaluate("db.atividades.length")
    ws = wb["Contratos e etapas"]; r0 = 4 + len(linhas)
    # contrato novo NOVO-01 com 2 etapas (30% em data, 70% 45 dias após a 1)
    ws.cell(r0, 2, "NOVO-01"); ws.cell(r0, 3, "residencial beta"); ws.cell(r0, 4, "Sondagem Exemplo"); ws.cell(r0, 5, "Sondagem"); ws.cell(r0, 6, 20000)
    ws.cell(r0, 8, 1); ws.cell(r0, 9, "Mobilização"); c = ws.cell(r0, 10, 0.3); c.number_format = "0%"
    d = ws.cell(r0, 12, datetime.datetime(2027, 1, 15)); d.number_format = "dd/mm/yyyy"; ws.cell(r0, 15, "S")
    ws.cell(r0 + 1, 2, "NOVO-01"); ws.cell(r0 + 1, 8, 2); ws.cell(r0 + 1, 9, "Relatório"); ws.cell(r0 + 1, 10, "70%"); ws.cell(r0 + 1, 13, 45); ws.cell(r0 + 1, 14, 2 - 1)
    # etapa nova no contrato existente BETA-07
    ws.cell(r0 + 2, 2, "BETA-07"); ws.cell(r0 + 2, 8, 2); ws.cell(r0 + 2, 9, "Complemento"); ws.cell(r0 + 2, 11, 1200); ws.cell(r0 + 2, 12, "10/02/2027")
    # empreendimento inexistente
    ws.cell(r0 + 3, 2, "X-01"); ws.cell(r0 + 3, 3, "Residencial Alfaa"); ws.cell(r0 + 3, 4, "Fulano"); ws.cell(r0 + 3, 9, "Etapa"); ws.cell(r0 + 3, 11, 10)
    # apaga a linha da etapa "Executivo" (não pode apagar no app)
    for col in range(1, 19): ws.cell(4 + 2, col).value = None
    # muda o nome da etapa Entrada
    ws.cell(4, 9, "Entrada (sinal)")
    wp = wb["Pagamentos"]
    wp.cell(4, 8, "N")                     # l1 estava pago → desmarcar (precisa confirmar)
    wp.cell(5, 8, "S"); wp.cell(5, 9, "12/12/2026")   # l2 passa a pago
    rp = 6; wp.cell(rp, 2, "NOVO-01"); wp.cell(rp, 3, 1); wp.cell(rp, 5, "20/01/2027")   # valor em branco = saldo
    wa = wb["Gastos avulsos"]; ra = 6
    wa.cell(ra, 2, "ALFA"); wa.cell(ra, 3, "Taxa de alvará"); wa.cell(ra, 4, 900); wa.cell(ra, 5, "30/12/2026"); wa.cell(ra, 6, "N")
    cam2 = f"{OUT}/fin_editada.xlsx"; wb.save(cam2)
    importar(pg, cam2)
    txt = pg.inner_text("#ctBody"); print("   ---\n" + "\n".join("   " + x for x in txt.splitlines()[:60]))
    pg.locator("#ctBody").screenshot(path=f"{OUT}/v132_conferencia.png")
    ok(pg.evaluate("JSON.stringify([db.contratos, db.avulsos])") == antes, "Conferência não grava nada")
    ok("Residencial Alfaa" in txt and "Você quis dizer" in txt, "Empreendimento errado: linha ignorada, com sugestão")
    ok("Contrato novo NOVO-01" in txt and "Etapa nova em BETA-07" in txt, "Mostra contrato novo e etapa nova")
    ok(pg.locator("#fxConfDesp").count() == 1, "Pagamento desmarcado pede confirmação")
    pg.click("#fxOk"); pg.wait_for_timeout(400)              # sem marcar a confirmação
    cs = pg.evaluate("db.contratos"); av = pg.evaluate("db.avulsos")
    c1 = cs["c1"]
    ok(c1["etapas"][0]["lanc"][0]["pago"] is True, "Sem confirmar, o pagamento continua pago")
    ok(c1["etapas"][1]["lanc"][0]["pago"] is True and c1["etapas"][1]["lanc"][0]["pagoEm"] == "2026-12-12", "Pagamento marcado como pago, com a data")
    ok([e["desc"] for e in c1["etapas"]] == ["Entrada (sinal)", "Estudo preliminar", "Executivo"], "Etapa apagada na planilha continua no app; nome alterado")
    ok(c1["codigo"] == "ALFA-01", "Código gravado no contrato")
    novo = [c for c in cs.values() if c.get("codigo") == "NOVO-01"]
    ok(len(novo) == 1, "Contrato novo criado")
    if novo:
        n = novo[0]
        print("   novo:", json.dumps(n, ensure_ascii=False)[:400])
        ok(n["projeto"] == B and n["valor"] == 20000, "Contrato novo: empreendimento (digitado em minúsculas) e valor")
        ok(n["etapas"][0]["valor"] == 6000 and n["etapas"][1]["valor"] == 14000, "Etapas pelo %: 6.000 (30% numérico do Excel) e 14.000 (70% texto)")
        ok(n["etapas"][0]["previsao"] == "2027-01-15", "Data digitada como data do Excel")
        ok(n["etapas"][1]["apos"] == {"de": n["etapas"][0]["id"], "dias": 45}, "Etapa 2: 45 dias após a etapa 1")
        ok(n["etapas"][0]["lanc"][0]["valor"] == 6000 and n["etapas"][0]["lanc"][0]["data"] == "2027-01-20", "Pagamento novo com valor em branco = saldo da etapa")
        ok(pg.evaluate("db.atividades.some(a => a.fin && a.titulo.startsWith('Cobrar entrega: Mobilização'))"), "Cobrar = S criou a atividade na agenda")
    ok([e["desc"] for e in cs["c2"]["etapas"]] == ["Única", "Complemento"] and cs["c2"]["etapas"][1]["previsao"] == "2027-02-10", "Etapa nova no contrato existente")
    taxa = [a for a in av.values() if a["descricao"] == "Taxa de alvará"]
    ok(len(taxa) == 1 and taxa[0]["projeto"] == A, "Gasto avulso novo (empreendimento pela sigla ALFA)")
    ok(not any("X-01" in json.dumps(c) for c in cs.values()), "Contrato com erro não entrou")

    print("--- desfazer")
    pg.evaluate("abrirFinExcel()"); pg.wait_for_timeout(200)
    ok(pg.locator("#fxDesfazer").count() == 1, "Botão Desfazer esta importação aparece")
    pg.click("#fxDesfazer"); pg.wait_for_timeout(300)
    ok(pg.evaluate("JSON.stringify([db.contratos, db.avulsos])") == pg.evaluate("a => JSON.stringify(JSON.parse(a))", antes) or
       json.loads(pg.evaluate("JSON.stringify([db.contratos, db.avulsos])")) == json.loads(antes), "Desfazer volta contratos e avulsos ao estado anterior")
    ok(not pg.evaluate("db.atividades.some(a => a.fin && a.titulo.startsWith('Cobrar entrega: Mobilização'))"), "Desfazer remove a atividade criada pela importação")

    print("--- importar de novo, confirmando o desmarcar")
    importar(pg, cam2); pg.check("#fxConfDesp"); pg.click("#fxOk"); pg.wait_for_timeout(300)
    ok(pg.evaluate("db.contratos.c1.etapas[0].lanc[0].pago") is False, "Com confirmação, o pagamento é desmarcado")
    ok(not erros, "PC sem erros de JavaScript " + str(erros))

    print("--- celular: cópia local no IndexedDB")
    cel = ctx.new_page(); ec = []
    cel.on("pageerror", lambda e: ec.append(str(e)))
    cel.route("**/config.js", lambda r: r.fulfill(body="", content_type="application/javascript"))
    cel.goto(CEL); cel.wait_for_timeout(700)
    ok(cel.evaluate("APP_VERSAO") == "V1.00.23", "Celular mostra V1.00.23")
    cel.evaluate("() => { db = normalizeDb({ versao: 1, atividades: [{ id: 'p1', titulo: 'pequeno', data: '2026-12-11' }] }); guardarCache(); }"); cel.wait_for_timeout(400)
    r = cel.evaluate("async () => { const c = await lerCacheCel(); return [c && c.db.atividades[0].titulo, !!localStorage.getItem(CACHE)]; }")
    ok(r == ["pequeno", True], "Arquivo pequeno: cópia no IndexedDB e também no localStorage")
    cel.evaluate("() => { db = normalizeDb({ versao: 1, atividades: Array.from({ length: 9000 }, (_, i) => ({ id: 'g' + i, titulo: 'atividade grande '.repeat(20) + i, data: '2026-12-11' })) }); guardarCache(); }")
    cel.wait_for_timeout(1500)
    tam = cel.evaluate("JSON.stringify(db).length")
    r = cel.evaluate("async () => { const c = await lerCacheCel(); return [c && c.db.atividades.length, localStorage.getItem(CACHE)]; }")
    ok(r[0] == 9000 and r[1] is None, f"Arquivo grande ({tam/1e6:.1f} milhões de caracteres): fica no IndexedDB (o localStorage não aguentaria)")
    cel.evaluate("""async () => { const d = await idbCel(); await new Promise(r => { const t = d.transaction('kv', 'readwrite'); t.objectStore('kv').delete(CACHE); t.oncomplete = r; });
      localStorage.setItem(CACHE, JSON.stringify({ db: { versao: 1, atividades: [{ id: 'v', titulo: 'cópia antiga' }] } })); }""")
    ok(cel.evaluate("async () => (await lerCacheCel()).db.atividades[0].titulo") == "cópia antiga", "Quem atualizar da V1.00.22 ainda acha a cópia antiga")
    ok(not ec, "Celular sem erros de JavaScript " + str(ec))
    br.close()
print("\nRESULTADO:", "TUDO OK" if not falhas else f"{len(falhas)} FALHA(S)")
sys.exit(1 if falhas else 0)
