# Rastreabilidade inicial

Os módulos deverão ser implementados por requisito funcional identificado na ERS.

| Item | Fonte | Estado |
|---|---|---|
| ERS | `../../01 - Requisitos/Valora_ERS_Especificacao_de_Requisitos.pdf` | Referência do modelo de dados, RNF-041 e RN-005/006/012 |
| Mockup | `../../02 - Mockup/mockup.html` | Base visual |
| Estrutura frontend | `../frontend` | Criada |
| Persistência backend | `../backend` | Implementada conforme seção 15 e RNF-041 / RN-005, RN-006 e RN-012 |
| Autenticação | `../backend/app/auth`, `../frontend/src/auth` | RF-001 a RF-006 e RF-008 a RF-011; testes em `backend/tests/test_auth.py` |
| Design System | `../03 - Designer System/Design_System_Valora.md` | Tokens e padrões visuais aplicados às telas de autenticação, configurações, dashboard, receitas, cartões, investimentos, dívidas e metas |
| Receitas | `../backend/app/incomes`, `../frontend/src/incomes` | RF-022 a RF-026 e RF-028; RN-005, RN-006, RN-007, RN-011 e RN-012; testes em `backend/tests/test_incomes.py` e `frontend/src/incomes/formatting.test.js` |
| Dashboard | `../backend/app/dashboard`, `../frontend/src/dashboard` | RF-012 a RF-015, RF-017, RF-018, RF-020 e RF-021; RN-009, RN-010, RN-012, RN-014 a RN-019; F-01 a F-06 e F-16; cenário de referência em `backend/tests/test_dashboard.py`; saldo de contas separado de investimentos/dívidas; metas RF-071 a RF-075 resumidas no painel |
| Despesas | `../backend/app/expenses`, `../frontend/src/expenses` | RF-029 a RF-038; RN-008, RN-010, RN-011, RN-012, RN-032, RN-033 e RN-035; despesas de cartão por competência, acesso à compra de origem e prevenção de duplicidade; testes em `backend/tests/test_expenses.py` e `backend/tests/test_cards.py` |
| Cartões | `../backend/app/cards`, `../frontend/src/cards` | RF-039 a RF-051, RF-053 e RF-054; RN-030 a RN-038, RN-039 e RN-060; histórico, ativação/inativação, compras, painel por estágio, consulta/detalhe de faturas, pagamento sem nova despesa e política de limite; testes em `backend/tests/test_cards.py` |
| Compras no cartão | `../backend/app/cards`, `../frontend/src/cards` | RF-043 a RF-048 e RF-054; RN-025, RN-026, RN-029, RN-033, RN-034, RN-037 e RN-059; F-08, PA-02/PA-03, alerta e confirmação/bloqueio de limite, despesas vinculadas, edição e cancelamento; testes em `backend/tests/test_cards.py` |
| Investimentos | `../backend/app/investments`, `../frontend/src/investments` | RF-056 a RF-060, RF-063 e RF-064; RN-018 e RN-040 a RN-042; posição F-11, aportes/resgates separados de receitas/despesas, limite de resgate, edição/exclusão e aviso de dados informados; testes em `backend/tests/test_investments.py` |
| Dívidas | `../backend/app/debts`, `../frontend/src/debts` | RF-065 a RF-069; RN-018, RN-043 a RN-049 e PA-20/F-12; cronograma, parcelas vinculadas a despesas, pagamento sem duplicidade, saldo devedor e alertas; testes em `backend/tests/test_debts.py` |
| Metas | `../backend/app/goals`, `../frontend/src/goals` | RF-071 a RF-075; RN-050 a RN-055 e F-13; CRUD por usuário, acumulado manual, progresso e status calculados; testes em `backend/tests/test_goals.py` |
| Planilha de referência | Não utilizada neste módulo | Conforme orientação; interface baseada no Design System |
| Outros módulos funcionais | A confirmar pelos RFs correspondentes | Não iniciados |
