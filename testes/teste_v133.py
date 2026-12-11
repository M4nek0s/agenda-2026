"""V1.00.33: quando o anexo não salva (ex.: a pasta de anexos mudou de lugar), o app mostra
a instrução em português e o botão para escolher a pasta de novo. Só dados fictícios."""
import os
PC = "file://" + os.environ.get("PC_HTML", "/home/claude/agenda-de-atividades.html")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
from playwright.sync_api import sync_playwright

OUT = os.environ.get('OUT', '/tmp/agenda-testes'); os.makedirs(OUT, exist_ok=True)
falhas = []
def ok(c, m):
    print(("  OK  " if c else "  FALHOU  ") + m)
    if not c: falhas.append(m)

DB = {"versao": 1, "atividades": [
    {"id": "a1", "titulo": "Protocolar alvará", "projeto": "Residencial Alfa", "data": "2026-12-11"},
], "cores": {"Residencial Alfa": "#2e7df3"}}

# pasta "sumida" (movida/renomeada) e pasta nova, simuladas no navegador
FAKES = """() => {
  const nf = () => { throw new DOMException("A requested file or directory could not be found at the time an operation was processed.", "NotFoundError"); };
  window.pastaSumida = { name: "Atividades - anexos", kind: "directory",
    queryPermission: async () => "granted", requestPermission: async () => "granted",
    getFileHandle: async () => nf(), removeEntry: async () => nf(), entries: async function* () {} };
  const arqs = new Map();
  window.pastaNova = { name: "Rotina e Atividades - Anexos", kind: "directory", arqs,
    queryPermission: async () => "granted", requestPermission: async () => "granted",
    getFileHandle: async (n, o) => {
      if (!arqs.has(n) && !(o && o.create)) nf();
      return { getFile: async () => arqs.get(n) || new File([], n),
               createWritable: async () => ({ write: async b => arqs.set(n, b), close: async () => {} }) };
    },
    removeEntry: async n => arqs.delete(n), entries: async function* () {} };
  window.pickerChamado = 0;
  window.showDirectoryPicker = async () => { pickerChamado++; return pastaNova; };
  const idbOriginal = idbSet;
  idbSet = (k, v) => k === "anexosDir" ? Promise.resolve() : idbOriginal(k, v);   // objeto simulado não vai para o IndexedDB
  anexosDir = pastaSumida;
}"""

with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    ctx = br.new_context(viewport={"width": 1366, "height": 768})
    ctx.add_init_script("""(() => { const R = Date; const f = new R('2026-12-11T09:30:00').getTime();
      class D extends R { constructor(...a) { if (!a.length) super(f); else super(...a); } static now() { return f; } } window.Date = D; })()""")
    pg = ctx.new_page(); erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.on("dialog", lambda d: d.dismiss())
    pg.goto(PC); pg.wait_for_timeout(600)
    pg.evaluate("d => { db = normalizeDb(d); rollover(); document.getElementById('overlay').hidden = true; render(); }", DB)
    ok(pg.evaluate("APP_VERSAO") == "V1.00.33", "PC mostra V1.00.33")
    pg.evaluate(FAKES)
    pg.evaluate("() => openDetails(document.querySelector('.day.today .item[data-id=a1]') || document.body, findTask('a1'))")
    pg.wait_for_timeout(300)
    anexar = "() => [...document.querySelectorAll('*')].find(e => e._anexar)._anexar([new File(['png'], 'image.png', { type: 'image/png' })])"
    pg.evaluate(anexar); pg.wait_for_timeout(400)
    txt = pg.locator("#axMsg").inner_text()
    print("  mensagem:", txt.replace("\n", " | "))
    ok("Não consegui salvar o anexo." in txt, "Diz que não salvou, em português")
    ok("Vá em Ajustes, procure por Pasta de anexos, clique em Escolher e siga os passos que o navegador indicar. Depois tente novamente." in txt.replace("\n", " "),
       "Mostra a instrução (Ajustes → Pasta de anexos → Escolher)")
    ok("requested file" not in txt, "Texto técnico em inglês não aparece na tela")
    ok("requested file" in (pg.locator("#axMsg").get_attribute("title") or ""), "Detalhe técnico fica guardado (ao passar o mouse)")
    ok(pg.locator("#axTrocar").is_visible() and pg.locator("#axRetry").is_visible(), "Botões 'Escolher a pasta agora' e 'Tentar de novo' visíveis")
    pg.locator(".det-modal").screenshot(path=f"{OUT}/v133_erro_anexo.png")
    ok(pg.evaluate("(findTask('a1').anexos || []).length") == 0, "Nada foi gravado na atividade enquanto falhou")
    # Tentar de novo com a pasta ainda sumida: continua mostrando a instrução
    pg.click("#axRetry"); pg.wait_for_timeout(400)
    ok("Vá em Ajustes" in pg.locator("#axMsg").inner_text(), "Tentar de novo (pasta ainda sumida) mostra a instrução outra vez")
    # Escolher a pasta nova pelo botão: abre o seletor e salva o print sozinho
    pg.click("#axTrocar"); pg.wait_for_timeout(600)
    ok(pg.evaluate("pickerChamado") == 1, "Botão abre o seletor de pasta do navegador")
    ok(pg.evaluate("anexosDir === pastaNova"), "App passa a usar a pasta nova")
    ok(pg.evaluate("(findTask('a1').anexos || []).length") == 1 and pg.evaluate("pastaNova.arqs.size") == 1, "Print salvo na pasta nova, sem precisar clicar de novo")
    ok("Vá em Ajustes" not in pg.locator("#axMsg").inner_text() and not pg.locator("#axMsg").get_attribute("title"), "Mensagem de erro some depois de salvar")
    pg.locator(".det-modal").screenshot(path=f"{OUT}/v133_salvo.png")
    # Ajustes → Pasta de anexos → Escolher… continua funcionando
    pg.evaluate("() => { anexosDir = pastaSumida; document.getElementById('cfAxBtn').click(); }"); pg.wait_for_timeout(300)
    ok(pg.evaluate("pickerChamado") == 2 and pg.evaluate("anexosDir === pastaNova"), "Ajustes → Escolher… troca a pasta")
    ok(not erros, "Sem erros de JavaScript" + (f": {erros}" if erros else ""))
    br.close()

print("RESULTADO:", "TUDO OK" if not falhas else f"{len(falhas)} FALHA(S): {falhas}")
