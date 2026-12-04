# Valora Backend

API Flask com SQLite integrado, migrações versionadas, autenticação,
configurações financeiras e receitas conforme RF-001 a RF-006, RF-008 a
RF-011, RF-022 a RF-026, RF-028 a RF-033, RF-035, RF-036 e RF-083 a RF-089.
Cartões, compras e faturas atendem RF-039 a RF-051, RF-053 e RF-054.
Investimentos e dívidas atendem RF-056 a RF-060, RF-063 a RF-069.
Metas financeiras atendem RF-071 a RF-075.
O dashboard atende RF-012 a RF-015, RF-017, RF-018, RF-020 e RF-021.

## Instalação limpa (Windows / PowerShell)

Na pasta `05 - Desenvolvimento\backend`:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\flask.exe --app run.py db-upgrade
.\.venv\Scripts\python.exe run.py
```

O SQLite usa `instance\valora.sqlite3`. A URL `sqlite:///valora.sqlite3` é
relativa à pasta de instância do Flask. Configure `DATABASE_URL` e `SECRET_KEY`
por ambiente; não altere código para escolher ambiente ou arquivo do banco.
As migrações são explícitas e não são executadas silenciosamente na inicialização.

API de verificação: `http://127.0.0.1:5000/api/health`
API de autenticação: `http://127.0.0.1:5000/api/auth`
API de receitas: `http://127.0.0.1:5000/api/incomes`
API de despesas: `http://127.0.0.1:5000/api/expenses`
API de cartões: `http://127.0.0.1:5000/api/cards`
API de investimentos: `http://127.0.0.1:5000/api/investments`
API de dívidas: `http://127.0.0.1:5000/api/debts`
API de metas: `http://127.0.0.1:5000/api/goals`
API do dashboard: `http://127.0.0.1:5000/api/dashboard`

## Migrações e esquema

- Migrações SQL imutáveis: `migrations/versions/NNNN_nome.sql`.
- Executar migrações pendentes: `flask --app run.py db-upgrade`.
- A tabela `schema_migrations` guarda versão, checksum e data de aplicação.
- Reaplicar o comando é idempotente; alterar uma migração já aplicada falha.
- Todas as conexões SQLite ativam `PRAGMA foreign_keys=ON`.
- FKs compostas (`id`, `user_id`) impedem referências entre proprietários.
- Origens de receita, formas de pagamento, tipos de investimento e instituições
  são cadastros relacionais vinculados ao usuário.
- Valores financeiros são inteiros `*_cents`, validados também no SQLite.
- `FinancialRepository` filtra consultas pelo proprietário, aplica exclusão
  lógica/desativação e grava antes/depois em `audit_events`.
- FKs usam `ON DELETE RESTRICT`; não há exclusão física em cascata.
- A migração `0002_authentication.sql` adiciona sessões revogáveis,
  bloqueio temporário de login e tokens de redefinição armazenados como hash.
- A migração `0003_configuration_transfers.sql` cria transferências próprias
  entre contas e registra exclusões físicas explícitas no histórico de auditoria.
- A migração `0004_income_recurrence_dates.sql` garante uma ocorrência por
  recorrência e data prevista, inclusive para séries semanais com mais de uma
  ocorrência na mesma competência mensal.
- A migração `0005_expense_occurrence_dates.sql` adiciona observações e garante
  uma despesa recorrente por vencimento, permitindo séries semanais no mesmo mês.
- A migração `0006_card_parameter_history.sql` registra snapshots versionados
  dos parâmetros dos cartões e bloqueia compras novas em cartões inativos.
- A migração `0007_card_purchases.sql` registra a política PA-02 no histórico
  dos cartões e permite despesas de cartão sem conta enquanto não pagas.
- A migração `0008_debt_installment_tracking.sql` registra parcelas já pagas
  antes do cadastro e permite despesas de dívida pendentes sem conta definida.
- A migração `0009_security_controls.sql` registra eventos de segurança sem
  credenciais e chaves/respostas de idempotência com escopo de usuário.
- A migração `0010_financial_goals.sql` armazena metas por usuário, em centavos
  inteiros, e preserva exclusões lógicas na trilha de auditoria.
- Senhas usam scrypt com salt aleatório; cookies de sessão são HttpOnly,
  SameSite=Lax e têm expiração por inatividade de 30 minutos. Escritas exigem
  CSRF; respostas incluem CSP e headers contra framing e MIME sniffing.
- O remetente simulado de redefinição não entrega e-mail e não registra link,
  token ou destinatário; configure um provedor antes de habilitar recuperação
  em produção.
