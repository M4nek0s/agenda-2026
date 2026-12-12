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
T = "2026-12-11"
ativ = [
  {"id": "f1", "titulo": "Pedir análise de risco", "projeto": A, "data": T, "foco": True},
  {"id": "f2", "titulo": "Elaborar o estudo de viabilidade com a seguradora, conferir todas as cláusulas da apólice e mandar para o jurídico revisar antes da assinatura", "projeto": B, "data": T},
  {"id": "f3", "titulo": "Registrar a convenção de condomínio", "projeto": G, "data": "2026-12-08"},
  {"id": "f4", "titulo": "Concluída hoje", "projeto": A, "data": T, "feita": True, "concluidaEm": "2026-12-11T09:00:00"},
  {"id": "w1", "titulo": "Análise do projeto legal com todas as pranchas revisadas e o memorial descritivo atualizado", "projeto": A, "data": T,
   "aguardando": {"quem": "PREFEITURA MUNICIPAL DE CURITIBA", "desde": "2026-12-02", "ate": "2026-12-05"}},
  {"id": "w2", "titulo": "Minuta do contrato", "projeto": B, "data": T, "aguardando": {"quem": "JURÍDICO", "desde": "2026-12-09", "ate": "2026-12-11"}},
  {"id": "w3", "titulo": "Retorno da vistoria", "projeto": G, "data": T, "aguardando": {"quem": "ENGENHARIA", "desde": "2026-12-11", "ate": "2026-12-18"}},
  {"id": "m1", "titulo": "Validade do alvará", "projeto": A, "data": "2026-12-14", "tipo": "marco"},
  {"id": "m2", "titulo": "Aprovação dos Bombeiros", "projeto": B, "data": "2027-02-01", "tipo": "marco"},
  {"id": "c1", "titulo": "Cobrar entrega: Levantamento — Topografia Exemplo", "projeto": B, "data": "2026-12-15", "fin": {"c": "k1", "e": "e2", "d": "2026-12-15"}},
]
ativ += [{"id": f"x{i}", "titulo": f"Atividade de teste número {i}", "projeto": [A, B, G][i % 3], "data": T} for i in range(14)]
DB = {"versao": 1, "atividades": ativ, "cores": {A: "#4b7fd1", B: "#c98420", G: "#3d9b59"},
  "contratos": {"k1": {"projeto": B, "fornecedor": "Topografia Exemplo", "valor": 20000, "etapas": [
      {"id": "e1", "desc": "Mobilização", "pct": 20, "valor": 4000, "previsao": "2026-12-16", "lanc": []},
      {"id": "e2", "desc": "Levantamento", "pct": 40, "valor": 8000, "previsao": "2027-01-20", "lanc": [], "agenda": True},
      {"id": "e3", "desc": "Entrega final", "pct": 40, "valor": 8000, "previsao": "2027-04-01", "lanc": []}]}},
  "config": {"etiquetas": {A: {"br": True, "fin": True, "sigla": "ALFA"}, B: {"br": True, "fin": True, "sigla": "BETA"}, G: {"br": True, "fin": True, "sigla": "GAMA"}}}}
CLOCK = """(() => { const R = Date; const f = new R('2026-12-11T10:00:00').getTime();
  class D extends R { constructor(...a) { if (!a.length) super(f); else super(...a); } static now() { return f; } } window.Date = D; })()"""

