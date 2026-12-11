"""Monta o index.html do celular copiando as regras do arquivo do computador (mesmas regras nos dois)."""
import re, sys
DESK = '/home/claude/agenda-de-atividades.html'
src = open(DESK, encoding='utf-8').read()
lines = src.split('\n')
FUNCS = ['iso','addDays','today0','br','uid','esc','easter','holidays','lastDayOfMonth','ruleMatches','ruleText','generateRecurring',
         'recurringPreviews','colorOf','parseChecklist','doneDate','startDate','fmtFull','norm','cfg','prazoInfo','projRank','projCmp',
         'sortList','findTask','allProjects','tagOpc','siglaDe','isRec','normalizeDb','mergeDb','daysBetween','rollover','statusOf','alertsList','addBusinessDays','prazoRapidoHtml','contarDiasUteis','feriadosNoPeriodo','ligarPrazoRapido','marcoData','marcoAviso','marcosEmAviso','marcosDoDia','marcosFuturos','faltamTxt',
         'hm','quandoTxt','diaDe','haTxt','quandoConcluiu','historico','historicoHtml','statusBusca','buscaRapida','marcar','brCampo','brProgresso',
         'brSlug','brData','brSincronizarMarcos','vincDef','vincLinhaExiste','vincNorm','brSecao','brAcharCampo','brCol','brLinhas','vincPreenchido','vincAberta',
         'segurosComApolice','sugerirVinculo','aplicarVinculo','vincPedido','vincStatus',
         'blocosLista','socioCampos','socioPF','qualificacao','revTitulo','mergeBriefing','brDatas']
CONSTS = ['MESES','MES_CURTO','holidayCache','PALETTE','colorsChanged','CFG_PADRAO','DIAS_CURTOS','DIA_SEM','BR_VINC','brDD','rev2']
out = []
def grab_func(name):
    for i, l in enumerate(lines):
        if re.match(rf'^(async )?function {name}\(', l):
            if l.count('{') and l.count('{') == l.count('}'):
                return l
            j = i
            while lines[j] != '}': j += 1
            return '\n'.join(lines[i:j+1])
    sys.exit(f'função não encontrada: {name}')
def grab_const(name):
    for i, l in enumerate(lines):
        if re.match(rf'^(const|let) {name}\b', l):
            j = i
            while not lines[j].rstrip().endswith(';'): j += 1
            return '\n'.join(lines[i:j+1])
    sys.exit(f'constante não encontrada: {name}')
for c in CONSTS: out.append(grab_const(c))
for f in FUNCS: out.append(grab_func(f))
core = '/* ---- Regras copiadas do arquivo do computador (agenda-de-atividades.html) ---- */\n' + '\n'.join(out) + '\n/* ---- fim das regras compartilhadas ---- */'
tpl = open('/home/claude/mobile/index.template.html', encoding='utf-8').read()
assert '/*__CORE__*/' in tpl
open('/home/claude/mobile/site/index.html', 'w', encoding='utf-8').write(tpl.replace('/*__CORE__*/', core))
print('ok', len(FUNCS), 'funções')