- A API `/api/configuration` permite administrar contas, categorias,
  subcategorias e cadastros auxiliares do usuário autenticado. Cadastros
  inativos não são retornados por padrão; `?include_inactive=true` é reservado
  à área de manutenção.
- O saldo de conta considera o saldo inicial desde a data informada, além de
  receitas recebidas, despesas manuais pagas, pagamentos de fatura, parcelas
  de dívida pagas, aportes/resgates e transferências. Transferências ficam em
  `account_transfers`, fora das tabelas de receitas e despesas.
- Novos usuários recebem categorias, subcategorias, origens, formas de
  pagamento e tipos de investimento editáveis. O módulo de receitas não utiliza
  a planilha de referência; os cadastros iniciais usam exemplos do mockup/ERS.
- O fuso horário do usuário é validado com a base IANA `tzdata`, necessária
  para execução consistente no Windows; BRL e DD/MM/AAAA permanecem fixos.

## Receitas (RF-022 a RF-026 e RF-028)

- `GET /api/incomes` aceita filtros combináveis `from`, `to`, `category_id`,
  `origin_id` e `status`; retorna `items` e `total_amount_cents`.
- `POST /api/incomes` cadastra uma receita com `amount_cents` inteiro. Para
  uma série, informe `recurrence_frequency` (`weekly`, `monthly` ou `yearly`)
  e, opcionalmente, `recurrence_end_date`.
- `PATCH /api/incomes/<id>` edita a receita. Em séries, `apply_to_future: true`
  aplica os campos alterados apenas às próximas ocorrências pendentes.
- `POST /api/incomes/<id>/receive` recebe `received_date` e `account_id`.
  Repetir a confirmação é idempotente; o saldo é derivado uma vez do estado da
  receita recebida.
- `DELETE /api/incomes/<id>` exige `{ "confirmed": true }` e faz exclusão
  lógica auditada.
- `POST /api/incomes/recurrences/generate` recebe `through_date` para gerar
  ocorrências pendentes até a data informada. O usuário controla o horizonte;
  repetir a geração não duplica lançamentos.
- Todas as rotas exigem sessão autenticada; operações de escrita também exigem
  `X-CSRF-Token`. Consultas e alterações são filtradas pelo usuário logado.

## Despesas (RF-029 a RF-033, RF-035 e RF-036)

- `GET /api/expenses` combina `from`, `to`, `category_id`, `subcategory_id`,
  `expense_type`, `payment_method_id` e `status`; retorna itens e total filtrado
  em centavos. O período consulta a data do lançamento para despesas manuais e
  de dívida; despesas de cartão são filtradas pela competência da fatura.
- `POST /api/expenses` recebe `amount_cents` inteiro e os campos de cadastro.
  `recurrence_frequency` aceita `weekly`, `monthly` ou `yearly`, com
  `recurrence_end_date` opcional.
- `PATCH /api/expenses/<id>` edita apenas despesas manuais; para recorrências,
  `apply_to_future: true` atualiza somente futuras despesas manuais pendentes.
- `POST /api/expenses/<id>/pay` recebe `paid_date` e `account_id`. A confirmação
  é idempotente; despesas de dívida atualizam também a parcela de origem.
- `DELETE /api/expenses/<id>` exige `{ "confirmed": true }` e executa exclusão
  lógica auditada apenas para despesas manuais.
- `POST /api/expenses/recurrences/generate` recebe `through_date` e não duplica
  vencimentos. O status atrasado é derivado no fuso horário do usuário quando
  uma despesa não paga tem vencimento anterior à data atual; no dia do vencimento
  continua pendente.
- A origem `card` e o vínculo `purchase_installment_id` ficam disponíveis para
  RF-037/RF-038. A tela não permite editar, excluir ou pagar parcelas de cartão;
  o pagamento deve ocorrer pela quitação da fatura.

## Cartões (RF-039 a RF-042)

- `GET /api/cards` lista os cartões do usuário autenticado, inclusive inativos.
- `POST /api/cards` recebe `name`, `institution_id`, `credit_limit_cents`,
  `closing_day`, `due_day` e, opcionalmente, `closing_day_policy`. A política
  aceita `on_close` ou `after_close` e usa `after_close` por padrão.
- `PATCH /api/cards/<id>` altera limite, fechamento, vencimento e política de
  fechamento. Mudanças nos dias atualizam datas somente de faturas `open`;
  faturas `closed` ou `paid`
  preservam as datas que já possuíam. O novo vencimento também é propagado às
  parcelas não pagas e às despesas vinculadas a essas parcelas.
