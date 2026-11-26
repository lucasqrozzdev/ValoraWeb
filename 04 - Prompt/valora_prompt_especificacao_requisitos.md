Atue como um(a) **Engenheiro(a) de Requisitos Sênior, Analista de
Sistemas e Arquiteto(a) de Software**, com experiência na elaboração de
especificações formais, modelagem de processos e sistemas financeiros.

Sua tarefa é elaborar uma **Especificação de Requisitos de Software
(ERS/SRS)** para o sistema web **Valora**, destinado à organização e ao
controle das finanças pessoais.

A especificação deverá ser profissional, detalhada, organizada,
tecnicamente consistente e adequada para orientar as etapas posteriores
de projeto, desenvolvimento, testes e validação do software.

Utilize como referência de estrutura e qualidade:

-   **ISO/IEC/IEEE 29148:** para organização, identificação, descrição,
    rastreabilidade, consistência, verificabilidade e validação dos
    requisitos.
-   **ISO/IEC 25010:** para definir e organizar os requisitos de
    qualidade do produto, considerando as características e
    subcaracterísticas aplicáveis ao sistema.

Não afirme que o documento possui certificação ou conformidade formal
com essas normas. Utilize-as como referências metodológicas.

## 1. Contexto do sistema

**Nome:** Valora\
**Tipo:** Sistema web de controle financeiro pessoal\
**Público-alvo:** Pessoas que desejam registrar, acompanhar, organizar e
analisar suas finanças pessoais.\
**Idioma inicial:** Português do Brasil (pt-BR).\
**Moeda padrão:** Real brasileiro (BRL --- R\$).\
**Formato de datas:** DD/MM/AAAA.\
**Fuso horário:** configurável ou definido de forma consistente para
cada usuário.

### 1.1 Objetivo geral

Desenvolver um sistema de organização financeira pessoal que permita aos
usuários registrar, monitorar e analisar suas movimentações financeiras,
contribuindo para uma melhor compreensão e gestão do próprio dinheiro.

### 1.2 Objetivos específicos

-   Permitir o cadastro, a autenticação e a recuperação de acesso dos
    usuários.
-   Centralizar receitas, despesas, cartões, faturas, investimentos,
    dívidas e metas financeiras.
-   Apresentar o saldo financeiro atualizado com base nas movimentações
    registradas.
-   Automatizar a distribuição de compras parceladas nas despesas dos
    meses correspondentes.
-   Permitir o acompanhamento de faturas, limites de cartões e
    compromissos financeiros.
-   Apresentar indicadores e relatórios que apoiem o planejamento
    financeiro.
-   Facilitar a identificação de padrões de consumo, capacidade de
    economia e evolução patrimonial.
-   Oferecer uma interface intuitiva, acessível e simples de utilizar.

## 2. Orientações para análise da planilha de referência

Antes de redigir os requisitos, examine a estrutura e o conteúdo da
planilha `Controle_Financeiro_Pessoal.xlsx`. Considere suas abas,
campos, categorias, fórmulas, indicadores, relacionamentos e fluxos de
informação.

A planilha possui, entre outras, as seguintes áreas funcionais:

1.  **Dashboard Geral:** consolidação do período, receitas, despesas,
    saldo acumulado, médias mensais, percentual da renda comprometida,
    investimentos, dívidas, patrimônio líquido estimado, evolução mensal
    e despesas por categoria.
2.  **Abas mensais:** controle de receitas recebidas e pendentes,
    despesas, despesas fixas e variáveis, parcelas de cartão,
    investimentos e fechamento financeiro mensal.
3.  **Controle de Cartões:** cadastro de cartões, limites, utilização,
    limite disponível, dias de fechamento e vencimento, compras à vista
    e parceladas, primeira cobrança, parcelas restantes e distribuição
    das parcelas entre os meses.
4.  **Contas e Dívidas:** credor, valor original, valor da parcela,
    quantidade de parcelas, parcelas pagas e restantes, próximo
    vencimento, saldo devedor e situação da dívida.
5.  **Investimentos:** saldo inicial, aportes, resgates, rendimentos,
    saldo atual por classe de ativo, rentabilidade e evolução mensal.
6.  **Metas Financeiras:** objetivo, categoria, valor desejado, valor
    acumulado, valor restante, prazo, aporte mensal necessário,
    percentual de conclusão e situação da meta.
7.  **Cadastro e Configurações:** categorias de receitas e despesas,
    subcategorias, origens de receitas, contas bancárias, formas de
    pagamento, tipos de investimento, instituições financeiras, cartões
    e parâmetros de fechamento e vencimento.

### 2.1 Categorias e exemplos identificados na planilha

Considere os exemplos abaixo como referências iniciais, permitindo que o
usuário personalize suas categorias:

**Receitas:** - Salário; - Horas extras; - Serviços extras; -
Freelances; - Entregas; - Vendas; - Rendimentos; - Outros.

**Origens de receita:** - Empregador; - Clientes; - Aplicativos; -
Corretora ou banco; - Vendas avulsas; - Outros.

**Despesas:** - Moradia; - Alimentação; - Transporte; - Combustível; -
Motocicleta; - Faculdade; - Academia; - Saúde; - Lazer; - Assinaturas; -
Compras pessoais; - Educação; - Contas e serviços; - Outros.

