# Sistema de Vendas de Passagens Terrestres

Aplicação Streamlit conectada ao Supabase/PostgreSQL. O banco deve conter as
tabelas, regras de negócio, gatilhos, `vw_compra`, `vw_veiculo` e a função
`realizar_compra` do projeto.

## Executar localmente

1. Configure `.streamlit/secrets.toml` com `SUPABASE_URL` e
   `SUPABASE_PUBLISHABLE_KEY` (ou `SUPABASE_KEY`).
2. No PowerShell, na pasta do projeto:

   ```powershell
   .\.venv\Scripts\streamlit.exe run app.py
   ```

3. Para habilitar os cinco relatórios, execute
   [`database/relatorios.sql`](database/relatorios.sql) no SQL Editor do
   Supabase antes de abrir a página Relatórios SQL.

## Páginas

- **Dashboard:** indicadores e próximas partidas com assentos livres/ocupados.
- **Comprar passagem:** busca de viagem, mapa de assentos, carrinho para vários
  passageiros e emissão atômica por `realizar_compra`.
- **Gerenciar compras:** consulta, alteração de compras/passagens e testes
  explícitos dos bloqueios de auditoria.
- **Cadastros CRUD:** operações nas nove tabelas. Compras e passagens são
  incluídas pelo fluxo de venda para preservar a atomicidade.
- **Relatórios SQL:** cinco consultas executadas em views/função PostgreSQL,
  com SQL exibido e exportação CSV.

Os campos usados pelas telas seguem o contrato já utilizado pelo app e pela
especificação (`codigo_catalogo`, `num_viagem`, `numero_assento`,
`cpf_comprador`, `forma_pagto`, entre outros). Se o schema implantado usar
nomes diferentes, ajuste os campos correspondentes antes de executar a view
SQL.
