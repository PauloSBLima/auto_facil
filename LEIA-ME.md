# 🚗 AUTO FÁCIL (V 1.2) — Agente de IA para Agendamento de Serviços em Oficinas Automotivas
## Atendimento Inteligente com LLM Local (Ollama) e Interface CustomTkinter
<br>
Bem-vindo(a) ao repositório do **AUTO FÁCIL**, um agente de atendimento e agendamento inteligente voltado para oficinas automotivas, desenvolvido em Python com integração a modelos locais via **Ollama** (`qwen2.5:1.5b`), calendário de feriados nacionais e estaduais (`holidays`), suporte multi-unidade/UF, controle de acesso por **senha master** <font color="orange">(a senha utilizada foi "soeusei")</font color> e interface gráfica em **CustomTkinter**.<br>
Este espaço centraliza os módulos principais da aplicação, as regras de negócio de agendamento e cancelamento, a persistência segmentada por unidade e a interface desktop de atendimento.<br>
<hr>

## 🚗 1. AUTO FÁCIL — Sistema Inteligente de Atendimento e Agendamento para Oficina Automotiva

O atendimento em oficinas mecânicas e centros automotivos exige agilidade na consulta de horários, transparência na tabela de serviços, rigor no calendário de funcionamento, proteção dos dados agendados e clareza ao lidar com perfis distintos — como clientes agendando serviços ou fornecedores agendando visitas presenciais.
O **AUTO FÁCIL** foi desenvolvido como um assistente conversacional com execução de ferramentas (*tool calling*) em Python e interface gráfica desktop em **CustomTkinter**. O sistema orienta o fluxo de atendimento passo a passo (data, horário e serviço/fornecedor), valida horários livres conforme o dia da semana, feriados da UF e agendamentos já gravados, aplica regras de confirmação interativa com validação de placa de veículo (padrão antigo e Mercosul), protege a visualização das agendas de clientes e fornecedores por **senha master** na sessão e registra os atendimentos e agendas por unidade.

## 💰 2. Aplicabilidade Comercial e ROI

No dia a dia de uma oficina automotiva, gargalos na recepção, dúvidas sobre disponibilidade em fins de semana ou feriados e falhas no registro ou exposição indevida de ordens de agendamento impactam diretamente a experiência do cliente, a privacidade dos dados e a organização da equipe técnica.

O `investimento operacional` em um assistente como o **AUTO FÁCIL** se justifica principalmente por quatro grandes frentes de valor:

**1. Agendamento Organizado e Respeito à Capacidade Operacional**
- `O Problema:` Agendar serviços em dias sem expediente (fins de semana ou feriados locais), em horários já ocupados ou fora da grade da oficina gera conflitos na agenda, retrabalho da recepção e espera desnecessária do cliente.

- `A Solução Comercial:` O sistema consulta automaticamente a grade oficial (`08:00` às `17:00`, com encerramento às `18:00`), verifica feriados oficiais por estado (`SC`, `SP`, `RJ`, `MG`, `PR`, `RS`, ou modo `BR`), desconta horários já reservados no arquivo da unidade e sugere o próximo dia útil quando não há expediente.

**2. Padronização de Preços, Tempos e Avaliação Presencial**
- `O Problema:` Serviços fora da tabela padrão ou demandas complexas exigem triagem adequada para não gerar promessas incorretas de preço ou duração antes da inspeção do veículo.

- `A Solução Comercial:` O agente consulta a tabela única de serviços da rede (`TABELA_PRECOS`) com valores e tempos médios estimados e, quando o cliente solicita um serviço não catalogado, orienta a avaliação presencial e oferece o agendamento como **`Serviço a ser avaliado presencialmente`**.

**3. Segregação entre Clientes e Fornecedores por Unidade e Privacidade da Agenda**
- `O Problema:` Misturar visitas comerciais de fornecedores com a agenda de serviços de clientes — ou deixar os registros de placas, serviços e fornecedores expostos sem controle na tela — cria ruído operacional e compromete a privacidade dos dados.

