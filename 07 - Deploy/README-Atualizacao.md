# Enviar alterações ao GitHub e atualizar o PythonAnywhere

Este guia cobre o fluxo para publicar alterações do Valora e atualizar uma
instalação já configurada no PythonAnywhere. Para a primeira configuração do
aplicativo PythonAnywhere, consulte o [guia de deploy](./README.md).

## Antes de começar

- Tenha Git e Node.js instalados no computador.
- Tenha acesso a um repositório GitHub vazio ou já existente.
- O aplicativo PythonAnywhere já deve estar funcionando e o repositório deve
  estar clonado em `~/valora`. Se usou outro caminho, substitua-o nos comandos.
- Faça e teste as alterações localmente antes de publicar.
- Nunca envie `.env`, arquivos SQLite, cópias de banco, credenciais ou tokens
  ao GitHub. O `.gitignore` do projeto já exclui esses arquivos; não remova
  essas regras.

## Manter a versão local e a publicada alinhadas

- O GitHub é a fonte do código. Não edite arquivos do aplicativo diretamente
  no PythonAnywhere; faça as alterações localmente, teste, envie ao GitHub e
  atualize o clone do servidor.
- Antes de publicar, valide o backend e o frontend:

  ```powershell
  Set-Location 'C:\FACULDADE\ValoraWeb\05 - Desenvolvimento\backend'
  .\.venv\Scripts\python.exe -m pytest

  Set-Location '..\frontend'
  npm.cmd test
  npm.cmd run build
  ```

- Publique o código e o `dist` compilado a partir da mesma revisão. Anote o
  identificador local da revisão após o commit:

  ```powershell
  Set-Location 'C:\FACULDADE\ValoraWeb'
  git rev-parse --short HEAD
  ```

  Depois do `git pull` no PythonAnywhere, confira o mesmo identificador:

  ```bash
  cd "$HOME/valora"
  git rev-parse --short HEAD
  ```

  Os identificadores devem ser iguais. Se não forem, não recarregue o app;
  confira a branch e atualize o clone.
- Se alterar tabelas ou dados estruturais do banco, crie uma nova migração
  SQL em `backend/migrations/versions/`. Não edite migrações que já foram
  aplicadas em produção; aplique a nova migração somente depois de fazer o
  backup descrito neste guia.
- O código e as funcionalidades são atualizados pelo Git, mas os dados do
  banco local e o banco de produção são separados de propósito. Nunca copie o
  SQLite local por cima do banco de produção. Preserve também o `.env` do
  PythonAnywhere; use nele os caminhos, segredo e configurações próprios do
  servidor, sem copiar o `.env` local.
- Sempre recompile e envie o `dist` junto com atualizações do frontend. Se
  `backend/requirements.txt` mudar, atualize o ambiente virtual no
  PythonAnywhere antes de recarregar.

## 1. Envie as alterações locais ao GitHub

Se ainda não criou um repositório GitHub, crie-o vazio (sem README, licença ou
`.gitignore`). Abra o PowerShell na raiz do projeto. Se esta pasta ainda não
for um repositório Git, inicialize-o e conecte-o ao GitHub uma única vez:

```powershell
Set-Location 'C:\FACULDADE\ValoraWeb'
git init
git branch -M main
git remote add origin https://github.com/SEU-USUARIO/NOME-DO-REPOSITORIO.git
```

Troque o endereço de exemplo pelo endereço do seu repositório. Se o projeto já
for um repositório Git, não rode `git init`; confira o remoto com
`git remote -v`. Se ainda não houver `origin`, adicione-o com `git remote add`
e o endereço correto.

Confira os arquivos alterados, depois adicione e revise o que será enviado:

```powershell
git status --short
git add .
git status --short
```

Não prossiga se a lista incluir `.env`, arquivos `.sqlite`, `.sqlite3`, `.db`,
`.venv`, `node_modules` ou `dist`. Registre e envie apenas depois de confirmar
que os arquivos staged estão corretos:

```powershell
git commit -m "Descreva as alterações"
git push origin main
```

Em atualizações seguintes, normalmente basta adicionar, revisar, registrar e
enviar as alterações. Para conferir o repositório remoto:

```powershell
git remote -v
```