**Subcategorias exemplificativas:** - Aluguel e condomínio; -
Supermercado; - Restaurante e delivery; - Gasolina e etanol; -
Manutenção; - Mensalidade; - Farmácia e consultas; - Streaming e
aplicativos; - Energia, água e internet; - Vestuário; - Diversos.

**Contas e formas de pagamento:** - Contas bancárias e carteiras; -
Pix; - Cartão de crédito; - Cartão de débito; - Boleto; - Débito
automático; - Transferência; - Dinheiro.

**Tipos de investimento:** - Reserva de emergência; - Poupança; - CDB; -
Tesouro Direto; - Fundos; - Renda variável; - Outros.

As categorias devem ser cadastráveis e editáveis pelo usuário. Não as
trate como uma lista imutável.

### 2.2 Princípio de adaptação da planilha

Não reproduza a planilha literalmente. Transforme sua lógica em
funcionalidades de um sistema web, com dados persistidos,
relacionamentos consistentes e atualização automática das informações.

A planilha possui um período de exemplo de novembro de 2026 a dezembro
de 2027. **Não limite o Valora a esse intervalo.** O sistema deverá
trabalhar com histórico contínuo, permitindo consultar períodos passados
e futuros sem depender de abas mensais previamente criadas.

Quando uma regra não estiver claramente definida na planilha,
identifique-a como uma decisão de negócio proposta ou como um ponto que
exige validação. Não apresente suposições como se fossem regras
originais da fonte.

------------------------------------------------------------------------

# 3. Escopo funcional do sistema

Especifique, no mínimo, os módulos e funcionalidades a seguir.

## 3.1 Cadastro de usuário

Criar uma tela para registro de novos usuários, contendo, no mínimo:

-   Nome completo;
-   E-mail;
-   Senha;
-   Confirmação de senha;
-   Aceite dos termos de uso e política de privacidade, quando
    aplicável.

Descrever validações de preenchimento, formato de e-mail, unicidade do
e-mail, política de senha, confirmação de senha e tratamento de erros.

Após o cadastro, o sistema deverá permitir que o usuário acesse sua área
financeira de maneira segura.

## 3.2 Login e autenticação

Criar uma tela de login com:

-   E-mail;
-   Senha;
-   Opção para visualizar ou ocultar a senha;
-   Opção de manter sessão, caso adotada;
-   Acesso à funcionalidade de recuperação de senha;
-   Mensagens claras para credenciais inválidas e demais erros.

Especificar autenticação, encerramento de sessão, expiração de sessão e
proteção contra tentativas abusivas de acesso.

## 3.3 Recuperação de senha

Implementar a opção **"Esqueceu sua senha?"**.

Descrever o fluxo de solicitação de recuperação, envio de instruções ao
e-mail cadastrado, validação de token ou link temporário, prazo de
validade, redefinição da senha e invalidação do mecanismo de recuperação
após o uso.

As mensagens não devem revelar desnecessariamente se determinado e-mail
possui ou não cadastro no sistema.

## 3.4 Dashboard financeiro

O dashboard deverá apresentar uma visão geral e objetiva da situação
financeira do usuário.

Especificar, no mínimo, os seguintes indicadores:

-   Saldo financeiro atual;
-   Total de receitas no período;
-   Total de despesas no período;
-   Resultado financeiro do período;
-   Receitas pendentes;
-   Despesas pendentes e atrasadas;
-   Total investido e saldo atual da carteira de investimentos;
-   Total de dívidas e saldo devedor;
-   Patrimônio líquido estimado;
-   Média mensal de receitas;
-   Média mensal de despesas;
-   Percentual da renda comprometida;
-   Percentual da renda economizada.

Incluir visualizações gráficas e listas resumidas, como:

-   Evolução mensal de receitas e despesas;
-   Resultado financeiro por mês;
-   Despesas por categoria;
-   Comparação entre despesas fixas e variáveis;
-   Evolução do saldo acumulado;
-   Evolução do patrimônio investido;
-   Próximas contas e faturas a vencer;
-   Metas financeiras e seus percentuais de progresso.

O dashboard deverá possuir filtro de período e deixar claro a qual
intervalo os indicadores se referem. Os valores apresentados deverão ser
atualizados após inclusão, edição, exclusão ou alteração de status de
movimentações.

O usuário deverá poder alterar o período pelos botões de período anterior
e próximo período ou pelo rótulo clicável do mês e ano. Ao escolher um
mês no seletor, o sistema deverá atualizar imediatamente os indicadores,
listas e dados de acordo com o mês selecionado. Ao sair do intervalo
personalizado, a navegação mensal deverá voltar automaticamente para o
modo mensal.

## 3.5 Receitas

Criar módulo para cadastrar, consultar, editar e excluir receitas.

Considerar os campos:

-   Descrição;
-   Valor;
-   Data prevista;
-   Data de recebimento;
-   Categoria;
-   Origem da receita;
-   Conta de recebimento;
-   Status (por exemplo: pendente ou recebida);
-   Recorrência, quando aplicável;
-   Observações.

