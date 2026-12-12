# Celular V1.00.24: tela de tablet deitado (painel em 3 colunas). Celular e tablet em pé continuam iguais.
import os, sys
from playwright.sync_api import sync_playwright

CEL = "file://" + os.environ.get("CEL_HTML", "/home/claude/mobile/site/index.html")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
OUT = os.environ.get("OUT", "/tmp/agenda-testes"); os.makedirs(OUT, exist_ok=True)
falhas = []
def ok(c, m):
    print(("  OK  " if c else "  FALHOU  ") + m)
    if not c: falhas.append(m)

CLOCK = """(() => { const R = Date; const f = new R('2026-12-11T10:00:00').getTime();
  class D extends R { constructor(...a) { if (!a.length) super(f); else super(...a); } static now() { return f; } } window.Date = D; })()"""
A, B, C, D = "Residencial Alfa", "Residencial Beta", "Residencial Gama", "Residencial Delta"
def at(i, tit, p, data, **k): return dict(id=f"a{i}", titulo=tit, projeto=p, data=data, **k)
DB = {"versao": 1, "cores": {A: "#6fb3ff", B: "#f39a2e", C: "#5fc77a", D: "#e8618c"},
  "config": {"etiquetas": {A: {"sigla": "ALFA"}, B: {"sigla": "BETA"}, C: {"sigla": "GAMA"}, D: {"sigla": "DELT"}}},
  "atividades": [
    at(1, "Conferir minuta da convenção de condomínio", A, "2026-12-11", foco=True),
    at(2, "Enviar memorial descritivo ao cartório", A, "2026-12-11"),
    at(3, "Pedir certidões negativas da SPE", B, "2026-12-11", prazo="2026-12-15"),
    at(5, "Agendar vistoria do Corpo de Bombeiros", C, "2026-12-11"),
    at(7, "Responder e-mail da construtora sobre o habite-se", D, "2026-12-11"),
    at(9, "Reunião semanal com os diretores", None, "2026-12-11", feita=True, feitaEm="2026-12-11"),
    at(20, "Análise do projeto legal", A, "2026-12-01", aguardando=dict(quem="PREFEITURA", desde="2026-12-02", ate="2026-12-09")),
    at(21, "Minuta do contrato de permuta", B, "2026-12-09", aguardando=dict(quem="JURÍDICO", desde="2026-12-09", ate="2026-12-11")),
    at(22, "Retorno da vistoria", C, "2026-12-10", aguardando=dict(quem="ENGENHARIA", desde="2026-12-10", ate="2026-12-16")),
    at(30, "Assinar contrato da sondagem", B, "2026-12-14"),
    at(31, "Conferir boletos do IPTU", A, "2026-12-14"),
    at(33, "Revisar briefing do Residencial Gama", C, "2026-12-17"),
    at(35, "Protocolar pedido de CNO", A, "2026-12-22"),
    at(36, "Fora dos 30 dias", C, "2027-02-05"),
    at(40, "Validade do alvará", A, "2026-12-14", tipo="marco", aviso=30),
    at(41, "Aprovação dos Bombeiros", B, "2027-01-20", tipo="marco", aviso=15),
  ]}

def abrir(br, w, h, nome, esc=1):
    ctx = br.new_context(viewport={"width": w, "height": h}, screen={"width": w, "height": h}, device_scale_factor=esc, has_touch=True)
    ctx.add_init_script(CLOCK)
    pg = ctx.new_page(); erros = []; pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.route("**/config.js", lambda r: r.fulfill(body="", content_type="application/javascript"))
    pg.route("https://**", lambda r: r.abort())
    pg.goto(CEL); pg.wait_for_timeout(500)
    pg.evaluate("d => { db = normalizeDb(d); document.getElementById('setup').hidden = true; setSync('', ''); render(); }", DB)
    pg.wait_for_timeout(200)
    pg.screenshot(path=f"{OUT}/cel24_{nome}.png")
    return pg, erros

