# Valora — Especificação de Requisitos de Software (ERS/SRS)

> Versão 0.1 — rascunho para validação do responsável pelo produto  
> Data: 23/11/2026  
> Conversão do documento PDF para Markdown. O conteúdo textual foi preservado; elementos gráficos e a diagramação original podem não ser reproduzidos integralmente.

---

ESPECIFICAÇÃO DE REQUISITOS DE SOFTWARE


Valora
Sistema web de organização e controle das finanças pessoais


Documento                       Especificação de Requisitos de Software (ERS/SRS)

Versão                          0.1 — rascunho para validação do responsável pelo produto

Data                            23/11/2026

Idioma / moeda / datas          Português do Brasil (pt-BR) · Real brasileiro (R$) · DD/MM/AAAA

Referências metodológicas       ISO/IEC/IEEE 29148 e ISO/IEC 25010 (sem alegação de certificação ou de conformidade
                                formal)


Este documento é um rascunho técnico. As regras identificadas como “Proposta — a validar” e os pontos listados na seção
## 20. dependem de decisão do responsável pelo produto.


Sumário

### 1. Capa e identificação do documento . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 5

### 2. Histórico de versões . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 5

### 3. Introdução . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 5

### 3.1. Propósito . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 5

### 3.2. Convenções adotadas . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 5

### 3.3. Fontes e limitações . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 5


### 4. Objetivo do sistema . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 5

### 4.1. Objetivo geral . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 5

### 4.2. Objetivos específicos . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 6


### 5. Escopo do produto . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 6

### 5.1. Dentro do escopo . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 6

### 5.2. Fora do escopo inicial . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 6


### 6. Referências normativas e bibliográficas . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 6

### 7. Definições, siglas e abreviações . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 7

### 8. Visão geral do sistema . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 7

### 8.1. Contexto . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 7

### 8.2. Módulos . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 8

### 8.3. Tecnologias definidas . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 8

### 8.4. Relação entre compra, parcela, fatura e pagamento . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 8


### 9. Perfis de usuários e atores . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 9

### 10. Requisitos funcionais . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 10

### 10.1. Cadastro, autenticação e recuperação de acesso . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 10

### 10.2. Dashboard financeiro . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 12

### 10.3. Receitas . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 15

### 10.4. Despesas . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 17

### 10.5. Cartões de crédito e faturas    . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 19

### 10.6. Investimentos . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 23

### 10.7. Contas, dívidas e parcelamentos . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 26

### 10.8. Metas financeiras . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 27

### 10.9. Relatórios financeiros . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 28

### 10.10. Categorias, contas e configurações . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 30


### 11. Requisitos não funcionais . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 34


### 11.1. Adequação funcional . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 34

### 11.2. Eficiência de desempenho . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 34

### 11.3. Compatibilidade . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 35

### 11.4. Usabilidade e experiência do usuário . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 35

### 11.5. Confiabilidade . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 36

### 11.6. Segurança     . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 36

### 11.7. Manutenibilidade . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 37

### 11.8. Portabilidade e outras características . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 37


### 12. Regras de negócio . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 38

### 12.1. Usuários e acesso     . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 38

### 12.2. Receitas e despesas . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 38

### 12.3. Saldo financeiro . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 39

### 12.4. Cartões e faturas . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 40

### 12.5. Investimentos . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 41

### 12.6. Dívidas . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 41

### 12.7. Metas financeiras . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 42

### 12.8. Categorias, configurações e competência . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 42


### 13. Regras e fórmulas de cálculo financeiro . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 43

### 13.1. Cenário de referência dos exemplos . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 43

### 13.2. Fórmulas . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 43

### 13.3. Reconciliação do cenário . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 46


### 14. Fluxos de uso . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 47

### 15. Modelo conceitual de dados . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 50

### 16. Requisitos de interface e usabilidade . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 51

### 17. Rastreabilidade . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 52

### 17.1. Objetivos, módulos e requisitos . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 52

### 17.2. Matriz de rastreabilidade por requisito funcional . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 53

### 17.3. Perguntas de validação aplicadas . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 55

### 17.4. Revisão de consistência do documento        . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 56


### 18. Priorização e delimitação do MVP . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 57

### 18.1. Funcionalidades essenciais para a primeira versão (MVP) — 68 RF           . . . . . . . . . . . . . . . . . . . . . . . . . 58

### 18.2. Funcionalidades recomendadas para a segunda etapa — 24 RF . . . . . . . . . . . . . . . . . . . . . . . . . . . 60

### 18.3. Funcionalidades que dependem de serviços externos ou decisões adicionais            . . . . . . . . . . . . . . . . . . . . 60

### 18.4. Fora do escopo inicial . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 60


### 19. Premissas, restrições, dependências e riscos . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 61

### 19.1. Premissas . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 61


### 19.2. Restrições . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 61

### 19.3. Dependências . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 61

### 19.4. Riscos . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 61


### 20. Pontos em aberto . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 62

### 21. Critérios gerais de aceitação . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 63


### 1. Capa e identificação do documento
 Título                           Especificação de Requisitos de Software (ERS/SRS) do sistema Valora

 Sistema                          Valora — sistema web de controle financeiro pessoal

 Versão e situação                0.1 — rascunho, pendente de revisão e aprovação

 Data de emissão                  23/11/2026

 Elaboração                       Claude (assistente de IA da Anthropic), a partir do documento de entrada
                                  valora_prompt_especificacao_requisitos.md

 Revisão e aprovação              Pendente — responsável pelo produto (a ser identificado)

 Base metodológica                ISO/IEC/IEEE 29148 (estrutura, identificação, rastreabilidade e verificabilidade dos requisitos) e
                                  ISO/IEC 25010 (requisitos de qualidade). São referências metodológicas; este documento não
                                  possui certificação nem conformidade formal com essas normas.

 Distribuição                     Analistas, designers, desenvolvedores e profissionais de testes da equipe do Valora.


### 2. Histórico de versões
 Versão     Data             Descrição                                                         Autoria       Situação

### 0.1. 23/11/2026       Versão inicial completa da ERS, com 92 RF, 43 RNF, 60 RN,         Claude        Pendente de revisão
## 17. fórmulas, 12 fluxos e 21 pontos em aberto.


### 3. Introdução
### 3.1. Propósito
Este documento especifica os requisitos do Valora, sistema web destinado a registrar, acompanhar, organizar e
analisar as finanças pessoais de seus usuários. Ele serve de base para o projeto, o desenvolvimento, os testes e
a validação do software.

### 3.2. Convenções adotadas
• Linguagem normativa: “O sistema deverá…” indica obrigação; propostas a validar são identificadas como tal.
• Identificadores únicos e estáveis: OBJ (objetivos), RF, RNF, RN, F (fórmulas), FL (fluxos), PA (pontos em
   aberto), P (premissas), C (restrições), D (dependências), R (riscos), RI (requisitos de interface) e CT (casos de
   teste).
• Prioridades: Alta (essencial para a operação principal), Média (importante, mas não impede o funcionamento
   básico) e Baixa (melhoria complementar ou evolução futura).
• Origem das regras de negócio: “Planilha” (funcionalidade descrita para a planilha de referência), “Proposta”
   (regra criada para completar o sistema) e “Proposta — a validar” (decisão que exige confirmação).
• Valores de exemplo em reais (R$) usam o cenário de referência da seção 13.1.

### 3.3. Fontes e limitações
A estrutura funcional foi derivada do documento de entrada, que descreve as áreas da planilha
Controle_Financeiro_Pessoal.xlsx. O arquivo da planilha não foi inspecionado na elaboração deste documento;
por isso, as regras marcadas como “Planilha” refletem a descrição do prompt e devem ser confirmadas contra o
arquivo (PA-21). Não foram assumidos integração bancária, importação de extratos, Open Finance, SMS ou
notificações externas.

### 4. Objetivo do sistema
### 4.1. Objetivo geral
Desenvolver um sistema de organização financeira pessoal que permita aos usuários registrar, monitorar e
analisar suas movimentações financeiras, contribuindo para uma melhor compreensão e gestão do próprio
dinheiro.


### 4.2. Objetivos específicos
 ID            Objetivo

### OBJ-01 — Permitir o cadastro, a autenticação e a recuperação de acesso dos usuários.

### OBJ-02 — Centralizar receitas, despesas, cartões, faturas, investimentos, dívidas e metas financeiras.

### OBJ-03 — Apresentar o saldo financeiro atualizado com base nas movimentações registradas.

### OBJ-04 — Automatizar a distribuição de compras parceladas nas despesas dos meses correspondentes.

### OBJ-05 — Permitir o acompanhamento de faturas, limites de cartões e compromissos financeiros.

### OBJ-06 — Apresentar indicadores e relatórios que apoiem o planejamento financeiro.

### OBJ-07 — Facilitar a identificação de padrões de consumo, capacidade de economia e evolução patrimonial.

### OBJ-08 — Oferecer uma interface intuitiva, acessível e simples de utilizar.


### 5. Escopo do produto
### 5.1. Dentro do escopo
• Cadastro, autenticação e recuperação de senha de usuários.
• Dashboard financeiro com indicadores, gráficos e listas resumidas.
• Receitas, despesas (manuais, de cartão e de dívida), recorrências e transferências entre contas próprias.
• Cartões de crédito, compras à vista e parceladas, distribuição automática de parcelas, faturas e seus
   pagamentos.
• Investimentos (aportes, resgates, rendimentos informados), dívidas e parcelamentos, metas financeiras.
• Relatórios, com exportação conforme decisão PA-17, e cadastros configuráveis pelo usuário.
• Isolamento de dados entre usuários e histórico financeiro contínuo, sem limitação de períodos.

### 5.2. Fora do escopo inicial
Os itens abaixo não foram definidos no documento de entrada e são tratados como fora do escopo inicial ou
evolução proposta:
• Integração bancária automática, importação de extratos e Open Finance.
• Envio de SMS e notificações externas (push ou mensagens), exceto o e-mail de recuperação de senha.
• Multimoeda e internacionalização além de pt-BR.
• Cotação automática de ativos e cálculo de tributos sobre investimentos.
• Contas compartilhadas entre usuários e perfis administrativos com acesso a dados financeiros.
• Aplicativos móveis nativos (o sistema é web responsivo).

### 6. Referências normativas e bibliográficas
### 1. ISO/IEC/IEEE 29148 — Systems and software engineering — Life cycle processes — Requirements
engineering. Utilizada como referência metodológica para organização, identificação, rastreabilidade e
verificabilidade dos requisitos.
### 2. ISO/IEC 25010 — Systems and software engineering — Systems and software Quality Requirements and
Evaluation (SQuaRE) — Product quality model. Utilizada como referência para organização dos requisitos não
funcionais.
### 3. BRASIL. Lei nº 13.709, de 14 de agosto de 2018 (Lei Geral de Proteção de Dados Pessoais — LGPD).
### 4. W3C. Web Content Accessibility Guidelines (WCAG) 2.1. Referência para critérios de acessibilidade.
### 5. OWASP. OWASP Top 10 — Web Application Security Risks. Referência para requisitos de segurança de
aplicações web.
### 6. Planilha de referência Controle_Financeiro_Pessoal.xlsx, conforme descrição constante do prompt de
especificação do Valora.


### 7. Documento de entrada: valora_prompt_especificacao_requisitos.md.

### 7. Definições, siglas e abreviações
 Termo                               Definição

 Competência                         Mês de referência ao qual uma despesa ou receita é atribuída para fins de apuração. Para
                                     parcelas de cartão, é o mês de vencimento da fatura (RN-059).

 Compra no cartão                    Fato de consumo realizado com cartão de crédito, com valor total e número de parcelas.

 Parcela                             Fração do valor de uma compra atribuída a uma fatura e a uma competência.

 Fatura                              Obrigação agregada de um cartão, referente a um ciclo entre dois fechamentos, com data de
                                     vencimento.

 Pagamento de fatura                 Liquidação da obrigação da fatura por meio de saída em uma conta; não é nova despesa de
                                     consumo.

 Receita pendente / recebida         Receita prevista que ainda não entrou em conta / receita com recebimento confirmado.

 Despesa pendente / paga /           Despesa não paga com vencimento futuro ou no dia / com pagamento confirmado / não paga
 atrasada                            com vencimento anterior à data atual.

 Saldo disponível                    Saldo consolidado das contas bancárias e carteiras, sem investimentos (RN-014).

 Resultado operacional               Receitas recebidas menos despesas pagas no período (RN-015).

 Patrimônio líquido estimado         Ativos considerados pelo sistema menos obrigações pendentes, conforme RN-019.

 Aporte / Resgate                    Alocação de recursos em investimento / retirada de recursos do investimento.

 MVP                                 Produto mínimo viável: conjunto de funcionalidades essenciais da primeira versão.

 RF / RNF / RN                       Requisito funcional / requisito não funcional / regra de negócio.

 ERS/SRS                             Especificação de Requisitos de Software (Software Requirements Specification).

 LGPD                                Lei Geral de Proteção de Dados Pessoais (Lei nº 13.709/2018).

 HTTPS / TLS                         Protocolo de comunicação segura / protocolo de segurança da camada de transporte.

 BRL                                 Real brasileiro, moeda padrão do sistema.

 RPO / RTO                           Ponto objetivo de recuperação (perda máxima de dados aceita) / tempo objetivo de recuperação.

 WCAG                                Web Content Accessibility Guidelines, diretrizes de acessibilidade do W3C.

 OWASP                               Open Worldwide Application Security Project, projeto que mantém a lista das vulnerabilidades
                                     web mais comuns.


### 8. Visão geral do sistema
### 8.1. Contexto
 Nome                           Valora

 Tipo                           Sistema web de controle financeiro pessoal

 Público-alvo                   Pessoas que desejam registrar, acompanhar, organizar e analisar suas finanças pessoais.

 Idioma inicial                 Português do Brasil (pt-BR)

 Moeda padrão                   Real brasileiro (BRL — R$)

 Formato de datas               DD/MM/AAAA

 Fuso horário                   Configurável por usuário (RF-088); a data atual, usada para atrasos, segue o fuso do usuário.


### 8.2. Módulos
 Código        Módulo                                                                        Requisitos funcionais

 AUT           Cadastro, autenticação e recuperação de acesso                                RF-001 a RF-011

 DSH           Dashboard financeiro                                                          RF-012 a RF-021

 REC           Receitas                                                                      RF-022 a RF-028

 DSP           Despesas                                                                      RF-029 a RF-038

 CAR           Cartões de crédito e faturas                                                  RF-039 a RF-055

 INV           Investimentos                                                                 RF-056 a RF-064

 DIV           Contas, dívidas e parcelamentos                                               RF-065 a RF-070

 MET           Metas financeiras                                                             RF-071 a RF-075

 REL           Relatórios financeiros                                                        RF-076 a RF-082

 CFG           Categorias, contas e configurações                                            RF-083 a RF-092


### 8.3. Tecnologias definidas
 Camada                         Tecnologia

 Front-end                      HTML, CSS, JavaScript e React

 Back-end                       Python com Flask

 Banco de dados                 SQLite (integrado)
As tecnologias foram indicadas no documento de entrada. O modelo conceitual de dados (seção 15) permanece independente
de tecnologia.

### 8.4. Relação entre compra, parcela, fatura e pagamento
A integração entre cartões e despesas é o núcleo do sistema. A compra é registrada uma única vez, gera
parcelas, as parcelas compõem faturas e a fatura é liquidada por um pagamento. O consumo é contabilizado nas
parcelas (e, portanto, nas despesas mensais); o pagamento da fatura apenas liquida a obrigação e baixa a conta,
sem criar nova despesa.


          Compra                          Parcelas 1..n                           Fatura                             Pagamento
       fato de consumo                     fração por fatura                  obrigação do ciclo                     liquida a fatura


                                                     consumo contabilizado                                sem nova despesa


                                        Despesas do mês                                                            Saldo da conta
                                        competência da fatura                                                        saída da fatura


Figura 1 — Fluxo conceitual entre compra, parcela, fatura e pagamento (RN-032, RN-033, RN-035, RN-038).


### 9. Perfis de usuários e atores
 Ator                        Tipo               Descrição e responsabilidades

 Visitante                   Humano             Pessoa sem sessão ativa; pode cadastrar-se, entrar e solicitar recuperação de senha.

 Usuário                     Humano             Pessoa autenticada; gerencia exclusivamente os próprios dados financeiros em todos
                                                os módulos.

 Sistema                     Automático         Executa cálculos, classificações (por exemplo, atrasos), geração de parcelas, faturas,
                                                recorrências e indicadores.

 Serviço de e-mail           Externo            Entrega as mensagens de recuperação de senha (dependência D-01).

 Responsável pelo            Parte              Valida decisões pendentes (seção 20); não possui papel operacional no sistema.
 produto                     interessada
Não há perfil administrativo definido no documento de entrada (PA-13). No escopo inicial, nenhum perfil além do próprio usuário
acessa dados financeiros.


### 10. Requisitos funcionais
Os requisitos estão organizados por módulo, com identificadores sequenciais e estáveis. Cada requisito descreve
uma capacidade principal em linguagem verificável. A linha “Vínculos” indica módulo, objetivos, regras de negócio
relacionadas e fase de entrega (seção 18).

### 10.1. Cadastro, autenticação e recuperação de acesso
### RF-001 — Cadastro de usuário

 Descrição                  O sistema deverá disponibilizar tela de cadastro com nome completo, e-mail, senha e confirmação de
                            senha e criar a conta quando todos os dados forem válidos.

 Prioridade                 Alta

 Ator                       Visitante

 Pré-condições              Visitante não autenticado; e-mail ainda não cadastrado.

 Pós-condições              Conta criada com senha armazenada somente como hash; sessão autenticada iniciada e usuário
                            direcionado à área financeira.

 Critérios de aceitação     • Cadastro com dados válidos cria exatamente um usuário.
                            • Nome vazio ou com mais de 120 caracteres é rejeitado.
                            • Nenhuma senha em texto claro é persistida.
                            • Após o cadastro o usuário acessa o dashboard sem novo login.
                            • Falha de gravação não deixa usuário parcialmente criado.
 Vínculos                   Módulo AUT · OBJ-01 · RN: RN-001, RN-005 · Fase: MVP

### RF-002 — Validação do e-mail no cadastro

 Descrição                  O sistema deverá validar o formato do e-mail e garantir sua unicidade, sem distinção entre maiúsculas e
                            minúsculas.

 Prioridade                 Alta

 Ator                       Sistema

 Pré-condições              Formulário de cadastro submetido.

 Pós-condições              Cadastro bloqueado quando o e-mail for inválido ou já existir.

 Critérios de aceitação     • E-mail sem '@' ou sem domínio é rejeitado com mensagem junto ao campo.
                            • 'Ana@x.com' e 'ana@x.com' são tratados como o mesmo e-mail.
                            • E-mail já cadastrado impede a criação e exibe mensagem orientando a usar o login ou a recuperação
                            de senha.

 Vínculos                   Módulo AUT · OBJ-01 · RN: RN-001 · Fase: MVP

### RF-003 — Validação da senha no cadastro

 Descrição                  O sistema deverá aplicar a política de senha (mínimo de 8 e máximo de 128 caracteres, com ao menos
                            uma letra e um número) e exigir que a confirmação seja idêntica à senha.

 Prioridade                 Alta

 Ator                       Sistema

 Pré-condições              Formulário de cadastro ou de redefinição submetido.

 Pós-condições              Senha aceita somente se atender à política e à confirmação.

 Critérios de aceitação     • Senha com 7 caracteres é rejeitada.
                            • Senha sem número ou sem letra é rejeitada.
                            • Confirmação diferente da senha é rejeitada com mensagem específica.
                            • A política é validada no cliente e no servidor.
 Vínculos                   Módulo AUT · OBJ-01 · RN: RN-001 · Fase: MVP


### RF-004 — Aceite de termos e política de privacidade

 Descrição                  O sistema deverá exigir o aceite dos termos de uso e da política de privacidade no cadastro e registrar a
                            data, a hora e a versão dos textos aceitos.

 Prioridade                 Média

 Ator                       Visitante

 Pré-condições              Textos de termos e política disponíveis para consulta.

 Pós-condições              Aceite registrado e vinculado ao usuário.

 Critérios de aceitação     • Cadastro sem aceite marcado é bloqueado.
                            • O registro do aceite contém data/hora e identificador da versão dos textos.
                            • Os textos podem ser lidos antes do aceite.
 Vínculos                   Módulo AUT · OBJ-01 · RN: RN-001 · Fase: MVP

### RF-005 — Autenticação por e-mail e senha

 Descrição                  O sistema deverá autenticar o usuário por e-mail e senha e exibir a mensagem genérica 'E-mail ou senha
                            inválidos' quando as credenciais forem incorretas.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Conta cadastrada e não bloqueada.

 Pós-condições              Sessão autenticada criada; usuário direcionado ao dashboard.

 Critérios de aceitação     • Credenciais corretas iniciam sessão.
                            • E-mail inexistente e senha incorreta produzem a mesma mensagem e tempo de resposta equivalente.
                            • Rotas financeiras acessadas sem sessão redirecionam ao login.
 Vínculos                   Módulo AUT · OBJ-01 · RN: RN-002 · Fase: MVP

### RF-006 — Exibir ou ocultar senha

 Descrição                  O sistema deverá oferecer controle para exibir ou ocultar o conteúdo dos campos de senha nas telas de
                            login, cadastro e redefinição.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Tela com campo de senha aberta.

 Pós-condições              Campo alterna entre texto visível e oculto sem perder o conteúdo digitado.

 Critérios de aceitação     • O estado inicial do campo é oculto.
                            • O controle é acionável por teclado e possui rótulo acessível.
 Vínculos                   Módulo AUT · OBJ-01, OBJ-08 · sem RN específica · Fase: MVP

### RF-007 — Manter sessão

 Descrição                  O sistema deverá oferecer a opção 'Manter conectado', que estende a duração da sessão até o limite
                            configurado (proposta: 30 dias).

 Prioridade                 Baixa

 Ator                       Usuário

 Pré-condições              Tela de login exibida.

 Pós-condições              Sessão estendida quando a opção for marcada.

 Critérios de aceitação     • Sem a opção marcada, a sessão expira conforme RF-008.
                            • Com a opção marcada, a sessão persiste após fechar o navegador até o limite.
                            • O usuário pode encerrar a sessão manualmente a qualquer momento.
 Vínculos                   Módulo AUT · OBJ-01 · RN: RN-002 · Fase: 2ª etapa


