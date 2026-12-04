# Valora Frontend

Aplicação React criada com Vite. A autenticação usa `/api/auth`; após login, a
área de cadastros e configurações usa `/api/configuration` e segue o mockup.

## Comandos

```powershell
npm.cmd install
npm.cmd run dev
npm.cmd run build
npm.cmd test
```

Os módulos serão organizados em `src/features/` e as integrações HTTP em
`src/services/`.

## Desenvolvimento local

Com o backend em execução após aplicar as migrações, inicie o Vite:

```powershell
npm.cmd run dev
```

O proxy local envia `/api` para `http://127.0.0.1:5000`. Os testes cobrem
validação de valores em centavos e formatação de moeda e data; execute-os com
`npm.cmd test`.
