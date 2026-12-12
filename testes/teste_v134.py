"""V1.00.34: ⏳ Aguardando abre numa janela no centro (sem a coluna da esquerda) e o que muda nela
muda na agenda; aviso do backup em português quando a pasta ou o HTML mudam de lugar. Só dados fictícios."""
import os
PC = "file://" + os.environ.get("PC_HTML", "/home/claude/agenda-de-atividades.html")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
from playwright.sync_api import sync_playwright

OUT = os.environ.get('OUT', '/tmp/agenda-testes'); os.makedirs(OUT, exist_ok=True)
falhas = []
def ok(c, m):
    print(("  OK  " if c else "  FALHOU  ") + m)
    if not c: falhas.append(m)

W = lambda quem, desde, ate: {"quem": quem, "desde": desde, "ate": ate}
DB = {"versao": 1, "atividades": [
    {"id": "w1", "titulo": "Acompanhar análise do projeto legal", "projeto": "Residencial Alfa", "data": "2026-12-11", "aguardando": W("PREFEITURA", "2026-12-08", "2026-12-10")},
    {"id": "w2", "titulo": "Receber minuta do contrato", "projeto": "Residencial Beta", "data": "2026-12-11", "aguardando": W("JURÍDICO", "2026-12-10", "2026-12-11")},
    {"id": "w3", "titulo": "Retorno da vistoria", "projeto": "Residencial Alfa", "data": "2026-12-11", "aguardando": W("ENGENHARIA", "2026-12-11", "2026-12-18")},
    {"id": "n1", "titulo": "Atividade comum", "projeto": "Residencial Beta", "data": "2026-12-11"},
], "cores": {"Residencial Alfa": "#2e7df3", "Residencial Beta": "#f39a2e"}}

FAKES = """() => {
  const nf = () => { throw new DOMException("A requested file or directory could not be found at the time an operation was processed.", "NotFoundError"); };
  const arqs = new Map();
  window.bkArqs = arqs;
  window.pastaBk = { name: "Backup", kind: "directory", queryPermission: async () => "granted", requestPermission: async () => "granted",
    getFileHandle: async (n, o) => { if (!arqs.has(n) && !(o && o.create)) nf();
      return { getFile: async () => arqs.get(n), createWritable: async () => ({ write: async b => arqs.set(n, b), close: async () => {} }) }; },
    removeEntry: async n => arqs.delete(n), entries: async function* () { for (const n of arqs.keys()) yield [n, { kind: "file" }]; } };
  window.pastaSumida = { name: "Backup antigo", kind: "directory", queryPermission: async () => "granted", requestPermission: async () => "granted",
    getFileHandle: async () => nf(), removeEntry: async () => nf(), entries: async function* () {} };
  window.appSumido = { name: "agenda-de-atividades.html", kind: "file", queryPermission: async () => "granted", requestPermission: async () => "granted", getFile: async () => nf() };
  window.appNovo = { name: "agenda-de-atividades.html", kind: "file", queryPermission: async () => "granted", requestPermission: async () => "granted",
    getFile: async () => new File(['const APP_VERSAO = "V1.00.34";'], "agenda-de-atividades.html", { type: "text/html" }) };
  window.showOpenFilePicker = async () => [appNovo];
  const idbOriginal = idbSet;
  idbSet = (k, v) => ["appHandle", "backupDir"].includes(k) ? Promise.resolve() : idbOriginal(k, v);
}"""