with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    for W, H in [(1366, 768), (1920, 1080)]:
        print(f"--- tela {W}x{H}")
        ctx = br.new_context(viewport={"width": W, "height": H}, locale="pt-BR"); ctx.add_init_script(CLOCK)
        pg = ctx.new_page(); erros = []
        pg.on("pageerror", lambda e: erros.append(str(e))); pg.on("dialog", lambda d: d.accept())
        pg.goto(PC); pg.wait_for_timeout(600)
        pg.evaluate("d => { db = normalizeDb(d); rollover(); document.getElementById('overlay').hidden = true; resetUndo(); render(); }", DB)
        pg.wait_for_timeout(200)
        ok(pg.evaluate("APP_VERSAO") == "V1.00.37", "PC mostra V1.00.37")
        ok(pg.evaluate("document.body.classList.contains('painel')"), "Painel é a tela principal")
        ok(pg.evaluate("!document.getElementById('nav3') && !document.getElementById('d3PrevW')"), "Faixa antiga de navegação e botões de semana saíram")
        ok(pg.evaluate("document.querySelectorAll('#cal .day').length") == 1, "Centro mostra só o dia")
        box = lambda s: pg.evaluate(f"(() => {{ const r = document.querySelector('{s}').getBoundingClientRect(); return [Math.round(r.x), Math.round(r.width), Math.round(r.y)]; }})()")
        ag, rd = box("#agCol"), box("#rdCol")
        ok(ag[1] == 330 and rd[1] == 330 and ag[0] == 0 and rd[0] + rd[1] == W, f"Colunas laterais de 330px nas bordas ({ag}, {rd})")
        ok(pg.evaluate("document.documentElement.scrollWidth") <= W, "Sem barra de rolagem horizontal")
        tb = pg.evaluate("(() => { const t = document.querySelector('.topbar'); return [t.scrollWidth, t.clientWidth, [...t.children].every(c => c.getBoundingClientRect().right <= innerWidth + 1)]; })()")
        ok(tb[0] <= tb[1] and tb[2], f"Barra do topo cabe na tela {tb}")
        # ⏳ esquerda
        ok(pg.evaluate("document.querySelectorAll('#agCol .item').length") == 3, "⏳ Aguardando: 3 pedidos na coluna da esquerda")
        ok(pg.evaluate("findTask(document.querySelector('#agCol .item').dataset.id).titulo").startswith("Análise do projeto legal"), "Atrasado aparece primeiro")
        ok("1 atrasado" in pg.inner_text("#agCol h2"), "Cabeçalho mostra 1 atrasado")
        ok(pg.evaluate("!document.querySelector('#cal .wait-sep') && !document.querySelector('#cal .item.waiting')"), "⏳ não se repete no centro")
        ok(pg.evaluate("(() => { const l = [...document.querySelectorAll('#cal .day.today .items > li')]; const iAdd = l.findIndex(x => x.classList.contains('add-row')), iDone = l.findIndex(x => x.classList.contains('done-sep')); return iAdd > 0 && iDone > iAdd && l[iDone + 1].dataset.id === 'f4'; })()"),
           "Concluídas continuam no fim, com '+ nova atividade' antes delas")
        # uma linha
        hs = pg.evaluate("[...document.querySelectorAll('#cal .item .l1, #agCol .item .l1')].map(e => Math.round(e.getBoundingClientRect().height))")
        ok(max(hs) <= 22, f"Cada atividade em uma linha só (maior altura {max(hs)}px)")
        wl = pg.evaluate("[...document.querySelectorAll('#agCol .wait-line')].map(e => Math.round(e.getBoundingClientRect().height))")
        ok(max(wl) <= 18, "Linha 'aguardando…' também em uma linha só")
        cort = pg.evaluate("(() => { const e = document.querySelector('#cal .item[data-id=f2] .tt'); return [e.scrollWidth > e.clientWidth, getComputedStyle(e).textOverflow]; })()")
        ok(cort == [True, "ellipsis"] or W > 1366, "Texto grande é cortado com '…'")
        rh = pg.evaluate("[...document.querySelectorAll('#rdCol .rd')].map(e => Math.round(e.getBoundingClientRect().height))")
        ok(max(rh) <= 28, "Coluna da direita em uma linha por item")
        # dica rápida
        pg.hover("#cal .item[data-id=f2] .tt", position={"x": 5, "y": 5}); pg.wait_for_timeout(250)
        d = pg.evaluate("[getComputedStyle(dica).display, dica.textContent]")
        ok(d[0] == "block" and "mandar para o jurídico revisar" in d[1], "Texto inteiro aparece ao passar o mouse (em 0,25 s)")
        pg.mouse.move(W / 2, H - 5); pg.wait_for_timeout(50)
        ok(pg.evaluate("getComputedStyle(dica).display") == "none", "Dica some ao tirar o mouse")
        if W == 1366: pg.screenshot(path=f"{OUT}/v136_painel_1366.png")
        # V1.00.36: barra do dia em uma linha, sem barras de rolagem, laterais apagadas
        ok(pg.evaluate("getComputedStyle(document.getElementById('wkHead')).display") == "none", "Sem a linha 'HOJE · SEXTA' separada")
        cab = pg.inner_text("#cal .dh")
        ok("HOJE · SEXTA, 11 DEZ" in cab and "17 a fazer · 2 feitas" in cab, f"Barra do dia em uma linha ({cab!r})")
        ok(pg.evaluate("Math.round(document.querySelector('#cal .dh').getBoundingClientRect().height)") <= 32, "Barra do dia com uma linha só de altura")
        ok(pg.evaluate("[getComputedStyle(document.documentElement).scrollbarWidth, getComputedStyle(agCol).scrollbarWidth, getComputedStyle(rdCol).scrollbarWidth]") == ["none"] * 3, "Sem barras de rolagem (página e colunas)")
        op = pg.evaluate("[...document.querySelectorAll('#agCol .item')].map(li => [findTask(li.dataset.id).titulo.slice(0, 8), getComputedStyle(li).opacity])")
        ok(op[0][1] == "1" and op[1][1] == "1" and op[2][1] == "0.5", f"⏳: atrasado e previsto para hoje acesos, o resto apagado {op}")
        ok(pg.evaluate("[...document.querySelectorAll('#rdCol .rd')].every(r => getComputedStyle(r).opacity === '0.5')"), "Direita apagada (nada vence hoje nos dados do teste)")
        lado0 = pg.evaluate("agCol.getBoundingClientRect().width")
        pg.click("#cal .dh .wbtn[data-w='1']"); pg.wait_for_timeout(100)
        ok(pg.evaluate("agCol.getBoundingClientRect().width") == lado0 - 20, "+ deixa o dia mais largo (laterais 20px mais estreitas)")
        pg.click("#cal .dh .wbtn[data-w='-1']"); pg.wait_for_timeout(100)
        # direita
        rdt = pg.evaluate("document.getElementById('rdCol').textContent")
        ok("Pagamentos (90 dias)" in rdt and "Mobilização" in rdt and "Levantamento" in rdt and "Entrega final" not in rdt, "Pagamentos: 90 dias (16/12 e 20/01 entram, 01/04 não)")
        ok("Levantamento — Topografia Exemplo" in rdt, "Entregas a cobrar")
        ok("Validade do alvará" in rdt and "Bombeiros" in rdt, "Próximos marcos")
        pg.evaluate("view.pagDias = 30; render()")
        rdt = pg.evaluate("document.getElementById('rdCol').textContent")
        ok("Pagamentos (30 dias)" in rdt and "Mobilização" in rdt and "Levantamento" not in rdt.split("Entregas")[0], "Período de 30 dias respeitado")
        pg.evaluate("view.pagDias = 90; render()")
        # navegação
        ok(pg.input_value("#dData") == T, "Campo de data mostra o dia aberto")
        pg.click("#dNext"); ok(pg.evaluate("centro3") == "2026-12-12", "dia › avança")
        pg.click("#dPrev"); pg.click("#dPrev"); ok(pg.evaluate("centro3") == "2026-12-10", "‹ dia volta")
        pg.focus("#dData"); pg.keyboard.type("10102030"); pg.keyboard.press("Enter"); pg.wait_for_timeout(100)
        ok(pg.evaluate("centro3") == "2030-10-10", "Digitar 10/10/2030 + Enter vai para o dia")
        ok("QUINTA, 10 OUT 2030" in pg.inner_text("#cal .dh"), "Centro mostra QUINTA, 10 OUT 2030")
        pg.click("#goToday"); ok(pg.evaluate("centro3") == T and pg.input_value("#dData") == T, "Hoje volta")
        pg.keyboard.press("ArrowRight"); ok(pg.evaluate("centro3") == "2026-12-12", "Seta → continua funcionando")
        pg.click("#goToday")
        pg.click("#rdCol .rd[data-dia='2026-12-14']"); ok(pg.evaluate("centro3") == "2026-12-14", "Clicar num marco vai para o dia dele")
        pg.click("#goToday")
        # concluir pela coluna da esquerda
        w2 = pg.evaluate("db.atividades.find(a => a.titulo === 'Minuta do contrato' && a.aguardando).id")
        pg.click(f"#agCol .item[data-id='{w2}'] .check"); pg.wait_for_timeout(200)
        ok(pg.evaluate(f"findTask('{w2}').feita") and pg.evaluate("document.querySelectorAll('#agCol .item').length") == 2, "Concluir na coluna ⏳ funciona")
        # modos
        pg.click("#modoBtn"); ok(pg.evaluate("view.modo") == "3d" and pg.evaluate("document.querySelectorAll('#cal .day').length") == 3 and not pg.evaluate("document.body.classList.contains('painel')"), "Botão de modo: 3 dias")
        pg.click("#modoBtn"); ok(pg.evaluate("view.modo") == "semana" and pg.evaluate("document.getElementById('dPrev').hidden"), "Botão de modo: semana")
        pg.click("#modoBtn"); ok(pg.evaluate("view.modo") == "painel", "Botão de modo: volta ao painel")
        ok(not erros, "Sem erros de JavaScript " + str(erros[:2]))
        ctx.close()
    # quem já usava o modo 3 dias passa para o painel (uma vez)
    ctx = br.new_context(viewport={"width": 1366, "height": 768}); ctx.add_init_script(CLOCK)
    pg = ctx.new_page(); pg.goto(PC); pg.wait_for_timeout(300)
    pg.evaluate("localStorage.setItem(VIEW_KEY, JSON.stringify({ modo: '3d', antes: 0, depois: 6 }))"); pg.reload(); pg.wait_for_timeout(400)
    ok(pg.evaluate("view.modo") == "painel", "Quem usava 3 dias abre no painel")
    pg.evaluate("view.modo = '3d'; saveView()"); pg.reload(); pg.wait_for_timeout(400)
    ok(pg.evaluate("view.modo") == "3d", "Depois disso, a escolha do botão de modo é respeitada")
    br.close()
print("\nRESULTADO: " + ("TUDO OK" if not falhas else f"{len(falhas)} FALHA(S): {falhas}"))
sys.exit(1 if falhas else 0)
