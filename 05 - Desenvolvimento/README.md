# Valora

Sistema web de organização e controle das finanças pessoais.

## Repositórios

- `frontend/`: interface React criada com Vite.
- `backend/`: API REST em Python com Flask e SQLite.
- `docs/`: contratos, rastreabilidade e instruções técnicas.

## Desenvolvimento por módulos

O desenvolvimento será realizado um módulo por vez, vinculado aos RF da ERS.
Nenhum módulo funcional deve ser iniciado sem uma instrução explícita indicando
os RF relacionados.

## Documentação base

- ERS: `../01 - Requisitos/Valora_ERS_Especificacao_de_Requisitos.pdf`
- Mockup: `../02 - Mockup/mockup.html`

## Início rápido

Consulte `frontend/README.md` e `backend/README.md`. O backend precisa receber
`flask --app run.py db-upgrade` antes de iniciar pela primeira vez.
O esquema, os critérios de persistência e o fluxo de implantação estão em
`docs/persistencia.md`. Cadastro, autenticação e recuperação (RF-001 a RF-006,
RF-008 a RF-011) estão descritos em `docs/autenticacao.md`.

Para publicar gratuitamente na internet, consulte `..\07 - Deploy\README.md`.