with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    for (w, h) in [(1366, 768), (1920, 1080)]:
        ctx = br.new_context(viewport={"width": w, "height": h})
        ctx.add_init_script("""(() => { const R = Date; const f = new R('2026-12-11T09:30:00').getTime();
          class D extends R { constructor(...a) { if (!a.length) super(f); else super(...a); } static now() { return f; } } window.Date = D; })()""")
        pg = ctx.new_page(); erros = []; dialogos = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        pg.on("dialog", lambda d: (dialogos.append(d.message), d.dismiss()))
        pg.goto(PC); pg.wait_for_timeout(600)
        pg.evaluate("d => { db = normalizeDb(d); rollover(); document.getElementById('overlay').hidden = true; view.modo = '3d'; render(); }", DB)
        print(f"--- tela {w}x{h}")   # modo 3 dias (desde a V1.00.35 o modo painel tem a sua própria coluna ⏳, testada no teste_v136)
        if w == 1366: ok(pg.evaluate("APP_VERSAO") == "V1.00.37", "PC mostra V1.00.37")
        # sem a coluna da esquerda
        ok(not pg.locator("#side").is_visible(), "Coluna ⏳ da esquerda não aparece mais")
        cx = pg.locator("#cal").bounding_box()["x"]
        ok(cx < 5, f"Agenda usa a largura toda (começa em x={round(cx)})")
        ok("(3)" in pg.locator("#toggleSide").inner_text(), "Botão ⏳ mostra a contagem (3)")
        ok(pg.locator("#cfLat").count() == 0, "Opção 'Mostrar o painel Aguardando' saiu dos Ajustes")
        # abrir a janela
        pg.click("#toggleSide"); pg.wait_for_timeout(200)
        bx = pg.locator("#side").bounding_box()
        print("  janela:", {k: round(v) for k, v in bx.items()})
        ok(pg.locator("#side").is_visible() and pg.locator("#aguardBg").is_visible(), "⏳ abre a janela com fundo escurecido")
        ok(abs((bx["x"] + bx["width"] / 2) - w / 2) < 3 and abs((bx["y"] + bx["height"] / 2) - h / 2) < 3, "Janela no centro da tela")
        ok(bx["width"] >= min(880, w * .9) - 2 and bx["height"] <= h * .87, "Janela larga, sem passar da tela")
        I = pg.evaluate("() => Object.fromEntries(db.atividades.filter(a => a.aguardando && !a.feita).map(a => [a.titulo, a.id]))")
        w1, w2, w3 = I["Acompanhar análise do projeto legal"], I["Receber minuta do contrato"], I["Retorno da vistoria"]
        ids = pg.evaluate("[...document.querySelectorAll('#side .item')].map(e => e.dataset.id)")
        ok(sorted(ids) == sorted([w1, w2, w3]) and ids[0] == w1, "Mostra só os aguardando, o mais urgente primeiro")
        txt = pg.locator("#side").inner_text()
        ok("aguardando PREFEITURA" in txt and "Atividade comum" not in txt, "Texto do aguardando aparece; atividade comum não")
        pg.screenshot(path=f"{OUT}/v134_aguardando_{w}.png")
        # clicar no 'aguardando…' abre a janelinha por cima; Esc fecha só ela
        pg.click(f"#side .item[data-id='{w3}'] .wait-line"); pg.wait_for_timeout(200)
        ok(pg.locator(".pop").count() == 1 and pg.locator(".pop").is_visible(), "Clicar em 'aguardando…' abre a janelinha de edição por cima")
        pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
        ok(pg.locator(".pop").count() == 0 and pg.locator("#side").is_visible(), "Esc fecha a janelinha e a janela ⏳ continua aberta")
        # concluir dentro da janela muda a agenda
        pg.click(f"#side .item[data-id='{w2}'] .check"); pg.wait_for_timeout(300)
        ok(pg.evaluate(f"!!findTask('{w2}').feita"), "Concluir na janela marca a atividade como feita")
        ok(pg.locator(f"#side .item[data-id='{w2}']").count() == 0, "Ela sai da janela ⏳")
        ok(pg.evaluate("[...document.querySelectorAll('#cal .item.done')].some(e => e.textContent.includes('Receber minuta'))"), "E aparece concluída na agenda atrás")
        ok("(2)" in pg.locator("#toggleSide").inner_text(), "Contagem do botão cai para (2)")
        # abrir 📝 a partir da janela: a janela 📝 fica por cima
        pg.evaluate(f"() => openDetails(document.querySelector('#side .item[data-id=\\'{w1}\\']'), findTask('{w1}'))"); pg.wait_for_timeout(250)
        ok(pg.locator(".det-modal").is_visible(), "📝 abre por cima da janela ⏳")
        pg.fill("#dObs", "Ligar na segunda"); pg.click("#dSave"); pg.wait_for_timeout(200)
        ok(pg.evaluate(f"findTask('{w1}').obs") == "Ligar na segunda" and pg.locator("#side").is_visible(), "Salvar no 📝 grava e volta para a janela ⏳")
        # Esc fecha a janela
        pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
        ok(not pg.locator("#side").is_visible(), "Esc fecha a janela ⏳")
        # filtro do topo
        pg.select_option("#filtro", "Residencial Alfa"); pg.wait_for_timeout(150)
        pg.click("#toggleSide"); pg.wait_for_timeout(150)
        ids = pg.evaluate("[...document.querySelectorAll('#side .item')].map(e => e.dataset.id)")
        ok(sorted(ids) == sorted([w1, w3]) and "só Residencial Alfa" in pg.locator("#side").inner_text(), "Respeita o filtro de empreendimento")
        # clicar fora fecha; ✕ fecha
        pg.mouse.click(8, h - 8); pg.wait_for_timeout(150)
        ok(not pg.locator("#side").is_visible(), "Clicar fora fecha")
        pg.click("#toggleSide"); pg.click("#aguardX"); pg.wait_for_timeout(150)
        ok(not pg.locator("#side").is_visible(), "✕ fecha")
        pg.select_option("#filtro", ""); pg.wait_for_timeout(100)

        if w == 1366:
            print("--- backup")
            pg.evaluate(FAKES)
            # HTML mudou de lugar
            pg.evaluate("async () => { backupDir = pastaBk; appHandle = appSumido; await backupIfNeeded(); }")
            ok(pg.evaluate("backupState") == "ok", "Backup da lista funciona")
            pg.evaluate("() => openBackup()"); pg.wait_for_timeout(150)
            ok(not pg.locator("#bkErro").is_visible(), "Sem aviso quando está tudo certo")
            pg.click("#bkNow"); pg.wait_for_timeout(300)
            ok(not dialogos, "Nenhuma caixa de alerta em inglês" + (f": {dialogos}" if dialogos else ""))
            t = pg.locator("#bkErro").inner_text() if pg.locator("#bkErro").count() else ""
            print("  aviso:", t.replace("\n", " | "))
            ok("Não consegui copiar o app (HTML)." in t and "Cópia do app (HTML) no backup" in t and "Escolher o arquivo do app" in t, "Aviso em português explica como resolver (HTML)")
            ok("requested file" not in t, "Texto técnico em inglês não aparece")
            pg.locator(".bk-pop").screenshot(path=f"{OUT}/v134_backup_app.png")
            pg.click("#bkAppDeNovo"); pg.wait_for_timeout(400)
            ok(pg.evaluate("appHandle === appNovo") and pg.evaluate("bkArqs.has(`agenda-de-atividades-${APP_VERSAO}.html`)"), "Botão escolhe o HTML de novo e copia o app")
            ok(pg.locator(".bk-pop").count() == 0, "Janelinha do backup fecha depois de dar certo")
            # pasta do backup mudou de lugar
            pg.evaluate("async () => { backupDir = pastaSumida; await backupIfNeeded(); }")
            ok(pg.evaluate("backupState") == "err" and "Trocar a pasta" in pg.locator("#backupBtn").get_attribute("title"), "Pasta sumida: botão 🛡 avisa em português")
            pg.evaluate("() => openBackup()"); pg.wait_for_timeout(150)
            t = pg.locator("#bkErro").inner_text()
            ok("Não consegui gravar na pasta de backup." in t and "Trocar a pasta de backup" in t, "Aviso em português explica como resolver (pasta)")
            pg.locator(".bk-pop").screenshot(path=f"{OUT}/v134_backup_pasta.png")
            pg.evaluate("() => { window.showDirectoryPicker = async () => pastaBk; }")
            pg.click("#bkPick"); pg.wait_for_timeout(400)
            ok(pg.evaluate("backupState") == "ok" and pg.locator(".bk-pop").count() == 0, "Trocar a pasta resolve e fecha a janelinha")
        ok(not erros, "Sem erros de JavaScript" + (f": {erros}" if erros else ""))
        ctx.close()
    br.close()

print("RESULTADO:", "TUDO OK" if not falhas else f"{len(falhas)} FALHA(S): {falhas}")
