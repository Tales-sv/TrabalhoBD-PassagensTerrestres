# Especificação Funcional e Técnica — Sistema Web (Streamlit)
**Projeto:** BD de Vendas de Passagens Terrestres  
**Disciplinas:** Banco de Dados I e Laboratório de Banco de Dados I (CEFET-MG — 5º Período / 2º Sem. 2026)  
**Integrantes:** Tales Campos, Iury Symon, Gabriel Macedo  
**Stack:** Python + Streamlit + Supabase (PostgreSQL)

---

## 1. Requisitos Mínimos Obrigatórios do Trabalho Prático

De acordo com a especificação oficial da disciplina (Etapas 3, 4 e 5), o sistema e sua documentação devem cumprir rigorosamente os seguintes critérios para avaliação:

1. **Banco de Dados Relacional e Regras de Negócio (Etapa 3):**
   * Mínimo de **10 regras de negócio** implementadas (o projeto contempla **15 regras: `RN01` a `RN15`**).
   * Implementação estrutural via DDL (`PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `CHECK`, `NOT NULL`, `ON DELETE CASCADE`) e **no mínimo 5 gatilhos (`TRIGGER`)** (o projeto implementa **6 gatilhos**).
   * Apresentação de todos os comandos SQL utilizados e suas respectivas saídas no PDF final.
2. **Povoamento Inicial (Etapa 4):**
   * Mínimo de **5 registros inseridos em cada uma das 9 tabelas** (`empresa`, `veiculo`, `assento`, `terminal`, `catalogo`, `viagem`, `pessoa`, `compra`, `passagem`).
3. **Sistema de Informação Web — CRUD Completo (Etapa 5a):**
   * **Inclusão (`INSERT`)**, **Alteração (`UPDATE`)**, **Consulta (`SELECT`)** e **Remoção (`DELETE` ou cancelamento lógico conforme `RN15`)** funcionando para **todas as 9 tabelas** do banco de dados.
4. **Relatórios Analíticos SQL (Etapa 5b):**
   * Exibição na interface Web (e documentada com SQL + resultados no PDF) de **5 consultas obrigatórias**:
     1. **Junção Interna (`INNER JOIN`)** envolvendo no mínimo duas tabelas.
     2. **Junção Externa (`LEFT JOIN` / `RIGHT JOIN`)** envolvendo no mínimo duas tabelas.
     3. **Sentença de Grupo (`GROUP BY`)** combinada com junções.
     4. **Sentença com Cláusula `HAVING`** filtrando os resultados agrupados.
     5. **Sentença com Subconsulta (`SUBQUERY`)** construída sobre as consultas/visões anteriores.
5. **Entregáveis Finais:**
   * Documento único em **PDF** contendo todas as etapas (Universo de Discurso, DER no DIA, MDR/DDL/Triggers, Povoamento, Prints do Sistema Web e Relatórios SQL).
   * **Vídeo de demonstração de 5 a 10 minutos** publicado em plataforma on-line (ex.: YouTube), mostrando o funcionamento do sistema Web, os CRUDs, os relatórios e o disparo das regras de negócio, com o link inserido no PDF.

---

## 2. Como Deve Funcionar um Aplicativo de Compra de Passagens Terrestres

Do ponto de vista do usuário final e da operação rodoviária, o aplicativo deve reproduzir o fluxo real de uma plataforma de bilhetagem eletrônica (como ClickBus ou Buser), dividido em três pilares:

### 2.1. Visão do Operador / Administrador (Backoffice)
* **Gestão de Viações e Frota:** Cadastra as empresas de ônibus (`EMPRESA`) e vincula cada veículo (`VEICULO`) à sua respectiva viação. Em seguida, mapeia a configuração interna de poltronas (`ASSENTO`) de cada ônibus (número e classe: `convencional`, `executivo` ou `leito`). A capacidade total do ônibus nunca é digitada manualmente — o sistema calcula automaticamente pela quantidade de poltronas cadastradas (`RN04`).
* **Malha Rodoviária e Grade de Horários:** Cadastra os terminais rodoviários (`TERMINAL`) e define os trechos válidos entre origem e destino no catálogo (`CATALOGO`), bloqueando trechos circulares ou duplicados (`RN05`). A partir do catálogo, publica as viagens datadas (`VIAGEM`), escolhendo o veículo, horários de partida/chegada e tarifa base. O sistema impede que o mesmo ônibus seja escalado em duas viagens com horários sobrepostos (`RN09`).

### 2.2. Visão do Cliente / Passageiro (Fluxo de Compra)
1. **Busca de Viagens:** O cliente filtra as viagens disponíveis por **terminal de origem**, **terminal de destino** e **data**, visualizando apenas viagens com situação `programada` e horário futuro (`RN15`), além da quantidade de assentos ainda livres.
2. **Seleção de Poltronas (Mapa de Assentos):** Ao escolher uma viagem, o sistema exibe as poltronas cadastradas para o ônibus escalado (`RN13`), diferenciando visualmente quais estão **livres** e quais já estão **ocupadas** por bilhetes ativos (`RN14`). Assentos de bilhetes previamente cancelados voltam a aparecer como livres imediatamente.
3. **Identificação do Comprador e dos Passageiros:**
   * O usuário seleciona ou cadastra rapidamente os dados da `PESSOA` (CPF, nome, data de nascimento, e-mail e telefone — `RN10`).
   * **Compra para Terceiros (`RN12`):** Um único comprador pode adquirir múltiplos bilhetes no mesmo carrinho (ex.: para si mesmo e para familiares), informando o CPF do passageiro titular de cada poltrona. Um mesmo CPF não pode ocupar duas poltronas ativas na mesma viagem (`RN14`).
4. **Pagamento e Emissão Atômica (`RN11`):**
   * O usuário escolhe a forma de pagamento (`pix`, `cartao_credito`, `cartao_debito`, `dinheiro` ou `boleto`) e confere o valor total somado automaticamente a partir dos bilhetes no carrinho.
   * Ao confirmar, a função transacional `realizar_compra` grava simultaneamente o cabeçalho da `COMPRA` e todas as `PASSAGENS` associadas, garantindo que nenhuma compra exista sem bilhetes.

### 2.3. Pós-Venda e Auditoria Operacional
* **Consulta e Utilização de Bilhetes:** O passageiro ou operador consulta os bilhetes emitidos pelo número da compra ou CPF, podendo atualizar o status da passagem para `utilizada` no momento do embarque ou para `cancelada` em caso de desistência.
* **Trilha de Auditoria (`RN15`):** Viagens e passagens canceladas **nunca** são apagadas do banco (`DELETE` bloqueado por gatilho). Elas permanecem registradas para conferência financeira, enquanto a poltrona cancelada é liberada para nova venda.

---

## 3. Arquitetura de Páginas e Funcionalidades no Streamlit

Para atender simultaneamente ao fluxo de negócio e à exigência acadêmica de CRUD completo nas 9 tabelas, o projeto Streamlit deve ser organizado em **5 módulos (páginas)**:

```text
passagens-terrestres-web/
├── .streamlit/secrets.toml          # Credenciais (SUPABASE_URL e SUPABASE_PUBLISHABLE_KEY)
├── db.py                            # Conexão singleton com Supabase
├── app.py                           # 1. Dashboard Inicial (Visão Geral e Métricas)
└── pages/
    ├── 1_Comprar_Passagem.py        # 2. Fluxo Completo de Venda (Carrinho + Mapa de Assentos + RPC)
    ├── 2_Gerenciar_Compras.py       # 3. Consulta, Cancelamento e Edição de Compras e Passagens
    ├── 3_Cadastros_CRUD.py          # 4. CRUD Completo das 9 Tabelas (Etapa 5a)
    └── 4_Relatorios_SQL.py          # 5. Os 5 Relatórios Analíticos Obrigatórios (Etapa 5b)
```

---

### Página 1: Dashboard Inicial (`app.py`)
* **Indicadores (KPIs no topo):**
  * Total de viagens `programadas`.
  * Frota total cadastrada e soma de poltronas disponíveis.
  * Total de compras realizadas e **Faturamento Total (R$)** (lido da view `vw_compra`).
* **Painel de Próximas Partidas:** Tabela interativa exibindo código do trecho, origem $\rightarrow$ destino, data/hora de partida, veículo alocado, tarifa base e contagem de assentos livres vs. ocupados.

---

### Página 2: Comprar Passagem — Fluxo do Cliente (`pages/1_Comprar_Passagem.py`)
Implementa a experiência completa de venda em etapas guiadas (usando `st.session_state` para o carrinho):

1. **Filtro de Busca:** Selectboxes de *Origem* e *Destino* (carregados de `terminal` / `catalogo`) e filtro opcional de data.
2. **Seleção da Viagem e Mapa Visual de Assentos:**
   * Exibe os assentos do ônibus da viagem selecionada em formato de grade (ex.: colunas de 4 poltronas), indicando número, classe (`leito`, `executivo`, `convencional`) e status (`Livre` em verde / `Ocupado` em vermelho, consultando `passagem` com `status <> 'cancelada'`).
3. **Carrinho de Bilhetes (Suporte a Múltiplos Passageiros):**
   * Permite adicionar 1 ou mais poltronas ao carrinho na mesma transação (`RN11`), associando cada assento a um CPF de `PESSOA` (com opção de cadastro rápido de nova pessoa via `st.expander` caso o passageiro ainda não exista no banco) e permitindo ajuste do valor pago (ex.: meia-entrada/desconto, validando `RN12`).
4. **Checkout Transacional:**
   * Exibe o resumo do carrinho com o `valor_total` somado em tempo real.
   * Selectbox do *Comprador (Pagador)* e da *Forma de Pagamento*.
   * Botão **"Confirmar Compra"**, que invoca `supabase.rpc("realizar_compra", ...)` e exibe o comprovante com o número da compra e dos bilhetes gerados, ou exibe o erro amigável caso algum gatilho (`RN13`, `RN14`, `RN15`) seja disparado.

---

### Página 3: Gerenciar Compras e Bilhetes (`pages/2_Gerenciar_Compras.py`)
Focada na operação de pós-venda, alteração de status e validação de auditoria:

* **Listagem de Compras (`vw_compra`):** Exibe número da compra, comprador, data/hora, forma de pagamento, quantidade de bilhetes e `valor_total` derivado.
* **Detalhamento e Ações sobre Passagens (`PASSAGEM`):**
  * Filtrar bilhetes por número da compra, CPF do passageiro ou viagem.
  * **Alterar Status (`UPDATE`):** Botões/seletor para marcar passagem como `utilizada` (embarque) ou `cancelada` (desistência — liberando imediatamente o assento para nova venda conforme `RN14` e `RN15`).
  * **Alterar Assento ou Valor (`UPDATE`):** Permite troca de poltrona dentro da mesma viagem (disparando validação automática do gatilho `RN13` e `RN14`).
  * **Teste de Auditoria (`DELETE`):** Botão para tentar excluir fisicamente uma passagem ou viagem, demonstrando no vídeo o bloqueio pelo gatilho `RN15` quando o registro possui `status = 'cancelada'`.

---

### Página 4: Cadastros Gerais — CRUD Completo (`pages/3_Cadastros_CRUD.py`)
Garante o cumprimento estrito do item **5.a** do enunciado (*Inclusão, Remoção e Alteração de dados em todas as tabelas*), organizado em abas (`st.tabs`):

| Aba | Tabela(s) | Operações Obrigatórias na Interface | Regras Validadas na Tela |
| :--- | :--- | :--- | :--- |
| **1. Empresas** | `empresa` | Listar, Incluir (`CNPJ`, `nome`), Editar `nome`, Excluir (bloqueia se houver veículos vinculados). | `RN01` |
| **2. Frota e Assentos** | `veiculo` + `assento` | Listar veículos via `vw_veiculo` (mostrando `capacidade` calculada), Incluir/Editar/Excluir veículo (demonstrando `ON DELETE CASCADE` nos assentos); Incluir/Editar/Excluir assentos por veículo e classe. | `RN02`, `RN03`, `RN04` |
| **3. Terminais e Catálogo** | `terminal` + `catalogo` | CRUD completo de terminais (`sigla`, `nome`, `endereco`) e CRUD de trechos do catálogo (`codigo`, `sigla_origem`, `sigla_destino`). | `RN05` |
| **4. Viagens** | `viagem` | Listar viagens, Agendar nova viagem (`codigo_catalogo`, `num_viagem`, `placa_veiculo`, `partida`, `chegada`, `preco_base`), Alterar horários/veículo/status (`programada`, `cancelada`, `realizada`) e Excluir (bloqueado se `cancelada`). | `RN06`, `RN07`, `RN08`, `RN09`, `RN15` |
| **5. Pessoas** | `pessoa` | CRUD completo de pessoas (`cpf`, `nome`, `data_nasc`, `email`, `telefone`), atendendo compradores e passageiros. | `RN10` |
| **6. Compras e Passagens** | `compra` + `passagem` | CRUD administrativo (alteração de forma de pagamento/comprador em `compra`; inclusão/alteração/remoção em `passagem` respeitando `RN11` a `RN15`). | `RN11`, `RN12`, `RN13`, `RN14`, `RN15` |

> **Dica para gravação do vídeo:** Em cada aba de cadastro, inclua um seletor *"Selecionar registro para Editar ou Excluir"* logo abaixo da tabela de listagem (`st.dataframe`), preenchendo os campos com os valores atuais do banco para executar o `UPDATE` e o `DELETE` de forma limpa e rápida.

---

### Página 5: Relatórios Analíticos SQL (`pages/4_Relatorios_SQL.py`)
Implementa a visualização interativa e exportação em CSV dos **5 relatórios obrigatórios da Etapa 5b**, exibindo também o comando SQL correspondente em um bloco `st.expander("Ver consulta SQL")` para facilitar a demonstração no vídeo:

1. **Relatório 1 — Junção Interna (`INNER JOIN`):**
   * *Manifesto de Passageiros Ativos:* Cruza `passagem`, `pessoa`, `viagem`, `catalogo`, `terminal` (origem e destino) e `assento`, listando todos os bilhetes ativos com nome do passageiro, trecho completo, data de partida, placa, poltrona, classe e valor pago.
2. **Relatório 2 — Junção Externa (`LEFT JOIN`):**
   * *Ocupação e Escala da Frota:* Cruza `veiculo`, `empresa`, `assento` e `viagem` via `LEFT JOIN`, listando **todos** os veículos cadastrados (inclusive os que ainda não possuem viagens escaladas), sua capacidade total e o número de viagens programadas/realizadas.
3. **Relatório 3 — Agrupamento com Junção (`GROUP BY`):**
   * *Desempenho Financeiro por Trecho do Catálogo:* Agrupa por trecho (`catalogo` + `terminal` + `viagem` + `passagem`), exibindo a quantidade de bilhetes vendidos e a receita total acumulada por rota.
4. **Relatório 4 — Filtro de Grupo (`HAVING`):**
   * *Trechos de Alto Faturamento:* Filtra o agrupamento anterior utilizando `HAVING SUM(pa.valor) > 200.00` (com campo numérico ajustável pelo usuário no Streamlit para testar diferentes faixas de corte).
5. **Relatório 5 — Subconsulta (`SUBQUERY`):**
   * *Clientes Acima do Ticket Médio:* Utiliza uma subconsulta escalar (`WHERE vc.valor_total > (SELECT AVG(valor_total) FROM vw_compra WHERE valor_total > 0)`) para identificar os compradores que gastaram acima da média geral da plataforma.