- `GET /api/cards/<id>/history` consulta os parâmetros e suas datas de vigência.
- `POST /api/cards/<id>/activate` e `/deactivate` alteram a situação sem excluir
  faturas ou parcelas. Uma restrição SQLite também impede inserir ou vincular
  compras a um cartão inativo.
- `GET /api/cards/<id>/panel` retorna limite utilizado e disponível em centavos,
  utilização em décimos de percentual, fatura atual, faturas futuras, compras
  parceladas, parcelas futuras, datas de fechamento/vencimento e os totais
  lançado, faturado, pendente e a cobrar. Limite utilizado segue RN-031; o
  calendário segue RN-030. O parâmetro opcional `competence=AAAA-MM` filtra os
  totais por competência; sem ele, o painel considera todo o período.

## Compras no cartão (RF-043 a RF-048)

- `GET /api/cards/<id>/purchases` lista compras e parcelas, inclusive registros
  cancelados. `POST /api/cards/<id>/purchases` registra uma compra; envie
  `description`, `purchase_date` (AAAA-MM-DD), `total_amount_cents`,
  `installment_count` (1 para compra à vista, até 48), `category_id`,
  `subcategory_id` opcional e `notes` opcional.
- O registro é atômico: compra, parcelas, faturas e despesas são persistidas
  juntas. F-08 divide os centavos inteiros e distribui o resíduo nas primeiras
  parcelas. A competência é o mês de vencimento da fatura (RN-059); no dia do
  fechamento, PA-02 usa a política configurada para o cartão.
- Cada parcela cria uma despesa `origin=card`, vinculada por
  `purchase_installment_id`. Como a conta só é escolhida no pagamento da fatura,
  a conta fica nula enquanto a parcela não for paga; isso não altera saldos.
- `PATCH /api/cards/<id>/purchases/<purchase_id>` altera descrição, categoria e
  observações; valor, data e quantidade de parcelas só podem mudar enquanto
  houver parcelas não pagas. O total não pode ser inferior ao já pago.
- `POST /api/cards/<id>/purchases/<purchase_id>/cancel` exige
  `{ "confirmed": true }`; parcelas pendentes são removidas e auditadas, e as
  parcelas pagas permanecem intactas.
- O cartão aceita `over_limit_policy` (`confirm` ou `reject`), configurável no
  cadastro e edição. `confirm` é o padrão para cartões novos. Uma compra que
  ultrapasse o limite é salva somente com `over_limit_confirmed: true`; na
  política `reject`, o backend a bloqueia mesmo que a interface seja ignorada.

## Faturas e pagamento (RF-049 a RF-051, RF-053 e RF-054)

- `GET /api/cards/<id>/invoices` lista faturas, datas, valor, quantidade de
  parcelas e situação derivada: aberta antes do fechamento, fechada até o
  vencimento, atrasada após o vencimento e paga após quitação.
- `GET /api/cards/<id>/invoices/<invoice_id>` detalha as parcelas e a compra
  original; o total corresponde à soma das parcelas.
- `POST /api/cards/<id>/invoices/<invoice_id>/pay` recebe `payment_date` e
  `account_id`, valida a conta ativa e paga integralmente apenas faturas
  fechadas e não pagas. Na mesma transação registra `invoice_payments`, marca
  fatura/parcelas como pagas e atualiza as despesas vinculadas; não cria nova
  despesa. O saldo da conta é debitado pelo registro do pagamento, enquanto as
  parcelas existentes continuam sendo a única representação do consumo.
- O painel exibe os quatro estágios definidos em RF-053; o limite utilizado
  considera parcelas não pagas. Os valores lançados são agrupados pelo mês da
  compra; faturado, pendente e a cobrar usam a competência da fatura. RF-052
  (estorno) permanece fora deste escopo.

## Investimentos (RF-056 a RF-060, RF-063 e RF-064)

- `GET /api/investments` lista investimentos, movimentações e posições agrupadas
  por tipo e instituição, com totais em centavos.
- `POST /api/investments` recebe `type_id`, `institution_id`, `description` e
  `opening_balance_cents`. O saldo inicial estabelece a posição e não movimenta
  nenhuma conta.
- `POST /api/investments/<id>/movements` aceita `movement_type` (`deposit`,
  `withdrawal` ou `earnings`), `movement_date` e `amount_cents`. Aportes e
  resgates exigem `account_id`; rendimento não aceita conta e não altera o saldo
  disponível. Resgates que deixariam a posição negativa são bloqueados.
- `PATCH` e `DELETE /api/investments/<id>/movements/<movement_id>` editam ou
  removem a movimentação de forma auditada; a posição ao longo da linha do
  tempo é validada novamente. Saldos são recalculados pelas movimentações, sem
  criar receitas ou despesas.