### RF-008 — Encerramento e expiração de sessão

 Descrição                  O sistema deverá permitir o encerramento manual da sessão e expirá-la automaticamente após período
                            de inatividade (proposta: 30 minutos).

 Prioridade                 Alta

 Ator                       Usuário e Sistema

 Pré-condições              Sessão ativa.

 Pós-condições              Sessão invalidada no servidor; acesso às rotas financeiras bloqueado.

 Critérios de aceitação     • Após 'Sair', o botão Voltar do navegador não exibe dados financeiros sem nova autenticação.
                            • Após 30 minutos sem atividade, a próxima ação exige novo login.
                            • O token de sessão invalidado é rejeitado pelo servidor.
 Vínculos                   Módulo AUT · OBJ-01 · RN: RN-002 · Fase: MVP

### RF-009 — Proteção contra tentativas abusivas de acesso

 Descrição                  O sistema deverá bloquear temporariamente novas tentativas de login após 5 falhas consecutivas em 15
                            minutos para o mesmo e-mail, por 15 minutos (parâmetros propostos).

 Prioridade                 Alta

 Ator                       Sistema

 Pré-condições              Tentativas de login registradas.

 Pós-condições              Acesso temporariamente bloqueado; evento de segurança registrado.

 Critérios de aceitação     • A sexta tentativa em 15 minutos é recusada mesmo com senha correta.
                            • A mensagem exibida não revela se o e-mail possui cadastro.
                            • Após o período de bloqueio o login volta a funcionar.
 Vínculos                   Módulo AUT · OBJ-01 · RN: RN-002 · Fase: MVP

### RF-010 — Solicitação de recuperação de senha

 Descrição                  O sistema deverá disponibilizar a opção 'Esqueceu sua senha?', receber o e-mail e, se existir conta, enviar
                            link temporário de redefinição, exibindo sempre a mesma mensagem de confirmação.

 Prioridade                 Alta

 Ator                       Visitante

 Pré-condições              Serviço de envio de e-mail disponível (dependência externa).

 Pós-condições              Token de recuperação gerado, armazenado como hash e enviado ao e-mail cadastrado.

 Critérios de aceitação     • A resposta ao visitante é idêntica para e-mail cadastrado e não cadastrado.
                            • O token tem validade de 60 minutos (proposta) e é de uso único.
                            • Nova solicitação invalida o token anterior ainda não utilizado.
 Vínculos                   Módulo AUT · OBJ-01 · RN: RN-003 · Fase: MVP

### RF-011 — Redefinição de senha por token

 Descrição                  O sistema deverá permitir definir nova senha mediante link com token válido, aplicar a política de senha,
                            invalidar o token após o uso e encerrar as demais sessões do usuário.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Token existente, não expirado e não utilizado.

 Pós-condições              Senha atualizada; token invalidado; sessões anteriores encerradas.

 Critérios de aceitação     • Token expirado ou já utilizado exibe mensagem e não permite a alteração.
                            • Após a redefinição, a senha antiga deixa de autenticar.
                            • Reutilizar o mesmo link é rejeitado.
 Vínculos                   Módulo AUT · OBJ-01 · RN: RN-003 · Fase: MVP


### 10.2. Dashboard financeiro


### RF-012 — Filtro de período do dashboard

 Descrição                  O sistema deverá permitir selecionar o período do dashboard (mês, intervalo personalizado) e exibir, de
                            forma visível, o intervalo ao qual os indicadores se referem.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Usuário autenticado.

 Pós-condições              Indicadores recalculados para o período selecionado.

 Critérios de aceitação     • O período padrão é o mês corrente.
                            • O intervalo aplicado (DD/MM/AAAA a DD/MM/AAAA) é exibido no topo do dashboard.
                            • Períodos passados e futuros podem ser consultados sem limite de meses pré-criados.
 Vínculos                   Módulo DSH · OBJ-03, OBJ-06 · RN: RN-009 · Fase: MVP

### RF-013 — Indicadores de saldo e resultado

 Descrição                  O sistema deverá exibir saldo financeiro atual, total de receitas e de despesas do período e resultado
                            financeiro do período, conforme as fórmulas da seção 13.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Período selecionado.

 Pós-condições              Indicadores exibidos com valores em R$.

 Critérios de aceitação     • Cada indicador possui rótulo que informa sua base de cálculo (realizado ou previsto).
                            • Os valores coincidem com os cálculos do cenário de referência da seção 13.
                            • Valores de naturezas diferentes (conta, investimento) não são somados no saldo.
 Vínculos                   Módulo DSH · OBJ-03, OBJ-06 · RN: RN-014, RN-015, RN-016 · Fase: MVP

### RF-014 — Indicadores de pendências

 Descrição                  O sistema deverá exibir o valor e a quantidade de receitas pendentes e de despesas pendentes e
                            atrasadas do período.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Período selecionado.

 Pós-condições              Pendências exibidas separadas dos valores efetivados.

 Critérios de aceitação     • Despesas atrasadas são exibidas separadamente das pendentes a vencer.
                            • Receitas pendentes não compõem o total de receitas recebidas.
 Vínculos                   Módulo DSH · OBJ-03, OBJ-05 · RN: RN-007, RN-008, RN-010 · Fase: MVP

### RF-015 — Totais de investimentos e dívidas

 Descrição                  O sistema deverá exibir o total investido, o saldo atual da carteira, o total de dívidas e o saldo devedor.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Investimentos ou dívidas cadastrados.

 Pós-condições              Totais exibidos em quadros próprios.

 Critérios de aceitação     • O saldo da carteira é igual à soma das posições por classe de ativo.
                            • O saldo devedor é igual à soma dos saldos devedores das dívidas ativas.
 Vínculos                   Módulo DSH · OBJ-02, OBJ-06 · RN: RN-040, RN-044, RN-046 · Fase: MVP


### RF-016 — Patrimônio líquido estimado

 Descrição                  O sistema deverá calcular e exibir o patrimônio líquido estimado conforme a fórmula F-14, informando que
                            se trata de estimativa baseada em dados registrados pelo usuário.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Contas, investimentos e obrigações cadastrados.

 Pós-condições              Indicador exibido com nota metodológica.

 Critérios de aceitação     • O resultado coincide com o exemplo F-14 (R$ 1.975,00).
                            • Nenhum valor é contado simultaneamente como ativo e passivo ou em duas parcelas do mesmo
                            passivo.

 Vínculos                   Módulo DSH · OBJ-07 · RN: RN-019 · Fase: 2ª etapa

### RF-017 — Médias mensais e percentuais

 Descrição                  O sistema deverá exibir média mensal de receitas e de despesas, percentual da renda comprometida e
                            percentual da renda economizada.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Ao menos um mês com movimentações no período.

 Pós-condições              Indicadores exibidos com a metodologia descrita na seção 13.

 Critérios de aceitação     • Com o período de três meses do exemplo F-16, a média de receitas é R$ 4.300,00.
                            • Divisão por zero (período sem receitas) exibe 'não aplicável' e não gera erro.
 Vínculos                   Módulo DSH · OBJ-06, OBJ-07 · RN: RN-015 · Fase: MVP

### RF-018 — Gráficos principais do dashboard

 Descrição                  O sistema deverá exibir gráficos de evolução mensal de receitas e despesas, resultado por mês e
                            despesas por categoria para o período filtrado.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Período selecionado.

 Pós-condições              Gráficos renderizados com os mesmos dados dos indicadores.

 Critérios de aceitação     • A soma das categorias do gráfico é igual ao total de despesas do período.
                            • Cada gráfico possui título, legenda e alternativa textual (tabela de dados).
 Vínculos                   Módulo DSH · OBJ-06, OBJ-07 · RN: RN-009 · Fase: MVP

### RF-019 — Gráficos complementares do dashboard

 Descrição                  O sistema deverá exibir gráficos de despesas fixas versus variáveis, evolução do saldo acumulado e
                            evolução do patrimônio investido.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Período selecionado.

 Pós-condições              Gráficos exibidos conforme período.

 Critérios de aceitação     • A soma de fixas e variáveis é igual ao total de despesas do período.
                            • A evolução do saldo acumulado coincide com o saldo final mensal (F-01).
 Vínculos                   Módulo DSH · OBJ-06, OBJ-07 · RN: RN-017 · Fase: 2ª etapa


### RF-020 — Listas resumidas do dashboard

 Descrição                  O sistema deverá exibir lista das próximas contas, parcelas de dívidas e faturas a vencer e lista de metas
                            com percentual de progresso.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Registros com vencimento futuro ou metas ativas.

 Pós-condições              Listas exibidas em ordem de vencimento.

 Critérios de aceitação     • Os itens são ordenados por data de vencimento crescente.
                            • Atrasados aparecem destacados antes dos demais.
                            • A lista de metas exibe o percentual concluído de cada meta ativa.
 Vínculos                   Módulo DSH · OBJ-05, OBJ-06 · RN: RN-010, RN-048 · Fase: MVP

### RF-021 — Atualização automática dos indicadores

 Descrição                  O sistema deverá recalcular os indicadores do dashboard após inclusão, edição, exclusão ou alteração de
                            status de qualquer movimentação.

 Prioridade                 Alta

 Ator                       Sistema

 Pré-condições              Operação financeira concluída com sucesso.

 Pós-condições              Dashboard reflete a nova situação.

 Critérios de aceitação     • Marcar uma despesa como paga altera o dashboard na próxima exibição sem ação adicional do
                            usuário.
                            • Dashboard, listagens e relatórios apresentam o mesmo valor para o mesmo período e filtro.
 Vínculos                   Módulo DSH · OBJ-03 · RN: RN-012 · Fase: MVP


### 10.3. Receitas
### RF-022 — Cadastro de receita

 Descrição                  O sistema deverá permitir cadastrar receita com descrição, valor, data prevista, data de recebimento,
                            categoria, origem, conta de recebimento, status, recorrência e observações.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Categoria, origem e conta cadastradas.

 Pós-condições              Receita persistida e vinculada ao usuário.

 Critérios de aceitação     • Valor menor ou igual a zero é rejeitado.
                            • Descrição, valor, data prevista, categoria e conta são obrigatórios.
                            • Status 'recebida' exige data de recebimento.
                            • Status 'pendente' não altera o saldo da conta.
 Vínculos                   Módulo REC · OBJ-02 · RN: RN-005, RN-006, RN-007, RN-023 · Fase: MVP

### RF-023 — Consulta e filtros de receitas

 Descrição                  O sistema deverá listar receitas com filtros por período, categoria, origem e status e exibir o total do
                            resultado filtrado.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Receitas cadastradas.

 Pós-condições              Lista filtrada e total exibidos.

 Critérios de aceitação     • Filtros combinados aplicam-se simultaneamente (operador E).
                            • O total exibido é igual à soma dos itens listados.
                            • Lista vazia exibe mensagem informativa.
 Vínculos                   Módulo REC · OBJ-02, OBJ-06 · RN: RN-007 · Fase: MVP


### RF-024 — Edição de receita

 Descrição                  O sistema deverá permitir editar os dados de uma receita, mantendo as validações do cadastro.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Receita existente do próprio usuário.

 Pós-condições              Receita atualizada; indicadores e saldo recalculados.

 Critérios de aceitação     • Alterar o valor de receita recebida atualiza o saldo da conta.
                            • Tentativa de editar receita de outro usuário é negada.
 Vínculos                   Módulo REC · OBJ-02 · RN: RN-002, RN-012 · Fase: MVP

### RF-025 — Exclusão de receita

 Descrição                  O sistema deverá permitir excluir receita mediante confirmação explícita, preservando registro de auditoria
                            (exclusão lógica).

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Receita existente do próprio usuário.

 Pós-condições              Receita deixa de compor listagens e cálculos; trilha de auditoria mantida.

 Critérios de aceitação     • Sem confirmação a receita não é excluída.
                            • Após a exclusão, saldo, dashboard e relatórios deixam de considerar o valor.
 Vínculos                   Módulo REC · OBJ-02 · RN: RN-012 · Fase: MVP

### RF-026 — Confirmação de recebimento

 Descrição                  O sistema deverá permitir confirmar o recebimento de receita pendente, informando data de recebimento e
                            conta.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Receita com status pendente.

 Pós-condições              Status 'recebida'; saldo da conta acrescido do valor.

 Critérios de aceitação     • A data de recebimento não pode ser vazia.
                            • O saldo da conta aumenta exatamente pelo valor da receita, uma única vez.
                            • Confirmar duas vezes a mesma receita não duplica a entrada.
 Vínculos                   Módulo REC · OBJ-03 · RN: RN-007, RN-014 · Fase: MVP

### RF-027 — Reversão de recebimento

 Descrição                  O sistema deverá permitir reverter uma receita recebida para pendente, estornando seu efeito no saldo da
                            conta.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Receita com status recebida.

 Pós-condições              Status 'pendente'; saldo da conta reduzido do valor.

 Critérios de aceitação     • O saldo retorna ao valor anterior à confirmação.
                            • A reversão é registrada em histórico.
 Vínculos                   Módulo REC · OBJ-03 · RN: RN-007, RN-022 · Fase: 2ª etapa


### RF-028 — Receitas recorrentes

 Descrição                  O sistema deverá gerar ocorrências de receitas recorrentes conforme a periodicidade (semanal, mensal
                            ou anual) e a data final opcionais, sem gerar duplicidades.

 Prioridade                 Média

 Ator                       Sistema

 Pré-condições              Receita marcada como recorrente.

 Pós-condições              Ocorrências geradas com status pendente nas datas previstas.

 Critérios de aceitação     • Executar a geração duas vezes para a mesma competência não cria segunda ocorrência.
                            • Alterar a recorrência afeta somente ocorrências futuras ainda pendentes.
 Vínculos                   Módulo REC · OBJ-02 · RN: RN-011 · Fase: MVP


### 10.4. Despesas
### RF-029 — Cadastro de despesa

 Descrição                  O sistema deverá permitir cadastrar despesa com descrição, valor, data de lançamento, vencimento, data
                            de pagamento, categoria, subcategoria, tipo (fixa ou variável), forma de pagamento, conta, status,
                            recorrência e observações.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Categoria e conta cadastradas.

 Pós-condições              Despesa persistida com origem 'manual'.

 Critérios de aceitação     • Valor menor ou igual a zero é rejeitado.
                            • Descrição, valor, vencimento, categoria, tipo e conta são obrigatórios.
                            • Subcategoria deve pertencer à categoria escolhida.
                            • Status 'paga' exige data de pagamento.
 Vínculos                   Módulo DSP · OBJ-02 · RN: RN-005, RN-006, RN-008, RN-013 · Fase: MVP

### RF-030 — Consulta e filtros de despesas

 Descrição                  O sistema deverá listar despesas por período, categoria, subcategoria, tipo, forma de pagamento e
                            situação, exibindo o total filtrado.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Despesas cadastradas.

 Pós-condições              Lista filtrada e total exibidos.

 Critérios de aceitação     • O total é igual à soma dos itens listados.
                            • Parcelas de cartão e despesas manuais aparecem na mesma lista, identificadas pela origem.
 Vínculos                   Módulo DSP · OBJ-02, OBJ-07 · RN: RN-008, RN-013 · Fase: MVP

### RF-031 — Edição de despesa manual

 Descrição                  O sistema deverá permitir editar despesas de origem manual; despesas geradas por cartão ou dívida
                            deverão ser alteradas apenas na compra ou dívida de origem.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Despesa existente do próprio usuário.

 Pós-condições              Despesa atualizada; indicadores recalculados.

 Critérios de aceitação     • Despesa de origem 'cartão' exibe os campos de valor e vencimento bloqueados com indicação do
                            registro de origem.
                            • Alterações em despesa paga atualizam o saldo da conta.
 Vínculos                   Módulo DSP · OBJ-02 · RN: RN-012, RN-013 · Fase: MVP


### RF-032 — Exclusão de despesa manual

 Descrição                  O sistema deverá permitir excluir despesa manual mediante confirmação, com exclusão lógica e
                            atualização dos cálculos.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Despesa manual existente do próprio usuário.

 Pós-condições              Despesa removida das listagens e cálculos; auditoria mantida.

 Critérios de aceitação     • Despesa de origem 'cartão' ou 'dívida' não pode ser excluída pela tela de despesas.
                            • Excluir despesa paga estorna a saída na conta.
 Vínculos                   Módulo DSP · OBJ-02 · RN: RN-012, RN-013 · Fase: MVP

### RF-033 — Confirmação de pagamento de despesa

 Descrição                  O sistema deverá permitir confirmar o pagamento de despesa pendente ou atrasada, informando data de
                            pagamento e conta.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Despesa manual ou de dívida com status pendente ou atrasada.

 Pós-condições              Status 'paga'; saldo da conta reduzido.

 Critérios de aceitação     • O saldo da conta diminui exatamente pelo valor, uma única vez.
                            • Parcelas de cartão só mudam para 'paga' pelo pagamento da fatura (RF-051).
 Vínculos                   Módulo DSP · OBJ-03 · RN: RN-008, RN-014 · Fase: MVP

### RF-034 — Reversão de pagamento de despesa

 Descrição                  O sistema deverá permitir reverter uma despesa paga para pendente, estornando o efeito no saldo da
                            conta.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Despesa manual paga.

 Pós-condições              Status 'pendente' ou 'atrasada' conforme o vencimento; saldo restituído.

 Critérios de aceitação     • O saldo retorna ao valor anterior ao pagamento.
 Vínculos                   Módulo DSP · OBJ-03 · RN: RN-008, RN-022 · Fase: 2ª etapa

### RF-035 — Identificação de despesas atrasadas

 Descrição                  O sistema deverá classificar como atrasada toda despesa não paga cujo vencimento seja anterior à data
                            atual no fuso do usuário.

 Prioridade                 Alta

 Ator                       Sistema

 Pré-condições              Despesa com vencimento e sem pagamento.

 Pós-condições              Situação 'atrasada' exibida e contabilizada nos indicadores.

 Critérios de aceitação     • No dia do vencimento a despesa ainda é 'pendente'.
                            • No dia seguinte sem pagamento passa a 'atrasada' sem ação do usuário.
                            • Despesa paga nunca é 'atrasada'.
 Vínculos                   Módulo DSP · OBJ-05 · RN: RN-010 · Fase: MVP


### RF-036 — Despesas recorrentes

 Descrição                  O sistema deverá gerar ocorrências de despesas recorrentes (semanal, mensal ou anual) sem
                            duplicidades.

 Prioridade                 Média

 Ator                       Sistema

 Pré-condições              Despesa marcada como recorrente.

 Pós-condições              Ocorrências geradas com status pendente.

 Critérios de aceitação     • Executar a geração duas vezes não duplica a ocorrência da competência.
                            • Alterar a recorrência não altera ocorrências já pagas.
 Vínculos                   Módulo DSP · OBJ-02 · RN: RN-011 · Fase: MVP

### RF-037 — Exibição das parcelas de cartão nas despesas

 Descrição                  O sistema deverá exibir cada parcela de compra no cartão na lista de despesas da competência
                            correspondente, com identificação da compra original, cartão e numeração 'n/N' (por exemplo, 2/10).

 Prioridade                 Alta

 Ator                       Sistema

 Pré-condições              Compra parcelada registrada.

 Pós-condições              Parcela visível exatamente uma vez na competência correta.

 Critérios de aceitação     • A parcela 2/10 do notebook aparece em 12/2026 e somente nela.
                            • A descrição exibe o nome da compra e a numeração 'n/N'.
                            • Clicar na parcela leva à compra de origem.
 Vínculos                   Módulo DSP · OBJ-04 · RN: RN-013, RN-032, RN-033 · Fase: MVP

### RF-038 — Prevenção de duplicidade com compras de cartão

 Descrição                  O sistema deverá impedir o cadastro de despesa manual com forma de pagamento 'cartão de crédito',
                            direcionando o usuário ao registro de compra no cartão.

 Prioridade                 Alta

 Ator                       Sistema

 Pré-condições              Usuário cadastrando despesa manual.

 Pós-condições              Nenhuma despesa de cartão é criada fora do módulo de cartões.

 Critérios de aceitação     • Selecionar 'cartão de crédito' na despesa exibe orientação e abre o fluxo de compra no cartão.
                            • Não existe caminho na interface para salvar despesa manual paga com cartão.
 Vínculos                   Módulo DSP · OBJ-04 · RN: RN-013, RN-035 · Fase: MVP


### 10.5. Cartões de crédito e faturas
### RF-039 — Cadastro de cartão de crédito

 Descrição                  O sistema deverá permitir cadastrar cartão com nome, instituição, limite total, dia de fechamento, dia de
                            vencimento e situação.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Instituição financeira cadastrada.

 Pós-condições              Cartão ativo vinculado ao usuário.

 Critérios de aceitação     • Limite deve ser maior que zero.
                            • Dias de fechamento e vencimento aceitam valores de 1 a 31.
                            • Nome do cartão é único por usuário entre cartões ativos.
 Vínculos                   Módulo CAR · OBJ-02, OBJ-05 · RN: RN-005, RN-030 · Fase: MVP


### RF-040 — Edição de parâmetros do cartão

 Descrição                  O sistema deverá permitir alterar limite, dia de fechamento e dia de vencimento, aplicando novos dias
                            somente a faturas ainda não fechadas e preservando o histórico.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Cartão existente.

 Pós-condições              Parâmetros atualizados com data de vigência registrada.

 Critérios de aceitação     • Faturas já fechadas não mudam de data de fechamento ou vencimento.
                            • O histórico de parâmetros fica consultável.
 Vínculos                   Módulo CAR · OBJ-05 · RN: RN-039 · Fase: MVP

### RF-041 — Inativação e reativação de cartão

 Descrição                  O sistema deverá permitir inativar e reativar cartão; cartão inativo não aceita novas compras, mas mantém
                            histórico e faturas.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Cartão existente.

 Pós-condições              Situação do cartão alterada.

 Critérios de aceitação     • Registrar compra em cartão inativo é bloqueado.
                            • Faturas e parcelas existentes continuam consultáveis e pagáveis.
 Vínculos                   Módulo CAR · OBJ-05 · RN: RN-036, RN-057 · Fase: MVP

### RF-042 — Painel do cartão

 Descrição                  O sistema deverá exibir, por cartão, limite total, utilizado e disponível, percentual de utilização, fatura atual,
                            faturas futuras, compras parceladas, saldo comprometido em parcelas futuras e datas de fechamento e
                            vencimento.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Cartão cadastrado.

 Pós-condições              Painel exibido com valores calculados.

 Critérios de aceitação     • No cenário de referência: utilizado R$ 2.960,00, disponível R$ 2.040,00 e utilização 59,2%.
                            • Data do próximo fechamento e vencimento respeitam RN-030.
 Vínculos                   Módulo CAR · OBJ-05 · RN: RN-030, RN-031 · Fase: MVP