Especificar o tratamento de receitas previstas e efetivamente recebidas.
O sistema deverá permitir filtros por período, categoria, origem e
status.

## 3.6 Despesas

Criar módulo para cadastrar, consultar, editar e excluir despesas.

Considerar os campos:

-   Descrição;
-   Valor;
-   Data da compra ou lançamento;
-   Data de vencimento;
-   Data de pagamento;
-   Categoria;
-   Subcategoria;
-   Tipo (fixa ou variável);
-   Forma de pagamento;
-   Conta ou cartão relacionado;
-   Status (pendente, paga ou atrasada, conforme aplicável);
-   Recorrência;
-   Observações.

Permitir visualizar despesas por período, categoria, subcategoria, tipo,
forma de pagamento e situação.

Diferenciar despesas registradas manualmente das despesas geradas
automaticamente a partir de compras no cartão, evitando duplicidade de
lançamentos.

## 3.7 Cartões de crédito e faturas

Este módulo é um dos principais componentes do sistema e deverá
reproduzir, de maneira aprimorada, a lógica de integração da planilha.

Permitir cadastrar e administrar cartões com os seguintes dados:

-   Nome ou identificação do cartão;
-   Instituição financeira;
-   Limite total;
-   Dia de fechamento da fatura;
-   Dia de vencimento;
-   Situação do cartão (ativo ou inativo).

Apresentar, para cada cartão:

-   Limite total;
-   Limite utilizado;
-   Limite disponível;
-   Percentual de utilização;
-   Fatura atual;
-   Faturas futuras;
-   Compras parceladas;
-   Saldo comprometido em parcelas futuras;
-   Data de fechamento;
-   Data de vencimento.

Permitir registrar compras à vista e parceladas, informando:

-   Descrição da compra;
-   Cartão utilizado;
-   Data da compra;
-   Valor total;
-   Quantidade de parcelas;
-   Categoria e subcategoria da despesa;
-   Observações.

### Integração automática entre cartões e despesas

A integração deve ser tratada como requisito central e detalhada com
critérios de aceitação.

Ao cadastrar uma compra no cartão:

1.  O sistema deverá criar o registro da compra e sua relação com o
    cartão.
2.  Deverá calcular o valor das parcelas, respeitando o arredondamento
    monetário.
3.  Deverá identificar a fatura de primeira cobrança conforme a data da
    compra e as regras de fechamento do cartão.
4.  Deverá distribuir as parcelas nas respectivas faturas e competências
    mensais.
5.  Cada parcela deverá aparecer automaticamente na tela de despesas do
    mês correspondente.
6.  As parcelas deverão conter identificação da compra original, número
    da parcela e quantidade total, por exemplo, `2/10`.
7.  A edição ou exclusão da compra deverá refletir nas parcelas futuras,
    respeitando o histórico e o estado de pagamento.
8.  O sistema deverá impedir que a mesma compra seja contabilizada
    novamente como uma despesa manual.
9.  A quitação da fatura não deverá gerar uma segunda despesa
    correspondente às compras já contabilizadas. O pagamento deverá ser
    tratado como liquidação da obrigação da fatura, sem duplicar o
    consumo.
10. O sistema deverá apresentar claramente o que já foi lançado, o que
    está faturado, o que está pendente e o que ainda será cobrado.

Especifique o comportamento para compras realizadas no dia do
fechamento, após o fechamento, em cartões com fechamento no fim do mês e
em situações de alteração dos dias de fechamento ou vencimento.

Não presuma que a data de compra é sempre a data de cobrança. Defina a
competência da parcela conforme o ciclo de faturamento do cartão.

## 3.8 Investimentos

Criar módulo para registrar e acompanhar investimentos.

Considerar os campos:

-   Tipo ou classe do investimento;
-   Instituição financeira;
-   Descrição ou identificação;
-   Data da movimentação;
-   Valor aplicado (aporte);
-   Valor resgatado;
-   Rendimento informado;
-   Saldo ou posição atual;
-   Observações.

Permitir:

-   Registrar aportes;
-   Registrar resgates;
-   Registrar rendimentos;
-   Consultar posição por tipo de investimento;
-   Consultar posição por instituição;
-   Acompanhar evolução mensal;
-   Visualizar total aportado, total resgatado e rendimentos acumulados;
-   Consultar rentabilidade informada ou calculada, deixando explícita a
    metodologia utilizada.

Diferenciar movimentação de aporte/resgate de despesa de consumo.
Transferir dinheiro de uma conta para um investimento não deve ser
tratado automaticamente como consumo ou despesa operacional.

Caso o sistema não tenha integração com instituições financeiras, deixar
claro que saldos e rendimentos dependerão de informações inseridas pelo
usuário.

## 3.9 Contas, dívidas e parcelamentos

Embora seja uma área adicional à lista inicial de telas, incluir o
controle de dívidas identificado na planilha.

Permitir registrar:

-   Nome da dívida ou compromisso;
-   Credor;
-   Valor original contratado;
-   Valor da parcela;
-   Quantidade total de parcelas;
-   Quantidade de parcelas pagas;
-   Quantidade de parcelas restantes;
-   Dia de vencimento;
-   Próximo vencimento;
-   Valor amortizado;
-   Saldo devedor;
-   Status.

