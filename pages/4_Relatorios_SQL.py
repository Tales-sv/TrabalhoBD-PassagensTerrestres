from __future__ import annotations

import pandas as pd
import streamlit as st

from db import error_message, fetch_rows, get_supabase

st.set_page_config(page_title="Relatórios SQL", page_icon="📊", layout="wide")
st.title("Relatórios analíticos SQL")
st.caption(
    "Os relatórios são executados no PostgreSQL/Supabase. "
    "A preparação das views e da função está em database/relatorios.sql."
)

supabase = get_supabase()


def _show_report(
    *,
    title: str,
    description: str,
    sql: str,
    view_name: str | None = None,
    rpc_name: str | None = None,
    rpc_params: dict[str, float] | None = None,
) -> None:
    st.subheader(title)
    st.caption(description)
    with st.expander("Ver consulta SQL"):
        st.code(sql, language="sql")
    try:
        if view_name:
            rows = fetch_rows(view_name)
        elif rpc_name:
            rows = supabase.rpc(rpc_name, rpc_params or {}).execute().data or []
        else:
            raise ValueError("O relatório não tem uma fonte de dados configurada.")
    except Exception as error:
        st.error(
            f"Falha ao executar este relatório: {error_message(error)}. "
            "Confirme que database/relatorios.sql foi executado no SQL Editor do Supabase "
            "e que a API possui permissão de leitura."
        )
        return

    dataframe = pd.DataFrame(rows)
    st.dataframe(dataframe, width="stretch", hide_index=True)
    st.download_button(
        "Exportar CSV",
        data=dataframe.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"{title.lower().replace(' ', '_')}.csv",
        mime="text/csv",
        key=f"download_{view_name or rpc_name}",
    )
    if dataframe.empty:
        st.info("A consulta foi executada sem retornar registros.")


_show_report(
    title="1 — Manifesto de passageiros ativos (INNER JOIN)",
    description="Bilhetes não cancelados com passageiro, rota, viagem, assento, classe e valor.",
    view_name="vw_relatorio_manifesto_passageiros",
    sql="""SELECT pa.cpf_passageiro, pe.nome, ca.codigo, origem.nome, destino.nome,
       vi.num_viagem, vi.partida, vi.placa_veiculo, pa.numero_assento,
       ase.classe, pa.valor
FROM passagem pa
INNER JOIN pessoa pe ON pe.cpf = pa.cpf_passageiro
INNER JOIN viagem vi
    ON vi.codigo_catalogo = pa.codigo_catalogo
   AND vi.num_viagem = pa.num_viagem
INNER JOIN catalogo ca ON ca.codigo = vi.codigo_catalogo
INNER JOIN terminal origem ON origem.sigla = ca.sigla_origem
INNER JOIN terminal destino ON destino.sigla = ca.sigla_destino
INNER JOIN assento ase
    ON ase.placa_veiculo = vi.placa_veiculo
   AND ase.numero = pa.numero_assento
WHERE pa.status <> 'cancelada';""",
)

_show_report(
    title="2 — Ocupação e escala da frota (LEFT JOIN)",
    description="Inclui veículos sem viagens e deriva capacidade pela quantidade de assentos.",
    view_name="vw_relatorio_ocupacao_frota",
    sql="""SELECT ve.placa, ve.modelo, em.nome AS empresa,
       COUNT(DISTINCT ase.numero) AS capacidade,
       COUNT(DISTINCT (vi.codigo_catalogo::text || ':' || vi.num_viagem::text))
           FILTER (WHERE vi.status IN ('programada', 'realizada')) AS viagens
FROM veiculo ve
INNER JOIN empresa em ON em.cnpj = ve.cnpj_empresa
LEFT JOIN assento ase ON ase.placa_veiculo = ve.placa
LEFT JOIN viagem vi ON vi.placa_veiculo = ve.placa
GROUP BY ve.placa, ve.modelo, em.nome;""",
)

_show_report(
    title="3 — Desempenho financeiro por trecho (GROUP BY)",
    description="Agrupa os bilhetes ativos por rota e calcula quantidade vendida e receita.",
    view_name="vw_relatorio_financeiro_trecho",
    sql="""SELECT ca.codigo, origem.nome AS origem, destino.nome AS destino,
       COUNT(*) AS bilhetes_vendidos, SUM(pa.valor) AS receita_total
FROM catalogo ca
INNER JOIN terminal origem ON origem.sigla = ca.sigla_origem
INNER JOIN terminal destino ON destino.sigla = ca.sigla_destino
INNER JOIN viagem vi ON vi.codigo_catalogo = ca.codigo
INNER JOIN passagem pa
    ON pa.codigo_catalogo = vi.codigo_catalogo
   AND pa.num_viagem = vi.num_viagem
WHERE pa.status <> 'cancelada'
GROUP BY ca.codigo, origem.nome, destino.nome;""",
)

threshold = st.number_input(
    "Limite mínimo de faturamento por trecho (R$)",
    min_value=0.0,
    value=200.0,
    step=50.0,
    format="%.2f",
    key="having_threshold",
)
_show_report(
    title="4 — Trechos de alto faturamento (HAVING)",
    description="Executa a agregação no PostgreSQL e filtra a receita acima do limite escolhido.",
    rpc_name="relatorio_trechos_having",
    rpc_params={"p_limite": threshold},
    sql="""SELECT ca.codigo, origem.nome AS origem, destino.nome AS destino,
       COUNT(*) AS bilhetes_vendidos, SUM(pa.valor) AS receita_total
FROM catalogo ca
INNER JOIN terminal origem ON origem.sigla = ca.sigla_origem
INNER JOIN terminal destino ON destino.sigla = ca.sigla_destino
INNER JOIN viagem vi ON vi.codigo_catalogo = ca.codigo
INNER JOIN passagem pa
    ON pa.codigo_catalogo = vi.codigo_catalogo
   AND pa.num_viagem = vi.num_viagem
WHERE pa.status <> 'cancelada'
GROUP BY ca.codigo, origem.nome, destino.nome
HAVING SUM(pa.valor) > :limite;""",
)

_show_report(
    title="5 — Compras acima do ticket médio (SUBQUERY)",
    description="Mostra as compras com valor total acima da média das compras positivas.",
    view_name="vw_relatorio_compras_acima_ticket_medio",
    sql="""SELECT vc.*
FROM vw_compra vc
WHERE vc.valor_total > (
    SELECT AVG(valor_total)
    FROM vw_compra
    WHERE valor_total > 0
);""",
)
