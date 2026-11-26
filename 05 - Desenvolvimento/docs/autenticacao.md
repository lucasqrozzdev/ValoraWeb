# Autenticação Valora — RF-001 a RF-006 e RF-008 a RF-011

## Escopo e decisões

Implementação de cadastro, validação de e-mail e senha, aceite versionado dos
textos legais, login, exibição/ocultação de senha, sessão com expiração por
inatividade, bloqueio temporário e recuperação por token de uso único.
RF-007 (manter conectado) permanece fora deste escopo. O usuário autenticado
pode exportar seus dados e encerrar a conta com confirmação de senha.

As senhas são armazenadas com scrypt (`scrypt:32768:8:1`) e salt aleatório.
O cookie `valora_session` contém um token aleatório HttpOnly; o banco guarda
somente seu SHA-256 e mantém a sessão revogável. As rotas `/api/*` são
protegidas por padrão, exceto os endpoints públicos de saúde e autenticação.
Operações autenticadas que alteram dados exigem `X-CSRF-Token`. As gravações
financeiras enviam `Idempotency-Key`, vinculada ao usuário, rota e conteúdo;
a chave é mantida quando a conexão falha sem resposta e descartada depois de
uma resposta, permitindo novas ações idênticas sem replay acidental.

A sessão é renovada por atividade e expira após 30 minutos sem requisição. O
quinto login inválido dentro da janela de 15 minutos cria bloqueio por 15
minutos; tentativas seguintes, inclusive com a senha correta, são recusadas.
Eventos de autenticação são registrados com identificadores pseudonimizados.
O remetente de e-mail simulado não entrega mensagens nem registra endereço,
token ou URL de recuperação.

As respostas Flask incluem CSP, `X-Content-Type-Options`, `X-Frame-Options`,
`Referrer-Policy` e `Permissions-Policy`. Em produção, a aplicação exige HTTPS,
cookie `Secure`, segredo persistente e hosts permitidos. Configure o proxy
confiável somente quando ele terminar TLS e propagar `X-Forwarded-Proto`.
React renderiza valores como texto; não use `dangerouslySetInnerHTML` para dados
do usuário.

Os documentos de Termos e Política de Privacidade exibidos no cadastro são
rascunhos `draft-1.0`; precisam ser aprovados por responsável jurídico antes de
uso real. A exportação contém os dados do usuário autenticado, sem hashes de
senha, sessões ou tokens. O encerramento exige a senha atual, apaga os dados da
conta e substitui os backups por uma cópia sem essa conta. O remetente simulado
não substitui um provedor de e-mail.

## Executar

Terminal 1 — backend, na pasta `05 - Desenvolvimento\backend`:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\flask.exe --app run.py db-upgrade
.\.venv\Scripts\python.exe run.py
```

Terminal 2 — frontend, na pasta `05 - Desenvolvimento\frontend`:

```powershell
npm.cmd run dev
```

Abra `http://localhost:5173`. A migração `0009_security_controls.sql` deve ser
aplicada antes de usar os controles novos. Para instalação limpa, siga os
passos de `backend/README.md`.

## Critérios e evidências

| Requisito | Verificação |
|---|---|
| RF-001 | `test_registration_hashes_password_records_consent_and_starts_session` confirma usuário único, hash, aceite e sessão; `test_registration_rolls_back_user_if_session_creation_fails` confirma atomicidade. |
| RF-002 / RN-001 | `test_registration_is_case_insensitive_and_duplicate_message_guides_user` cobre e-mail duplicado sem diferenciar caixa; os testes parametrizados cobrem formato inválido e mensagem junto ao campo. |
| RF-003 | Testes parametrizados do backend e `frontend/src/auth/validation.test.js` cobrem tamanho, letra, número e confirmação; o servidor repete a validação. |
| RF-004 | `test_legal_documents_are_readable_and_versions_match_registration` confirma leitura/versão; o cadastro exige checkbox e persiste data/hora, versão dos termos e versão da política. |
| RF-005 / RN-002 | `test_login_uses_same_generic_error_for_unknown_email_and_bad_password` verifica resposta genérica; `test_api_is_protected_logout_revokes_server_session_and_disables_cache` verifica proteção de rotas e revogação. |
| RF-006 | Campos começam ocultos e o botão acessível alterna `password`/`text` sem substituir o valor digitado. |
| RF-008 | `test_session_expires_after_inactivity_and_invalidates_server_token` e `test_api_is_protected_logout_revokes_server_session_and_disables_cache` cobrem expiração, saída e replay de token. |
| RF-009 | `test_fifth_login_failure_locks_account_and_sixth_attempt_is_refused` verifica cinco falhas, recusa da sexta e desbloqueio após expiração. |
| RF-010 / RN-003 | `test_reset_request_is_generic_stores_only_hash_and_replaces_previous_token` verifica resposta não enumerável, hash, uso único e invalidação após novo pedido. |
| RF-011 | Os testes de redefinição verificam expiração, senha antiga recusada, token reutilizado recusado e revogação das sessões anteriores. |
| RNF-028, RNF-032 | Testes de autenticação verificam hash scrypt com salt, cookie HttpOnly/SameSite, expiração e revogação. |
| RNF-029, RNF-031 | `test_security_controls.py` verifica redirecionamento HTTPS, headers, host permitido e bloqueio CSRF; buscas não encontram sinks HTML inseguros no frontend. |
| RNF-030, RN-002, RN-005 | Testes de módulos financeiros verificam isolamento, referências cruzadas e consultas do usuário autenticado. |
| RNF-033, RNF-034 | Eventos de autenticação persistidos sem senha/token; teste do remetente verifica ausência de e-mail/link nos logs. |
| RNF-035 | `/api/auth/export` exporta os dados próprios; `/api/auth/close` requer senha e apaga dados. A aprovação jurídica da política continua pendente. |
| RNF-036 | Banco e backups ficam em `instance`, fora da raiz pública; em POSIX aplica-se modo restrito. O instalador da tarefa limita as ACLs de `instance` à conta atual. |
| RNF-025 | `test_financial_mutation_replay_does_not_create_duplicate` e o teste do cliente verificam replay por chave explícita, inclusive após falha de rede, sem confundir uma nova ação idêntica com reenvio. |
| RNF-026 | `test_backup.py` comprova integridade, restauração e retenção; instale tarefa diária com `scripts/Install-DailyBackupTask.ps1`. |

Comandos de validação:

```powershell
# Backend
.\.venv\Scripts\python.exe -m pytest

# Frontend
npm.cmd test
npm.cmd run build
npm.cmd run lint
```

O comando de lint não está configurado neste frontend: `npm.cmd run lint`
falha porque não há `eslint.config.*`. Não alterei essa configuração fora do
escopo; testes e build foram executados com sucesso.

## Inspecionar alterações

`05 - Desenvolvimento` não está atualmente dentro de um repositório Git;
portanto `git diff` não dispõe de uma revisão-base. Revise os arquivos no
Explorer do VS Code. Se o diretório for conectado a um repositório Git, use
`git diff -- backend frontend docs` para inspecionar as alterações em relação
à revisão-base.