### RF-043 — Registro de compra à vista no cartão

 Descrição                  O sistema deverá registrar compra à vista como compra de uma parcela, vinculada a um único cartão,
                            categoria e subcategoria.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Cartão ativo.

 Pós-condições              Compra e parcela 1/1 criadas e atribuídas à fatura correta.

 Critérios de aceitação     • A compra gera exatamente uma parcela de valor igual ao total.
                            • A parcela aparece nas despesas da competência da fatura.
 Vínculos                   Módulo CAR · OBJ-04 · RN: RN-024, RN-027, RN-032 · Fase: MVP


### RF-044 — Registro de compra parcelada

 Descrição                  O sistema deverá registrar compra parcelada informando descrição, cartão, data da compra, valor total,
                            número de parcelas, categoria, subcategoria e observações, calculando o valor das parcelas conforme
                            RN-026.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Cartão ativo.

 Pós-condições              Compra e todas as parcelas criadas de forma atômica.

 Critérios de aceitação     • Número de parcelas deve ser inteiro de 1 até o máximo configurado (proposta: 48).
                            • R$ 1.000,00 em 3x gera 333,34 + 333,33 + 333,33.
                            • A soma das parcelas é sempre igual ao valor total.
                            • Falha na criação de qualquer parcela desfaz toda a operação.
 Vínculos                   Módulo CAR · OBJ-04 · RN: RN-024, RN-025, RN-026 · Fase: MVP

### RF-045 — Determinação da fatura de primeira cobrança

 Descrição                  O sistema deverá determinar a fatura da primeira parcela a partir da data da compra e dos dias de
                            fechamento e vencimento vigentes do cartão.

 Prioridade                 Alta

 Ator                       Sistema

 Pré-condições              Compra registrada.

 Pós-condições              Primeira parcela atribuída à fatura correta.

 Critérios de aceitação     • Cartão com fechamento no dia 25: compra em 20/10/2026 vai para a fatura que vence em 05/11/2026.
                            • Compra em 26/10/2026 vai para a fatura que vence em 05/12/2026.
                            • Compra no dia do fechamento segue a política configurada (RN-029).
                            • Fechamento no dia 31 em mês com 30 dias ocorre no dia 30.
 Vínculos                   Módulo CAR · OBJ-04 · RN: RN-027, RN-028, RN-029, RN-030 · Fase: MVP

### RF-046 — Distribuição das parcelas em faturas e competências

 Descrição                  O sistema deverá atribuir cada parcela subsequente à fatura do mês seguinte, gerando as faturas futuras
                            necessárias e definindo a competência da parcela conforme RN-059.

 Prioridade                 Alta

 Ator                       Sistema

 Pré-condições              Primeira fatura determinada.

 Pós-condições              Todas as parcelas associadas a faturas e competências distintas.

 Critérios de aceitação     • Compra de 10 parcelas em 20/10/2026 gera parcelas em 11/2026, 12/2026 até 08/2027.
                            • Cada fatura contém no máximo uma parcela da mesma compra.
                            • Faturas futuras são criadas automaticamente quando inexistentes.
 Vínculos                   Módulo CAR · OBJ-04 · RN: RN-032, RN-033, RN-059 · Fase: MVP

### RF-047 — Edição de compra no cartão

 Descrição                  O sistema deverá permitir editar descrição, categoria e observações de qualquer compra e valor, número
                            de parcelas ou data somente quando houver parcelas não pagas, recalculando apenas as parcelas ainda
                            não pagas.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Compra existente.

 Pós-condições              Compra e parcelas não pagas atualizadas; parcelas pagas preservadas.

 Critérios de aceitação     • Parcelas já pagas não têm valor, data ou fatura alterados.
                            • A soma das parcelas continua igual ao valor total após a edição.
                            • Não é possível reduzir o total abaixo do valor já pago.
 Vínculos                   Módulo CAR · OBJ-04 · RN: RN-034 · Fase: MVP


### RF-048 — Exclusão ou cancelamento de compra

 Descrição                  O sistema deverá permitir cancelar compra, removendo as parcelas não pagas e mantendo as pagas, com
                            registro do cancelamento.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Compra existente.

 Pós-condições              Parcelas futuras removidas; limite liberado; histórico mantido.

 Critérios de aceitação     • Compra sem parcelas pagas é cancelada integralmente.
                            • Compra com parcelas pagas mantém as pagas e remove as demais.
                            • O limite utilizado reduz-se do valor das parcelas removidas.
 Vínculos                   Módulo CAR · OBJ-04 · RN: RN-034 · Fase: MVP

### RF-049 — Consulta de faturas

 Descrição                  O sistema deverá listar faturas por cartão e competência com situação (aberta, fechada, paga ou
                            atrasada), datas de fechamento e vencimento e valor total.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Cartão com compras.

 Pós-condições              Lista de faturas exibida.

 Critérios de aceitação     • Fatura aberta é a que ainda não atingiu a data de fechamento.
                            • Fatura fechada e não paga após o vencimento é exibida como atrasada.
 Vínculos                   Módulo CAR · OBJ-05 · RN: RN-030, RN-038 · Fase: MVP

### RF-050 — Detalhamento da fatura

 Descrição                  O sistema deverá exibir, para cada fatura, as parcelas que a compõem com compra de origem, data da
                            compra, numeração e valor, além do total.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Fatura existente.

 Pós-condições              Detalhamento exibido.

 Critérios de aceitação     • O total exibido é igual à soma das parcelas listadas.
                            • Fatura de 12/2026 do cenário de referência totaliza R$ 540,00.
 Vínculos                   Módulo CAR · OBJ-05 · RN: RN-038 · Fase: MVP

### RF-051 — Pagamento de fatura

 Descrição                  O sistema deverá registrar o pagamento integral da fatura, informando data e conta, liquidando suas
                            parcelas e debitando a conta, sem criar nova despesa de consumo.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Fatura fechada com valor maior que zero e não paga.

 Pós-condições              Fatura 'paga'; parcelas liquidadas; saída registrada na conta.

 Critérios de aceitação     • O total de despesas do período não aumenta com o pagamento.
                            • O saldo da conta diminui exatamente pelo valor da fatura.
                            • Pagar a mesma fatura duas vezes é bloqueado.
                            • Parcelas passam a 'paga' na data do pagamento.
 Vínculos                   Módulo CAR · OBJ-04, OBJ-05 · RN: RN-035, RN-038, RN-060 · Fase: MVP


### RF-052 — Estorno de pagamento de fatura

 Descrição                  O sistema deverá permitir desfazer o pagamento de fatura, reabrindo as parcelas e estornando a saída na
                            conta.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Fatura paga.

 Pós-condições              Fatura e parcelas retornam ao estado anterior ao pagamento.

 Critérios de aceitação     • O saldo da conta retorna ao valor anterior.
                            • O estorno fica registrado em histórico.
 Vínculos                   Módulo CAR · OBJ-05 · RN: RN-022, RN-035 · Fase: 2ª etapa

### RF-053 — Visão de estágios das compras do cartão

 Descrição                  O sistema deverá apresentar separadamente o que já foi lançado, o que está faturado, o que está
                            pendente de pagamento e o que ainda será cobrado em faturas futuras.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Cartão com compras.

 Pós-condições              Quatro totais exibidos por cartão e por período.

 Critérios de aceitação     • Lançado = soma de todas as compras; faturado = parcelas de faturas fechadas; pendente = faturado
                            não pago; a cobrar = parcelas de faturas ainda abertas ou futuras.
                            • Os totais são coerentes entre si e com o limite utilizado.
 Vínculos                   Módulo CAR · OBJ-04, OBJ-05 · RN: RN-038 · Fase: MVP

### RF-054 — Alerta de compra acima do limite

 Descrição                  O sistema deverá sinalizar a compra que exceda o limite disponível do cartão e, conforme a política
                            configurada, bloquear ou exigir confirmação do usuário.

 Prioridade                 Alta

 Ator                       Sistema

 Pré-condições              Compra em fase de registro.

 Pós-condições              Alerta exibido antes da gravação.

 Critérios de aceitação     • Compra de R$ 3.000,00 com limite disponível de R$ 2.040,00 exibe o alerta.
                            • Na política 'confirmar', a compra é gravada somente após confirmação explícita.
 Vínculos                   Módulo CAR · OBJ-05 · RN: RN-037 · Fase: MVP

### RF-055 — Estorno de compra no cartão

 Descrição                  O sistema deverá registrar estorno parcial ou total de compra como crédito na fatura aberta, reduzindo o
                            limite utilizado.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Compra existente.

 Pós-condições              Crédito aplicado na fatura aberta.

 Critérios de aceitação     • O estorno não pode exceder o valor da compra.
                            • O valor total da fatura é reduzido do estorno.
 Vínculos                   Módulo CAR · OBJ-05 · RN: RN-022, RN-031 · Fase: 2ª etapa


### 10.6. Investimentos


### RF-056 — Cadastro de investimento

 Descrição                  O sistema deverá permitir cadastrar investimento com tipo, instituição, descrição e saldo inicial opcional.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Tipo e instituição cadastrados.

 Pós-condições              Investimento disponível para movimentações.

 Critérios de aceitação     • Tipo e instituição são obrigatórios.
                            • Saldo inicial negativo é rejeitado.
                            • Saldo inicial não gera despesa nem receita.
 Vínculos                   Módulo INV · OBJ-02 · RN: RN-005, RN-043 · Fase: MVP

### RF-057 — Registro de aporte

 Descrição                  O sistema deverá registrar aporte em investimento, debitando a conta de origem e aumentando o valor
                            aplicado, sem tratá-lo como despesa de consumo.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Investimento e conta existentes.

 Pós-condições              Aporte registrado; saldo da conta reduzido; posição aumentada.

 Critérios de aceitação     • Aporte de R$ 500,00 reduz a conta em R$ 500,00 e não altera o total de despesas.
                            • Valor deve ser maior que zero.
 Vínculos                   Módulo INV · OBJ-02, OBJ-03 · RN: RN-018, RN-040 · Fase: MVP

### RF-058 — Registro de resgate

 Descrição                  O sistema deverá registrar resgate, creditando a conta de destino e reduzindo a posição, sem tratá-lo
                            como receita operacional.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Posição disponível suficiente.

 Pós-condições              Resgate registrado; saldo da conta acrescido; posição reduzida.

 Critérios de aceitação     • Resgate superior à posição é rejeitado.
                            • O resgate não compõe o total de receitas do período.
 Vínculos                   Módulo INV · OBJ-02, OBJ-03 · RN: RN-018, RN-040 · Fase: MVP

### RF-059 — Registro de rendimento

 Descrição                  O sistema deverá registrar rendimento informado pelo usuário, separado dos aportes, aumentando a
                            posição sem afetar contas.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Investimento existente.

 Pós-condições              Rendimento registrado; posição aumentada.

 Critérios de aceitação     • O rendimento não altera o saldo de nenhuma conta.
                            • O rendimento é armazenado e exibido separado de aportes e resgates.
 Vínculos                   Módulo INV · OBJ-02 · RN: RN-041 · Fase: MVP


### RF-060 — Posição por tipo e por instituição

 Descrição                  O sistema deverá consultar a posição atual agrupada por tipo de investimento e por instituição.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Investimentos cadastrados.

 Pós-condições              Posições exibidas e totalizadas.

 Critérios de aceitação     • A soma das posições por tipo é igual à soma por instituição e ao saldo da carteira.
                            • No exemplo F-11, a posição do CDB é R$ 5.545,00.
 Vínculos                   Módulo INV · OBJ-02, OBJ-07 · RN: RN-044 · Fase: MVP

### RF-061 — Evolução mensal e totais da carteira

 Descrição                  O sistema deverá exibir a evolução mensal da posição e os totais aportado, resgatado e de rendimentos
                            acumulados.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Movimentações registradas.

 Pós-condições              Evolução e totais exibidos para o período.

 Critérios de aceitação     • Posição final = posição inicial + aportes − resgates + rendimentos, para cada mês.
 Vínculos                   Módulo INV · OBJ-07 · RN: RN-040, RN-041 · Fase: 2ª etapa

### RF-062 — Rentabilidade com metodologia explícita

 Descrição                  O sistema deverá exibir a rentabilidade do período calculada pela fórmula F-17 e informar a metodologia e
                            o período utilizados.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Rendimentos registrados no período.

 Pós-condições              Rentabilidade exibida com nota metodológica.

 Critérios de aceitação     • No exemplo F-17 a rentabilidade é 0,82%.
                            • A tela informa que o cálculo é simplificado e baseado em dados informados.
 Vínculos                   Módulo INV · OBJ-07 · RN: RN-042 · Fase: 2ª etapa

### RF-063 — Edição e exclusão de movimentações de investimento

 Descrição                  O sistema deverá permitir editar ou excluir movimentações de investimento, recalculando posições e
                            saldos de conta vinculados.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Movimentação existente.

 Pós-condições              Posição e contas recalculadas.

 Critérios de aceitação     • A exclusão de um aporte devolve o valor ao saldo da conta.
                            • Edição que tornaria a posição negativa é rejeitada.
 Vínculos                   Módulo INV · OBJ-02 · RN: RN-012, RN-040 · Fase: MVP


### RF-064 — Aviso sobre dados informados pelo usuário

 Descrição                  O sistema deverá informar, no módulo de investimentos, que saldos e rendimentos dependem de
                            informações inseridas pelo usuário e não de integração com instituições.

 Prioridade                 Média

 Ator                       Sistema

 Pré-condições              Módulo de investimentos exibido.

 Pós-condições              Aviso visível.

 Critérios de aceitação     • O aviso aparece na tela de posição e nos relatórios de investimentos.
 Vínculos                   Módulo INV · OBJ-02 · RN: RN-042 · Fase: MVP


### 10.7. Contas, dívidas e parcelamentos
### RF-065 — Cadastro de dívida

 Descrição                  O sistema deverá permitir cadastrar dívida com nome, credor, valor original, valor da parcela, quantidade
                            de parcelas, parcelas pagas, dia de vencimento e status.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Usuário autenticado.

 Pós-condições              Dívida ativa com cronograma de parcelas gerado.

 Critérios de aceitação     • Parcelas pagas deve estar entre 0 e a quantidade total.
                            • Valor da parcela e quantidade devem ser maiores que zero.
                            • Dívida com parcelas pagas igual ao total é criada como quitada.
 Vínculos                   Módulo DIV · OBJ-02, OBJ-05 · RN: RN-045, RN-046, RN-047 · Fase: MVP

### RF-066 — Cálculos e situação da dívida

 Descrição                  O sistema deverá calcular e exibir parcelas restantes, valor amortizado, saldo devedor e próximo
                            vencimento.

 Prioridade                 Alta

 Ator                       Sistema

 Pré-condições              Dívida cadastrada.

 Pós-condições              Valores exibidos e atualizados.

 Critérios de aceitação     • Para 12 parcelas de R$ 550,00 com 5 pagas: restantes 7, amortizado R$ 2.750,00, saldo devedor R$
                            3.850,00.
                            • O saldo devedor nunca é negativo.
 Vínculos                   Módulo DIV · OBJ-05, OBJ-06 · RN: RN-045, RN-046 · Fase: MVP

### RF-067 — Pagamento de parcela de dívida

 Descrição                  O sistema deverá registrar o pagamento de parcela de dívida, informando data e conta, atualizando
                            parcelas pagas e saldo devedor.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Dívida com parcela em aberto.

 Pós-condições              Parcela paga; conta debitada; indicadores atualizados.

 Critérios de aceitação     • Pagar a mesma parcela duas vezes é bloqueado.
                            • A última parcela paga altera a dívida para 'quitada'.
 Vínculos                   Módulo DIV · OBJ-05 · RN: RN-047, RN-049 · Fase: MVP


### RF-068 — Despesa vinculada à parcela de dívida

 Descrição                  O sistema deverá gerar uma despesa vinculada para cada parcela de dívida na competência do
                            vencimento e impedir seu cadastro duplicado como despesa manual.

 Prioridade                 Alta

 Ator                       Sistema

 Pré-condições              Dívida ativa.

 Pós-condições              Uma despesa vinculada por parcela em aberto.

 Critérios de aceitação     • Cada parcela corresponde a exatamente uma despesa de origem 'dívida'.
                            • Pagar a parcela pela dívida ou pela despesa produz um único pagamento.
                            • Ao cadastrar despesa manual semelhante, o sistema oferece vinculá-la a uma dívida existente.
 Vínculos                   Módulo DIV · OBJ-04, OBJ-05 · RN: RN-013, RN-049 · Fase: MVP

### RF-069 — Alertas de vencimento e quitação

 Descrição                  O sistema deverá sinalizar dívidas com vencimento em até 7 dias (parâmetro proposto), parcelas em
                            atraso e dívidas quitadas.

 Prioridade                 Média

 Ator                       Sistema

 Pré-condições              Dívidas ativas.

 Pós-condições              Alertas exibidos no módulo e no dashboard.

 Critérios de aceitação     • Parcela vencendo em 7 dias exibe alerta de vencimento próximo.
                            • Parcela vencida e não paga exibe alerta de atraso.
 Vínculos                   Módulo DIV · OBJ-05 · RN: RN-048 · Fase: MVP

### RF-070 — Edição e encerramento de dívida

 Descrição                  O sistema deverá permitir editar dados da dívida e encerrá-la, preservando as parcelas já pagas.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Dívida existente.

 Pós-condições              Dívida atualizada ou encerrada; histórico preservado.

 Critérios de aceitação     • Parcelas pagas não são alteradas pela edição.
                            • Alterar quantidade de parcelas para menos que as pagas é rejeitado.
 Vínculos                   Módulo DIV · OBJ-02 · RN: RN-045, RN-047 · Fase: 2ª etapa


### 10.8. Metas financeiras
### RF-071 — Cadastro de meta financeira

 Descrição                  O sistema deverá permitir cadastrar meta com nome, categoria, valor desejado, valor já acumulado, data
                            limite e observações.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Usuário autenticado.

 Pós-condições              Meta criada com status calculado.

 Critérios de aceitação     • Valor desejado deve ser maior que zero.
                            • Valor acumulado não pode ser negativo.
 Vínculos                   Módulo MET · OBJ-02, OBJ-07 · RN: RN-050, RN-055 · Fase: 2ª etapa


### RF-072 — Atualização do valor acumulado

 Descrição                  O sistema deverá permitir atualizar o valor acumulado da meta e recalcular o progresso automaticamente.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Meta existente.

 Pós-condições              Valor acumulado e indicadores atualizados.

 Critérios de aceitação     • Após atualizar, restante, percentual e aporte mensal refletem o novo valor.
                            • O valor acumulado não está vinculado automaticamente ao saldo de contas ou investimentos.
 Vínculos                   Módulo MET · OBJ-07 · RN: RN-055 · Fase: 2ª etapa

### RF-073 — Cálculo do progresso da meta

 Descrição                  O sistema deverá calcular valor restante, percentual concluído, meses restantes e aporte mensal
                            necessário conforme a fórmula F-13.

 Prioridade                 Média

 Ator                       Sistema

 Pré-condições              Meta existente.

 Pós-condições              Indicadores exibidos.

 Critérios de aceitação     • No exemplo F-13: restante R$ 9.000,00, 25,00%, 11 meses e aporte de R$ 818,19.
                            • O percentual é limitado a 100%.
 Vínculos                   Módulo MET · OBJ-07 · RN: RN-050, RN-051, RN-053 · Fase: 2ª etapa

### RF-074 — Status da meta

 Descrição                  O sistema deverá classificar a meta como 'em progresso', 'atingida' ou 'prazo expirado'.

 Prioridade                 Média

 Ator                       Sistema

 Pré-condições              Meta existente.

 Pós-condições              Status exibido e atualizado diariamente.

 Critérios de aceitação     • Acumulado maior ou igual ao desejado resulta em 'atingida', mesmo após a data limite.
                            • Meta não atingida com data limite passada resulta em 'prazo expirado'.
 Vínculos                   Módulo MET · OBJ-07 · RN: RN-052, RN-054 · Fase: 2ª etapa

### RF-075 — Edição e exclusão de meta

 Descrição                  O sistema deverá permitir editar e excluir metas mediante confirmação.

 Prioridade                 Baixa

 Ator                       Usuário

 Pré-condições              Meta existente.

 Pós-condições              Meta atualizada ou removida.

 Critérios de aceitação     • A exclusão exige confirmação.
                            • Editar o valor desejado recalcula todos os indicadores.
 Vínculos                   Módulo MET · OBJ-02 · RN: RN-055 · Fase: 2ª etapa


### 10.9. Relatórios financeiros


### RF-076 — Relatórios de receitas e de despesas por período

 Descrição                  O sistema deverá gerar relatórios de receitas e de despesas por período, com filtros e totais.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Movimentações no período.

 Pós-condições              Relatório exibido em tela.

 Critérios de aceitação     • O total do relatório é igual ao total das listagens para o mesmo filtro.
                            • Parcelas de cartão e despesas manuais são distinguíveis pela origem.
 Vínculos                   Módulo REL · OBJ-06 · RN: RN-009, RN-013 · Fase: MVP

### RF-077 — Relatórios analíticos de despesas

 Descrição                  O sistema deverá gerar relatórios de despesas por categoria e subcategoria, comparativo entre receitas e
                            despesas, resultado mensal e despesas fixas versus variáveis.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Movimentações no período.

 Pós-condições              Relatórios exibidos.

 Critérios de aceitação     • A soma das categorias é igual ao total de despesas.
                            • O resultado mensal coincide com F-04.
 Vínculos                   Módulo REL · OBJ-06, OBJ-07 · RN: RN-015 · Fase: 2ª etapa

### RF-078 — Relatório de cartões e faturas

 Descrição                  O sistema deverá gerar relatório de cartões e faturas com compras, parcelas, totais por fatura, limite
                            utilizado e compromisso futuro.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Cartões com compras.

 Pós-condições              Relatório exibido.

 Critérios de aceitação     • O total por fatura coincide com RF-050.
                            • O compromisso futuro coincide com o saldo comprometido de RF-042.
 Vínculos                   Módulo REL · OBJ-05, OBJ-06 · RN: RN-031, RN-038 · Fase: 2ª etapa

### RF-079 — Relatório de dívidas e compromissos

 Descrição                  O sistema deverá gerar relatório de dívidas e compromissos com saldo devedor, parcelas e vencimentos.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Dívidas cadastradas.

 Pós-condições              Relatório exibido.

 Critérios de aceitação     • O saldo devedor total coincide com o dashboard.
 Vínculos                   Módulo REL · OBJ-05, OBJ-06 · RN: RN-046 · Fase: 2ª etapa


### RF-080 — Relatórios de investimentos e de metas

 Descrição                  O sistema deverá gerar relatórios de evolução dos investimentos e das metas financeiras.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Investimentos ou metas cadastrados.

 Pós-condições              Relatórios exibidos.

 Critérios de aceitação     • A posição final do relatório coincide com RF-060.
                            • O percentual das metas coincide com RF-073.
 Vínculos                   Módulo REL · OBJ-06, OBJ-07 · RN: RN-044, RN-051 · Fase: 2ª etapa

