# Design System Valora

Sistema visual para autenticação, dashboard, movimentações, cadastros e
configurações. A implementação dos tokens está em
`05 - Desenvolvimento/frontend/src/design-system/tokens.css`; os padrões de
componentes e layouts ficam em `05 - Desenvolvimento/frontend/src/styles.css`.

## Direção visual

As duas referências compartilham um aplicativo financeiro de aparência clara:
fundo cinza-azulado muito suave, superfícies brancas, contornos finos, cartões
arredondados, tipografia sem serifa compacta, navegação discreta e azul vivo
para ações e seleção. A primeira imagem prioriza um dashboard geral, com
indicadores em cartões, tabela e resumo lateral; a segunda dá mais espaço a
gráficos e usa cores distintas para categorias. O dashboard do Valora combina
essas duas ênfases em um layout de duas colunas que se torna uma coluna em telas
estreitas.

**Decisões quando as referências divergem**

- Adotamos a densidade e o equilíbrio entre resumo e conteúdo da primeira
  imagem como base para todas as páginas. A segunda orienta a apresentação de
  dados de despesas e categorias, sem impor gráficos a telas que não os têm.
- O azul é a cor de ação e navegação. Verde, vermelho, amarelo/laranja, ciano
  e roxo ficam reservados a estados financeiros e séries de dados; não são
  cores de marca concorrentes.
- Mantemos o nome, o logotipo e os fluxos funcionais existentes do Valora. A
  marca “minhasfinanças” mostrada nas referências pertence a outro produto e
  não deve ser copiada.
- As referências mostram navegação lateral com ícones, mas as telas atuais
  têm navegação superior com rótulos e ações existentes. Preservamos essa
  navegação para não remover rotas nem introduzir ícones ou destinos sem
  correspondência funcional. O cabeçalho superior é tratado como uma barra
  compacta e responsiva.
- A composição com barra lateral de ícones não substitui o menu superior
  funcional do Valora. O menu superior mantém todos os destinos visíveis e
  destaca a página ativa; a seleção mensal e as ações do usuário continuam no
  cabeçalho existente.
- Os gráficos do dashboard usam os valores agregados disponibilizados pelo
  backend. Como o sistema ainda não possui uma entidade de orçamento, as barras
  por categoria representam participação nas despesas e não limites orçados.
- O total de faturas é um indicador separado, não uma nova despesa. Despesas
  pagas continuam contando somente os lançamentos existentes, sem duplicar o
  pagamento de fatura.

## Tokens

### Cores

| Token | Valor | Uso |
|---|---|---|
| `--color-page` | `#f3f6fa` | Fundo geral |
| `--color-surface` | `#ffffff` | Cartões, formulários, menus e diálogos |
| `--color-surface-subtle` | `#f7f9fc` | Cabeçalhos de tabela e superfícies de apoio |
| `--color-border` | `#e4e9f0` | Contornos e divisórias padrão |
| `--color-border-strong` | `#cbd4df` | Contorno de controle em hover |
| `--color-text` | `#202124` | Texto primário |
| `--color-text-secondary` | `#5f6368` | Texto secundário |
| `--color-muted` | `#667085` | Texto auxiliar e metadados |
| `--color-primary` | `#1a73e8` | Ação principal, seleção e links |
| `--color-primary-hover` | `#1558b0` | Hover da ação principal |
| `--color-primary-active` | `#124a94` | Pressionado/ativo |
| `--color-primary-soft` | `#e8f0fe` | Seleção e destaque discreto |
| `--color-success` / `--color-success-soft` | `#1e9e55` / `#e9f7ef` | Receitas e estados positivos |
| `--color-success-text` | `#176b3b` | Texto positivo com contraste reforçado |
| `--color-warning` / `--color-warning-soft` | `#a15c00` / `#fff7df` | Atenção e categorias |
| `--color-danger` / `--color-danger-soft` | `#d93025` / `#fff1ef` | Despesas, erros e estados críticos |
| `--color-danger-text` | `#b3261e` | Texto de erro com contraste reforçado |
| `--color-chart-teal` | `#0b7285` | Série/categoria em gráficos |
| `--color-chart-purple` | `#6941c6` | Série/categoria em gráficos |
| `--color-chart-orange` | `#b54708` | Série/categoria em gráficos |
| `--color-chart-blue` | `#175cd3` | Série/categoria em gráficos |
| `--color-chart-green` | `#067647` | Série/categoria em gráficos |

O significado das cores não deve depender apenas da cor: estados e séries
precisam manter rótulo, legenda ou texto acessível.

### Tipografia

- Família: `Inter`, com fallback para Segoe UI e fontes sans-serif do sistema;
  não carregar fonte externa.
- Tamanhos: auxiliar 11–12 px, texto corrente 13 px, subtítulo 16 px e título
  24 px (com adaptação responsiva).
- Títulos usam peso 650–700 e espaçamento de letras levemente negativo.
- Valores financeiros usam algarismos tabulares quando disponíveis e podem
  quebrar em telas estreitas.
- Manter contraste entre títulos, valores, rótulos e texto auxiliar sem usar
  caixa alta como estilo padrão.

### Espaçamento, raios e elevação