- `A Solução Comercial:` O sistema separa os perfis **Cliente** e **Fornecedor** (gravando visitas de fornecedores em `Fornecedores_<UF>.txt` com nome da empresa/fornecedor, data e horário, e serviços de clientes em `agendamentos_<UF>.txt` com serviço, data, horário e placa), bloqueia a visualização das listas laterais de agendamentos por **senha master** (liberada por sessão) e atualiza endereço físico, WhatsApp e feriados ao trocar a UF.

**4. Controle de Tentativas e Rastreabilidade de Conversas**
- `O Problema:` Conversas improdutivas ou sucessivas tentativas inválidas podem consumir tempo de atendimento sem conclusão.

- `A Solução Comercial:` O fluxo monitora o contador de tentativas (limite de `3` tentativas, com indicador visual colorido na interface gráfica) e registra o histórico das interações em `conversa.txt` para auditoria e acompanhamento.

> **Por que o investimento se paga (ROI)❓**
>
> O retorno sobre o investimento (ROI) nesse tipo de solução vem:
> * da redução de conflitos e falhas de agendamento na grade da oficina,
> * da padronização e privacidade no atendimento e visualização de agendas de clientes e fornecedores entre unidades,
> * da triagem clara de serviços catalogados e avaliações presenciais e
> * do registro estruturado de agendas e conversas.

## 🎯 3. Objetivos

- **Do Repositório:** Fornecer uma aplicação desktop em Python com agente de IA local para atendimento, agendamento e cancelamento em oficinas automotivas, separando a interface gráfica (`auto_facil.py`) das regras de negócio, segurança, ferramentas e persistência (`funcoes_af.py`).

- **Dos Módulos:** O fluxo é dividido em componentes integrados:
   - 1º) **Motor de Regras, Segurança, Calendário e Ferramentas (`funcoes_af.py`)**: Normalização de datas e horários, verificação de dias úteis e feriados via `holidays`, consulta à tabela de preços/tempos, validação de placas, validação criptográfica da **senha master** (`PBKDF2-HMAC-SHA256`), controle de limite de tentativas, confirmação/cancelamento e ferramentas para o modelo (`verificar_horarios_disponiveis`, `consultar_orcamento` e `preparar_cancelamento`).
   - 2º) **Persistência Regional e Logs**: Gravação e leitura de agendas por estado (`agendamentos_SC.txt`, `agendamentos_MG.txt`, etc., com fallback para `agendamentos.txt`), visitas de fornecedores (`Fornecedores_SC.txt`, `Fornecedores_MG.txt`, etc.) e histórico de atendimentos (`conversa.txt`).
   - 3º) **Interface Gráfica Desktop (`auto_facil.py`)**: Janela em `CustomTkinter` com chat colorido, seletor de perfil (`Cliente` / `Fornecedor`), seletor de unidade/UF (`SC`, `SP`, `RJ`, `MG`, `PR`, `RS`, `BR`), abas laterais de **Orçamentos** e **Agendamentos** (bloqueada por senha master), painel exclusivo de visitas para fornecedores (também protegido por senha master) e modais de confirmação, entrada de senha/placa/fornecedor e escolha de agendamento para cancelamento.

## 👁‍🗨 4. Visão Geral dos Dados e Regras de Domínio (Data & Domain Overview)

Origem dos Dados (Input): Interações textuais no chat, tabela de serviços da oficina, calendário oficial de feriados e arquivos texto locais por unidade.