### RF-081 — Identificação do relatório

 Descrição                  O sistema deverá exibir, em todo relatório, o período, os critérios de filtragem e a data e hora de geração.

 Prioridade                 Média

 Ator                       Sistema

 Pré-condições              Relatório gerado.

 Pós-condições              Cabeçalho informativo exibido.

 Critérios de aceitação     • Todo relatório contém período, filtros aplicados e data/hora de geração no fuso do usuário.
 Vínculos                   Módulo REL · OBJ-06 · sem RN específica · Fase: 2ª etapa

### RF-082 — Exportação de relatórios

 Descrição                  O sistema deverá exportar relatórios em PDF e/ou CSV, conforme decisão de escopo (ponto em aberto
                            PA-17).

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Relatório gerado.

 Pós-condições              Arquivo exportado com os mesmos dados da tela.

 Critérios de aceitação     • O arquivo exportado possui os mesmos totais do relatório em tela.
                            • O CSV usa codificação UTF-8 e separador definido na configuração.
 Vínculos                   Módulo REL · OBJ-06 · sem RN específica · Fase: 2ª etapa


### 10.10. Categorias, contas e configurações
### RF-083 — Gestão de categorias e subcategorias

 Descrição                  O sistema deverá permitir criar, editar e desativar categorias e subcategorias de receitas e de despesas.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Usuário autenticado.

 Pós-condições              Categorias disponíveis para novos lançamentos.

 Critérios de aceitação     • Nome único por tipo e usuário.
                            • Subcategoria pertence a exatamente uma categoria.
                            • Categoria desativada deixa de ser oferecida em novos lançamentos.
 Vínculos                   Módulo CFG · OBJ-02 · RN: RN-056, RN-057 · Fase: MVP


### RF-084 — Gestão de cadastros auxiliares

 Descrição                  O sistema deverá permitir gerenciar origens de receita, formas de pagamento, tipos de investimento e
                            instituições financeiras.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Usuário autenticado.

 Pós-condições              Cadastros disponíveis nos formulários.

 Critérios de aceitação     • Itens vinculados a movimentações não podem ser excluídos, somente desativados.
                            • Nomes duplicados são rejeitados.
 Vínculos                   Módulo CFG · OBJ-02 · RN: RN-056, RN-057 · Fase: MVP

### RF-085 — Gestão de contas e carteiras

 Descrição                  O sistema deverá permitir cadastrar contas bancárias e carteiras com saldo inicial e data do saldo inicial.

 Prioridade                 Alta

 Ator                       Usuário

 Pré-condições              Instituição cadastrada, quando aplicável.

 Pós-condições              Conta disponível para movimentações.

 Critérios de aceitação     • O saldo inicial passa a compor o saldo da conta a partir da data informada.
                            • O saldo atual é calculado conforme F-01.
 Vínculos                   Módulo CFG · OBJ-02, OBJ-03 · RN: RN-014, RN-021 · Fase: MVP

### RF-086 — Desativação em vez de exclusão

 Descrição                  O sistema deverá bloquear a exclusão de categoria, conta, cartão ou cadastro auxiliar com
                            movimentações e oferecer a desativação.

 Prioridade                 Alta

 Ator                       Sistema

 Pré-condições              Tentativa de exclusão de item vinculado.

 Pós-condições              Item desativado; histórico preservado.

 Critérios de aceitação     • Tentativa de excluir categoria com lançamentos exibe mensagem e oferece desativar.
                            • Itens desativados continuam aparecendo nos lançamentos antigos.
 Vínculos                   Módulo CFG · OBJ-02 · RN: RN-057, RN-058 · Fase: MVP

### RF-087 — Cadastros padrão iniciais

 Descrição                  O sistema deverá criar, para cada novo usuário, categorias, subcategorias, origens, formas de pagamento
                            e tipos de investimento iniciais baseados nos exemplos da planilha de referência, todos editáveis.

 Prioridade                 Média

 Ator                       Sistema

 Pré-condições              Novo usuário criado.

 Pós-condições              Cadastros iniciais disponíveis.

 Critérios de aceitação     • Todos os itens padrão podem ser renomeados ou desativados.
                            • Os cadastros de um usuário não afetam os de outro.
 Vínculos                   Módulo CFG · OBJ-02, OBJ-08 · RN: RN-056 · Fase: MVP


### RF-088 — Preferências do usuário

 Descrição                  O sistema deverá permitir configurar fuso horário e preferências de exibição, mantendo BRL e
                            DD/MM/AAAA como padrões.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Usuário autenticado.

 Pós-condições              Preferências aplicadas a todas as telas.

 Critérios de aceitação     • Alterar o fuso muda a data atual usada para identificar atrasos.
                            • Moeda e formato de data seguem o padrão quando não configurados.
 Vínculos                   Módulo CFG · OBJ-08 · RN: RN-010 · Fase: MVP

### RF-089 — Transferência entre contas próprias

 Descrição                  O sistema deverá registrar transferência entre contas do mesmo usuário como par de saída e entrada,
                            sem afetar receitas ou despesas.

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Duas contas ativas do usuário.

 Pós-condições              Saldo da origem reduzido e do destino aumentado pelo mesmo valor.

 Critérios de aceitação     • O saldo consolidado das contas permanece inalterado.
                            • Transferência não aparece em receitas, despesas nem no resultado do período.
 Vínculos                   Módulo CFG · OBJ-03 · RN: RN-020 · Fase: MVP

### RF-090 — Ajuste de saldo de conta

 Descrição                  O sistema deverá permitir registrar ajuste de saldo com justificativa, preservando o histórico.

 Prioridade                 Baixa

 Ator                       Usuário

 Pré-condições              Conta existente.

 Pós-condições              Ajuste registrado como movimentação própria.

 Critérios de aceitação     • O ajuste exige justificativa e não é contabilizado como receita nem despesa.
 Vínculos                   Módulo CFG · OBJ-03 · RN: RN-022 · Fase: 2ª etapa

### RF-091 — Encerramento da conta do usuário

 Descrição                  O sistema deverá permitir ao usuário solicitar o encerramento da conta, conforme a política de retenção e
                            privacidade definida (PA-09).

 Prioridade                 Média

 Ator                       Usuário

 Pré-condições              Usuário autenticado e reautenticado.

 Pós-condições              Conta encerrada e dados tratados conforme política.

 Critérios de aceitação     • A solicitação exige confirmação da senha.
                            • Após o encerramento o login deixa de ser possível.
 Vínculos                   Módulo CFG · OBJ-01 · RN: RN-004 · Fase: 2ª etapa


### RF-092 — Exportação dos dados do usuário

 Descrição                  O sistema deverá permitir ao usuário exportar seus dados financeiros em formato aberto (CSV).

 Prioridade                 Baixa

 Ator                       Usuário

 Pré-condições              Usuário autenticado.

 Pós-condições              Arquivo com os dados do usuário gerado.

 Critérios de aceitação     • O arquivo contém somente dados do usuário solicitante.
 Vínculos                   Módulo CFG · OBJ-01 · RN: RN-002, RN-004 · Fase: 2ª etapa


### 11. Requisitos não funcionais
Os requisitos de qualidade foram organizados segundo as características do modelo de qualidade do produto da
ISO/IEC 25010, apenas como referência metodológica. Valores marcados como “proposto” são parâmetros a
validar em teste, conforme PA-18. Não foram criados requisitos para características sem aplicação ao escopo.

### 11.1. Adequação funcional
 ID         Categoria ISO/IEC    Descrição                            Métrica ou critério                     Prior.   Verificação
            25010

### RNF-001 — Adequação            O sistema deverá implementar         100% dos RF de prioridade Alta com      Alta     Teste de aceitação
            funcional —          todos os requisitos funcionais de    casos de teste aprovados.
            Completude           prioridade Alta antes da liberação
            funcional            da primeira versão.

### RNF-002 — Adequação            Os cálculos financeiros deverão      Diferença de R$ 0,00 entre o            Alta     Teste automatizado
            funcional —          seguir as fórmulas da seção 13.      resultado do sistema e os exemplos
            Correção funcional                                        numéricos da seção 13 em 100% dos
                                                                      testes automatizados.

### RNF-003 — Adequação            A soma das parcelas de cada          Diferença zero em 100% dos casos        Alta     Teste automatizado
            funcional —          compra deverá ser exatamente         testados, incluindo valores com
            Correção funcional   igual ao valor total.                dízima (ex.: R$ 1.000,00 em 3x, R$
                                                                      100,00 em 7x).

### RNF-004 — Adequação            Dashboard, listagens e relatórios    Divergência zero entre telas em suíte   Alta     Teste automatizado
            funcional —          deverão apresentar o mesmo valor     de testes de consistência executada
            Correção funcional   para o mesmo período e filtro.       após cada operação financeira.


### 11.2. Eficiência de desempenho
 ID         Categoria ISO/IEC    Descrição                            Métrica ou critério                     Prior.   Verificação
            25010

### RNF-005 — Eficiência de        As telas principais deverão ser      95% das cargas de telas em até 3 s,     Média    Teste de desempenho
            desempenho —         carregadas com rapidez               com 5.000 movimentações por
            Comportamento        mensurável.                          usuário e conexão de 10 Mbps
            temporal                                                  (parâmetro proposto a validar).

### RNF-006 — Eficiência de        Consultas e aplicação de filtros     95% das consultas em até 2 s com        Média    Teste de carga
            desempenho —         nas listagens deverão responder      5.000 movimentações por usuário e
            Comportamento        em tempo definido.                   50 usuários simultâneos (proposto).
            temporal

### RNF-007 — Eficiência de        O processamento do dashboard         95% das requisições do dashboard        Média    Teste de desempenho
            desempenho —         para até 24 meses de histórico       em até 2 s no servidor com 5.000
            Comportamento        deverá ser concluído em tempo        movimentações (proposto).
            temporal             definido.

### RNF-008 — Eficiência de        A geração e a exportação de          Relatório de 12 meses em até 10 s;      Média    Teste de desempenho
            desempenho —         relatórios deverão ter limites de    exportação em PDF ou CSV em até
            Comportamento        tempo.                               15 s (proposto).
            temporal

### RNF-009 — Eficiência de        O desempenho deverá degradar         Aumento de 5.000 para 20.000            Baixa    Teste de volume
            desempenho —         de forma controlada com o            movimentações por usuário eleva os
            Capacidade           aumento do volume de                 tempos de resposta em no máximo
                                 movimentações.                       50% (proposto).

### RNF-010 — Eficiência de        O sistema deverá suportar uso        100 usuários simultâneos sem erro de    Média    Teste de carga
            desempenho —         simultâneo de múltiplos usuários     isolamento e dentro dos limites de
            Capacidade           com isolamento de dados.             RNF-006 (proposto).


### 11.3. Compatibilidade
 ID         Categoria ISO/IEC    Descrição                              Métrica ou critério                       Prior.   Verificação
            25010

### RNF-011 — Compatibilidade —    O sistema deverá funcionar nos         Últimas 2 versões estáveis de             Alta     Teste em navegadores
            Coexistência         navegadores modernos.                  Chrome, Edge, Firefox e Safari, sem
                                                                        falhas nos fluxos principais
                                                                        (proposto).

### RNF-012 — Compatibilidade —    O layout deverá ser responsivo         Telas utilizáveis de 360 px a 1920 px     Alta     Teste em dispositivos
            Interoperabilidade   para computadores, tablets e           de largura, sem rolagem horizontal da
                                 smartphones.                           página.

### RNF-013 — Compatibilidade —    A comunicação entre front-end e        100% dos pontos de acesso                 Média    Inspeção de
            Interoperabilidade   back-end deverá seguir contratos       documentados; mudanças                             documentação
                                 de interface documentados e            incompatíveis geram nova versão do
                                 versionados.                           contrato.

### RNF-014 — Compatibilidade —    A arquitetura não deverá impedir       Camada de acesso a serviços               Baixa    Inspeção de arquitetura
            Interoperabilidade   integrações futuras com serviços       externos isolada em módulo próprio;
                                 externos, que permanecem fora do       nenhuma integração implementada
                                 escopo inicial.                        na versão inicial.


### 11.4. Usabilidade e experiência do usuário
 ID         Categoria ISO/IEC    Descrição                              Métrica ou critério                       Prior.   Verificação
            25010

### RNF-015 — Usabilidade —        A navegação entre módulos              Qualquer módulo principal acessível       Média    Inspeção e teste
            Reconhecibilidade    deverá ser simples.                    em até 2 cliques a partir do menu
            e operabilidade                                             principal.

### RNF-016 — Usabilidade —        O cadastro de lançamentos deverá       Em teste com ao menos 5 pessoas,          Média    Teste de usabilidade
            Apreensibilidade     ser concluído sem treinamento.         80% concluem o cadastro de uma
                                                                        despesa em até 60 s sem ajuda
                                                                        (proposto).

### RNF-017 — Usabilidade —        Os formulários deverão validar os      100% dos campos obrigatórios e            Alta     Teste funcional
            Proteção contra      campos e indicar o erro junto ao       formatados validados no cliente e no
            erros do usuário     campo com orientação de                servidor.
                                 correção.

### RNF-018 — Usabilidade —        Operações destrutivas ou               100% das exclusões, cancelamentos         Alta     Teste funcional
            Proteção contra      irreversíveis deverão exigir           e encerramentos com confirmação.
            erros do usuário     confirmação explícita.

### RNF-019 — Usabilidade —        As mensagens de sucesso, alerta        Nenhuma mensagem exibe código             Média    Inspeção
            Operabilidade        e erro deverão ser compreensíveis      técnico ou pilha de erro; padrão único
                                 e padronizadas.                        de cores e posição.

### RNF-020 — Usabilidade —        As listagens deverão facilitar a       Busca por texto e filtro por período em   Média    Teste funcional
            Operabilidade        localização de receitas, despesas      todas as listagens financeiras.
                                 e faturas.

### RNF-021 — Usabilidade —        Cores, ícones, botões e                Uso de uma única biblioteca de            Baixa    Inspeção
            Estética da          componentes deverão ser                componentes; zero variações de
            interface            padronizados.                          estilo para o mesmo tipo de ação na
                                                                        inspeção.

### RNF-022 — Usabilidade —        A interface deverá observar            Contraste mínimo de 4,5:1 para texto;     Média    Inspeção e teste
            Acessibilidade       critérios básicos de acessibilidade,   todos os fluxos operáveis por teclado;             automatizado
                                 tomando como referência as             todos os campos com rótulo
                                 WCAG 2.1 nível AA.                     associado.


### 11.5. Confiabilidade
 ID         Categoria ISO/IEC     Descrição                              Métrica ou critério                      Prior.   Verificação
            25010

### RNF-023 — Confiabilidade —      O sistema deverá ter                   99,0% de disponibilidade mensal,         Média    Monitoramento
            Disponibilidade       disponibilidade mínima em              excluídas manutenções programadas
                                  produção.                              (proposto a validar).

### RNF-024 — Confiabilidade —      Operações financeiras compostas        Em testes com falha injetada, 0          Alta     Teste de falha
            Tolerância a falhas   deverão ser atômicas.                  registros parciais (compra sem
                                                                         parcelas, pagamento sem baixa).

### RNF-025 — Confiabilidade —      O sistema deverá impedir               Duas requisições idênticas em até 5 s    Alta     Teste automatizado
            Maturidade            duplicação de lançamentos por          criam um único registro (chave de
                                  reenvio de formulário.                 idempotência).

### RNF-026 — Confiabilidade —      Os dados deverão possuir backup        Backup diário automático com             Alta     Teste de restauração
            Recuperabilidade      e plano de recuperação.                retenção de 30 dias; RPO de até 24
                                                                         h; RTO de até 8 h (proposto);
                                                                         restauração testada ao menos uma
                                                                         vez antes da liberação.

### RNF-027 — Confiabilidade —      As alterações confirmadas              Dados confirmados permanecem             Alta     Teste funcional
            Maturidade            deverão permanecer persistidas.        íntegros após reinício dos serviços.


### 11.6. Segurança
 ID         Categoria ISO/IEC     Descrição                              Métrica ou critério                      Prior.   Verificação
            25010

### RNF-028 — Segurança —           Senhas deverão ser armazenadas         0 senhas em texto claro na base, em      Alta     Inspeção e análise
            Confidencialidade     apenas como hash com algoritmo         logs ou em e-mails.
                                  adaptativo e salt individual (por
                                  exemplo, Argon2id ou bcrypt).

### RNF-029 — Segurança —           Toda comunicação deverá ocorrer        100% das requisições em TLS 1.2 ou       Alta     Teste e varredura
            Confidencialidade     por HTTPS.                             superior; requisições HTTP
                                                                         redirecionadas; cookies com atributo
                                                                         Secure.

### RNF-030 — Segurança —           Os dados deverão ser isolados por      Acesso a recurso de outro usuário        Alta     Teste de segurança
            Confidencialidade e   usuário no servidor.                   retorna negação em 100% dos testes;
            responsabilização                                            todas as consultas filtradas pelo
                                                                         usuário autenticado.

### RNF-031 — Segurança —           Os dados deverão ser validados         Proteção contra injeção de SQL           Alta     Teste e análise estática
            Integridade           no cliente e no servidor e o           (consultas parametrizadas), XSS e
                                  sistema deverá se proteger contra      CSRF verificada por testes e análise
                                  ataques comuns.                        estática, tomando as vulnerabilidades
                                                                         mais comuns de aplicações web
                                                                         (OWASP Top 10) como referência.

### RNF-032 — Segurança —           As sessões deverão ser geridas de      Cookies HttpOnly, Secure e               Alta     Inspeção e teste
            Autenticidade         forma segura.                          SameSite; identificador de sessão
                                                                         regenerado após login; expiração por
                                                                         inatividade de 30 minutos (proposto).

### RNF-033 — Segurança —           Eventos relevantes de segurança        Registro de login (sucesso e falha),     Média    Inspeção de logs
            Responsabilização     deverão ser registrados.               bloqueio, solicitação e conclusão de
                                                                         recuperação de senha e
                                                                         encerramento de conta, com data,
                                                                         hora e identificador do usuário.

### RNF-034 — Segurança —           Mensagens de erro e logs não           0 ocorrências de senha, token ou         Alta     Inspeção e análise
            Confidencialidade     deverão expor dados financeiros        valor financeiro em logs e mensagens
                                  ou técnicos desnecessários.            ao usuário.

### RNF-035 — Segurança —           O tratamento de dados pessoais         Política de privacidade publicada;       Alta     Inspeção e análise
            Confidencialidade     deverá considerar a LGPD:              coleta limitada aos campos
            (privacidade)         transparência, finalidade,             especificados; funções de exportação
                                  minimização, controle de acesso e      e encerramento disponíveis; revisão
                                  direitos dos titulares. A existência   jurídica registrada.
                                  deste requisito não implica
                                  conformidade legal automática.

### RNF-036 — Segurança —           O acesso da aplicação ao arquivo       Arquivo do banco acessível somente       Média    Inspeção
            Controle de acesso    do banco de dados deverá seguir        pela conta de serviço da aplicação,
                                  o princípio do menor privilégio.       fora do diretório público do servidor.


### 11.7. Manutenibilidade
 ID         Categoria ISO/IEC    Descrição                              Métrica ou critério                     Prior.   Verificação
            25010

### RNF-037 — Manutenibilidade —   O sistema deverá ser organizado        Regras de cálculo financeiro isoladas   Média    Inspeção de código
            Modularidade         em módulos com separação entre         em módulo próprio, sem dependência
                                 apresentação, regras de negócio e      de interface.
                                 persistência.

### RNF-038 — Manutenibilidade —   As regras de cálculo financeiro        Cobertura de testes de no mínimo        Alta     Medição de cobertura
            Testabilidade        deverão possuir testes                 80% das linhas do módulo de regras
                                 automatizados.                         financeiras (proposto).

### RNF-039 — Manutenibilidade —   O código deverá seguir padrão de       Análise estática e formatação sem       Média    Inspeção
            Analisabilidade e    estilo verificado automaticamente      pendências; documentação dos
            modificabilidade     e possuir documentação técnica.        contratos de interface e do modelo de
                                                                        dados atualizada a cada versão.

### RNF-040 — Manutenibilidade —   Deverá existir rastreabilidade entre   100% dos RF de prioridade Alta com      Média    Inspeção da matriz
            Testabilidade        requisitos, implementação e            ao menos um caso de teste
                                 testes.                                referenciando o identificador.


### 11.8. Portabilidade e outras características
 ID         Categoria ISO/IEC    Descrição                              Métrica ou critério                     Prior.   Verificação
            25010

### RNF-041 — Portabilidade —      O sistema deverá poder ser             Implantação de um ambiente limpo        Média    Teste de implantação
            Instalabilidade      implantado em ambientes                concluída seguindo apenas a
                                 compatíveis por meio de                documentação, sem alteração de
                                 configuração externa e migrações       código.
                                 de banco versionadas.

### RNF-042 — Portabilidade —      Os dados deverão poder ser             Restauração de uma cópia em             Média    Teste de restauração
            Substituibilidade    exportados e restaurados.              ambiente limpo reproduz os mesmos
                                                                        totais do ambiente de origem.

### RNF-043 — Flexibilidade —      Parâmetros operacionais (prazos        Alteração de parâmetro refletida sem    Baixa    Inspeção e teste
            Adaptabilidade       de sessão, limites de tentativa,       nova compilação.
                                 janela de alerta de vencimento,
                                 máximo de parcelas) deverão ser
                                 configuráveis sem alteração de
                                 código.


### 12. Regras de negócio
As regras governam o funcionamento do Valora independentemente da tela. A coluna “Origem” diferencia as
regras descritas para a planilha de referência das regras propostas para completar o sistema; as pendentes de
decisão estão detalhadas na seção 20.

### 12.1. Usuários e acesso
  ID e nome          Descrição                                       Justificativa           Módulos         Exceções        Origem
                                                                                             afetados

### RN-001 — Um endereço de e-mail identifica                Evitar contas           Autenticação    Nenhuma.        Proposta
  Unicidade do       unicamente uma conta, sem distinção entre       duplicadas e
  e-mail             maiúsculas e minúsculas.                        ambiguidade de
                                                                     autenticação.

### RN-002 — Um usuário somente pode consultar e             Proteger a              Todos           Nenhuma.        Proposta
  Isolamento de      manipular seus próprios dados financeiros.      privacidade e a
  dados                                                              integridade.

### RN-003 — O mecanismo de recuperação de senha é           Reduzir risco de        Autenticação    Nenhuma.        Proposta
  Recuperação de     temporário, de uso único e armazenado de        acesso indevido.
  senha              forma não reversível; novas solicitações
  temporária         invalidam as anteriores.