Apresentar alertas de vencimento próximo, atraso e quitação.

Especificar como as parcelas das dívidas serão refletidas nas despesas,
evitando duplicidade quando uma obrigação já estiver cadastrada como
despesa recorrente ou manual.

## 3.10 Metas financeiras

Incluir módulo para planejamento de objetivos financeiros.

Permitir cadastrar:

-   Nome da meta;
-   Categoria;
-   Valor desejado;
-   Valor já acumulado;
-   Data limite;
-   Observações.

O sistema deverá calcular e apresentar:

-   Valor restante;
-   Percentual concluído;
-   Quantidade de meses restantes;
-   Aporte mensal necessário para alcançar a meta;
-   Status da meta (em progresso, atingida ou prazo expirado).

Permitir atualizar o valor acumulado e consultar o progresso de cada
objetivo.

## 3.11 Relatórios financeiros

Criar área para geração de relatórios simples, claros e úteis ao
planejamento financeiro.

Prever, no mínimo:

-   Relatório de receitas por período;
-   Relatório de despesas por período;
-   Despesas por categoria e subcategoria;
-   Comparativo entre receitas e despesas;
-   Resultado mensal;
-   Despesas fixas versus variáveis;
-   Relatório de cartões e faturas;
-   Relatório de dívidas e compromissos;
-   Evolução dos investimentos;
-   Evolução das metas financeiras.

Permitir filtros por período e demais dimensões relevantes. Prever
exportação em PDF e/ou CSV quando compatível com o escopo definido.

Os relatórios devem informar o período, os critérios de filtragem e a
data de geração.

## 3.12 Categorias, contas e configurações

Permitir que o usuário personalize:

-   Categorias e subcategorias de receitas;
-   Categorias e subcategorias de despesas;
-   Origens de receita;
-   Contas bancárias e carteiras;
-   Formas de pagamento;
-   Tipos de investimento;
-   Instituições financeiras;
-   Preferências de moeda, data e notificações, quando aplicável.

Impedir a exclusão de categorias que estejam vinculadas a movimentações
sem antes definir como os registros históricos serão preservados.
Preferir desativação a exclusão definitiva quando houver dependências.

------------------------------------------------------------------------

# 4. Requisitos funcionais (RF)

Elabore uma seção exclusiva de requisitos funcionais.

Os requisitos devem descrever **o que o sistema deverá fazer**, sem
misturar características de qualidade ou regras gerais de negócio.

Organize-os por módulo e utilize identificadores únicos e sequenciais,
por exemplo:

-   RF-001 --- Cadastro de usuário;
-   RF-002 --- Validação de e-mail;
-   RF-003 --- Autenticação;
-   RF-004 --- Recuperação de senha;
-   RF-005 --- Exibição do dashboard;
-   RF-006 --- Cadastro de receitas;
-   RF-007 --- Cadastro de despesas.

Continue a numeração sem repetições e sem reutilizar identificadores.

Para cada requisito funcional, apresente obrigatoriamente:

  -----------------------------------------------------------------------
  Campo                               Descrição
  ----------------------------------- -----------------------------------
  ID                                  Identificador único, como RF-001

  Nome                                Título curto e objetivo

  Descrição                           Comportamento esperado do sistema,
                                      em linguagem clara e verificável

  Prioridade                          Alta, Média ou Baixa

  Ator                                Usuário ou sistema, conforme
                                      aplicável

  Pré-condições                       Condições necessárias para execução

  Pós-condições                       Resultado esperado após a execução

  Critérios de aceitação              Condições objetivas para verificar
                                      se o requisito foi atendido
  -----------------------------------------------------------------------

Os requisitos deverão ser atômicos sempre que possível: cada requisito
deve expressar uma capacidade principal, evitando juntar vários
comportamentos independentes em uma única descrição.

Utilize linguagem normativa e consistente, preferencialmente a expressão
**"O sistema deverá..."**.

Evite termos vagos como "rápido", "fácil", "adequado", "inteligente" ou
"eficiente" sem critérios mensuráveis.

Inclua requisitos para operações de inclusão, consulta, edição, exclusão
ou desativação, filtros, validações, cálculos, atualização de
indicadores e tratamento de erros, conforme aplicável.

------------------------------------------------------------------------

# 5. Requisitos não funcionais (RNF)

Elabore uma seção exclusiva de requisitos não funcionais, fundamentada
nas características de qualidade da **ISO/IEC 25010**.

Considere as características aplicáveis ao Valora e organize os
requisitos por categoria:

## 5.1 Adequação funcional

Avaliar completude, correção e adequação das funcionalidades
financeiras. Especificar critérios para consistência dos cálculos,
atualização de saldos e integridade dos dados apresentados.

## 5.2 Eficiência de desempenho

Definir metas mensuráveis para:

-   Tempo de carregamento das telas;
-   Tempo de resposta para consultas e filtros;
-   Tempo de processamento do dashboard;
-   Tempo de geração de relatórios;
-   Comportamento com crescimento da quantidade de movimentações.

Utilize metas realistas e identifique as condições de teste, como volume
de dados e ambiente de execução. Se os limites dependerem de decisões
técnicas, indique-os como parâmetros propostos a validar.

