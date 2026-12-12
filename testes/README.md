# Testes automáticos do app (PC e celular)

Rede de segurança: rodar **todos** estes testes antes de entregar uma versão nova.
Usam só **dados fictícios** (Residencial Alfa, Beta…). Nenhum dado real, nenhum `atividades.json`.

O arquivo do computador (`agenda-de-atividades.html`) **não fica no GitHub**. Os testes o leem de fora.

## Como rodar

Precisa de Python com Playwright, openpyxl e do Google Chrome (o LibreOffice é opcional).

```
PC_HTML=/caminho/agenda-de-atividades.html \
CEL_HTML=/caminho/mobile/site/index.html \
python3 testes/teste_v131.py
```

Rodar todos: `for t in testes/teste_v1*.py; do python3 "$t"; done`. Cada teste termina com `RESULTADO: TUDO OK`.

Variáveis opcionais: `CHROME` (caminho do Chrome) e `OUT` (pasta dos prints; padrão `/tmp/agenda-testes`).

## O que cada um cobre

| Arquivo | Versão | Cobre |
|---|---|---|
| teste_v128.py | V1.00.28 | Coluna SPE na planilha/PDF do Financeiro, caixinhas 📒/💰 por etiqueta, merge, celular sem dados de exemplo |
| teste_v129.py | V1.00.29 | Vínculo com o briefing para linhas novas (Aprovações e Seguros), PC e celular |
| teste_v130.py | V1.00.30 | Janela 📝 no centro da tela (fecha só em Salvar/✕/Cancelar), notebook e monitor grande |
| teste_v131.py | V1.00.31 | Desfazer leve (20), JSON compacto, cópia de emergência no IndexedDB, redesenho só quando muda, barra ☰, ajuda, siglas, agrupar hoje |
| teste_v132.py | V1.00.32 | Financeiro no Excel (baixar, conferência, importar sem apagar, desmarcar pago só com confirmação, desfazer) · celular com cópia local no IndexedDB |
| teste_v136.py | V1.00.35–36 | Painel principal: ⏳ à esquerda, o dia no centro, 💰 pagamentos (30–180 dias), 📅 entregas e ⚑ marcos à direita; navegação ‹ dia · Hoje · dia › e campo de data; uma linha por atividade com "…" e dica rápida; troca de modo painel → 3 dias → semana; barra do dia em uma linha, sem barras de rolagem, colunas laterais apagadas (acesas só para hoje/atrasado) |
| teste_v137.py | V1.00.37 | Janela ⏳ agrupada por empreendimento (o mais urgente primeiro; dentro, pelo prazo), concluir na janela, Esc fecha |
| teste_v1cel24.py | celular V1.00.24 | Tablet deitado: painel em 3 colunas (⏳ aguardando · dia · marcos e próximos 30 dias), busca no topo, janela centralizada, virar o tablet; celular e tablet em pé continuam iguais |

Os testes de versões antigas continuam valendo: confirmam que nada do que já funcionava quebrou.
Ao rodar numa versão nova, ajuste só a linha que confere o número da versão.