Se o GitHub pedir autenticação por HTTPS, use um token do GitHub com a
permissão necessária no campo de senha; não coloque o token na URL, no código
ou em arquivos versionados.

## 2. Compile a interface para produção

O diretório `dist` é gerado localmente e não é enviado ao GitHub. No PowerShell:

```powershell
Set-Location 'C:\FACULDADE\ValoraWeb\05 - Desenvolvimento\frontend'
npm.cmd ci
npm.cmd run build
Compress-Archive -Path .\dist -DestinationPath "$env:TEMP\valora-frontend.zip" -Force
```

Se não houve alteração nas dependências do frontend, `npm.cmd ci` pode ser
omitido. Confirme que o build terminou sem erros e que foi criado
`%TEMP%\valora-frontend.zip`.

## 3. Atualize o código no PythonAnywhere

No PythonAnywhere, abra um console **Bash** e atualize o clone:

```bash
cd "$HOME/valora"
git status --short
git pull --ff-only origin main
```

O `git status` deve estar limpo antes do pull. Se houver alterações locais no
servidor, pare e investigue antes de continuar; não descarte nem sobrescreva
essas alterações sem saber o que são.

Se o pull pedir autenticação para um repositório privado, use um token GitHub
com acesso de leitura ao repositório. Não grave o token em comandos, URLs ou
arquivos do projeto.

## 4. Envie e substitua os arquivos compilados do frontend

No site do PythonAnywhere, abra **Files** e envie
`valora-frontend.zip` (criado na pasta temporária do Windows) para sua pasta
pessoal. Em seguida, no console Bash, extraia o ZIP sobre a pasta do frontend:

```bash
unzip -o "$HOME/valora-frontend.zip" -d "$HOME/valora/05 - Desenvolvimento/frontend"
```

O resultado deve conter
`$HOME/valora/05 - Desenvolvimento/frontend/dist/index.html`. O ZIP precisa
conter a pasta `dist` na raiz, como no comando `Compress-Archive` deste guia.

## 5. Faça backup, instale dependências e aplique migrações

Antes de atualizar o esquema, faça um backup do banco de produção. No console
Bash, substitua `<usuario>` pelo seu usuário PythonAnywhere e escolha um nome
de backup com a data atual:

```bash
mkdir -p "$HOME/valora-data/backups"
workon valora
python -c "import sqlite3; src=sqlite3.connect('/home/<usuario>/valora-data/valora.sqlite3'); dst=sqlite3.connect('/home/<usuario>/valora-data/backups/valora-antes-update-AAAA-MM-DD.sqlite3'); src.backup(dst); dst.close(); src.close()"
```

Confirme que o arquivo de backup foi criado antes de continuar. Ajuste os
caminhos se o banco de produção estiver em outro local.

Se `backend/requirements.txt` mudou nesta publicação, instale as dependências
atualizadas no ambiente virtual:

```bash
workon valora
pip install -r "$HOME/valora/05 - Desenvolvimento/backend/requirements.txt"
```

Aplique as migrações pendentes:

```bash
workon valora
cd "$HOME/valora/05 - Desenvolvimento/backend"
flask --app run.py db-upgrade
```

Não apague nem substitua o banco SQLite para atualizar o sistema. As migrações
atualizam o esquema existente e devem ser executadas depois do backup.

## 6. Recarregue e confira o aplicativo

1. No PythonAnywhere, abra **Web** e clique em **Reload** para o aplicativo.
2. Confira `https://SEU-USUARIO.pythonanywhere.com/api/health`.
3. Abra `https://SEU-USUARIO.pythonanywhere.com` e teste o login e as funções
   alteradas.
4. Se houver erro, consulte os logs **Error log** e **Server log** na página
   **Web** antes de tentar novamente.

## Fluxo resumido para futuras atualizações

1. Teste as alterações localmente.
2. Na raiz do projeto, rode `git status`, `git add .`, `git commit` e
   `git push origin main`.
3. Compile o frontend e envie o ZIP atualizado pelo **Files**.
4. No Bash do PythonAnywhere, rode `git pull --ff-only origin main`.
5. Faça backup do banco, instale dependências se mudaram e aplique as
   migrações.
6. Clique em **Reload** e verifique o site e `/api/health`.
