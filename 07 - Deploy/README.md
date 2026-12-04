# Publicar o Valora gratuitamente

Para o passo a passo de envio de alterações ao GitHub e atualização de uma
instalação existente, consulte [README-Atualizacao.md](./README-Atualizacao.md).

## Caminho recomendado: PythonAnywhere (plano Beginner)

O Valora usa Flask e SQLite; o plano gratuito do PythonAnywhere oferece um
aplicativo web em `https://<usuario>.pythonanywhere.com`, sem precisar separar
frontend e API. A aplicação serve os arquivos React compilados e a API no mesmo
domínio, mantendo cookies de sessão e chamadas de API na mesma origem.

O plano gratuito tem limites de CPU, armazenamento e acesso à internet. É bom
para demonstração e uso pessoal leve, não para disponibilidade garantida ou
muitos usuários. Antes de armazenar dados financeiros reais, leia os termos e
a política de privacidade do provedor. O banco contém dados pessoais: não
publique o arquivo SQLite nem o `.env`.

### 1. Prepare um repositório

Envie o código para um repositório GitHub privado. O `.gitignore` exclui
`.env`, bancos SQLite, ambientes virtuais, `node_modules` e `dist`. Não remova
essas exclusões nem envie cópias de backup.

No console Bash do PythonAnywhere, clone seu repositório para `~/valora`:

```bash
git clone https://github.com/<organizacao>/<repositorio>.git "$HOME/valora"
```

Para repositórios privados, use um token GitHub somente de leitura quando o Git
pedir a senha; nunca inclua o token na URL, no código ou em arquivos
versionados.

### 2. Compile a interface

No computador de desenvolvimento, na pasta `05 - Desenvolvimento\frontend`:

```powershell
npm.cmd ci
npm.cmd run build
Compress-Archive -Path dist -DestinationPath "$env:TEMP\valora-frontend.zip" -Force
```

O `dist` gerado não deve ser enviado ao GitHub. No PythonAnywhere, clone o
repositório para sua pasta pessoal e extraia `valora-frontend.zip` dentro da
pasta `05 - Desenvolvimento\frontend`, de modo que o caminho final seja
`frontend/dist/index.html`. O ZIP pode ser enviado pela página **Files**.

### 3. Crie o aplicativo web

1. Crie uma conta gratuita **Beginner** no PythonAnywhere.
2. Em **Web**, crie um aplicativo com **Manual configuration** e Python 3.13.
3. Crie e associe um ambiente virtual para o backend:

   ```bash
   mkvirtualenv --python=/usr/bin/python3.13 valora
   workon valora
   pip install -r "$HOME/valora/05 - Desenvolvimento/backend/requirements.txt"
   ```

   Ajuste `"$HOME/valora"` ao caminho em que clonou o repositório.

4. Crie um diretório persistente para o banco:

   ```bash
   mkdir -p "$HOME/valora-data"
   chmod 700 "$HOME/valora-data"
   ```

5. Crie `backend/.env` (não o envie ao GitHub) com estes valores, substituindo
   `<usuario>` e os caminhos:

   ```dotenv
   VALORA_ENV=production
   FLASK_DEBUG=false
   SECRET_KEY=<segredo-aleatorio-com-pelo-menos-32-caracteres>
   DATABASE_URL=sqlite:////home/<usuario>/valora-data/valora.sqlite3
   FRONTEND_DIST_DIR=/home/<usuario>/valora/05 - Desenvolvimento/frontend/dist
   FRONTEND_BASE_URL=https://<usuario>.pythonanywhere.com
   CORS_ORIGINS=https://<usuario>.pythonanywhere.com
   ALLOWED_HOSTS=<usuario>.pythonanywhere.com
   HTTPS_ONLY=true
   SESSION_COOKIE_SECURE=true
   TRUSTED_PROXY_COUNT=1
   BACKUP_DIR=/home/<usuario>/valora-data/backups
   ```

   Gere um segredo exclusivo, por exemplo com `python -c "import secrets;
   print(secrets.token_hex(32))"`. Use o caminho real do repositório em
   `FRONTEND_DIST_DIR`; espaços no caminho são permitidos.

6. No console Bash, aplique as migrações:

   ```bash
   workon valora
   cd "$HOME/valora/05 - Desenvolvimento/backend"
   flask --app run.py db-upgrade
   ```

7. Em **Web**, configure o virtualenv e edite o arquivo WSGI. No bloco Flask,
   importe o aplicativo assim, ajustando o caminho:

   ```python
   import sys

   backend = "/home/<usuario>/valora/05 - Desenvolvimento/backend"
   if backend not in sys.path:
       sys.path.insert(0, backend)

   from run import app as application
   ```

8. Recarregue o aplicativo. Confira
   `https://<usuario>.pythonanywhere.com/api/health` e depois abra a URL raiz.

### Manutenção e limites

- Faça backup do SQLite fora da pasta pública e teste a restauração. O serviço
  gratuito não deve ser tratado como estratégia de backup.
- O fluxo atual de recuperação de senha usa remetente simulado; ele não envia
  e-mails. Não prometa recuperação de conta até configurar e testar um provedor
  de e-mail.
- Para publicar atualizações: envie o código ao GitHub, atualize o clone no
  PythonAnywhere, recompile e substitua `frontend/dist`, aplique
  `flask --app run.py db-upgrade` e recarregue o app.
- Se a página **Web** mostrar erro de proxy/HTTPS, confira primeiro os logs e
  a configuração de `TRUSTED_PROXY_COUNT`; não desative `HTTPS_ONLY` nem os
  cookies seguros em produção.

Consulte os limites e instruções oficiais antes de criar a conta:
[planos do PythonAnywhere](https://www.pythonanywhere.com/pricing/) e
[configuração Flask](https://help.pythonanywhere.com/pages/Flask/).