with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    print("Tablet deitado (Xiaomi Pad 6 ≈ 1280 x 800)")
    pg, er = abrir(br, 1280, 800, "tablet_deitado")
    ok(pg.evaluate("APP_VERSAO") == "V1.00.24", "Celular mostra V1.00.24")
    ok(pg.evaluate("document.documentElement.classList.contains('tab')"), "Reconhece o tablet deitado")
    ok(pg.locator("main.painel > section.col").count() == 3, "Painel com 3 colunas")
    ok(not pg.is_visible("#tabs"), "Abas de baixo escondidas no tablet")
    ok(pg.is_visible("#tBusca"), "Botão 🔎 Buscar no topo")
    esq = pg.inner_text("section.wcol")
    ok("Análise do projeto legal" in esq and "Retorno da vistoria" in esq and "1 atrasado" in esq, "Esquerda: ⏳ aguardando com o aviso de atrasado")
    ok(esq.index("Análise") < esq.index("Minuta") < esq.index("Retorno"), "Esquerda: ordem pelo prazo da resposta")
    cen = pg.inner_text("section.centro")
    ok("HOJE · SEXTA, 11 DEZ" in cen and "a fazer" in cen, "Centro: barra do dia de hoje")
    ok("Conferir minuta" in cen and "Validade do alvará" in cen, "Centro: atividades e marcos de hoje")
    ok("Assinar contrato da sondagem" not in cen, "Centro: não mostra dias futuros")
    dirt = pg.inner_text("section.col:nth-child(3)")
    ok("Validade do alvará" in dirt and "Aprovação dos Bombeiros" in dirt, "Direita: próximos marcos")
    ok("Assinar contrato da sondagem" in dirt and "Protocolar pedido de CNO" in dirt, "Direita: próximos 30 dias")
    ok("Fora dos 30 dias" not in dirt, "Direita: nada depois de 30 dias")
    ok(dirt.index("segunda, 14/12") < dirt.index("quinta, 17/12"), "Direita: separado por dia, em ordem")
    ok(pg.evaluate("document.documentElement.scrollHeight <= innerHeight + 1"), "A página não rola: cada coluna rola sozinha")
    ok(pg.evaluate("[...document.querySelectorAll('main.painel .col')].every(c => c.getBoundingClientRect().bottom <= innerHeight + 1)"), "Colunas cabem na tela")
    # tocar: concluir pela coluna da direita e abrir pela esquerda
    pg.locator("section.col:nth-child(3) .row", has_text="Assinar contrato da sondagem").locator(".ck").click(); pg.wait_for_timeout(150)
    ok(pg.evaluate("db.atividades.find(a => a.titulo === 'Assinar contrato da sondagem').feita === true"), "Concluir pela coluna da direita funciona")
    ok("Assinar contrato da sondagem" not in pg.inner_text("section.col:nth-child(3)"), "Concluída sai dos próximos 30 dias")
    pg.locator("section.wcol .row", has_text="Retorno da vistoria").locator(".ct").click(); pg.wait_for_timeout(150)
    ok(pg.is_visible("#sheet") and "Retorno da vistoria" in pg.input_value("#eTit"), "Tocar no aguardando abre a atividade")
    box = pg.locator("#sh").bounding_box()
    ok(box["width"] <= 710 and abs(box["x"] + box["width"] / 2 - 640) < 3, "Janela da atividade centralizada no tablet")
    pg.screenshot(path=f"{OUT}/cel24_tablet_janela.png")
    pg.click("#eCancel"); pg.wait_for_timeout(150)
    pg.locator(".mrow", has_text="Aprovação dos Bombeiros").click(); pg.wait_for_timeout(150)
    ok(pg.is_visible("#sheet") and "Aprovação dos Bombeiros" in pg.input_value("#eTit"), "Tocar no marco abre o marco")
    pg.click("#eCancel"); pg.wait_for_timeout(150)
    # busca e volta ao painel
    pg.click("#tBusca"); pg.wait_for_timeout(150)
    ok(pg.is_visible("#q") and pg.inner_text("#tBusca") == "📅 Painel", "🔎 abre a busca e o botão vira 📅 Painel")
    pg.fill("#q", "vistoria"); pg.wait_for_timeout(150)
    ok("Retorno da vistoria" in pg.inner_text("#res"), "Busca funciona no tablet")
    pg.click("#tBusca"); pg.wait_for_timeout(150)
    ok(pg.locator("main.painel > section.col").count() == 3, "📅 Painel volta às 3 colunas")
    # outro dia
    pg.click("#next"); pg.wait_for_timeout(150)
    ok("SÁBADO, 12 DEZ" in pg.inner_text("section.centro") and "AMANHÃ" in pg.inner_text("section.centro"), "Trocar de dia muda o centro")
    pg.click("#prev"); pg.wait_for_timeout(150)
    # virar o tablet (em pé) e voltar
    pg.set_viewport_size({"width": 800, "height": 1280}); pg.wait_for_timeout(200)
    ok(not pg.evaluate("document.documentElement.classList.contains('tab')") and pg.is_visible("#tabs"), "Tablet em pé: volta à tela do celular")
    ok(pg.locator("main.painel").count() == 0, "Tablet em pé: sem painel")
    pg.screenshot(path=f"{OUT}/cel24_tablet_em_pe.png")
    pg.click("#tabs [data-t=wait]"); pg.wait_for_timeout(100)
    pg.set_viewport_size({"width": 1280, "height": 800}); pg.wait_for_timeout(200)
    ok(pg.locator("main.painel > section.col").count() == 3, "Deitou de novo (estando na aba ⏳): volta ao painel")
    ok(not er, "Tablet sem erros de JavaScript " + str(er))

    print("Celular (em pé e deitado)")
    pg, er = abrir(br, 412, 860, "celular")
    ok(not pg.evaluate("document.documentElement.classList.contains('tab')") and pg.is_visible("#tabs") and not pg.is_visible("#tBusca"), "Celular em pé: tela de sempre")
    ok("7 pendentes" in pg.inner_text("main") or "pendente" in pg.inner_text("main"), "Celular: lista do dia como antes")
    ok(pg.evaluate("[...document.querySelectorAll('main *')].every(e => e.getBoundingClientRect().right <= innerWidth + 1)"), "Celular: nada passa da largura da tela")
    ok(not er, "Celular sem erros de JavaScript " + str(er))
    ctx = br.new_context(viewport={"width": 915, "height": 412}, screen={"width": 412, "height": 915}); ctx.add_init_script(CLOCK)
    pg = ctx.new_page(); pg.route("**/config.js", lambda r: r.fulfill(body="", content_type="application/javascript")); pg.route("https://**", lambda r: r.abort())
    pg.goto(CEL); pg.wait_for_timeout(400)
    pg.evaluate("d => { db = normalizeDb(d); document.getElementById('setup').hidden = true; render(); }", DB)
    ok(not pg.evaluate("document.documentElement.classList.contains('tab')"), "Celular deitado não vira painel")
    br.close()
print("\nRESULTADO:", "TUDO OK" if not falhas else f"{len(falhas)} FALHA(S)")
sys.exit(1 if falhas else 0)