- A tela exibe o aviso de que posições e rendimentos são estimativas baseadas
  em dados informados pelo usuário, sem integração bancária.

## Dívidas (RF-065 a RF-069)

- `GET /api/debts` lista credor, parcelas, amortização, próximo vencimento,
  alertas e saldo devedor calculado como parcelas restantes × valor da parcela
  (PA-20/F-12).
- `POST /api/debts` recebe `name`, `creditor`, `original_amount_cents`,
  `installment_amount_cents`, `installment_count`,
  `opening_paid_installment_count` e `due_day`. As parcelas pagas antes do
  cadastro são um saldo histórico e não geram baixa em conta; as parcelas
  restantes recebem vencimentos mensais.
- Cada parcela em aberto gera uma única despesa `origin=debt`, com referência
  exclusiva à parcela e sem conta até o pagamento. O vencimento é o dia
  configurado, limitado ao último dia do mês quando necessário.
- `POST /api/debts/<id>/installments/<installment_id>/pay` recebe `paid_date` e
  `account_id`; na mesma transação marca a parcela e a despesa vinculada como
  pagas, debita a conta uma vez e quita a dívida quando a última parcela é paga.
  A mesma parcela não pode ser paga novamente. O pagamento pela tela de
  despesas usa o mesmo vínculo e atualiza também a situação da dívida.
- Alertas incluem parcelas vencidas e parcelas com vencimento nos próximos
  sete dias. Ao tentar cadastrar despesa manual com valor/vencimento e dívida
  correspondentes, a tela oferece abrir a parcela já vinculada; a API também
  bloqueia a criação ou edição manual duplicada.

## Metas financeiras (RF-071 a RF-075)

- `GET /api/goals` lista as metas do usuário autenticado. `POST /api/goals`
  cadastra nome, categoria, valor desejado/acumulado em centavos, data limite e
  observações; `PATCH /api/goals/<id>` altera os dados e recalcula os indicadores.
- O valor acumulado é manual: não é derivado de contas, investimentos,
  receitas ou despesas. `DELETE /api/goals/<id>` exige `confirmed: true`, remove
  a meta da listagem e preserva a exclusão na auditoria.
- Restante, progresso, meses e aporte mensal seguem RN-050 a RN-055/F-13. O
  exemplo de referência (R$ 12.000,00, acumulado R$ 3.000,00, prazo 30/11/2027
  avaliado em dezembro/2026) resulta em R$ 9.000,00, 25,00%, 11 meses e aporte
  de R$ 818,19. O dashboard apresenta um resumo dessas mesmas metas.
- Testes em `tests/test_goals.py` cobrem fórmula, arredondamento para cima,
  prioridade do status atingida, prazo expirado, validação, isolamento,
  auditoria, exclusão confirmada e integração com o dashboard.

## Dashboard (RF-012 a RF-015, RF-017, RF-018, RF-020 e RF-021)

- `GET /api/dashboard` usa o mês corrente do fuso do usuário. Também aceita
  `from=AAAA-MM-DD&to=AAAA-MM-DD` para períodos personalizados sem limite
  dependente de meses pré-cadastrados.
- A resposta separa saldo atual, receitas/despesas realizadas, pendências,
  atrasos, resultados realizado/previsto e saldo previsto. Valores monetários
  são retornados como inteiros em centavos; percentuais usam pontos-base.
- O saldo de contas reutiliza o cálculo de Configurações por data de referência.
  Investimentos e dívidas aparecem em indicadores próprios e não são somados ao
  saldo financeiro.
- Os gráficos expõem tabelas com os mesmos dados como alternativa textual.
  Despesas por categoria incluem pagas, pendentes e atrasadas no período; a soma
  corresponde ao total de despesas exibido. A evolução mensal mostra apenas
  movimentações realizadas.
- Saldo de contas, investimentos e dívidas permanecem em indicadores separados.
  Patrimônio líquido estimado (RF-016) e evolução histórica do saldo (RF-019)
  não são incluídos, pois pertencem à etapa fora deste escopo.
- A lista de vencimentos reúne despesas manuais, parcelas de dívidas e faturas,
  prioriza atrasados e depois ordena pela data. As metas ativas aparecem no
  dashboard e na tela `/api/goals`; seu progresso usa F-13, sem alterar saldos
  de contas ou investimentos.
- Os cálculos de referência da seção 13.1 são reproduzidos em
  `tests/test_dashboard.py`, inclusive saldo final de R$ 3.510,00 e resultado
  operacional realizado de R$ 2.010,00. A fixture usa banco de teste e não
  insere dados demonstrativos em contas reais.