- **Fontes e Persistência Local:**
   * **Tabela de Serviços (`TABELA_PRECOS`):** 50 serviços automotivos catalogados (ex.: `alinhamento`, `balanceamento`, `freios`, `pastilha de freio`, `troca de óleo`, `revisão`, `embreagem`, `injeção eletrônica`, entre outros) com `preco` (`R$`) e `tempo` médio estimado.
   * **Agendas de Clientes:** Arquivos no padrão `agendamentos_<UF>.txt` (ex.: `agendamentos_SC.txt`, `agendamentos_MG.txt`), com fallback para `agendamentos.txt` quando o arquivo da UF ainda não existe e não há registros nela. A visualização na interface exige desbloqueio via **senha master**.
   * **Visitas de Fornecedores:** Arquivos no padrão `Fornecedores_<UF>.txt` (ex.: `Fornecedores_SC.txt`, `Fornecedores_MG.txt`). A visualização na interface também exige desbloqueio via **senha master**.
   * **Log de Conversas:** `conversa.txt` com registro cronológico de entradas e respostas.

Identificação e Escopo das Unidades e Regras Operacionais:

- **Unidades Cadastradas (`ENDERECOS_OFICINA`):**
   * `SC` — Unidade Santa Catarina — Florianópolis (`Av. Beira-Mar Norte, 1450 — Centro, Florianópolis - SC, CEP 88015-200` | WhatsApp: `(48) 99123-8888`)
   * `SP` — Unidade São Paulo — Capital (`Av. Cruzeiro do Sul, 2280 — Santana, São Paulo - SP, CEP 02030-100` | WhatsApp: `(11) 99234-8888`)
   * `RJ` — Unidade Rio de Janeiro — Capital (`Rua Barão de São Félix, 185 — Saúde, Rio de Janeiro - RJ, CEP 20085-040` | WhatsApp: `(21) 99345-8888`)
   * `MG` — Unidade Minas Gerais — Belo Horizonte (`Av. Antônio Carlos, 4120 — São Luiz, Belo Horizonte - MG, CEP 31270-010` | WhatsApp: `(31) 99456-8888`)
   * `PR` — Unidade Paraná — Curitiba (`Av. Presidente Kennedy, 1950 — Água Verde, Curitiba - PR, CEP 80610-010` | WhatsApp: `(41) 99567-8888`)
   * `RS` — Unidade Rio Grande do Sul — Porto Alegre (`Av. Sertório, 3890 — Jardim Lindóia, Porto Alegre - RS, CEP 91050-001` | WhatsApp: `(51) 99678-8888`)
   * `BR` — Modo nacional sem subdivisão estadual específica para feriados (`estado=None`).

- **Grade de Horários, Validações e Controle de Acesso:**
   * **Horários oficiais:** `08:00`, `09:00`, `10:00`, `11:00`, `12:00`, `13:00`, `14:00`, `15:00`, `16:00`, `17:00` (encerramento do expediente às `18:00`).
   * **Dias de funcionamento:** Segunda a sexta-feira em dias úteis conforme `holidays.country_holidays("BR", subdiv=uf)`.
   * **Placas aceitas:** Padrão antigo (`XXX-nnnn`) ou Mercosul (`XXX-nXnn`), normalizadas automaticamente (ex.: `ABC1234` ou `ABC1D23`).
   * **Proteção de Visualização (Senha Master):** Por segurança e privacidade, a listagem de agendamentos de clientes e de visitas de fornecedores permanece bloqueada na interface gráfica até que o operador informe a **senha master** válida (verificada por hash criptográfico `PBKDF2-HMAC-SHA256` em `verificar_senha_master`), liberando o acesso durante a sessão ativa.

## ✅ 5. A Escolha do Modelo e Arquitetura do Agente

Elencamos os principais motivos para a adoção do modelo **`qwen2.5:1.5b` via Ollama** aliado à validação determinística em Python:

- **Execução Local e Privacidade:** Rodar o modelo via **Ollama** permite operação local sem dependência de APIs externas pagas para o motor de linguagem, mantendo o controle sobre o ambiente e os arquivos locais de agenda e conversas.
- **Leveza e Resposta Ágil (`qwen2.5:1.5b`):** A variante de `1.5b` parâmetros oferece baixo consumo de recursos e resposta rápida em interações de recepção e consulta, adequada para fluxos conversacionais curtos e objetivos.
- **Camada Determinística e Segurança em Python sobre a LLM:** Para evitar alucinações em datas, dias da semana, feriados, disponibilidade de vagas, preços, placas e confirmações — além de proteger os registros armazenados contra visualização não autorizada via **senha master** (`PBKDF2-HMAC-SHA256`) —, o Python executa as ferramentas e aplica regras de segurança/fallback antes de concluir agendamentos, cancelamentos ou exibir agendas.
- **Desacoplamento da UI via Callbacks (`callbacks_ui`):** `processar_turno_agente` opera tanto em modo texto/terminal quanto acoplado à interface `CustomTkinter` por meio de callbacks (`pedir_confirmacao`, `pedir_placa`, `escolher_agendamento`, `notificar_erro` e `notificar_mensagem`), permitindo exibir orientações no chat antes do popup e confirmar na tela imediatamente após a confirmação do usuário.

## 🔄 6. Fases Técnicas Aplicadas (Iterações e Funcionalidades)

- **Fase 1: Núcleo de Agendamento, Calendário e Persistência (`funcoes_af.py`):**
   Implementação da tabela de serviços, extração de datas e horários em linguagem natural, verificação de feriados e próximo dia útil, leitura/escrita de agendas por UF, validação de placas e rotinas de confirmação e cancelamento.

- **Fase 2: Orquestração com LLM, Perfis e Controle de Tentativas:**
   Integração com `ollama.chat` e `TOOLS_AUTO_FACIL`, suporte aos perfis **Cliente** e **Fornecedor**, tratamento de serviços fora da tabela (`Serviço a ser avaliado presencialmente`) e incremento do contador de tentativas em cenários sem horários disponíveis ou inválidos até o limite de `3` tentativas.

- **Fase 3: Interface Gráfica Desktop em CustomTkinter e Controle de Acesso (`auto_facil.py` / `funcoes_af.py`):**
   Construção da interface `AppAutoFacil` (`V 1.2`) com barra superior de status e tentativa colorida, alternância de perfil e UF, chat com tags de cor, painel lateral de Orçamentos/Agendamentos (e painel de Fornecedores), diálogos modais executados em thread segura via fila (`_fila_ui`) e bloqueio da visualização das agendas de clientes e fornecedores por **senha master** (validada com `PBKDF2-HMAC-SHA256` por sessão).

## 🛠️ 7. Tecnologias e Ferramentas Utilizadas

- **Linguagem:** Python 3.10+
- **Interface Gráfica:** CustomTkinter (`customtkinter`)
- **IA Local / LLM:** Ollama (`ollama`) com modelo `qwen2.5:1.5b`
- **Calendário de Feriados:** `holidays` (feriados nacionais e estaduais do Brasil)
- **Bibliotecas Padrão Utilizadas:** `datetime`, `hashlib`, `hmac`, `json`, `os`, `re`, `unicodedata`, `queue`, `threading`
- **Ambiente de Desenvolvimento:** Visual Studio Code (VS Code) / Terminal
- **Controle de Versão:** Git e GitHub

## 🧱 8. Estrutura do Projeto

```text
└── auto-facil/
    ├── prints de testes          # Diretório contendo imagens de testes de execução  
    ├── auto_facil.py             # Interface gráfica desktop em CustomTkinter (AppAutoFacil - V 1.2)
    ├── funcoes_af.py             # Constantes, tabela de preços, senha master, calendário, ferramentas LLM e fluxos
    ├── agendamentos_<UF>.txt     # Agendas de clientes por estado (gerados/atualizados em execução, 
    ├── Fornecedores_<UF>.txt     # Registro de visitas de fornecedores por estado 
    ├── agendamentos.txt          # Arquivo legado/fallback de agendamentos (quando aplicável)
    ├── conversa.txt              # Histórico de atendimentos e respostas registradas
    ├── requirements.txt          # Arquivo das bibliotecas necessárias ao projeto    
    ├── Fluxo Auto Facil.jpeg     # Fluxo do Agente de Atendimento de IA            
    └── LEIA-ME.md/README.md      # Documentação do projeto
```