### RN-004 — O encerramento da conta segue política de       Atender à privacidade   Configurações   Política        Proposta — a
  Encerramento       retenção e privacidade que define o destino     e à preservação de                      pendente        validar
  da conta           de todos os dados associados.                   histórico.                              (PA-09).


### 12.2. Receitas e despesas
  ID e nome          Descrição                                       Justificativa           Módulos         Exceções        Origem
                                                                                             afetados

### RN-005 — Toda movimentação, cadastro e conta             Garantir isolamento e   Todos           Nenhuma.        Proposta
  Vínculo com o      pertence a um único usuário proprietário.       rastreabilidade.
  usuário

### RN-006 — Valores monetários possuem duas casas           Evitar erros de         Todos           Ajustes de      Proposta
  Precisão           decimais, são armazenados em centavos           arredondamento.                         saldo podem
  monetária          inteiros (nunca ponto flutuante) e valores de                                           ser
                     lançamentos são sempre maiores que zero.                                                negativos.

### RN-007 — Receita pendente não é receita recebida;        Impedir contagem de     Receitas,       Nenhuma.        Planilha (receitas
  Receita prevista   somente a receita recebida altera saldo e       valores ainda não       Dashboard                       recebidas e
  × recebida         resultado realizado.                            disponíveis.                                            pendentes)

### RN-008 — Despesa pendente ou atrasada não é              Impedir antecipação     Despesas,       Parcelas de     Proposta
  Despesa            despesa paga; somente a despesa paga            de saídas não           Dashboard       cartão têm
  pendente ×         altera saldo e resultado realizado.             realizadas.                             regra própria
  paga                                                                                                       (RN-035).

### RN-009 — Indicadores 'realizados' consideram apenas      Clareza                 Dashboard,      Nenhuma.        Proposta
  Influência do      movimentações efetivadas; indicadores           metodológica.           Relatórios
  status nos         'previstos' consideram efetivadas e
  indicadores        pendentes. Cada indicador informa sua
                     base.

### RN-010 — Despesa não paga com vencimento anterior        Padronizar a            Despesas,       Despesa         Proposta
  Despesa            à data atual, no fuso do usuário, é atrasada.   identificação de        Dívidas,        paga nunca é
  atrasada                                                           atrasos.                Dashboard       atrasada.

### RN-011 — Cada recorrência gera no máximo uma             Evitar duplicidade.     Receitas,       Nenhuma.        Proposta — a
  Recorrências       ocorrência por competência; alterações                                  Despesas                        validar (PA-10)
  sem duplicidade    afetam apenas ocorrências futuras não
                     pagas.

### RN-012 — Edição ou exclusão (lógica) de                  Consistência e          Todos           Nenhuma.        Proposta
  Atualização        movimentações atualiza saldos, indicadores      rastreabilidade.
  após edição ou     e relatórios e mantém trilha de auditoria.
  exclusão

### RN-013 — Toda despesa possui origem: manual,             Evitar duplicidade de   Despesas,       Nenhuma.        Proposta (a
  Origem do          cartão ou dívida. Despesas de cartão e de       consumo.                Cartões,                        planilha integra
  lançamento         dívida são geradas pelo sistema e alteradas                             Dívidas                         parcelas às abas
                     apenas na origem; nenhuma obrigação                                                                     mensais)
                     existe simultaneamente em duas origens.


### 12.3. Saldo financeiro
  ID e nome          Descrição                                     Justificativa              Módulos          Exceções        Origem
                                                                                              afetados

### RN-014 — Saldo da conta = saldo inicial + entradas     Definição única de         Contas,          Nenhuma.        Proposta (PA-01)
  Saldo de conta     efetivadas − saídas efetivadas, incluindo     saldo disponível.          Dashboard
                     recebimentos, pagamentos, pagamentos de
                     fatura, aportes, resgates e transferências.

### RN-015 — Resultado operacional realizado = receitas    Separar consumo de         Dashboard,       Nenhuma.        Proposta (descrito
  Resultado          recebidas − despesas pagas no período.        movimentação               Relatórios                       como referência no
  operacional        Aportes, resgates, transferências e           patrimonial.                                                prompt)
                     pagamentos de fatura não entram como
                     receita ou despesa.

### RN-016 — Saldo previsto = saldo atual + receitas       Apoiar planejamento.       Dashboard        Nenhuma.        Proposta
  Saldo previsto     pendentes − despesas pendentes e
                     atrasadas, nos itens do período
                     considerado.

### RN-017 — Saldo acumulado ao fim de cada mês é o        Evolução histórica         Dashboard        Nenhuma.        Proposta
  Saldo              saldo consolidado das contas nessa data.      consistente.
  acumulado          Investimentos não compõem esse valor.

### RN-018 — Aporte é alocação patrimonial e não é         Evitar distorção do        Investimentos,   Nenhuma.        Proposta (descrito
  Aporte e resgate   despesa de consumo; resgate é                 resultado.                 Dashboard                        como referência no
                     movimentação patrimonial e não é receita                                                                  prompt)
                     operacional.

### RN-019 — Patrimônio líquido estimado = saldo das       Visão patrimonial          Dashboard        Valores de      Proposta — a
  Patrimônio         contas + posição dos investimentos − saldo    sem dupla contagem.                         obrigações      validar (PA-08)
  líquido estimado   devedor das dívidas − parcelas de cartão                                                  futuras
                     não pagas − despesas manuais pendentes                                                    recorrentes
                     e atrasadas. Nenhum valor é contado duas                                                  não
                     vezes.                                                                                    constituídas
                                                                                                               não entram.

### RN-020 — Transferência entre contas do mesmo           Evitar inflar receitas e   Configurações,   Nenhuma.        Proposta — a
  Transferência      usuário reduz uma conta e aumenta outra       despesas.                  Contas                           validar (PA-07)
  entre contas       pelo mesmo valor e não é receita nem
  próprias           despesa.

### RN-021 — O saldo inicial de cada conta tem data de     Permitir adoção do         Contas           Nenhuma.        Proposta
  Saldo inicial      início; movimentações anteriores a essa       sistema em qualquer
                     data não alteram o saldo atual.               data.

### RN-022 — Estornos revertem o efeito do lançamento      Auditoria e correção       Todos            Nenhuma.        Proposta
  Estornos e         original e são registrados com data e         sem perda de
  ajustes            referência; ajustes de saldo exigem           histórico.
                     justificativa e não compõem receitas ou
                     despesas.

### RN-023 — Lançamentos com data anterior ao período      Permitir correções de      Todos            Faturas         Proposta — a
  Lançamentos        atual são permitidos, recalculam saldos e     histórico.                                  pagas não       validar (PA-10)
  retroativos        indicadores e não alteram faturas já pagas.                                               são reabertas
                                                                                                               por
                                                                                                               lançamento
                                                                                                               retroativo.


### 12.4. Cartões e faturas
  ID e nome            Descrição                                        Justificativa            Módulos     Exceções       Origem
                                                                                                 afetados

### RN-024 — Cada compra pertence a exatamente um             Integridade              Cartões     Nenhuma.       Planilha (cadastro
  Compra               cartão ativo no momento do registro.             referencial.                                        de cartões e
  vinculada a um                                                                                                            compras)
  único cartão

### RN-025 — A quantidade de parcelas é um número             Validação de entrada.    Cartões     Nenhuma.       Planilha (parcelas)
  Número de            inteiro positivo, no máximo igual ao                                                                 / limite proposto
  parcelas             parâmetro configurado (proposta: 48).

### RN-026 — Valor base da parcela = valor total dividido     Evitar diferença de      Cartões     Nenhuma.       Proposta — a
  Distribuição e       pelo número de parcelas, truncado em             centavos.                                           validar
  arredondamento       centavos; o resíduo em centavos é
                       distribuído à razão de R$ 0,01 por parcela, a
                       partir da primeira, de modo que a soma seja
                       exatamente o valor total.

### RN-027 — Cada compra pertence ao ciclo que contém         Definir a primeira       Cartões     Nenhuma.       Planilha (primeira
  Ciclo de             sua data conforme o dia de fechamento            cobrança sem                                        cobrança e
  fechamento           vigente; a primeira parcela é atribuída à        presumir que a data                                 fechamento) /
                       fatura desse ciclo.                              da compra é a data                                  regra proposta
                                                                        da cobrança.

### RN-028 — Compra realizada após o dia de fechamento        Regra padrão de          Cartões     Nenhuma.       Proposta
  Compra após o        integra a fatura seguinte.                       cartões.
  fechamento

### RN-029 — Compra realizada no dia do fechamento            Eliminar                 Cartões     Nenhuma.       Proposta — a
  Compra no dia        segue política configurável por cartão:          ambiguidade.                                        validar (PA-02)
  do fechamento        'fatura seguinte' (padrão proposto) ou 'fatura
                       corrente'.

### RN-030 — O vencimento respeita o dia cadastrado; se       Calendário               Cartões     Nenhuma.       Proposta
  Vencimento da        o dia não existir no mês, usa-se o último dia    consistente.
  fatura               do mês; se o dia de vencimento for menor
                       ou igual ao de fechamento, o vencimento
                       ocorre no mês seguinte ao do fechamento.
                       Idem para o fechamento no dia 29, 30 ou
                       31.

### RN-031 — Limite utilizado = soma das parcelas ainda       Refletir o               Cartões     Pode ser       Proposta — a
  Limite utilizado e   não pagas (faturadas ou futuras) menos           compromisso total no                 alterado       validar (PA-03)
  disponível           estornos; limite disponível = limite total −     limite.                              conforme
                       limite utilizado. O pagamento de fatura                                               PA-03.
                       libera o limite.

### RN-032 — Toda compra gera suas parcelas e as atribui      Eliminar lançamento      Cartões,    Nenhuma.       Planilha
  Geração              às faturas automaticamente, de forma             manual de parcelas.      Despesas                   (distribuição das
  automática de        atômica.                                                                                             parcelas entre
  parcelas                                                                                                                  meses)

### RN-033 — Cada parcela aparece uma única vez na            Evitar duplicidade.      Despesas,   Nenhuma.       Proposta
  Parcela única        competência correspondente das despesas.                                  Cartões
  por competência

### RN-034 — Alterações e cancelamentos afetam                Preservar histórico e    Cartões     Política       Proposta — a
  Alteração de         somente parcelas ainda não pagas;                pagamentos.                          detalhada em   validar (PA-04)
  compras              parcelas pagas permanecem inalteradas; o                                              PA-04.
                       total nunca fica abaixo do valor já pago.

### RN-035 — O pagamento da fatura liquida a obrigação,       Não duplicar o           Cartões,    Nenhuma.       Proposta (requisito
  Pagamento de         baixa a conta e marca as parcelas como           consumo.                 Despesas,                  central do prompt)
  fatura sem           pagas; não cria despesa de consumo                                        Dashboard
  duplicação           adicional. As parcelas contam como
                       despesas pagas na data do pagamento da
                       fatura.

### RN-036 — Cartão inativo não aceita novas compras,         Preservar                Cartões     Nenhuma.       Proposta
  Cartão inativo       mas preserva histórico e permite consultar e     obrigações.
                       pagar faturas existentes.

### RN-037 — Compra que exceda o limite disponível            Controle sem impedir     Cartões     Nenhuma.       Proposta — a
  Compra acima         dispara alerta e, conforme política por          o registro de fatos já                              validar
  do limite            cartão, é bloqueada ou exige confirmação         ocorridos.
                       (padrão proposto: confirmar).


  ID e nome           Descrição                                     Justificativa           Módulos          Exceções   Origem
                                                                                            afetados

### RN-038 — Compra é o fato de consumo; parcela é a       Evitar dupla            Cartões          Nenhuma.   Proposta
  Compra,             fração da compra atribuída a uma fatura;      contagem.
  parcela, fatura e   fatura é a obrigação agregada de um ciclo;
  pagamento           pagamento de fatura é a liquidação da
                      obrigação. São entidades distintas e não um
                      único lançamento.

### RN-039 — Novos dias de fechamento ou vencimento        Não alterar o           Cartões          Nenhuma.   Proposta — a
  Alteração de        valem para faturas ainda não fechadas;        passado.                                            validar
  dias de             faturas fechadas mantêm suas datas; o
  fechamento e        histórico de parâmetros é preservado.
  vencimento


### 12.5. Investimentos
  ID e nome           Descrição                                     Justificativa           Módulos          Exceções   Origem
                                                                                            afetados

### RN-040 — Aportes aumentam o valor aplicado e           Consistência da         Investimentos    Nenhuma.   Planilha (aportes e
  Aportes e           resgates o reduzem; resgate não pode          posição.                                            resgates)
  resgates            exceder a posição.

### RN-041 — Rendimentos são registrados                   Transparência.          Investimentos    Nenhuma.   Planilha
  Rendimentos         separadamente dos aportes e aumentam a                                                            (rendimentos)
  separados           posição sem afetar contas.

### RN-042 — A rentabilidade indica metodologia e          Evitar interpretação    Investimentos    Nenhuma.   Proposta — a
  Rentabilidade       período; é simplificada e baseada em dados    equivocada.                                         validar (PA-06)
                      informados pelo usuário.

### RN-043 — Saldo de investimento não é saldo             Separação de            Investimentos,   Nenhuma.   Proposta
  Saldo de            disponível; transferência de conta para       naturezas.              Dashboard
  investimento e      investimento próprio não é despesa de
  disponibilidade     consumo.

### RN-044 — A soma das posições por classe de ativo é     Consistência.           Investimentos,   Nenhuma.   Planilha (saldo por
  Consolidação        igual à posição total da carteira,                                    Dashboard                   classe de ativo)
  por classe          considerando somente registros válidos.


### 12.6. Dívidas
  ID e nome           Descrição                                     Justificativa           Módulos          Exceções   Origem
                                                                                            afetados

### RN-045 — Parcelas restantes = quantidade total −       Consistência.           Dívidas          Nenhuma.   Planilha (parcelas
  Parcelas            parcelas pagas, com limites entre 0 e o                                                           pagas e restantes)
  restantes           total.

### RN-046 — Saldo devedor = parcelas restantes × valor    Evitar valores          Dívidas          Pode ser   Planilha (saldo
  Saldo devedor       da parcela, nunca inferior a zero.            negativos.                               revisto    devedor) / cálculo
                                                                                                             conforme   proposto
                                                                                                             PA-20.

### RN-047 — A dívida é quitada quando parcelas            Critério objetivo.      Dívidas          Nenhuma.   Proposta
  Quitação            restantes forem zero.

### RN-048 — Parcela é 'a vencer em breve' dentro da       Alertas consistentes.   Dívidas,         Nenhuma.   Proposta
  Vencimentos         janela configurada (proposta: 7 dias) e                               Dashboard
  próximos e          'atrasada' após o vencimento sem
  atrasados           pagamento.

### RN-049 — Cada parcela corresponde a uma única          Evitar duplicidade.     Dívidas,         Nenhuma.   Proposta
  Pagamento de        despesa vinculada; o pagamento atualiza                               Despesas
  parcela de          dívida, despesa e conta uma única vez.
  dívida


### 12.7. Metas financeiras
  ID e nome         Descrição                                       Justificativa           Módulos         Exceções         Origem
                                                                                            afetados

### RN-050 — Valor restante = valor desejado − valor         Consistência.           Metas           Nenhuma.         Planilha (valor
  Valor restante    acumulado, nunca inferior a zero.                                                                        restante)

### RN-051 — Percentual concluído = acumulado ÷              Evitar valores acima    Metas           Nenhuma.         Planilha
  Percentual        desejado, limitado a 100%.                      de 100%.                                                 (percentual de
  concluído                                                                                                                  conclusão)

### RN-052 — Meta é atingida quando o acumulado              Critério objetivo.      Metas           Nenhuma.         Planilha (situação
  Meta atingida     alcança ou supera o desejado.                                                                            da meta)

### RN-053 — Aporte mensal necessário = valor restante ÷     Planejamento.           Metas           Meta atingida    Planilha (aporte
  Aporte mensal     meses restantes, arredondado para cima ao                                               ou expirada:     mensal
  necessário        centavo. Meses restantes = diferença de                                                 aporte igual a   necessário) /
                    meses de calendário até a data limite, no                                               zero.            critério proposto
                    mínimo 1 enquanto o prazo não vencer.

### RN-054 — Meta não atingida com data limite anterior à    Sinalização.            Metas           Meta atingida    Proposta
  Prazo vencido     data atual recebe o status 'prazo expirado'.                                            mantém o
                                                                                                            status.

### RN-055 — Qualquer atualização de valores recalcula       Consistência.           Metas           Nenhuma.         Proposta
  Recálculo         restante, percentual, meses, aporte e status.
  automático


### 12.8. Categorias, configurações e competência
  ID e nome         Descrição                                       Justificativa           Módulos         Exceções         Origem
                                                                                            afetados

### RN-056 — O usuário pode criar, editar e desativar        Flexibilidade           Configurações   Nenhuma.         Planilha
  Categorias        categorias, subcategorias e demais              solicitada.                                              (categorias) / regra
  personalizadas    cadastros; os itens padrão não são                                                                       do prompt
                    imutáveis.

### RN-057 — Itens com movimentações vinculadas não          Preservar integridade   Configurações   Itens sem        Regra do prompt
  Desativação em    são excluídos; são desativados e continuam      referencial.                            vínculo
  vez de exclusão   visíveis no histórico.                                                                  podem ser
                                                                                                            excluídos.

### RN-058 — A categoria original de uma movimentação é      Evitar alteração        Todos           Nenhuma.         Proposta — a
  Preservação da    preservada; reclassificação em massa não        silenciosa do                                            validar
  classificação     faz parte do escopo inicial.                    histórico.

### RN-059 — A competência da parcela é o mês do             Alinhar a despesa       Cartões,        Alternativa      Proposta — a
  Competência da    vencimento da fatura a que pertence.            mensal ao fluxo de      Despesas        em PA-14.        validar (PA-14)
  despesa de                                                        caixa da fatura.
  cartão

### RN-060 — No escopo inicial, o pagamento é integral;      Limitar o escopo        Cartões         Nenhuma.         Proposta — a
  Pagamento de      pagamento parcial, juros e multas não são       inicial.                                                 validar (PA-05)
  fatura            tratados.


### 13. Regras e fórmulas de cálculo financeiro
Esta seção consolida as fórmulas usadas em todo o sistema. Quando mais de uma metodologia é possível, é
adotada uma proposta coerente, identificada como decisão a validar na seção 20. As definições de saldo
permanecem separadas: saldo disponível em contas, saldo previsto, resultado do período, saldo acumulado,
patrimônio investido e patrimônio líquido estimado não são somados automaticamente.

### 13.1. Cenário de referência dos exemplos
 Data de referência               15/12/2026; competência de dezembro de 2026; fuso horário do usuário.

 Conta Corrente                   Saldo inicial em 01/12/2026: R$ 2.000,00. Única conta do cenário.

 Receitas                         Salário R$ 3.500,00 (recebido em 05/12); Freelance R$ 800,00 (recebido em 12/12); Serviço extra
                                  R$ 400,00 (pendente, previsto para 28/12).

 Despesas manuais                 Aluguel R$ 1.100,00 (paga em 06/12); Supermercado R$ 650,00 (paga em 08/12); Energia R$
                                  180,00 (pendente, vence em 20/12); Academia R$ 90,00 (vencida em 10/12, não paga: atrasada).

 Cartão Principal                 Limite R$ 5.000,00; fechamento dia 25; vencimento dia 05.

 Compra A (notebook)              20/10/2026, R$ 3.000,00 em 10x de R$ 300,00. Parcelas 1/10 em 11/2026 e 2/10 em 12/2026.

 Compra B (roupas)                20/11/2026, R$ 300,00 em 3x de R$ 100,00. Parcela 1/3 na fatura que vence em 05/12/2026.

 Compra C (restaurante)           10/11/2026, R$ 140,00 à vista, fatura que vence em 05/12/2026.

 Compras D                        Compras à vista entre 26/11 e 15/12/2026 que somam R$ 360,00, na fatura em aberto que vence
                                  em 05/01/2027.

 Fatura de 05/12/2026             R$ 540,00 (300 + 100 + 140), paga em 05/12/2026 pela Conta Corrente.

 Investimento CDB                 Saldo inicial R$ 5.000,00 em 01/12; aporte de R$ 500,00 em 10/12 (saída da Conta Corrente);
                                  rendimento informado de R$ 45,00 em 14/12.

 Dívida (empréstimo)              12 parcelas de R$ 550,00; 5 pagas; parcela 6 vence em 28/12/2026 (pendente).

 Meta (reserva de viagem)         Desejado R$ 12.000,00; acumulado R$ 3.000,00; data limite 30/11/2027.


### 13.2. Fórmulas
### F-01 — Saldo inicial e final de cada período

 Fórmula                        Saldo final = saldo inicial + entradas efetivadas − saídas efetivadas. O saldo inicial de um período é o
                                saldo final do período anterior (ou o saldo inicial cadastrado da conta).

 Dados utilizados               Movimentações das contas: recebimentos, pagamentos, pagamentos de fatura, aportes, resgates e
                                transferências.

 Status considerados            Somente recebida, paga e efetivadas. Pendentes e atrasadas não entram.

 Exemplo numérico               2.000,00 + 4.300,00 − 2.790,00 = R$ 3.510,00 (saídas: 1.100 + 650 + 540 fatura + 500 aporte).

 Cuidados contra dupla          Não somar as parcelas individuais do cartão ao saldo: apenas o pagamento da fatura reduz a conta.
 contagem

### F-02 — Receitas recebidas e pendentes

 Fórmula                        Recebidas = soma das receitas com status recebida e data de recebimento no período. Pendentes =
                                soma das receitas pendentes com data prevista no período.

 Dados utilizados               Receitas.

 Status considerados            Recebida; pendente.

 Exemplo numérico               Recebidas: 3.500,00 + 800,00 = R$ 4.300,00. Pendentes: R$ 400,00.

 Cuidados contra dupla          Receita pendente confirmada deixa de ser pendente no mesmo ato.
 contagem


### F-03 — Despesas pagas, pendentes e atrasadas

 Fórmula                        Pagas = soma das despesas pagas com pagamento no período (inclui parcelas de cartão liquidadas
                                por pagamento de fatura). Pendentes = não pagas com vencimento maior ou igual à data atual.
                                Atrasadas = não pagas com vencimento anterior à data atual.

 Dados utilizados               Despesas manuais, de cartão e de dívida.

 Status considerados            Paga, pendente, atrasada.

 Exemplo numérico               Pagas: 1.100 + 650 + 540 = R$ 2.290,00. Pendentes: 180 + 550 = R$ 730,00. Atrasadas: R$ 90,00.
                                Total: R$ 3.110,00.

 Cuidados contra dupla          O pagamento da fatura não é somado em adição às parcelas. Aportes e transferências não são
 contagem                       despesas.