## Frontend e autenticação

Em outro terminal, na pasta `05 - Desenvolvimento\frontend`:

```powershell
npm.cmd install
npm.cmd run dev
```

O Vite encaminha `/api` ao Flask em `127.0.0.1:5000`. Em produção, configure
`VALORA_ENV=production`, `SECRET_KEY` aleatória persistente (mínimo 32
caracteres), `ALLOWED_HOSTS`, `FRONTEND_BASE_URL` e `CORS_ORIGINS` somente
HTTPS. `HTTPS_ONLY=true` e `SESSION_COOKIE_SECURE=true` são obrigatórios. Se
houver proxy TLS, ajuste `TRUSTED_PROXY_COUNT` somente para proxies controlados
que definam `X-Forwarded-Proto`. Nunca habilite `FLASK_DEBUG` em produção.
No Windows, limite as ACLs do diretório `instance` à conta que executa o
backend; em POSIX o aplicativo restringe o diretório e o arquivo SQLite.

Os textos de Termos e Política de Privacidade são rascunhos identificados como
`draft-1.0`; precisam de validação jurídica antes de uso real. O código não
representa uma certificação de conformidade LGPD.

## Segurança, exportação e encerramento de conta

- `GET /api/auth/export` retorna somente o perfil e os registros do usuário
  autenticado em JSON para download. Hash de senha, sessão e tokens de
  recuperação não são exportados.
- `POST /api/auth/close` exige CSRF e senha atual, exclui em transação os dados
  relacionados à conta e revoga suas sessões. Depois, remove os snapshots
  anteriores e gera um backup limpo; se a limpeza não puder ser concluída, a
  resposta informa `backup_cleanup_complete: false` e o evento é registrado
  sem dados financeiros.
- Para idempotência, as escritas autenticadas dos módulos financeiros enviam
  `Idempotency-Key`, associado ao usuário, método, rota e fingerprint do corpo.
  A chave é reutilizada se a solicitação falhar antes de receber uma resposta;
  reenvios confirmados recebem a resposta anterior com
  `Idempotency-Replayed: true`. Reutilizar uma chave com corpo diferente retorna
  `409`. A tabela não armazena o corpo original da requisição.
- Os sinks do frontend usam interpolação JSX e não `dangerouslySetInnerHTML`;
  mantenha essa regra para toda entrada do usuário.

## Backup diário e restauração

O comando `flask --app run.py db-backup` usa a API de backup online do SQLite,
verifica integridade e referências, grava em `instance\backups` e remove
arquivos com mais de 30 dias. Instale a tarefa diária do Windows PowerShell,
executando na pasta do backend:

```powershell
.\scripts\Install-DailyBackupTask.ps1
```

O Agendador executa `db-backup` diariamente às 02:00 sob a conta atual. O
instalador restringe as ACLs do diretório `instance` à conta atual; se
`DATABASE_URL` apontar para fora dele, restrinja também o arquivo e sua pasta.
Para restaurar, pare a aplicação e execute:

```powershell
.\.venv\Scripts\flask.exe --app run.py db-restore --from "instance\backups\valora-AAAA-MM-DD.sqlite3"
```

Reinicie o backend e valide os dados. Testes automatizados exercitam backup,
integridade, retenção e restauração antes da liberação.

## Testes

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Os testes cobrem instalação limpa, migrações, integridade referencial,
persistência, isolamento e cadastros iniciais, saldos, transferências,
desativação com histórico preservado, cadastro, login, bloqueio, sessão,
consentimento, redefinição, headers, CSRF, exportação/encerramento, idempotência
e backup/restauração, receitas e despesas (centavos inteiros, saldos,
filtros combinados, isolamento, auditoria, confirmação, atrasos e recorrência),
cartões (validação, histórico, datas RN-030, painel e estágios RF-053,
isolamento, PA-02/PA-03, alerta/bloqueio de limite RF-054, compras à
vista/parceladas, F-08, RN-059, faturas/detalhamento/pagamento RF-049 a RF-051,
liquidação sem duplicidade, despesas por competência RF-037/RF-038, edição e
cancelamento), investimentos (posição F-11, movimentos de caixa, resgate acima
da posição, edição/exclusão e isolamento) e dívidas (cronograma, PA-20/F-12,
despesa vinculada única, pagamentos por dívida/despesa, alertas, quitação e
isolamento), além do dashboard (cenário de referência F-01 a F-05, períodos,
indicadores de pendências, percentuais, médias, gráficos acessíveis, vencimentos
e atualização na próxima consulta).
Veja `..\docs\autenticacao.md` para executar e relacionar cada RF às evidências.
