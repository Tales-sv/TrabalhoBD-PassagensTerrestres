import streamlit as st
import pandas as pd
from db import get_supabase

st.set_page_config(
    page_title="Passagens Terrestres",
    page_icon="🚌",
    layout="wide",
)

supabase = get_supabase()

st.title("Sistema de Vendas de Passagens Terrestres")
st.caption("CEFET-MG — Banco de Dados I e Laboratório de Banco de Dados I")

# Consulta métricas principais
viagens = supabase.table("viagem").select("*").eq("status", "programada").execute().data
compras = supabase.table("vw_compra").select("*").execute().data
veiculos = supabase.table("vw_veiculo").select("*").execute().data

faturamento = sum(float(c["valor_total"]) for c in compras)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Viagens Programadas", len(viagens))
col2.metric("Frota Cadastrada", len(veiculos))
col3.metric("Compras Realizadas", len(compras))
col4.metric("Receita Total (R$)", f"{faturamento:,.2f}")

st.divider()
st.subheader("Próximas Viagens Programadas")
if viagens:
    st.dataframe(pd.DataFrame(viagens), use_container_width=True, hide_index=True)
else:
    st.info("Nenhuma viagem programada encontrada.")