## 5.3 Compatibilidade

Especificar:

-   Compatibilidade com navegadores modernos;
-   Funcionamento em computadores, tablets e smartphones;
-   Layout responsivo;
-   Compatibilidade entre módulos e componentes do sistema;
-   Regras para integração futura com serviços externos, caso prevista.

## 5.4 Usabilidade e experiência do usuário

Especificar:

-   Interface intuitiva e consistente;
-   Navegação simples entre módulos;
-   Formulários claros e com validação;
-   Mensagens de sucesso, alerta e erro compreensíveis;
-   Prevenção de erros de preenchimento;
-   Facilidade para localizar receitas, despesas e faturas;
-   Padronização de cores, ícones, botões e componentes;
-   Acessibilidade, incluindo contraste, navegação por teclado e
    identificação de campos.

Não confunda estética visual com usabilidade mensurável.

## 5.5 Confiabilidade

Especificar:

-   Disponibilidade esperada;
-   Tratamento de falhas;
-   Integridade e consistência dos registros;
-   Prevenção de perda e duplicação de movimentações;
-   Backup e recuperação de dados;
-   Comportamento diante de falhas durante operações financeiras;
-   Persistência das alterações confirmadas.

## 5.6 Segurança

Considerar a sensibilidade das informações financeiras e pessoais.

Especificar:

-   Armazenamento seguro de senhas com algoritmo apropriado de hash;
-   Comunicação protegida por HTTPS;
-   Controle de acesso e isolamento dos dados por usuário;
-   Proteção contra acesso não autorizado;
-   Validação de dados no cliente e no servidor;
-   Proteção contra ataques comuns a aplicações web;
-   Gestão segura de sessão;
-   Recuperação de senha por mecanismo temporário e seguro;
-   Registro de eventos relevantes de segurança;
-   Princípio do menor privilégio;
-   Não exposição de dados financeiros em mensagens de erro ou logs
    desnecessários.

Considere a LGPD no tratamento de dados pessoais, incluindo
transparência, finalidade, minimização, controle de acesso e direitos
dos titulares. Não afirme conformidade legal automática apenas pela
existência desses requisitos.

## 5.7 Manutenibilidade

Especificar:

-   Organização modular do sistema;
-   Padronização de código;
-   Documentação técnica;
-   Facilidade de correção e evolução;
-   Testabilidade;
-   Separação de responsabilidades;
-   Rastreabilidade entre requisitos, implementação e testes.

## 5.8 Portabilidade

Especificar a capacidade de implantação e execução em ambientes
compatíveis, bem como procedimentos de migração, exportação e
restauração dos dados, quando aplicável.

## 5.9 Outras características aplicáveis

Avalie também flexibilidade, escalabilidade e segurança operacional
quando forem pertinentes ao escopo. Não crie requisitos artificiais
apenas para preencher categorias.

Para cada requisito não funcional, utilize identificadores únicos, como
RNF-001, RNF-002 etc., e apresente:

  -----------------------------------------------------------------------
  Campo                               Descrição
  ----------------------------------- -----------------------------------
  ID                                  Identificador único

  Categoria ISO/IEC 25010             Característica ou subcaracterística
                                      relacionada

  Descrição                           Qualidade esperada

  Métrica ou critério                 Como a qualidade será avaliada

  Prioridade                          Alta, Média ou Baixa

  Método de verificação               Teste, inspeção, análise ou outro
                                      método
  -----------------------------------------------------------------------

Os requisitos não funcionais devem ser mensuráveis e verificáveis sempre
que possível.

------------------------------------------------------------------------

# 6. Regras de negócio (RN)

Elabore uma seção exclusiva de regras de negócio.

As regras deverão representar políticas, restrições, cálculos e
condições que governam o funcionamento do Valora, independentemente da
tela em que sejam aplicadas.

Utilize identificadores únicos, como RN-001, RN-002 etc.

Considere obrigatoriamente as seguintes regras e aprofunde-as:

## 6.1 Regras de usuários e acesso

-   Um endereço de e-mail deverá identificar unicamente uma conta.
-   Um usuário somente poderá consultar e manipular seus próprios dados
    financeiros.
-   A recuperação de senha deverá utilizar mecanismo temporário e não
    reutilizável.
-   O encerramento ou exclusão da conta deverá possuir tratamento
    definido para os dados associados, conforme política de retenção e
    privacidade.

## 6.2 Regras de receitas e despesas

-   Toda movimentação deverá estar associada ao usuário proprietário.
-   Valores financeiros deverão ser armazenados com precisão monetária
    apropriada.
-   Receitas previstas não deverão ser confundidas com receitas
    efetivamente recebidas.
-   Despesas pendentes não deverão ser apresentadas como despesas pagas.
-   O status de uma movimentação deverá influenciar os indicadores de
    acordo com a metodologia definida.
-   Uma despesa atrasada deverá ser identificada a partir do vencimento
    e da ausência de pagamento, respeitando o status do registro.
-   Movimentações recorrentes deverão gerar ocorrências conforme a
    periodicidade configurada, sem duplicar registros já gerados.
-   A exclusão ou edição de movimentações deverá atualizar os
    indicadores e relatórios relacionados.