### F-04 — Resultado operacional mensal

 Fórmula                        Realizado = receitas recebidas − despesas pagas. Previsto = (recebidas + pendentes) − (pagas +
                                pendentes + atrasadas).

 Dados utilizados               F-02 e F-03.

 Status considerados            Realizado: efetivadas. Previsto: todas.

 Exemplo numérico               Realizado: 4.300,00 − 2.290,00 = R$ 2.010,00. Previsto: 4.700,00 − 3.110,00 = R$ 1.590,00.

 Cuidados contra dupla          Aportes e resgates ficam fora do resultado (RN-018).
 contagem

### F-05 — Percentual de economia

 Fórmula                        Economia (%) = resultado operacional realizado ÷ receitas recebidas × 100.

 Dados utilizados               F-02 e F-04.

 Status considerados            Realizado.

 Exemplo numérico               2.010,00 ÷ 4.300,00 × 100 = 46,74%.

 Cuidados contra dupla          Receitas recebidas iguais a zero: exibir 'não aplicável'.
 contagem

### F-06 — Percentual da renda comprometida

 Fórmula                        Comprometida (%) = (despesas pagas + pendentes + atrasadas) ÷ (receitas recebidas + pendentes) ×
                                100.

 Dados utilizados               F-02 e F-03.

 Status considerados            Todas as despesas do período e todas as receitas previstas.

 Exemplo numérico               3.110,00 ÷ 4.700,00 × 100 = 66,17%.

 Cuidados contra dupla          Receitas totais iguais a zero: 'não aplicável'.
 contagem

### F-07 — Limite utilizado e disponível do cartão

 Fórmula                        Utilizado = soma das parcelas ainda não pagas (faturadas ou futuras) − estornos. Disponível = limite
                                total − utilizado. Utilização (%) = utilizado ÷ limite total × 100.

 Dados utilizados               Parcelas e estornos do cartão.

 Status considerados            Parcela não paga; fatura aberta, fechada ou futura.

 Exemplo numérico               2.400 (notebook: 8 parcelas) + 200 (roupas: 2) + 360 (fatura aberta) = R$ 2.960,00. Disponível: R$
                                2.040,00. Utilização: 59,20%.

 Cuidados contra dupla          Parcelas de faturas pagas não entram; política de limite sujeita a PA-03.
 contagem


### F-08 — Valor das parcelas e centavos

 Fórmula                        Base = valor total ÷ n, truncado em centavos. Resíduo = total − base × n (em centavos). As primeiras
                                parcelas, na razão de R$ 0,01 cada, recebem o resíduo.

 Dados utilizados               Valor total e número de parcelas.

 Status considerados            Não se aplica.

 Exemplo numérico               R$ 1.000,00 em 3x: 333,34 + 333,33 + 333,33 = 1.000,00. R$ 100,00 em 7x: quatro parcelas de 14,29
                                e três de 14,28 = 100,00.

 Cuidados contra dupla          A soma das parcelas deve ser exatamente o total.
 contagem

### F-09 — Valor total da fatura

 Fórmula                        Total = soma das parcelas atribuídas à fatura − estornos aplicados.

 Dados utilizados               Parcelas e estornos da fatura.

 Status considerados            Todas as parcelas atribuídas.

 Exemplo numérico               300 + 100 + 140 = R$ 540,00.

 Cuidados contra dupla          Uma parcela pertence a uma única fatura.
 contagem

### F-10 — Total aportado, resgatado e rendimentos

 Fórmula                        Cada total = soma das movimentações do respectivo tipo no período ou no acumulado.

 Dados utilizados               Movimentações de investimento.

 Status considerados            Movimentações válidas (não excluídas).

 Exemplo numérico               CDB em dezembro: aportes R$ 500,00; resgates R$ 0,00; rendimentos R$ 45,00.

 Cuidados contra dupla          Rendimentos nunca são somados aos aportes.
 contagem

### F-11 — Saldo atual da carteira

 Fórmula                        Posição = saldo inicial + aportes − resgates + rendimentos.

 Dados utilizados               Movimentações de investimento.

 Status considerados            Movimentações válidas.

 Exemplo numérico               5.000,00 + 500,00 − 0,00 + 45,00 = R$ 5.545,00.

 Cuidados contra dupla          A carteira não compõe o saldo disponível em conta.
 contagem

### F-12 — Saldo devedor e parcelas restantes

 Fórmula                        Restantes = total − pagas. Amortizado = pagas × valor da parcela. Saldo devedor = restantes × valor
                                da parcela (mínimo zero).

 Dados utilizados               Dívida.

 Status considerados            Parcelas pagas e em aberto.

 Exemplo numérico               Restantes: 12 − 5 = 7. Amortizado: R$ 2.750,00. Saldo devedor: 7 × 550,00 = R$ 3.850,00.

 Cuidados contra dupla          Valores contratuais com juros ficam sujeitos a PA-20.
 contagem


### F-13 — Valor restante, percentual e aporte mensal da meta

 Fórmula                        Restante = máx(0; desejado − acumulado). Percentual = mín(100; acumulado ÷ desejado × 100).
                                Meses = (ano limite − ano atual) × 12 + (mês limite − mês atual), mínimo 1. Aporte = restante ÷ meses,
                                arredondado para cima ao centavo.

 Dados utilizados               Meta.

 Status considerados            Em progresso.

 Exemplo numérico               Restante: R$ 9.000,00. Percentual: 25,00%. Meses: (2027 − 2026) × 12 + (11 − 12) = 11. Aporte:
                                9.000 ÷ 11 = 818,1818 → R$ 818,19.

 Cuidados contra dupla          Meta atingida ou expirada tem aporte igual a zero.
 contagem

### F-14 — Patrimônio líquido estimado

 Fórmula                        PL = (saldo das contas + posição dos investimentos) − (saldo devedor das dívidas + parcelas de
                                cartão não pagas + despesas manuais pendentes e atrasadas).

 Dados utilizados               Contas, investimentos, dívidas, cartões e despesas.

 Status considerados            Ativos: efetivados. Passivos: obrigações constituídas.

 Exemplo numérico               Ativos: 3.510 + 5.545 = 9.055. Passivos: 3.850 + 2.960 + 270 = 7.080. PL = R$ 1.975,00.

 Cuidados contra dupla          A parcela da dívida em aberto (R$ 550,00) já integra o saldo devedor e não é somada de novo como
 contagem                       despesa pendente; a despesa vinculada é excluída do item de despesas manuais.

### F-15 — Saldo previsto

 Fórmula                        Saldo previsto = saldo atual + receitas pendentes − (despesas pendentes + atrasadas).

 Dados utilizados               F-01, F-02, F-03.

 Status considerados            Efetivadas e pendentes.

 Exemplo numérico               3.510,00 + 400,00 − (730,00 + 90,00) = R$ 3.090,00.

 Cuidados contra dupla          Não incluir investimentos.
 contagem

### F-16 — Médias mensais

 Fórmula                        Média = soma mensal dos valores realizados ÷ número de meses do intervalo selecionado.

 Dados utilizados               Receitas recebidas e despesas pagas por mês.

 Status considerados            Realizadas.

 Exemplo numérico               Receitas de 4.100, 4.500 e 4.300: R$ 4.300,00. Despesas de 2.200, 2.350 e 2.290: R$ 2.280,00.

 Cuidados contra dupla          Meses futuros sem realização não entram no divisor.
 contagem

### F-17 — Rentabilidade simplificada

 Fórmula                        Rentabilidade (%) = rendimentos do período ÷ (saldo inicial + aportes − resgates) × 100.

 Dados utilizados               Movimentações de investimento.

 Status considerados            Movimentações válidas.

 Exemplo numérico               45,00 ÷ (5.000 + 500 − 0) × 100 = 0,82%.

 Cuidados contra dupla          Método simplificado, não ponderado pelo tempo; a metodologia é exibida ao usuário (PA-06).
 contagem


### 13.3. Reconciliação do cenário
O cenário é coerente entre as fórmulas: o saldo final da conta (R$ 3.510,00) é igual ao saldo inicial (R$ 2.000,00)
mais o resultado operacional realizado (R$ 2.010,00) menos o aporte em investimento (R$ 500,00), pois aportes
não são despesas, mas reduzem a conta. O pagamento da fatura (R$ 540,00) reduz a conta e, ao mesmo tempo,
as mesmas parcelas já compõem as despesas pagas; ele não é somado duas vezes.


### 14. Fluxos de uso
Os fluxos descrevem a operação de ponta a ponta. O fluxo FL-07 detalha a relação entre compra original,
parcelas, faturas e despesas mensais.

### FL-01 — Cadastro e primeiro acesso

 Pré-condições               Visitante sem conta.

 Passos principais           1. Visitante acessa a tela de cadastro e informa nome, e-mail, senha, confirmação e aceite dos termos.
### 2. Sistema valida os campos (RF-002 e RF-003) e a unicidade do e-mail.
### 3. Sistema cria o usuário, armazena a senha como hash, registra o aceite e cadastra categorias padrão
                             (RF-087).
### 4. Sistema inicia a sessão e direciona o usuário ao dashboard vazio.
 Alternativas e exceções     E-mail já cadastrado: mensagem orientando o login. Senha fora da política: erro no campo. Falha de
                             gravação: nenhum dado é criado e uma mensagem genérica é exibida.

 Resultado esperado          Usuário autenticado com cadastros padrão e dashboard sem movimentações.

### FL-02 — Login e recuperação de senha

 Pré-condições               Usuário com conta.

 Passos principais           1. Usuário informa e-mail e senha e aciona 'Entrar'.
### 2. Sistema autentica e cria a sessão.
### 3. Se esqueceu a senha, aciona 'Esqueceu sua senha?' e informa o e-mail.
### 4. Sistema exibe mensagem idêntica para qualquer e-mail e, se houver conta, envia link temporário.
### 5. Usuário abre o link, define nova senha, o sistema invalida o token e encerra outras sessões.
 Alternativas e exceções     Credenciais inválidas: mensagem genérica. Cinco falhas em 15 minutos: bloqueio temporário. Token
                             expirado ou usado: nova solicitação.

 Resultado esperado          Acesso restabelecido com a nova senha.

### FL-03 — Receita e confirmação de recebimento

 Pré-condições               Conta e categoria cadastradas.

 Passos principais           1. Usuário cadastra a receita com status pendente e data prevista.
### 2. Sistema inclui a receita nos pendentes e na previsão.
### 3. Na data, usuário confirma o recebimento com data e conta.
### 4. Sistema altera o status para recebida, credita a conta e recalcula os indicadores.
 Alternativas e exceções     Valor inválido: erro no campo. Reverter o recebimento (RF-027) estorna o saldo.

 Resultado esperado          Receita recebida compõe resultado e saldo; sem duplicidade.

### FL-04 — Despesa e confirmação de pagamento

 Pré-condições               Conta e categoria cadastradas.

 Passos principais           1. Usuário cadastra a despesa com vencimento e tipo.
### 2. Sistema classifica como pendente e passa a considerá-la nas pendências.
### 3. Se não paga após o vencimento, o sistema a classifica como atrasada.
### 4. Usuário confirma o pagamento com data e conta; o sistema debita a conta e recalcula os indicadores.
 Alternativas e exceções     Forma de pagamento 'cartão de crédito': o sistema direciona ao fluxo de compra no cartão (RF-038).

 Resultado esperado          Despesa paga compõe resultado e saldo.

### FL-05 — Cadastro de cartão de crédito

 Pré-condições               Instituição financeira cadastrada.

 Passos principais           1. Usuário informa nome, instituição, limite, dias de fechamento e vencimento.
### 2. Sistema valida e cria o cartão ativo.
### 3. Painel do cartão é exibido com limite disponível igual ao total.
 Alternativas e exceções     Dias fora de 1 a 31 ou limite zero: erro no campo.

 Resultado esperado          Cartão pronto para registrar compras.


### FL-06 — Compra à vista e geração de fatura

 Pré-condições               Cartão ativo.

 Passos principais           1. Usuário registra a compra (descrição, data, valor, categoria).
### 2. Sistema cria a compra e a parcela 1/1.
### 3. Sistema determina a fatura pelo ciclo de fechamento (RN-027 a RN-029) e a cria, se não existir.
### 4. Parcela aparece nas despesas da competência e o limite utilizado é atualizado.
 Alternativas e exceções     Valor acima do limite disponível: alerta e confirmação (RN-037). Cartão inativo: bloqueio.

 Resultado esperado          Fatura com o valor da compra; consumo contabilizado uma única vez.

### FL-07 — Compra parcelada e distribuição das parcelas

 Pré-condições               Cartão ativo; no exemplo, fechamento no dia 25 e vencimento no dia 05.

 Passos principais           1. Usuário registra o notebook: 20/10/2026, R$ 3.000,00, 10 parcelas.
### 2. Sistema calcula 10 parcelas de R$ 300,00 (F-08) em transação única.
### 3. Como 20/10 é anterior ao fechamento de 25/10, a primeira parcela vai para a fatura que vence em
                             05/11/2026.
### 4. Sistema distribui as demais parcelas nas faturas mensais seguintes, criando as faturas futuras:
                             12/2026, 01/2027, até 08/2027.
### 5. Cada parcela surge nas despesas da respectiva competência com a identificação 'Notebook 2/10',
                             'Notebook 3/10' etc.
### 6. O limite utilizado aumenta em R$ 3.000,00 e o valor é visto em 'lançado', 'faturado', 'pendente' e 'a
                             cobrar' conforme o estágio.

 Alternativas e exceções     Edição ou cancelamento afetam apenas parcelas não pagas (RN-034). Falha em qualquer parcela
                             desfaz a operação inteira.

 Resultado esperado          Uma compra, 10 parcelas, 10 faturas e 10 despesas mensais, sem duplicidade.


Distribuição das parcelas do exemplo (compra em 20/10/2026, fechamento no dia 25, vencimento no
dia 05)
 Parcela                  Fatura                                                Competência         Valor

 Notebook 1/10            Fecha 25/11 · vence 05/11/2026                        11/2026             R$ 300,00

 Notebook 2/10            Fecha 25/12 · vence 05/12/2026                        12/2026             R$ 300,00 (paga em 05/12/2026)

 Notebook 3/10            Fecha 25/01 · vence 05/01/2027                        01/2027             R$ 300,00

 Notebook 4/10            Fecha 25/02 · vence 05/02/2027                        02/2027             R$ 300,00

 Notebook 5/10            Fecha 25/03 · vence 05/03/2027                        03/2027             R$ 300,00

 Notebook 6/10            Fecha 25/04 · vence 05/04/2027                        04/2027             R$ 300,00

 Notebook 7/10            Fecha 25/05 · vence 05/05/2027                        05/2027             R$ 300,00

 Notebook 8/10            Fecha 25/06 · vence 05/06/2027                        06/2027             R$ 300,00

 Notebook 9/10            Fecha 25/07 · vence 05/07/2027                        07/2027             R$ 300,00

 Notebook 10/10           Fecha 25/08 · vence 05/08/2027                        08/2027             R$ 300,00

 Total                                                                                              R$ 3.000,00


### FL-08 — Consulta e pagamento de fatura

 Pré-condições               Fatura fechada e não paga.

 Passos principais           1. Usuário abre a lista de faturas e seleciona a fatura de 05/12/2026.
### 2. Sistema exibe o detalhamento com R$ 540,00.
### 3. Usuário informa data e conta e confirma o pagamento.
### 4. Sistema marca a fatura como paga, liquida as parcelas, debita a conta em R$ 540,00 e libera o limite.
### 5. Dashboard recalcula: despesas pagas incluem as parcelas uma única vez; nenhuma nova despesa é
                             criada.

 Alternativas e exceções     Pagamento duplicado é bloqueado. Estorno do pagamento reabre a fatura (RF-052).

 Resultado esperado          Fatura paga, conta debitada, consumo não duplicado.


### FL-09 — Aporte, resgate e rendimento

 Pré-condições               Investimento e conta cadastrados.

 Passos principais           1. Usuário registra aporte de R$ 500,00 a partir da Conta Corrente.
### 2. Sistema reduz a conta e aumenta a posição, sem criar despesa.
### 3. Usuário registra rendimento de R$ 45,00; a posição aumenta sem afetar contas.
### 4. Em resgate, o sistema credita a conta e reduz a posição, sem criar receita.
 Alternativas e exceções     Resgate maior que a posição: bloqueio.

 Resultado esperado          Posição atualizada e resultado operacional preservado.

### FL-10 — Dívida e pagamento de parcela

 Pré-condições               Usuário autenticado.

 Passos principais           1. Usuário cadastra a dívida (12 parcelas de R$ 550,00, 5 pagas).
### 2. Sistema calcula restantes, amortizado e saldo devedor e gera uma despesa vinculada por parcela.
### 3. Usuário paga a parcela (pela dívida ou pela despesa vinculada), informando data e conta.
### 4. Sistema atualiza a dívida, a despesa e a conta uma única vez.
 Alternativas e exceções     Despesa manual semelhante: o sistema oferece vincular à dívida (RF-068).

 Resultado esperado          Dívida atualizada; quitada quando as restantes chegam a zero.

### FL-11 — Meta financeira

 Pré-condições               Usuário autenticado.

 Passos principais           1. Usuário cadastra a meta com valor desejado, acumulado e data limite.
### 2. Sistema calcula restante, percentual, meses e aporte mensal necessário (F-13).
### 3. Usuário atualiza o valor acumulado periodicamente.
### 4. Sistema recalcula e atualiza o status.
 Alternativas e exceções     Prazo vencido sem atingir: status 'prazo expirado'.

 Resultado esperado          Progresso acompanhado no módulo e no dashboard.

### FL-12 — Consulta e exportação de relatório

 Pré-condições               Movimentações no período.

 Passos principais           1. Usuário escolhe o relatório, o período e os filtros.
### 2. Sistema gera o relatório com período, filtros e data de geração.
### 3. Usuário exporta em PDF ou CSV, quando disponível (RF-082).
 Alternativas e exceções     Período sem dados: mensagem informativa. Exportação indisponível: relatório continua consultável em
                             tela.

 Resultado esperado          Relatório consistente com dashboard e listagens.


### 15. Modelo conceitual de dados
O modelo é independente de tecnologia e propõe as entidades necessárias para sustentar os requisitos.
Princípios gerais: todo registro financeiro possui vínculo com o usuário (RN-005); valores monetários são inteiros
em centavos (RN-006); exclusões financeiras são lógicas e auditáveis (RN-012); itens com vínculos são
desativados, não excluídos (RN-057); a integridade referencial é obrigatória.
Relações centrais: Cartão 1:N Compra; Compra 1:N Parcela; Fatura 1:N Parcela; Parcela 1:1 Despesa (origem
cartão); Fatura 1:0..1 Pagamento de fatura; Dívida 1:N Parcela de dívida; Parcela de dívida 1:1 Despesa (origem
dívida); Investimento 1:N Movimentação.

 Entidade         Atributos principais e identificador                    Relacionamentos                   Restrições relevantes

 Usuário          id (PK); nome; e-mail (único); hash_senha;              Possui todas as demais            E-mail único sem diferenciar caixa;
                  fuso_horário; aceite_termos_em; versão_termos;          entidades (1:N).                  nenhuma outra entidade existe sem
                  situação; criado_em.                                                                      usuário.

 Conta            id (PK); usuário_id (FK); nome; tipo (conta,            Usuário 1:N; recebe Receitas,     Nome único por usuário; sem exclusão
 financeira       carteira); instituição; saldo_inicial;                  Despesas, Transferências,         com movimentações (desativação).
                  data_saldo_inicial; ativa.                              Aportes e Pagamentos de
                                                                          fatura.

 Categoria        id (PK); usuário_id (FK); nome; natureza (receita       Usuário 1:N; Categoria 1:N        Nome único por natureza e usuário.
                  ou despesa); ativa.                                     Subcategoria.

 Subcategoria     id (PK); categoria_id (FK); nome; ativa.                Pertence a uma Categoria.         Nome único dentro da categoria.

 Receita          id (PK); usuário_id; descrição; valor;                  Categoria, Origem, Conta,         valor > 0; status recebida exige
                  data_prevista; data_recebimento; categoria_id;          Recorrência (N:1).                data_recebimento.
                  origem_id; conta_id; status; recorrência_id;
                  observações; excluída_em.

 Despesa          id (PK); usuário_id; descrição; valor;                  Categoria, Subcategoria,          valor > 0; origem cartão exige parcela_id
                  data_lançamento; vencimento; data_pagamento;            Conta, Forma de pagamento         e origem dívida exige parcela_dívida_id;
                  categoria_id; subcategoria_id; tipo (fixa, variável);   (N:1); 1:1 opcional com Parcela   parcela_id único (uma despesa por
                  forma_pagamento_id; conta_id; status; origem            da compra ou Parcela de           parcela); despesa manual não pode usar
                  (manual, cartão, dívida); parcela_id (FK, opcional);    dívida.                           cartão de crédito.
                  parcela_dívida_id (FK, opcional); recorrência_id;
                  excluída_em.

 Recorrência      id (PK); usuário_id; periodicidade; data_início;        Gera Receitas ou Despesas         Única ocorrência por recorrência e
                  data_fim; próxima_geração; ativa.                       (1:N).                            competência (restrição de unicidade).

 Cartão           id (PK); usuário_id; nome; instituição; limite_total;   Usuário 1:N; Cartão 1:N           limite_total > 0; dias entre 1 e 31; nome
                  dia_fechamento; dia_vencimento;                         Compra; Cartão 1:N Fatura;        único por usuário entre ativos.
                  política_dia_fechamento; política_limite_excedido;      Cartão 1:N Histórico de
                  situação.                                               parâmetros.

 Compra no        id (PK); usuário_id; cartão_id; descrição;              Cartão (N:1); Compra 1:N          qtde_parcelas inteiro entre 1 e o máximo;
 cartão           data_compra; valor_total; qtde_parcelas;                Parcela.                          soma das parcelas = valor_total.
                  categoria_id; subcategoria_id; observações;
                  cancelada_em.

 Parcela da       id (PK); compra_id (FK); número; valor; fatura_id       Compra e Fatura (N:1); 1:1 com    Número único por compra; no máximo
 compra           (FK); competência; situação (a cobrar, faturada,        Despesa.                          uma parcela da mesma compra por
                  paga, cancelada); pago_em.                                                                fatura; valor > 0.

 Fatura           id (PK); cartão_id (FK); competência;                   Cartão (N:1); Fatura 1:N          Única por cartão e competência; datas
                  data_fechamento; data_vencimento; valor_total;          Parcela; Fatura 1:0..1            calculadas por RN-030.
                  situação (aberta, fechada, paga); pagamento_id          Pagamento de fatura.
                  (FK, opcional).

 Pagamento de     id (PK); fatura_id (FK); conta_id (FK); valor;          Fatura (1:1) e Conta (N:1).       valor = valor_total da fatura; uma fatura
 fatura           data_pagamento; estornado_em.                                                             possui no máximo um pagamento ativo.

 Investimento     id (PK); usuário_id; tipo_id; instituição_id;           Usuário 1:N; Investimento 1:N     Posição calculada nunca negativa.
                  descrição; saldo_inicial; ativo.                        Movimentação.

 Movimentação     id (PK); investimento_id (FK); tipo (aporte, resgate,   Investimento (N:1); Conta (N:1,   valor > 0; aporte e resgate exigem conta;
 de               rendimento); data; valor; conta_id (FK, para aporte     opcional).                        rendimento não possui conta.
 investimento     e resgate); observações; excluída_em.

 Dívida           id (PK); usuário_id; nome; credor; valor_original;      Usuário 1:N; Dívida 1:N Parcela   qtde_parcelas > 0; valor_parcela > 0.
                  valor_parcela; qtde_parcelas; dia_vencimento;           de dívida.
                  status.

 Parcela de       id (PK); dívida_id (FK); número; vencimento; valor;     Dívida (N:1); 1:1 com Despesa.    Número único por dívida; parcelas pagas
 dívida           data_pagamento; conta_id (FK, opcional);                                                  entre 0 e o total.
                  situação.


 Entidade          Atributos principais e identificador               Relacionamentos                Restrições relevantes

 Meta financeira   id (PK); usuário_id; nome; categoria;              Usuário 1:N; Meta 1:N Aporte   valor_desejado > 0; valor_acumulado >=
                   valor_desejado; valor_acumulado; data_limite;      para meta.                     0.
                   observações.

 Aporte para       id (PK); meta_id (FK); data; valor; observação.    Meta (N:1).                    valor > 0; o acumulado da meta é igual
 meta                                                                                                ao inicial mais a soma dos aportes.

 Transferência     id (PK); usuário_id; conta_origem_id;              Duas Contas do mesmo           Origem diferente do destino; valor > 0;
 entre contas      conta_destino_id; valor; data.                     usuário.                       não gera receita nem despesa.

 Cadastros         Origem de receita, Forma de pagamento, Tipo de     Referenciados por Receita,     Nome único por usuário e tipo de
 auxiliares        investimento, Instituição financeira: id (PK);     Despesa, Investimento, Conta   cadastro; desativação em vez de
                   usuário_id; nome; ativo.                           e Cartão.                      exclusão.

 Histórico de      id (PK); cartão_id (FK); vigência_a_partir;        Cartão (N:1).                  Datas de vigência crescentes; usado
 parâmetros do     limite_total; dia_fechamento; dia_vencimento.                                     para recalcular apenas faturas abertas.
 cartão

 Token de          id (PK); usuário_id (FK); hash_token; criado_em;   Usuário (N:1).                 Uso único; expiração; somente o hash é
 recuperação de    expira_em; utilizado_em.                                                          armazenado.
 senha

 Sessão            id (PK); usuário_id (FK); hash_identificador;      Usuário (N:1).                 Invalidada no logout, na expiração e na
                   criada_em; último_acesso; expira_em; mantida.                                     redefinição de senha.

 Trilha de         id (PK); usuário_id; entidade; registro_id;        Referencia registros das       Não editável pelo usuário; preserva
 auditoria         operação; momento; valor_anterior.                 demais entidades.              exclusões lógicas e estornos.


