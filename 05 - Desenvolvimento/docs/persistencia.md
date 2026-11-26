# Persistência e critérios de verificação

## Escopo

Implementação do modelo conceitual da seção 15 da ERS e dos princípios de
RN-005 (proprietário), RN-006 (precisão monetária), RN-012 (atualização e
auditoria) e RNF-041 (instalação configurável com migrações versionadas).

O esquema cobre usuários, contas, categorias/subcategorias, origens de receita,
formas de pagamento, tipos de investimento, instituições, recorrências, receitas,
despesas, cartões, compras, parcelas, faturas/pagamentos, investimentos e
movimentações, dívidas/parcelas e eventos de auditoria. Os cadastros de apoio
foram incluídos porque o modelo define esses relacionamentos por identificador.
Nenhuma tela, regra de cálculo financeiro, endpoint de módulo ou outro módulo
foi incluído.

Esta etapa de persistência não alterou a interface. O Design System derivado do
mockup foi criado posteriormente para os fluxos de autenticação e está
documentado em `..\03 - Designer System\Design_System_Valora.md`.

## Execução local

No PowerShell:

```powershell
Set-Location "C:\FACULDADE\Organização-Financeira\05 - Desenvolvimento\backend"
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\flask.exe --app run.py db-upgrade
.\.venv\Scripts\python.exe run.py
```

Para executar os testes:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Configure `DATABASE_URL` e `SECRET_KEY` por variáveis de ambiente ou `.env`.
`DATABASE_URL=sqlite:///valora.sqlite3` aponta para
`backend\instance\valora.sqlite3`. A aplicação não cria tabelas implicitamente:
o comando `db-upgrade` deve ser executado no deploy antes de iniciar o serviço.

## Como inspecionar as alterações

Os arquivos de implementação estão em `backend\app`,
`backend\migrations\versions` e `backend\tests`; a documentação está em
`docs\persistencia.md`, no README do backend e em `docs\rastreabilidade.md`.
A raiz de trabalho não está atualmente dentro de um repositório Git, então
`git diff` não dispõe de uma revisão-base. No VS Code, revise os arquivos
listados no Explorer; para um diff versionado, conecte `05 - Desenvolvimento`
a um repositório Git e compare com a revisão-base do projeto.

## Critérios e evidências

| Critério verificável | Evidência |
|---|---|
| Instalação limpa documentada, sem alteração de código por ambiente (RNF-041) | README e comando `flask --app run.py db-upgrade`; teste `test_versioned_migration_command_supports_clean_install` |
| Migração numerada, repetível e imutável depois de aplicada | `schema_migrations`; testes de migração idempotente e checksum |
| FKs ativas e referências de outro usuário rejeitadas (RN-005) | `PRAGMA foreign_keys`; FKs compostas; `test_foreign_keys_reject_cross_user_references` |
| Valores monetários armazenados como inteiros positivos em centavos (RN-006) | Colunas `*_cents`, `typeof(...) = 'integer'` e `CHECK`; `test_cent_values_are_integers_and_positive` |
| Exclusão lógica preserva registro e trilha de auditoria (RN-012) | `deleted_at`/desativação e `audit_events`; `test_edits_and_soft_deletes_are_audited_and_hidden` |
| Subcategoria pertence à categoria selecionada e ao mesmo usuário | FK composta; `test_subcategory_must_match_parent_category` |
| Despesa manual não aceita meio de pagamento cartão | Trigger de integridade; `test_manual_expense_cannot_use_credit_card_payment` |

Migrações aplicadas são tratadas como imutáveis: novas mudanças de esquema
devem ser entregues em novo arquivo numerado, nunca editando um arquivo já
registrado no banco.