## 6.3 Regras de saldo financeiro

Defina com precisão o conceito de saldo e diferencie:

-   Saldo disponível em contas;
-   Saldo previsto;
-   Resultado do período;
-   Saldo acumulado;
-   Patrimônio investido;
-   Patrimônio líquido estimado.

Não some automaticamente valores de naturezas diferentes.

Apresente fórmulas conceituais, explicando quais movimentações entram ou
não em cada cálculo.

Como referência, considere:

-   **Resultado operacional do período:** receitas efetivamente
    recebidas menos despesas de consumo consideradas no período.
-   **Saldo de uma conta:** saldo anterior mais entradas efetivadas
    menos saídas efetivadas.
-   **Fluxo líquido de investimentos:** aportes menos resgates,
    acrescidos dos rendimentos quando a metodologia de posição
    patrimonial assim determinar.
-   **Patrimônio líquido estimado:** ativos financeiros considerados
    pelo sistema menos obrigações pendentes, sem somar novamente valores
    já contabilizados em contas ou investimentos.

Deixe explícito que aporte em investimento é transferência ou alocação
patrimonial, não despesa de consumo. Resgate também não deverá ser
tratado automaticamente como receita operacional.

Defina como o sistema tratará saldos iniciais, transferências entre
contas próprias, estornos, ajustes e lançamentos retroativos.

## 6.4 Regras de cartões e faturas

Detalhe as regras de maior importância para a integridade financeira:

-   Cada compra deverá estar vinculada a um único cartão.
-   A quantidade de parcelas deverá ser um número inteiro positivo.
-   O valor total da compra deverá ser distribuído entre as parcelas.
-   O arredondamento deverá garantir que a soma das parcelas seja
    exatamente igual ao valor total da compra.
-   A primeira parcela deverá ser direcionada à fatura correspondente ao
    ciclo de fechamento do cartão.
-   Compras realizadas após o fechamento deverão, em regra, integrar a
    fatura seguinte.
-   Compras realizadas no próprio dia de fechamento deverão seguir uma
    política explícita e configurável, sem comportamento ambíguo.
-   O vencimento da fatura deverá respeitar o dia cadastrado para o
    cartão e as regras de calendário definidas.
-   O limite disponível deverá considerar compras que comprometem o
    limite, pagamentos e estornos conforme política definida.
-   Compras parceladas deverão gerar parcelas futuras automaticamente.
-   Cada parcela deverá aparecer uma única vez na competência
    correspondente da área de despesas.
-   Alterações em compras deverão atualizar as parcelas futuras sem
    corromper parcelas já pagas.
-   O pagamento da fatura não poderá duplicar as despesas originadas
    pelas compras.
-   Cartões inativos não deverão aceitar novas compras, mas deverão
    preservar o histórico e permitir a consulta de obrigações
    existentes.
-   O sistema deverá sinalizar compras que ultrapassem o limite
    disponível, conforme política de bloqueio ou autorização definida.

Explique a diferença entre compra, parcela, fatura e pagamento de
fatura. Não trate esses conceitos como um único lançamento financeiro.

## 6.5 Regras de investimentos

-   Aportes deverão aumentar o valor aplicado.
-   Resgates deverão reduzir o valor aplicado.
-   Rendimentos deverão ser registrados separadamente dos aportes.
-   A rentabilidade deverá indicar a metodologia de cálculo e o período
    utilizado.
-   A transferência entre conta e investimento próprio não deverá ser
    contabilizada como despesa de consumo.
-   O saldo de investimento não deverá ser considerado saldo disponível
    em conta corrente.
-   A soma por classe de ativo deverá corresponder à consolidação da
    carteira, respeitando os registros válidos.

## 6.6 Regras de dívidas e parcelamentos

-   A quantidade de parcelas restantes deverá corresponder à quantidade
    total menos a quantidade de parcelas pagas, respeitando limites
    mínimos e máximos.
-   O saldo devedor não poderá ser inferior a zero.
-   Uma dívida deverá ser marcada como quitada quando não houver
    parcelas restantes ou saldo devedor, conforme critério definido.
-   O sistema deverá identificar vencimentos próximos e atrasados.
-   O pagamento de uma parcela deverá atualizar os indicadores de dívida
    e a despesa correspondente sem duplicidade.

## 6.7 Regras de metas financeiras

-   O valor restante deverá ser igual ao valor desejado menos o valor
    acumulado, nunca inferior a zero.
-   O percentual concluído deverá ser limitado a 100%.
-   Uma meta deverá ser considerada atingida quando o valor acumulado
    alcançar ou superar o valor desejado.
-   O aporte mensal necessário deverá considerar o valor restante e o
    tempo disponível até o prazo.
-   Metas com prazo vencido deverão receber status específico, exceto
    quando já atingidas.
-   Atualizações de valores deverão recalcular o progresso
    automaticamente.

## 6.8 Regras de categorias e configurações

-   O usuário poderá criar categorias personalizadas.
-   Categorias vinculadas a movimentações históricas não deverão ser
    excluídas de maneira que comprometa os registros.
-   A alteração de parâmetros de cartões deverá ter efeito definido
    sobre compras futuras e não alterar indevidamente o histórico.