- Escala de espaçamento: 4, 8, 12, 16, 20, 24, 32 e 40 px.
- Raios: 8 px para controles compactos, 12 px para campos, 22 px para cartões e
  999 px para badges/pílulas.
- Cartões usam contorno fino e sombra muito leve (`--shadow-card`); diálogos
  usam elevação mais pronunciada (`--shadow-popover`).
- Superfícies não devem depender apenas de sombras para separar conteúdo.

## Componentes e estados

| Componente | Padrão e interação |
|---|---|
| Barra superior | Superfície branca, marca Valora, navegação rotulada e ações de usuário; quebra em telas médias e vira fluxo vertical em telas estreitas. |
| Botão primário | Azul com texto branco; hover azul mais escuro, pressionado azul profundo, foco visível e desabilitado com opacidade reduzida e sem sombra. |
| Botão secundário | Branco com contorno; hover usa fundo sutil e contorno reforçado. Usar para navegação e ações de menor prioridade. |
| Botão destrutivo | Vermelho somente para ação irreversível; hover escurece. Não usar como ação primária genérica. |
| Campo e seletor | Label persistente, superfície branca, contorno neutro e raio de 10 px; foco em azul com anel visível; erro com contorno vermelho e mensagem associada; desabilitado não parece interativo. |
| Cartão | Superfície branca, contorno discreto, raio de 22 px e sombra leve; agrupar informações relacionadas, sem decoração gratuita. |
| Abas | Linha inferior discreta; aba ativa em azul e com indicador inferior; hover oferece destaque leve sem parecer seleção persistente. |
| Tabela | Cabeçalho em superfície suave, linhas separadas por divisórias, hover sutil e rolagem horizontal em telas estreitas; manter valores e ações legíveis. |
| Badge de estado | Pílula com texto e cor semântica: verde ativo/positivo, cinza inativo, vermelho vencido/erro e amarelo para atenção. |
| Gráfico e legenda | Azul para ação/receita, verde para resultado positivo, vermelho para despesas; cores adicionais distinguem categorias. Toda série tem legenda textual. |
| Seletor de mês | Pílula com mês e ano, botões de mês anterior/próximo e foco visível; carregamento desabilita as setas. |
| Pesquisa financeira | Barra de ações com criação à esquerda e período/lupa à direita. A lupa abre um painel de filtros na própria página, fechado por padrão; Buscar aplica critérios à lista e aos totais, enquanto Limpar remove apenas os filtros avançados e conserva o período principal. |
| Indicadores financeiros | Cartões resumem total, valores recebidos/pagos, pendentes e vencidos no escopo dos filtros ativos. Cada estado tem ícone, rótulo, valor e contexto textual; não inferir percentuais sem uma base de comparação disponível. |
| Indicador de variação | Badge com seta, percentual contra o mês anterior e cor semântica; valores sem base de comparação usam estado neutro. |
| Fluxo de caixa | Linha de saldo realizado acumulado; receitas e despesas do gráfico semanal são valores efetivamente recebidos e pagos. |
| Diálogo | Cartão branco centralizado, raio de cartão, sombra elevada, cabeçalho com título e fechar, ações explícitas e conteúdo rolável quando necessário. |
| Ícone | Usar traços simples e consistentes, dentro de círculo semântico nos indicadores; manter rótulo acessível e não substituir navegação funcional por glifos decorativos. |

Estados interativos devem oferecer feedback perceptível por mouse e teclado.
Foco é sempre visível; hover não pode ser o único indicador de estado. Erros,
sucesso, carregamento e ausência de conteúdo precisam de mensagem textual e
região acessível adequada.

## Regras de uso e responsividade

1. Usar os tokens em vez de reintroduzir valores de cor, raio ou sombra locais.
2. Aplicar azul a ações e seleção; reservar cores semânticas para dados e
   estados. Não colorir conteúdo financeiro sem um significado definido.
3. Manter um botão primário por grupo de ações; oferecer alternativa explícita
   para cancelar ou voltar quando houver confirmação/formulário.
4. Preservar rótulos em controles, texto de status e unidades monetárias.
   Não ocultar colunas importantes: tabelas rolam horizontalmente.
5. Em telas menores, reduzir colunas e empilhar conteúdo; preservar ordem,
   navegação, ações e foco. Evitar rolagem horizontal da página.
6. Usar cartões para grupos de informação, não para cada elemento individual;
   manter ritmo de 12–20 px entre grupos relacionados.
7. Preferir ícones familiares e consistentes se incorporados posteriormente;
   combinar sempre com nome acessível e não inventar ações sem destino.
8. Não copiar a identidade da marca da referência nem inventar conteúdo,
   métricas ou visualizações sem suporte nos dados do Valora.
9. Exibir valores monetários como R$ em pt-BR e conservar valores em centavos
   inteiros na API; percentual e saldo previsto devem manter uma descrição
   textual além da cor.
10. Não chamar participação de categoria de orçamento até que o produto tenha
    limites de orçamento cadastrados por usuário/categoria.

## Elementos que completam a especificação

As referências não definem estados de foco, erro, carregamento, desabilitado,
modal, nem todos os comportamentos responsivos. Os anéis de foco, estados
acessíveis e os padrões de superfícies/tabelas acima são complementos
necessários para tornar o sistema utilizável e uniforme; não alteram a
identidade visual observada.
