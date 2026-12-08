# Agenda de Atividades — versão para celular

Este repositório tem **só o aplicativo**. Nenhuma atividade fica aqui: os dados continuam no seu
`atividades.json`, no seu Google Drive, e só abrem depois de você entrar com a sua conta Google.

O celular e o computador usam o **mesmo arquivo**. Se você mexer nos dois quase ao mesmo tempo,
as alterações são juntadas.

---

## Parte 1 — Publicar no GitHub (5 minutos)

1. Entre em **github.com** → botão **New** (novo repositório).
2. Nome: **agenda** · marque **Public** · clique em **Create repository**.
3. Na página do repositório, clique em **uploading an existing file**.
4. Arraste **todos os arquivos** desta pasta (index.html, config.js, sw.js, manifest.webmanifest,
   os 3 ícones .png e este README.md) → clique em **Commit changes**.
5. Vá em **Settings** → **Pages** (menu da esquerda).
   Em **Branch**, escolha **main** e **/(root)** → **Save**.
6. Espere 1 a 2 minutos. O endereço do aplicativo será:
   **https://SEU-USUARIO.github.io/agenda/**

---

## Parte 2 — Ligar ao Google Drive (Google Cloud, ~10 minutos)

Tudo em **console.cloud.google.com**, com a **mesma conta Google** onde está o atividades.json.

1. **Criar o projeto**: no topo, clique no seletor de projeto → **Novo projeto** → nome **Agenda** → **Criar**.
   Confira que o projeto "Agenda" ficou selecionado no topo.

2. **Ativar as APIs**: menu ☰ → **APIs e serviços** → **Biblioteca**.
   Procure e clique em **Ativar** em:
   - **Google Drive API**
   - **Google Picker API**

3. **Tela de login (Google Auth Platform)**: menu ☰ → **Google Auth Platform**
   (se pedir, clique em **Começar / Get started**):
   - **Informações do app**: nome **Agenda**, e-mail de suporte = o seu e-mail.
   - **Público (Audience)**: **Externo (External)**.
   - **Informações de contato**: o seu e-mail → aceite e **Criar**.
   - Depois, em **Público (Audience)** → **Usuários de teste** → **Add users** → coloque o seu Gmail → **Salvar**.
     (O app fica em modo "Teste". É o certo para uso pessoal.)
   - Em **Acesso a dados (Data access)** → **Adicionar escopos** → marque
     `.../auth/drive.file` → **Atualizar** → **Salvar**.

4. **Client ID**: ainda em Google Auth Platform → **Clientes (Clients)** → **Criar cliente**:
   - Tipo: **Aplicativo da Web (Web application)** · Nome: **Agenda**
   - **Origens JavaScript autorizadas** → **Adicionar URI** → `https://SEU-USUARIO.github.io`
     (sem barra no final e sem /agenda)
   - **Criar** → copie o **ID do cliente** (termina em `.apps.googleusercontent.com`).

5. **Chave de API**: menu ☰ → **APIs e serviços** → **Credenciais** → **Criar credenciais** → **Chave de API**.
   Depois, clique na chave criada para editar:
   - **Restrições de aplicativo**: **Sites** → adicione `https://SEU-USUARIO.github.io/*`
   - **Restrições de API**: **Restringir chave** → marque **Google Picker API** e **Google Drive API**
   - **Salvar** e copie a chave (começa com `AIza`).

6. **Número do projeto**: menu ☰ → **Visão geral do Cloud / Painel** → cartão **Informações do projeto**
   → copie o **Número do projeto** (só números).

7. **Colar no aplicativo**: no GitHub, abra o arquivo **config.js** → ícone do lápis ✏️ → troque os três
   `COLE_AQUI_...` pelos valores dos passos 4, 5 e 6 → **Commit changes**.

> Esses três dados **não são senhas**: só identificam o aplicativo para o Google e funcionam apenas no
> seu endereço do GitHub.

---

## Parte 3 — Primeiro acesso e instalação no Android

1. **No computador** (Chrome), abra **https://SEU-USUARIO.github.io/agenda/** → **Entrar com Google**.
   O Google vai avisar que o app "não foi verificado" (normal no modo Teste): **Avançado → Acessar Agenda**.
2. Clique em **Escolher no Google Drive** e selecione o seu **atividades.json**.
   (Esse passo é feito uma vez só. Ele dá ao aplicativo permissão para **esse arquivo** — e nada mais do Drive.)
3. **No celular** (Chrome), abra o mesmo endereço → **Entrar com Google**. Ele já encontra o arquivo sozinho.
4. Menu do Chrome **⋮** → **Instalar app** (ou **Adicionar à tela inicial**). Pronto: vira um ícone
   "Agenda" e abre em tela cheia.

---

## Uso no dia a dia

- **Dia**: setas ‹ › ou deslizar o dedo para o lado mudam o dia. Tocar na data volta para hoje.
- **Círculo**: conclui. Aparece **Desfazer** embaixo por alguns segundos.
- **Tocar na atividade**: abre os detalhes — nome, empreendimento, data, prazo, foco, checklist,
  observações e **⏳ Fiz o pedido — aguardar resposta**.
- **+**: nova atividade em qualquer data.
- **Aguardando** e **Buscar**: abas de baixo.
- O Google pede para entrar de novo de vez em quando (a sessão dura cerca de 1 hora). Se aparecer
  **Entrar** no topo, toque nele: suas alterações ficam guardadas e vão para o Drive logo depois.
- Sem internet, o app mostra a última cópia e guarda o que você fizer; envia quando a conexão voltar.

Empreendimentos (renomear/cores), repetições, ajustes, relatórios e resumo da semana continuam no
computador.