-   O sistema deverá preservar a classificação original das
    movimentações ou aplicar uma política explícita de atualização em
    massa.

Para cada regra de negócio, apresente:

  Campo              Descrição
  ------------------ -----------------------------------
  ID                 Identificador único, como RN-001
  Nome               Título objetivo
  Descrição          Regra em linguagem clara
  Justificativa      Motivo da existência da regra
  Módulos afetados   Áreas do sistema impactadas
  Exceções           Situações especiais, se existirem

Diferencie regras confirmadas pela planilha de regras propostas para
completar o funcionamento do sistema.

------------------------------------------------------------------------

# 7. Regras de cálculo e consistência financeira

Crie uma seção específica para consolidar as fórmulas e os critérios de
cálculo usados em todo o sistema.

No mínimo, formalize:

1.  Saldo inicial e saldo final de cada período.
2.  Total de receitas recebidas e receitas pendentes.
3.  Total de despesas pagas, pendentes e atrasadas.
4.  Resultado operacional mensal.
5.  Percentual de economia.
6.  Percentual da renda comprometida.
7.  Limite utilizado e limite disponível de cada cartão.
8.  Valor das parcelas e tratamento de centavos.
9.  Valor total da fatura.
10. Total aportado, total resgatado e rendimentos.
11. Saldo atual da carteira de investimentos.
12. Saldo devedor e parcelas restantes.
13. Valor restante, percentual concluído e aporte mensal das metas.
14. Patrimônio líquido estimado.

Para cada fórmula, informe:

-   Nome do indicador;
-   Fórmula;
-   Dados utilizados;
-   Status considerados;
-   Exemplo numérico;
-   Cuidados para evitar dupla contagem.

Quando houver mais de uma metodologia possível, explique a diferença e
escolha uma proposta coerente para o Valora, identificando a decisão
como proposta a validar.

------------------------------------------------------------------------

# 8. Fluxos principais de uso

Descreva os fluxos de ponta a ponta, com pré-condições, passos
principais, alternativas e resultado esperado.

Inclua pelo menos:

1.  Cadastro e primeiro acesso do usuário.
2.  Login e recuperação de senha.
3.  Cadastro de uma receita e confirmação de recebimento.
4.  Cadastro de uma despesa e confirmação de pagamento.
5.  Cadastro de cartão de crédito.
6.  Registro de uma compra à vista no cartão e geração da fatura.
7.  Registro de compra parcelada e distribuição automática das parcelas.
8.  Consulta e pagamento de fatura sem duplicação de despesas.
9.  Registro de aporte, resgate e rendimento de investimento.
10. Cadastro e pagamento de parcela de dívida.
11. Criação e acompanhamento de meta financeira.
12. Consulta e exportação de relatório.

Dê atenção especial ao fluxo de compra parcelada, demonstrando a relação
entre compra original, parcelas, faturas e despesas mensais.

------------------------------------------------------------------------

# 9. Modelo conceitual de dados

Apresente uma proposta de entidades e relacionamentos necessários para
sustentar os requisitos.

Avalie, no mínimo, as seguintes entidades:

-   Usuário;
-   Conta financeira;
-   Categoria;
-   Subcategoria;
-   Receita;
-   Despesa;
-   Recorrência;
-   Cartão;
-   Compra no cartão;
-   Parcela da compra;
-   Fatura;
-   Pagamento de fatura;
-   Investimento;
-   Movimentação de investimento;
-   Dívida;
-   Parcela de dívida;
-   Meta financeira;
-   Aporte para meta, se necessário;
-   Sessão ou token de recuperação de senha.

Para cada entidade, indique os principais atributos, identificador,
relacionamentos e restrições relevantes.

Considere que os registros financeiros devem possuir vínculo com o
usuário e que o sistema deverá preservar histórico e integridade
referencial.

Não é necessário escolher um banco de dados específico, a menos que isso
seja solicitado. O modelo deve ser independente de tecnologia.

------------------------------------------------------------------------

# 10. Rastreabilidade e validação

Seguindo as boas práticas da ISO/IEC/IEEE 29148, crie uma matriz de
rastreabilidade relacionando:

-   Objetivos do sistema;
-   Requisitos funcionais;
-   Requisitos não funcionais;
-   Regras de negócio;
-   Módulos afetados;
-   Critérios de aceitação ou casos de teste.

Cada requisito deverá possuir identificador único. Evite requisitos
duplicados, contraditórios ou sem relação com os objetivos do Valora.

Inclua uma seção de validação com perguntas de verificação, como:

-   O requisito é necessário?
-   Está claro e sem ambiguidade?
-   É tecnicamente viável?
-   É verificável por teste, inspeção ou análise?
-   Possui critérios de aceitação?
-   Está consistente com as regras de negócio?
-   Está relacionado a um objetivo do sistema?
-   Possui dependências identificadas?

------------------------------------------------------------------------

# 11. Priorização e delimitação de escopo

Classifique os requisitos utilizando:

-   **Alta:** essencial para a operação principal do sistema;
-   **Média:** importante, mas não impede o funcionamento básico;
-   **Baixa:** melhoria complementar ou evolução futura.

Identifique também:

