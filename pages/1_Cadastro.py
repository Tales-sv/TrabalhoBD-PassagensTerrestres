import streamlit as st
import pandas as pd
from db import get_supabase

st.set_page_config(page_title="Cadastros", page_icon="🗂️", layout="wide")
supabase = get_supabase()

st.header("Gestão de Frota e Assentos")

tab_veiculo, tab_assento = st.tabs(["Veículos (RN02 / RN04)", "Assentos (RN03)"])

with tab_veiculo:
    empresas = supabase.table("empresa").select("cnpj, nome").execute().data
    mapa_empresas = {f"{e['nome']} ({e['cnpj']})": e["cnpj"] for e in empresas}

    with st.form("novo_veiculo", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        placa = c1.text_input("Placa (ex: XYZ9K88)", max_chars=8).upper().strip()
        modelo = c2.text_input("Modelo")
        emp_label = c3.selectbox("Empresa Proprietária", list(mapa_empresas.keys()))
        if st.form_submit_button("Cadastrar Veículo"):
            try:
                supabase.table("veiculo").insert(
                    {"placa": placa, "modelo": modelo, "cnpj_empresa": mapa_empresas[emp_label]}
                ).execute()
                st.success(f"Veículo {placa} cadastrado.")
                st.rerun()
            except Exception as e:
                st.error(f"Erro ao cadastrar veículo: {e}")

    st.subheader("Frota Atual (Capacidade Derivada via vw_veiculo)")
    df_veiculos = pd.DataFrame(supabase.table("vw_veiculo").select("*").order("placa").execute().data)
    st.dataframe(df_veiculos, use_container_width=True, hide_index=True)

with tab_assento:
    veiculos = supabase.table("veiculo").select("placa, modelo").order("placa").execute().data
    placas = [v["placa"] for v in veiculos]

    with st.form("novo_assento", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        placa_sel = c1.selectbox("Veículo", placas)
        num_assento = c2.text_input("Número do Assento (ex: 04, 12A)", max_chars=10).strip()
        classe = c3.selectbox("Classe", ["convencional", "executivo", "leito"])
        if st.form_submit_button("Adicionar Assento"):
            try:
                supabase.table("assento").insert(
                    {"placa_veiculo": placa_sel, "numero": num_assento, "classe": classe}
                ).execute()
                st.success(f"Assento {num_assento} adicionado ao veículo {placa_sel}.")
                st.rerun()
            except Exception as e:
                st.error(f"Erro ao cadastrar assento: {e}")

    df_assentos = pd.DataFrame(supabase.table("assento").select("*").order("placa_veiculo, numero").execute().data)
    st.dataframe(df_assentos, use_container_width=True, hide_index=True)