### 16. Requisitos de interface e usabilidade
Complementam os requisitos RNF-015 a RNF-022 com diretrizes específicas das telas.

 ID / tópico                      Descrição

 Telas                            Cadastro; Login; Recuperação e redefinição de senha; Dashboard; Receitas; Despesas; Cartões
                                  (painel, compras, faturas); Investimentos; Dívidas; Metas; Relatórios; Cadastros e configurações.

 RI-001 Navegação                 Menu principal persistente (lateral em telas largas e retrátil em telas pequenas) com acesso a todos os
                                  módulos.

 RI-002 Formulários               Rótulos visíveis, campos obrigatórios identificados, validação ao sair do campo e ao enviar, foco
                                  levado ao primeiro erro.

 RI-003 Valores e datas           Valores em R$ com separador de milhar e duas casas decimais; datas no formato DD/MM/AAAA;
                                  campos de valor aceitam vírgula decimal.

 RI-004 Estados da interface      Estados de carregamento, vazio e erro para toda lista, gráfico e relatório.

 RI-005 Indicação de origem       Despesas de cartão e de dívida exibem selo de origem e link para o registro original.

 RI-006 Cores e significado       Cores de status (pendente, paga, atrasada) acompanhadas de texto ou ícone, nunca apenas de cor.

 RI-007 Gráficos                  Todo gráfico possui título, legenda, unidade e alternativa em tabela.

 RI-008 Confirmações              Exclusão, cancelamento, estorno e encerramento exibem diálogo com descrição do efeito.

 RI-009 Responsividade            Tabelas largas rolam horizontalmente em seu próprio contêiner; ações principais acessíveis em telas
                                  de 360 px.

 RI-010 Filtros                   Filtros persistentes na sessão do usuário e botão para limpar todos os filtros.


### 17. Rastreabilidade
### 17.1. Objetivos, módulos e requisitos
 Objetivo     Módulos            Requisitos funcionais                Regras de negócio             Requisitos não funcionais

### OBJ-01 — AUT, CFG           RF-001 a RF-011, RF-091, RF-092      RN-001 a RN-005               RNF-017, RNF-018, RNF-022,
                                                                                                    RNF-028 a RNF-036

### OBJ-02 — CAR, CFG, DIV,     RF-015, RF-022 a RF-025, RF-028 a    RN-002, RN-005 a RN-008,      RNF-002 a RNF-004, RNF-006,
              DSH, DSP, INV,     RF-032, RF-036, RF-039, RF-056 a     RN-011 a RN-014, RN-018,      RNF-007, RNF-009, RNF-012,
              MET, REC           RF-060, RF-063 a RF-065, RF-070,     RN-021, RN-023, RN-030,       RNF-015, RNF-017, RNF-018,
                                 RF-071, RF-075, RF-083 a RF-087      RN-040 a RN-047, RN-050,      RNF-022, RNF-024, RNF-025,
                                                                      RN-055 a RN-058               RNF-027, RNF-030, RNF-035,
                                                                                                    RNF-036

### OBJ-03 — CFG, DSH, DSP,     RF-012 a RF-014, RF-021, RF-026,     RN-007 a RN-010, RN-012,      RNF-002, RNF-004, RNF-006,
              INV, REC           RF-027, RF-033, RF-034, RF-057,      RN-014 a RN-016, RN-018,      RNF-007, RNF-009, RNF-012,
                                 RF-058, RF-085, RF-089, RF-090       RN-020 a RN-022, RN-040       RNF-015, RNF-017, RNF-018,
                                                                                                    RNF-022, RNF-024, RNF-025,
                                                                                                    RNF-030, RNF-035, RNF-036

### OBJ-04 — CAR, DIV, DSP      RF-037, RF-038, RF-043 a RF-048,     RN-013, RN-024 a RN-030,      RNF-002 a RNF-004, RNF-006,
                                 RF-051, RF-053, RF-068               RN-032 a RN-035, RN-038,      RNF-009, RNF-017, RNF-018,
                                                                      RN-049, RN-059, RN-060        RNF-024, RNF-025, RNF-027,
                                                                                                    RNF-030

### OBJ-05 — CAR, DIV, DSH,     RF-014, RF-020, RF-035, RF-039 a     RN-005, RN-007, RN-008,       RNF-002 a RNF-004, RNF-006 a
              DSP, REL           RF-042, RF-049 a RF-055, RF-065 a    RN-010, RN-013, RN-022,       RNF-009, RNF-012, RNF-015,
                                 RF-069, RF-078, RF-079               RN-030, RN-031, RN-035 a      RNF-017, RNF-018, RNF-022,
                                                                      RN-039, RN-045 a RN-049,      RNF-024, RNF-025, RNF-027,
                                                                      RN-057, RN-060                RNF-030, RNF-034

### OBJ-06 — DIV, DSH, REC,     RF-012, RF-013, RF-015, RF-017 a     RN-007, RN-009, RN-010,       RNF-002, RNF-004, RNF-006 a
              REL                RF-020, RF-023, RF-066, RF-076 a     RN-013 a RN-017, RN-031,      RNF-009, RNF-012, RNF-015,
### RF-082 — RN-038, RN-040, RN-044 a      RNF-017, RNF-018, RNF-022,
                                                                      RN-046, RN-048, RN-051        RNF-024, RNF-025, RNF-030,
                                                                                                    RNF-034

### OBJ-07 — DSH, DSP, INV,     RF-016 a RF-019, RF-030, RF-060 a    RN-008, RN-009, RN-013,       RNF-002, RNF-004, RNF-006 a
              MET, REL           RF-062, RF-071 a RF-074, RF-077,     RN-015, RN-017, RN-019,       RNF-009, RNF-012, RNF-015,
### RF-080 — RN-040 a RN-042, RN-044,      RNF-017, RNF-018, RNF-022,
                                                                      RN-050 a RN-055               RNF-024, RNF-025, RNF-030,
                                                                                                    RNF-034

### OBJ-08 — AUT, CFG           RF-006, RF-087, RF-088               RN-010, RN-056                RNF-017, RNF-018, RNF-022,
                                                                                                    RNF-028 a RNF-036
A rastreabilidade dos RNF é feita por módulo. Os casos de teste derivam dos critérios de aceitação de cada RF; cada caso
recebe o identificador CT-RF-nnn correspondente ao RF.


### 17.2. Matriz de rastreabilidade por requisito funcional
 RF         Mód.    Objetivos        Regras de negócio         RNF (por módulo)                      Caso de teste   Critérios

### RF-001 — AUT     OBJ-01           RN-001, RN-005            RNF-017, RNF-022, RNF-028, RNF-029,   CT-RF-001       5
                                                               RNF-031 a RNF-034

### RF-002 — AUT     OBJ-01           RN-001                    RNF-017, RNF-022, RNF-028, RNF-029,   CT-RF-002       3
                                                               RNF-031 a RNF-034

### RF-003 — AUT     OBJ-01           RN-001                    RNF-017, RNF-022, RNF-028, RNF-029,   CT-RF-003       4
                                                               RNF-031 a RNF-034

### RF-004 — AUT     OBJ-01           RN-001                    RNF-017, RNF-022, RNF-028, RNF-029,   CT-RF-004       3
                                                               RNF-031 a RNF-034

### RF-005 — AUT     OBJ-01           RN-002                    RNF-017, RNF-022, RNF-028, RNF-029,   CT-RF-005       3
                                                               RNF-031 a RNF-034

### RF-006 — AUT     OBJ-01, OBJ-08   —                         RNF-017, RNF-022, RNF-028, RNF-029,   CT-RF-006       2
                                                               RNF-031 a RNF-034

### RF-007 — AUT     OBJ-01           RN-002                    RNF-017, RNF-022, RNF-028, RNF-029,   CT-RF-007       3
                                                               RNF-031 a RNF-034

### RF-008 — AUT     OBJ-01           RN-002                    RNF-017, RNF-022, RNF-028, RNF-029,   CT-RF-008       3
                                                               RNF-031 a RNF-034

### RF-009 — AUT     OBJ-01           RN-002                    RNF-017, RNF-022, RNF-028, RNF-029,   CT-RF-009       3
                                                               RNF-031 a RNF-034

### RF-010 — AUT     OBJ-01           RN-003                    RNF-017, RNF-022, RNF-028, RNF-029,   CT-RF-010       3
                                                               RNF-031 a RNF-034

### RF-011 — AUT     OBJ-01           RN-003                    RNF-017, RNF-022, RNF-028, RNF-029,   CT-RF-011       3
                                                               RNF-031 a RNF-034

### RF-012 — DSH     OBJ-03, OBJ-06   RN-009                    RNF-004, RNF-007, RNF-009, RNF-012,   CT-RF-012       3
                                                               RNF-015, RNF-022

### RF-013 — DSH     OBJ-03, OBJ-06   RN-014, RN-015, RN-016    RNF-004, RNF-007, RNF-009, RNF-012,   CT-RF-013       3
                                                               RNF-015, RNF-022

### RF-014 — DSH     OBJ-03, OBJ-05   RN-007, RN-008, RN-010    RNF-004, RNF-007, RNF-009, RNF-012,   CT-RF-014       2
                                                               RNF-015, RNF-022

### RF-015 — DSH     OBJ-02, OBJ-06   RN-040, RN-044, RN-046    RNF-004, RNF-007, RNF-009, RNF-012,   CT-RF-015       2
                                                               RNF-015, RNF-022

### RF-016 — DSH     OBJ-07           RN-019                    RNF-004, RNF-007, RNF-009, RNF-012,   CT-RF-016       2
                                                               RNF-015, RNF-022

### RF-017 — DSH     OBJ-06, OBJ-07   RN-015                    RNF-004, RNF-007, RNF-009, RNF-012,   CT-RF-017       2
                                                               RNF-015, RNF-022

### RF-018 — DSH     OBJ-06, OBJ-07   RN-009                    RNF-004, RNF-007, RNF-009, RNF-012,   CT-RF-018       2
                                                               RNF-015, RNF-022

### RF-019 — DSH     OBJ-06, OBJ-07   RN-017                    RNF-004, RNF-007, RNF-009, RNF-012,   CT-RF-019       2
                                                               RNF-015, RNF-022

### RF-020 — DSH     OBJ-05, OBJ-06   RN-010, RN-048            RNF-004, RNF-007, RNF-009, RNF-012,   CT-RF-020       3
                                                               RNF-015, RNF-022

### RF-021 — DSH     OBJ-03           RN-012                    RNF-004, RNF-007, RNF-009, RNF-012,   CT-RF-021       2
                                                               RNF-015, RNF-022

### RF-022 — REC     OBJ-02           RN-005, RN-006,           RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-022       4
                                     RN-007, RN-023            RNF-018, RNF-024, RNF-025, RNF-030

### RF-023 — REC     OBJ-02, OBJ-06   RN-007                    RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-023       3
                                                               RNF-018, RNF-024, RNF-025, RNF-030

### RF-024 — REC     OBJ-02           RN-002, RN-012            RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-024       2
                                                               RNF-018, RNF-024, RNF-025, RNF-030

### RF-025 — REC     OBJ-02           RN-012                    RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-025       2
                                                               RNF-018, RNF-024, RNF-025, RNF-030

### RF-026 — REC     OBJ-03           RN-007, RN-014            RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-026       3
                                                               RNF-018, RNF-024, RNF-025, RNF-030

### RF-027 — REC     OBJ-03           RN-007, RN-022            RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-027       2
                                                               RNF-018, RNF-024, RNF-025, RNF-030

### RF-028 — REC     OBJ-02           RN-011                    RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-028       2
                                                               RNF-018, RNF-024, RNF-025, RNF-030


 RF         Mód.    Objetivos        Regras de negócio         RNF (por módulo)                      Caso de teste   Critérios

### RF-029 — DSP     OBJ-02           RN-005, RN-006,           RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-029       4
                                     RN-008, RN-013            RNF-018, RNF-024, RNF-025, RNF-030

### RF-030 — DSP     OBJ-02, OBJ-07   RN-008, RN-013            RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-030       2
                                                               RNF-018, RNF-024, RNF-025, RNF-030

### RF-031 — DSP     OBJ-02           RN-012, RN-013            RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-031       2
                                                               RNF-018, RNF-024, RNF-025, RNF-030

### RF-032 — DSP     OBJ-02           RN-012, RN-013            RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-032       2
                                                               RNF-018, RNF-024, RNF-025, RNF-030

### RF-033 — DSP     OBJ-03           RN-008, RN-014            RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-033       2
                                                               RNF-018, RNF-024, RNF-025, RNF-030

### RF-034 — DSP     OBJ-03           RN-008, RN-022            RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-034       1
                                                               RNF-018, RNF-024, RNF-025, RNF-030

### RF-035 — DSP     OBJ-05           RN-010                    RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-035       3
                                                               RNF-018, RNF-024, RNF-025, RNF-030

### RF-036 — DSP     OBJ-02           RN-011                    RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-036       2
                                                               RNF-018, RNF-024, RNF-025, RNF-030

### RF-037 — DSP     OBJ-04           RN-013, RN-032, RN-033    RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-037       3
                                                               RNF-018, RNF-024, RNF-025, RNF-030

### RF-038 — DSP     OBJ-04           RN-013, RN-035            RNF-002, RNF-006, RNF-009, RNF-017,   CT-RF-038       2
                                                               RNF-018, RNF-024, RNF-025, RNF-030

### RF-039 — CAR     OBJ-02, OBJ-05   RN-005, RN-030            RNF-002 a RNF-004, RNF-024,           CT-RF-039       3
                                                               RNF-025, RNF-027, RNF-030

### RF-040 — CAR     OBJ-05           RN-039                    RNF-002 a RNF-004, RNF-024,           CT-RF-040       2
                                                               RNF-025, RNF-027, RNF-030

### RF-041 — CAR     OBJ-05           RN-036, RN-057            RNF-002 a RNF-004, RNF-024,           CT-RF-041       2
                                                               RNF-025, RNF-027, RNF-030

### RF-042 — CAR     OBJ-05           RN-030, RN-031            RNF-002 a RNF-004, RNF-024,           CT-RF-042       2
                                                               RNF-025, RNF-027, RNF-030

### RF-043 — CAR     OBJ-04           RN-024, RN-027, RN-032    RNF-002 a RNF-004, RNF-024,           CT-RF-043       2
                                                               RNF-025, RNF-027, RNF-030

### RF-044 — CAR     OBJ-04           RN-024, RN-025, RN-026    RNF-002 a RNF-004, RNF-024,           CT-RF-044       4
                                                               RNF-025, RNF-027, RNF-030

### RF-045 — CAR     OBJ-04           RN-027, RN-028,           RNF-002 a RNF-004, RNF-024,           CT-RF-045       4
                                     RN-029, RN-030            RNF-025, RNF-027, RNF-030

### RF-046 — CAR     OBJ-04           RN-032, RN-033, RN-059    RNF-002 a RNF-004, RNF-024,           CT-RF-046       3
                                                               RNF-025, RNF-027, RNF-030

### RF-047 — CAR     OBJ-04           RN-034                    RNF-002 a RNF-004, RNF-024,           CT-RF-047       3
                                                               RNF-025, RNF-027, RNF-030

### RF-048 — CAR     OBJ-04           RN-034                    RNF-002 a RNF-004, RNF-024,           CT-RF-048       3
                                                               RNF-025, RNF-027, RNF-030

### RF-049 — CAR     OBJ-05           RN-030, RN-038            RNF-002 a RNF-004, RNF-024,           CT-RF-049       2
                                                               RNF-025, RNF-027, RNF-030

### RF-050 — CAR     OBJ-05           RN-038                    RNF-002 a RNF-004, RNF-024,           CT-RF-050       2
                                                               RNF-025, RNF-027, RNF-030

### RF-051 — CAR     OBJ-04, OBJ-05   RN-035, RN-038, RN-060    RNF-002 a RNF-004, RNF-024,           CT-RF-051       4
                                                               RNF-025, RNF-027, RNF-030

### RF-052 — CAR     OBJ-05           RN-022, RN-035            RNF-002 a RNF-004, RNF-024,           CT-RF-052       2
                                                               RNF-025, RNF-027, RNF-030

### RF-053 — CAR     OBJ-04, OBJ-05   RN-038                    RNF-002 a RNF-004, RNF-024,           CT-RF-053       2
                                                               RNF-025, RNF-027, RNF-030

### RF-054 — CAR     OBJ-05           RN-037                    RNF-002 a RNF-004, RNF-024,           CT-RF-054       2
                                                               RNF-025, RNF-027, RNF-030

### RF-055 — CAR     OBJ-05           RN-022, RN-031            RNF-002 a RNF-004, RNF-024,           CT-RF-055       2
                                                               RNF-025, RNF-027, RNF-030

### RF-056 — INV     OBJ-02           RN-005, RN-043            RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-056       3

### RF-057 — INV     OBJ-02, OBJ-03   RN-018, RN-040            RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-057       2

### RF-058 — INV     OBJ-02, OBJ-03   RN-018, RN-040            RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-058       2

### RF-059 — INV     OBJ-02           RN-041                    RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-059       2


 RF         Mód.    Objetivos        Regras de negócio         RNF (por módulo)                      Caso de teste   Critérios

### RF-060 — INV     OBJ-02, OBJ-07   RN-044                    RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-060       2

### RF-061 — INV     OBJ-07           RN-040, RN-041            RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-061       1

### RF-062 — INV     OBJ-07           RN-042                    RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-062       2

### RF-063 — INV     OBJ-02           RN-012, RN-040            RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-063       2

### RF-064 — INV     OBJ-02           RN-042                    RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-064       1

### RF-065 — DIV     OBJ-02, OBJ-05   RN-045, RN-046, RN-047    RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-065       3

### RF-066 — DIV     OBJ-05, OBJ-06   RN-045, RN-046            RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-066       2

### RF-067 — DIV     OBJ-05           RN-047, RN-049            RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-067       2

### RF-068 — DIV     OBJ-04, OBJ-05   RN-013, RN-049            RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-068       3

### RF-069 — DIV     OBJ-05           RN-048                    RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-069       2

### RF-070 — DIV     OBJ-02           RN-045, RN-047            RNF-002, RNF-004, RNF-024, RNF-030    CT-RF-070       2

### RF-071 — MET     OBJ-02, OBJ-07   RN-050, RN-055            RNF-002, RNF-004, RNF-030             CT-RF-071       2

### RF-072 — MET     OBJ-07           RN-055                    RNF-002, RNF-004, RNF-030             CT-RF-072       2

### RF-073 — MET     OBJ-07           RN-050, RN-051, RN-053    RNF-002, RNF-004, RNF-030             CT-RF-073       2

### RF-074 — MET     OBJ-07           RN-052, RN-054            RNF-002, RNF-004, RNF-030             CT-RF-074       2

### RF-075 — MET     OBJ-02           RN-055                    RNF-002, RNF-004, RNF-030             CT-RF-075       2

### RF-076 — REL     OBJ-06           RN-009, RN-013            RNF-004, RNF-008, RNF-012, RNF-034    CT-RF-076       2

### RF-077 — REL     OBJ-06, OBJ-07   RN-015                    RNF-004, RNF-008, RNF-012, RNF-034    CT-RF-077       2

### RF-078 — REL     OBJ-05, OBJ-06   RN-031, RN-038            RNF-004, RNF-008, RNF-012, RNF-034    CT-RF-078       2