Os arquivos de agenda (`agendamentos_*.txt`, `Fornecedores_*.txt`) e o log `conversa.txt` são criados ou atualizados conforme o uso da aplicação. A execução principal ocorre via `auto_facil.py`.

## 🔶 9. Visão Didática Passo a Passo

<img src="Fluxo Auto Facil.jpeg" alt="Fluxo do Auto Fácil" width="756">

**Resumo do Fluxo na Arquitetura**

`1. Mensagem` (auto_facil.py): O usuário escolhe a UF e o perfil (Cliente ou Fornecedor) e envia a solicitação pelo chat da interface CustomTkinter; quando há intenção explícita de cancelamento ou placa pendente, o fluxo pode seguir direto ao cancelamento sem depender da LLM.

`2. LLM` (Ollama · qwen2.5:1.5b): Nos fluxos mediados pelo modelo, interpreta a intenção da mensagem com base nas instruções da unidade ativa e seleciona a ferramenta adequada.

`3. Ferramenta` (funcoes_af.py): Executa verificar_horarios_disponiveis, consultar_orcamento ou preparar_cancelamento (ou inicia diretamente a rotina de cancelamento quando acionada por palavra-chave/placa pendente).

`4. Validação`: Aplica as regras determinísticas em Python — verifica fins de semana e feriados estaduais/nacionais (holidays), grade oficial (08:00–17:00), serviços catalogados ou avaliação presencial, e incrementa o contador de tentativas (até o limite de 3).

`5. Confirmação`: Abre os diálogos modais (Sim/Não) e valida a placa do veículo (padrão antigo ou Mercosul) ou o Nome da Empresa/Fornecedor.

`6. Salvar`: Grava o novo registro no arquivo da unidade (agendamentos_UF.txt ou Fornecedores_UF.txt) — ou remove o registro cancelado de agendamentos_UF.txt —, registra o histórico em conversa.txt e atualiza a lista lateral na interface (exibida após desbloqueio com senha master).

## ⚠️ 10. Limitações Conhecidas e Escopo do Agente

Destacamos as 3 que consideramos as maiores limitações da nossa solução:

- 1º) Capacidade de Atendimento por Horário (1 vaga por slot e sem bloqueio por duração):
   O sistema valida a disponibilidade considerando um único agendamento/visita por horário da grade (08:00 às 17:00), sem gerenciar múltiplos boxes/elevadores simultâneos e sem bloquear automaticamente os horários seguintes quando um serviço possui duração estimada superior a 1 hora (ex.: embreagem — 4h ou junta do cabeçote — 6h).

- 2º) Interpretação de Linguagem Natural em Frases Ambíguas ou Compostas (qwen2.5:1.5b):
   Por utilizar um modelo local leve (1.5B parâmetros) combinado com extração por regras/expressões regulares, entradas muito longas, com múltiplos pedidos na mesma frase, erros severos de digitação ou datas relativas complexas (ex.: "na segunda semana do mês que vem" ou "depois do feriado") podem não ser interpretadas corretamente de primeira, exigindo que o usuário reformule de forma mais direta.

- 3º) Persistência Local em Arquivos Texto (.txt) sem Controle de Concorrência:
   Os agendamentos (agendamentos_<UF>.txt), visitas (Fornecedores_<UF>.txt) e logs (conversa.txt) são gravados localmente em arquivos de texto simples, sem banco de dados relacional, perfis multiusuário com permissões granulares (além da senha master única de visualização) ou bloqueio contra acesso simultâneo por múltiplos terminais na mesma rede — além de o agente não realizar diagnósticos mecânicos remotos, emissão de notas fiscais ou pagamentos online.

## ▶ 11. Passo a Passo (Instalação e Execução)