-   Funcionalidades essenciais para a primeira versão (MVP);
-   Funcionalidades recomendadas para uma segunda etapa;
-   Funcionalidades que dependem de serviços externos ou decisões
    adicionais.

Não assuma que o Valora terá integração bancária automática, importação
de extratos, Open Finance, envio de SMS ou notificações externas, a
menos que isso esteja explicitamente definido. Quando forem
possibilidades futuras, identifique-as como fora do escopo inicial ou
como evolução proposta.

------------------------------------------------------------------------

# 12. Premissas, restrições, dependências e pontos em aberto

Crie seções específicas para:

-   Premissas adotadas;
-   Restrições conhecidas;
-   Dependências técnicas ou externas;
-   Riscos relevantes;
-   Decisões que precisam de validação do responsável pelo produto.

Destaque especialmente as decisões sobre:

-   Conceito oficial de saldo financeiro apresentado no dashboard;
-   Tratamento de compras no dia do fechamento;
-   Cálculo de limite utilizado em compras parceladas;
-   Política de alteração de compras já parcialmente pagas;
-   Tratamento de pagamentos de faturas;
-   Cálculo de rentabilidade dos investimentos;
-   Tratamento de transferências entre contas próprias;
-   Critérios de patrimônio líquido;
-   Exclusão de conta e retenção de histórico;
-   Política de recorrências e lançamentos retroativos.

Não esconda ambiguidades. Registre-as como pontos em aberto quando não
houver informação suficiente para decidir.

------------------------------------------------------------------------

# 13. Estrutura obrigatória do documento final

Organize a ERS/SRS final nesta ordem:

1.  Capa e identificação do documento;
2.  Histórico de versões;
3.  Introdução;
4.  Objetivo do sistema;
5.  Escopo do produto;
6.  Referências normativas e bibliográficas;
7.  Definições, siglas e abreviações;
8.  Visão geral do sistema;
9.  Perfis de usuários e atores;
10. Requisitos funcionais;
11. Requisitos não funcionais;
12. Regras de negócio;
13. Regras e fórmulas de cálculo financeiro;
14. Fluxos de uso;
15. Modelo conceitual de dados;
16. Requisitos de interface e usabilidade;
17. Rastreabilidade;
18. Priorização e delimitação do MVP;
19. Premissas, restrições, dependências e riscos;
20. Pontos em aberto;
21. Critérios gerais de aceitação.

------------------------------------------------------------------------

# 14. Orientações de qualidade e apresentação

O documento deverá:

-   Ser escrito em português brasileiro formal, com linguagem técnica
    clara.
-   Utilizar títulos hierárquicos e numeração consistente.
-   Utilizar tabelas para apresentar requisitos e regras de maneira
    organizada.
-   Manter identificadores únicos e estáveis.
-   Descrever requisitos de forma objetiva, individualizada e testável.
-   Evitar repetir a mesma regra em diferentes requisitos sem
    necessidade.
-   Diferenciar claramente requisitos, regras de negócio, premissas e
    decisões em aberto.
-   Utilizar exemplos financeiros em reais (R\$).
-   Demonstrar cálculos com exemplos coerentes.
-   Considerar o uso simultâneo de vários usuários, mantendo isolamento
    dos dados.
-   Prever histórico financeiro contínuo, sem limitação aos meses
    existentes na planilha.
-   Não inventar integrações, serviços, tecnologias ou funcionalidades
    não aprovadas.
-   Não apresentar requisitos subjetivos sem métricas ou critérios de
    avaliação.
-   Não deixar a integração de cartões e despesas descrita de forma
    superficial.
-   Priorizar a prevenção de inconsistências, duplicidades e erros de
    cálculo financeiro.

## 15. Resultado esperado

Entregue uma **Especificação de Requisitos de Software completa para o
Valora**, que possa ser utilizada como documento-base por analistas,
designers, desenvolvedores e profissionais de testes.

O documento deve ser suficientemente detalhado para que uma equipe
consiga compreender:

-   O que o sistema deverá fazer;
-   Como cada módulo deverá se comportar;
-   Quais dados deverão ser armazenados;
-   Quais validações deverão ser realizadas;
-   Como os cálculos financeiros deverão funcionar;
-   Como os módulos deverão se relacionar;
-   Quais regras não poderão ser violadas;
-   Como verificar se cada requisito foi implementado corretamente.

**Prioridade máxima:** garantir a consistência entre receitas, despesas,
cartões, parcelas, faturas, investimentos, dívidas, metas e saldo
financeiro. Em especial, a compra parcelada cadastrada uma única vez
deverá gerar suas parcelas nas competências corretas e aparecer
automaticamente nas despesas correspondentes, sem duplicar o valor
quando a fatura for paga.

Ao concluir, revise o documento para identificar lacunas, contradições,
ambiguidades, requisitos não verificáveis e regras de negócio
conflitantes. Apresente os pontos não definidos como decisões pendentes,
em vez de inventar uma resposta.


## 16. Tecnologias Utilizadas na criacao do sistema
Front-End = HTML, CSS, JS E REACT
Back-end = Python + Flask
Banco de dados = Postgree

------------------------------------------------------------------------

**Fim do prompt.**