### RF-079 — REL     OBJ-05, OBJ-06   RN-046                    RNF-004, RNF-008, RNF-012, RNF-034    CT-RF-079       1

### RF-080 — REL     OBJ-06, OBJ-07   RN-044, RN-051            RNF-004, RNF-008, RNF-012, RNF-034    CT-RF-080       2

### RF-081 — REL     OBJ-06           —                         RNF-004, RNF-008, RNF-012, RNF-034    CT-RF-081       1

### RF-082 — REL     OBJ-06           —                         RNF-004, RNF-008, RNF-012, RNF-034    CT-RF-082       2

### RF-083 — CFG     OBJ-02           RN-056, RN-057            RNF-017, RNF-018, RNF-030, RNF-035,   CT-RF-083       3
                                                               RNF-036

### RF-084 — CFG     OBJ-02           RN-056, RN-057            RNF-017, RNF-018, RNF-030, RNF-035,   CT-RF-084       2
                                                               RNF-036

### RF-085 — CFG     OBJ-02, OBJ-03   RN-014, RN-021            RNF-017, RNF-018, RNF-030, RNF-035,   CT-RF-085       2
                                                               RNF-036

### RF-086 — CFG     OBJ-02           RN-057, RN-058            RNF-017, RNF-018, RNF-030, RNF-035,   CT-RF-086       2
                                                               RNF-036

### RF-087 — CFG     OBJ-02, OBJ-08   RN-056                    RNF-017, RNF-018, RNF-030, RNF-035,   CT-RF-087       2
                                                               RNF-036

### RF-088 — CFG     OBJ-08           RN-010                    RNF-017, RNF-018, RNF-030, RNF-035,   CT-RF-088       2
                                                               RNF-036

### RF-089 — CFG     OBJ-03           RN-020                    RNF-017, RNF-018, RNF-030, RNF-035,   CT-RF-089       2
                                                               RNF-036

### RF-090 — CFG     OBJ-03           RN-022                    RNF-017, RNF-018, RNF-030, RNF-035,   CT-RF-090       1
                                                               RNF-036

### RF-091 — CFG     OBJ-01           RN-004                    RNF-017, RNF-018, RNF-030, RNF-035,   CT-RF-091       2
                                                               RNF-036

### RF-092 — CFG     OBJ-01           RN-002, RN-004            RNF-017, RNF-018, RNF-030, RNF-035,   CT-RF-092       1
                                                               RNF-036


### 17.3. Perguntas de validação aplicadas
Cada requisito foi avaliado com as perguntas abaixo antes da inclusão neste documento:
• O requisito é necessário?
• Está claro e sem ambiguidade?
• É tecnicamente viável?
• É verificável por teste, inspeção ou análise?
• Possui critérios de aceitação?


• Está consistente com as regras de negócio?
• Está relacionado a um objetivo do sistema?
• Possui dependências identificadas?

### 17.4. Revisão de consistência do documento
 Verificação                    Resultado

 Identificadores                Os 92 RF, 43 RNF e 60 RN possuem identificadores únicos e sequenciais; referências cruzadas foram
                                verificadas automaticamente na geração do documento.

 Duplicidade de consumo         Risco tratado por RN-013, RN-033, RN-035, RN-038, F-03 e F-14 (a parcela de dívida em aberto não
                                é somada duas vezes).

 Contradição potencial          Parcelas de cartão contam como despesas pagas na data de pagamento da fatura (RN-035),
                                enquanto a competência é o mês do vencimento (RN-059). Assumido como decisão proposta; ver
                                PA-14.

 Lacunas conhecidas             Perfil administrativo (PA-13), provedor de e-mail (PA-15), encargos em faturas e dívidas (PA-05 e
                                PA-20) e confirmação das regras da planilha (PA-21).

 Requisitos sem métrica         Nenhum RNF sem critério; parâmetros numéricos são marcados como propostos e dependem de
                                validação (PA-18).

 Ambiguidades registradas       Registradas como pontos em aberto, sem inventar resposta definitiva (seção 20).


### 18. Priorização e delimitação do MVP
 Prioridade         Critério                                                                        Qtde. de RF

 Alta               Essencial para a operação principal do sistema                                  54

 Média              Importante, mas não impede o funcionamento básico                               34

 Baixa              Melhoria complementar ou evolução futura                                        4


### 18.1. Funcionalidades essenciais para a primeira versão (MVP) — 68 RF
 RF           Requisito                                                                             Prioridade   Módulo

### RF-001 — Cadastro de usuário                                                                   Alta         AUT

### RF-002 — Validação do e-mail no cadastro                                                       Alta         AUT

### RF-003 — Validação da senha no cadastro                                                        Alta         AUT

### RF-004 — Aceite de termos e política de privacidade                                            Média        AUT

### RF-005 — Autenticação por e-mail e senha                                                       Alta         AUT

### RF-006 — Exibir ou ocultar senha                                                               Média        AUT

### RF-008 — Encerramento e expiração de sessão                                                    Alta         AUT

### RF-009 — Proteção contra tentativas abusivas de acesso                                         Alta         AUT

### RF-010 — Solicitação de recuperação de senha                                                   Alta         AUT

### RF-011 — Redefinição de senha por token                                                        Alta         AUT

### RF-012 — Filtro de período do dashboard                                                        Alta         DSH

### RF-013 — Indicadores de saldo e resultado                                                      Alta         DSH

### RF-014 — Indicadores de pendências                                                             Alta         DSH

### RF-015 — Totais de investimentos e dívidas                                                     Média        DSH

### RF-017 — Médias mensais e percentuais                                                          Média        DSH

### RF-018 — Gráficos principais do dashboard                                                      Alta         DSH

### RF-020 — Listas resumidas do dashboard                                                         Média        DSH

### RF-021 — Atualização automática dos indicadores                                                Alta         DSH

### RF-022 — Cadastro de receita                                                                   Alta         REC

### RF-023 — Consulta e filtros de receitas                                                        Alta         REC

### RF-024 — Edição de receita                                                                     Alta         REC

### RF-025 — Exclusão de receita                                                                   Alta         REC

### RF-026 — Confirmação de recebimento                                                            Alta         REC

### RF-028 — Receitas recorrentes                                                                  Média        REC

### RF-029 — Cadastro de despesa                                                                   Alta         DSP

### RF-030 — Consulta e filtros de despesas                                                        Alta         DSP

### RF-031 — Edição de despesa manual                                                              Alta         DSP

### RF-032 — Exclusão de despesa manual                                                            Alta         DSP

### RF-033 — Confirmação de pagamento de despesa                                                   Alta         DSP

### RF-035 — Identificação de despesas atrasadas                                                   Alta         DSP

### RF-036 — Despesas recorrentes                                                                  Média        DSP

### RF-037 — Exibição das parcelas de cartão nas despesas                                          Alta         DSP

### RF-038 — Prevenção de duplicidade com compras de cartão                                        Alta         DSP

### RF-039 — Cadastro de cartão de crédito                                                         Alta         CAR

### RF-040 — Edição de parâmetros do cartão                                                        Alta         CAR

### RF-041 — Inativação e reativação de cartão                                                     Média        CAR

### RF-042 — Painel do cartão                                                                      Alta         CAR

### RF-043 — Registro de compra à vista no cartão                                                  Alta         CAR

### RF-044 — Registro de compra parcelada                                                          Alta         CAR

### RF-045 — Determinação da fatura de primeira cobrança                                           Alta         CAR

### RF-046 — Distribuição das parcelas em faturas e competências                                   Alta         CAR

### RF-047 — Edição de compra no cartão                                                            Alta         CAR

### RF-048 — Exclusão ou cancelamento de compra                                                    Alta         CAR

### RF-049 — Consulta de faturas                                                                   Alta         CAR

### RF-050 — Detalhamento da fatura                                                                Alta         CAR

### RF-051 — Pagamento de fatura                                                                   Alta         CAR


 RF           Requisito                                                                             Prioridade   Módulo

### RF-053 — Visão de estágios das compras do cartão                                               Alta         CAR

### RF-054 — Alerta de compra acima do limite                                                      Alta         CAR

### RF-056 — Cadastro de investimento                                                              Alta         INV

### RF-057 — Registro de aporte                                                                    Alta         INV

### RF-058 — Registro de resgate                                                                   Alta         INV

### RF-059 — Registro de rendimento                                                                Alta         INV

### RF-060 — Posição por tipo e por instituição                                                    Alta         INV

### RF-063 — Edição e exclusão de movimentações de investimento                                    Média        INV

### RF-064 — Aviso sobre dados informados pelo usuário                                             Média        INV

### RF-065 — Cadastro de dívida                                                                    Alta         DIV

### RF-066 — Cálculos e situação da dívida                                                         Alta         DIV

### RF-067 — Pagamento de parcela de dívida                                                        Alta         DIV

### RF-068 — Despesa vinculada à parcela de dívida                                                 Alta         DIV

### RF-069 — Alertas de vencimento e quitação                                                      Média        DIV

### RF-076 — Relatórios de receitas e de despesas por período                                      Alta         REL

### RF-083 — Gestão de categorias e subcategorias                                                  Alta         CFG

### RF-084 — Gestão de cadastros auxiliares                                                        Alta         CFG

### RF-085 — Gestão de contas e carteiras                                                          Alta         CFG

### RF-086 — Desativação em vez de exclusão                                                        Alta         CFG

### RF-087 — Cadastros padrão iniciais                                                             Média        CFG

### RF-088 — Preferências do usuário                                                               Média        CFG

### RF-089 — Transferência entre contas próprias                                                   Média        CFG


### 18.2. Funcionalidades recomendadas para a segunda etapa — 24 RF
 RF           Requisito                                                                             Prioridade   Módulo

### RF-007 — Manter sessão                                                                         Baixa        AUT

### RF-016 — Patrimônio líquido estimado                                                           Média        DSH

### RF-019 — Gráficos complementares do dashboard                                                  Média        DSH

### RF-027 — Reversão de recebimento                                                               Média        REC

### RF-034 — Reversão de pagamento de despesa                                                      Média        DSP

### RF-052 — Estorno de pagamento de fatura                                                        Média        CAR

### RF-055 — Estorno de compra no cartão                                                           Média        CAR

### RF-061 — Evolução mensal e totais da carteira                                                  Média        INV

### RF-062 — Rentabilidade com metodologia explícita                                               Média        INV

### RF-070 — Edição e encerramento de dívida                                                       Média        DIV

### RF-071 — Cadastro de meta financeira                                                           Média        MET

### RF-072 — Atualização do valor acumulado                                                        Média        MET

### RF-073 — Cálculo do progresso da meta                                                          Média        MET

### RF-074 — Status da meta                                                                        Média        MET

### RF-075 — Edição e exclusão de meta                                                             Baixa        MET

### RF-077 — Relatórios analíticos de despesas                                                     Média        REL

### RF-078 — Relatório de cartões e faturas                                                        Média        REL

### RF-079 — Relatório de dívidas e compromissos                                                   Média        REL

### RF-080 — Relatórios de investimentos e de metas                                                Média        REL

### RF-081 — Identificação do relatório                                                            Média        REL

### RF-082 — Exportação de relatórios                                                              Média        REL

### RF-090 — Ajuste de saldo de conta                                                              Baixa        CFG

### RF-091 — Encerramento da conta do usuário                                                      Média        CFG

### RF-092 — Exportação dos dados do usuário                                                       Baixa        CFG


### 18.3. Funcionalidades que dependem de serviços externos ou decisões adicionais
 RF                        Dependência

### RF-007 — Decisão sobre manter sessão e prazos (PA-12).

 RF-010, RF-011            Serviço de envio de e-mail (D-01, PA-15).

### RF-016 — Critérios do patrimônio líquido (PA-08).

 RF-045, RF-054            Políticas de fechamento e de limite excedido (PA-02, PA-03).

 RF-051, RF-052            Política de pagamento de fatura (PA-05).

### RF-062 — Metodologia de rentabilidade (PA-06).

### RF-082 — Formato de exportação (PA-17).

### RF-091 — Política de retenção e revisão jurídica (PA-09).


### 18.4. Fora do escopo inicial
• Integração bancária automática, importação de extratos e Open Finance.
• SMS e notificações externas.
• Multimoeda, contas compartilhadas e perfis administrativos.


### 19. Premissas, restrições, dependências e riscos
### 19.1. Premissas
 ID         Premissa

 P-01       O Valora será usado por pessoas físicas, cada uma com seus próprios dados, em português do Brasil, moeda BRL e formato
            DD/MM/AAAA.

 P-02       Os registros financeiros são informados manualmente pelo usuário; não há integração bancária.

 P-03       O histórico é contínuo e não limitado ao período de novembro de 2026 a dezembro de 2027 da planilha de exemplo.

 P-04       A planilha de referência foi considerada conforme a descrição do prompt; o arquivo em si não foi inspecionado na elaboração deste
            documento.

 P-05       As tecnologias definidas são: front-end em HTML, CSS, JavaScript e React; back-end em Python com Flask; banco de dados
            SQLite integrado.

 P-06       Um serviço de envio de e-mail estará disponível para a recuperação de senha.


### 19.2. Restrições
 ID         Restrição

 C-01       Não haverá integração bancária, importação de extratos, Open Finance, SMS ou notificações externas no escopo inicial.

 C-02       O modelo conceitual de dados é independente de tecnologia; as tecnologias do item P-05 limitam a solução de implementação.

 C-03       Todos os valores monetários utilizam moeda única (BRL); multimoeda está fora do escopo.

 C-04       O documento utiliza ISO/IEC/IEEE 29148 e ISO/IEC 25010 apenas como referências metodológicas, sem alegação de certificação ou
            conformidade formal.


### 19.3. Dependências
 ID         Dependência

 D-01       Serviço de envio de e-mail (recuperação de senha). Externa.

 D-02       Ambiente de hospedagem com HTTPS e certificado válido. Externa.

 D-03       Rotina de backup do banco de dados. Técnica.

 D-04       Textos de termos de uso e política de privacidade validados pelo responsável. Externa.

 D-05       Arquivo Controle_Financeiro_Pessoal.xlsx para confirmação das regras originais. Documental.


### 19.4. Riscos
 ID      Risco                                           Prob.    Impacto      Mitigação

 R-01    Dupla contagem de consumo entre                 Média    Alto         Modelo com parcela única por despesa (RN-033), pagamento sem
         compras, parcelas, faturas e despesas.                                nova despesa (RN-035) e testes de consistência (RNF-004).

 R-02    Erros de arredondamento em parcelas e           Média    Alto         Inteiros em centavos (RN-006), algoritmo de resíduo (RN-026) e
         totais.                                                               testes (RNF-003).

 R-03    Interpretações divergentes de 'saldo' pelo      Alta     Médio        Definições distintas na seção 13 e decisão PA-01.
         responsável do produto.

 R-04    Vazamento de dados financeiros e                Baixa    Alto         RNF-028 a RNF-036 e testes de isolamento.
         pessoais.

 R-05    Degradação de desempenho com                    Média    Médio        Índices por usuário e período, testes de volume (RNF-009).
         crescimento de histórico.

 R-06    Divergência entre regras da planilha original   Média    Médio        Marcação de origem das regras e validação PA-21.
         e regras propostas.

 R-07    Indisponibilidade do envio de e-mails de        Média    Médio        Monitoramento e mensagem ao usuário sobre atraso.
         recuperação.

 R-08    Escopo excessivo para a primeira versão.        Alta     Médio        Delimitação do MVP (seção 18).

 R-09    Perda de dados por falha de infraestrutura.     Baixa    Alto         Backup diário e teste de restauração (RNF-026).

 R-10    Uso do sistema como se fosse integração         Média    Médio        Avisos de dados informados pelo usuário (RF-064).
         bancária, com saldos desatualizados.


### 20. Pontos em aberto
Decisões que precisam de validação do responsável pelo produto. A coluna “Proposta adotada” é a premissa
usada neste documento enquanto a decisão não é tomada; não deve ser entendida como regra original da fonte.

 ID       Tema                      Descrição                           Proposta adotada                            Impacto

### PA-01 — Conceito oficial de       Há saldo disponível, previsto,      Saldo atual = saldo disponível em contas    RN-014 a RN-017, RF-013
          saldo no dashboard        acumulado e patrimonial.            (F-01), sem investimentos; saldo previsto
                                                                        como indicador à parte.

### PA-02 — Compras no dia do         O dia de fechamento pode incluir    Política configurável por cartão; padrão:   RN-029, RF-045
          fechamento                ou não a compra na fatura           fatura seguinte.
                                    corrente.

### PA-03 — Limite utilizado em       O limite pode considerar o total    Total das parcelas não pagas, faturadas     RN-031, F-07
          compras parceladas        comprometido ou apenas o valor      ou futuras.
                                    faturado.

### PA-04 — Alteração de compras      Definir o que pode ser alterado     Alterações afetam apenas parcelas não       RN-034, RF-047, RF-048
          parcialmente pagas        após pagamento de parcelas.         pagas; total não pode ficar abaixo do já
                                                                        pago.

### PA-05 — Pagamentos de fatura      Pagamento parcial, antecipado,      Somente pagamento integral no escopo        RN-060, RF-051
                                    em atraso, com juros e multa.       inicial; encargos fora do escopo.

### PA-06 — Rentabilidade dos         Há métodos simples, ponderados      Método simplificado (F-17), com             RN-042, RF-062
          investimentos             pelo tempo e por valor de cota.     metodologia exibida.

### PA-07 — Transferências entre      Tratar ou não como lançamento       Transferência com par de saída e            RN-020, RF-089
          contas próprias           próprio.                            entrada, fora de receitas e despesas.

### PA-08 — Critérios do patrimônio   Quais ativos e passivos compõem     Fórmula F-14 sem bens físicos e sem         RN-019, RF-016
          líquido                   o indicador.                        obrigações futuras não constituídas.

### PA-09 — Exclusão de conta e       Definir prazo de retenção,          Exclusão dos dados pessoais após            RN-004, RF-091
          retenção de histórico     anonimização e obrigações           solicitação, com revisão jurídica do
                                    legais.                             prazo; dados agregados anonimizados,
                                                                        se adotado.

### PA-10 — Recorrências e            Efeito sobre períodos passados e    Alterações afetam ocorrências futuras       RN-011, RN-023
          lançamentos               sobre ocorrências já geradas.       pendentes; retroativos permitidos, exceto
          retroativos                                                   reabertura de faturas pagas.

### PA-11 — Verificação de e-mail e   O aviso de e-mail já cadastrado     Aceitar a mensagem no cadastro; avaliar     RF-002
          enumeração de contas      revela a existência da conta.       verificação de e-mail por link em
          no cadastro                                                   evolução futura.

### PA-12 — Manter sessão e           Prazos de inatividade e de sessão   30 minutos de inatividade; até 30 dias      RF-007, RF-008
          prazos                    estendida.                          com 'Manter conectado'.

### PA-13 — Perfis administrativos    O prompt não define                 Somente o perfil 'Usuário' no escopo        Seção 9
                                    administrador.                      inicial; suporte operacional sem acesso a
                                                                        dados financeiros.

### PA-14 — Competência da            Pode ser o mês da compra, do        Mês do vencimento da fatura.                RN-059, RF-046
          despesa de cartão         fechamento ou do vencimento da
                                    fatura.

### PA-15 — Provedor de envio de      Serviço não definido.               Definir antes da liberação.                 D-01
          e-mail

### PA-16 — Moeda e                   Somente BRL e pt-BR no escopo       Manter BRL e pt-BR.                         C-03
          internacionalização       inicial.

### PA-17 — Formato de                Definir PDF, CSV ou ambos.          CSV na segunda etapa; PDF opcional.         RF-082
          exportação

### PA-18 — Parâmetros de             Metas dependem de                   Valores propostos nos RNF a validar em      RNF-005 a RNF-010, RNF-023
          desempenho e              infraestrutura.                     teste.
          disponibilidade

### PA-19 — Número máximo de          Limite não consta no prompt.        48 parcelas, configurável.                  RN-025
          parcelas

### PA-20 — Juros e encargos em       Saldo devedor contratual pode       Saldo devedor = parcelas restantes ×        RN-046, F-12
          dívidas e faturas         diferir da multiplicação de         valor da parcela.
                                    parcelas.

### PA-21 — Confirmação das           O arquivo da planilha não foi       Cotejar as regras marcadas como             Seção 12, P-04
          regras originais da       inspecionado.                       'Planilha' com o arquivo e atualizar este
          planilha                                                      documento.


### 21. Critérios gerais de aceitação
### 1. Todos os requisitos de prioridade Alta do MVP implementados e com casos de teste aprovados.
### 2. Cálculos financeiros reproduzem exatamente os exemplos numéricos da seção 13, com diferença de R$ 0,00.
### 3. Uma compra parcelada cadastrada uma única vez gera suas parcelas nas competências corretas e aparece
nas despesas correspondentes, sem duplicar valor quando a fatura é paga (FL-07 e FL-08).
### 4. Dashboard, listagens e relatórios apresentam os mesmos valores para o mesmo período e filtro.
### 5. Usuários distintos não acessam dados uns dos outros em nenhum teste de segurança.
### 6. Operações financeiras compostas são atômicas: nenhuma falha deixa registros parciais.
### 7. Os requisitos não funcionais de prioridade Alta atendem às métricas definidas.
### 8. Nenhuma integração bancária, importação de extratos, SMS ou notificação externa foi implementada sem
aprovação.
### 9. Pontos em aberto com impacto no MVP foram decididos e registrados antes do desenvolvimento das
respectivas funcionalidades.
### 10. A matriz de rastreabilidade está atualizada e cada requisito Alto possui ao menos um caso de teste
referenciado.


                                                      — Fim do documento —


MANUTENCAO - RETIFICACAO DO ERS
Data: 24/11/2026


RF de navegacao por periodo - Dashboard e modulos periodicos

O usuario deve poder alterar o periodo mensal pelos botoes
de periodo anterior e proximo periodo.

O rotulo exibido como mes e ano deve ser clicavel e abrir um
seletor para escolher diretamente o mes e o ano.

Ao confirmar o periodo, indicadores, tabelas, graficos e
dados exibidos devem ser atualizados para o mes selecionado.

Ao sair de um intervalo personalizado, a navegacao mensal
deve retornar automaticamente ao modo mensal.

Criterio de aceitacao

### 1. A partir de dezembro/2026, o usuario navega para outro mes
 pela seta anterior ou posterior.
### 2. O usuario tambem navega clicando no rotulo mes/ano.
### 3. O mes exibido e os dados filtrados mudam em conjunto.
### 4. Nenhum recarregamento ou reinicio da pagina e necessario.

Motivo da manutencao

Correcao da navegacao mensal no mockup para eliminar a
ambiguidade ao tentar alterar o periodo pela data exibida.