- Pré-requisitos e Instalação de Dependências:
   Certifique-se de ter o **Ollama** instalado e em execução na máquina, com o modelo configurado em `MODELO_IA` (`qwen2.5:1.5b`) baixado:

```bash
ollama pull qwen2.5:1.5b
```

Instale as bibliotecas Python necessárias no ambiente:

```bash
pip install customtkinter ollama holidays
```

- Passos de Execução da Aplicação (`CustomTkinter`):
   1. Inicie o serviço do Ollama (caso ainda não esteja rodando em segundo plano).
   2. Execute o módulo principal da interface gráfica a partir da raiz do projeto:

```bash
python auto_facil.py
```

- Fluxo Típico de Uso na Interface:

  1. **Selecione a UF e o Perfil:** Na barra superior, escolha o estado (`SC`, `SP`, `RJ`, `MG`, `PR`, `RS` ou `BR`) para definir unidade, WhatsApp, feriados e arquivos de agenda, e alterne entre **Cliente** e **Fornecedor** conforme o atendimento.

  2. **Consulte Data e Horário:** Digite a data desejada (ex.: `hoje`, `amanhã`, `quinta-feira`, `23/11/2026`) e o horário da grade (`08:00` a `17:00`). Se não houver expediente ou horários livres, o sistema informa e oferece verificar o próximo dia útil.

  3. **Informe o Serviço ou Fornecedor:** Para **Cliente**, informe um serviço da tabela (ex.: `freios`, `troca de óleo`) ou um serviço fora da tabela para avaliação presencial; confirme no popup e informe a placa do veículo. Para **Fornecedor**, informe o horário, o `Nome da Empresa/Nome do Fornecedor` e confirme a visita presencial.

  4. **Cancele um Serviço Agendado:** No perfil **Cliente**, solicite o cancelamento pelo chat (ex.: `cancelar`, `cancelamento`, `desmarcar`), informe a placa do veículo, selecione o serviço (caso haja mais de um registro para a mesma placa) e confirme a exclusão no popup.
  
  5. **Acompanhe e Encerre:** Consulte valores na aba **Orçamentos**, clique em **🔒 Desbloquear Agendamentos** e informe a **senha master** para visualizar os registros na aba **Agendamentos** (ou no painel de fornecedores) durante a sessão, e digite `sair` para encerrar o atendimento.

- Exemplo de Saída / Interação no Chat:

```text
[🚗 AUTO FÁCIL] Atendente pronto! Digite sua solicitação ou 'sair' para encerrar.

Cliente: Quero agendar para amanha
Assistente: Não há horários disponíveis para 2026-11-22 (domingo). O próximo dia útil é 2026-11-23 (segunda-feira). Deseja verificar a disponibilidade para essa data?

Cliente: sim
Assistente: Para 2026-11-23 (segunda-feira), os horários livres são: 08:00, 09:00, 10:00, 11:00, 12:00, 13:00, 14:00, 15:00, 16:00, 17:00hs. Qual horário você prefere?

Cliente: 11hs
Assistente: Horário 11:00 disponível para 2026-11-23 (segunda-feira)! Qual serviço você gostaria de realizar?
```

## 💡 12. Contribuição

Contribuições, melhorias de código, ajustes de regras de negócio ou sugestões de novas funcionalidades são sempre bem-vindas!
Sinta-se à vontade para abrir uma "<i>issue</i>" ou enviar um "<i>pull request</i>".

## 📜 13. Licença

Este projeto é distribuído sob a licença MIT. Sinta-se livre para utilizá-lo em pesquisas, projetos acadêmicos ou soluções comerciais voltadas ao setor automotivo.

## 👨‍🏫 Desenvolvido por

Paulo Sérgio Barreiros Lima  
Bacharel em Ciências da Computação / Aperfeiçoamento em ML e Visão Computacional  
✉ paulosergiobarreiroslima@gmail.com  
👔 www.linkedin.com/in/paulosergiobarreiroslima  