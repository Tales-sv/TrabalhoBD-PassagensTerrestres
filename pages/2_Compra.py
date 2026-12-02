import streamlit as st
from db import get_supabase

st.set_page_config(page_title="Comprar Passagem", page_icon="🎫", layout="wide")
supabase = get_supabase()

st.header("Emissão de Passagens (Compra Transacional)")

# Carrega dados auxiliares para os seletores
pessoas = supabase.table("pessoa").select("cpf, nome").execute().data
viagens = supabase.table("viagem").select("*").eq("status", "programada").execute().data

if not pessoas or not viagens:
    st.warning("Cadastre ao menos uma pessoa e uma viagem programada antes de emitir bilhetes.")
    st.stop()

mapa_pessoas = {f"{p['nome']} ({p['cpf']})": p["cpf"] for p in pessoas}
mapa_viagens = {
    f"{v['codigo_catalogo']} | Viagem #{v['num_viagem']} | Veículo {v['placa_veiculo']} | R$ {v['preco_base']}": v
    for v in viagens
}

with st.form("form_compra"):
    col1, col2 = st.columns(2)
    comprador_label = col1.selectbox("Comprador (Pagador)", list(mapa_pessoas.keys()))
    forma_pagto = col2.selectbox(
        "Forma de Pagamento",
        ["pix", "cartao_credito", "cartao_debito", "dinheiro", "boleto"],
    )

    viagem_label = st.selectbox("Viagem", list(mapa_viagens.keys()))
    viagem_sel = mapa_viagens[viagem_label]

    # Busca assentos do veículo escalado na viagem selecionada
    assentos = (
        supabase.table("assento")
        .select("numero, classe")
        .eq("placa_veiculo", viagem_sel["placa_veiculo"])
        .order("numero")
        .execute()
        .data
    )
    mapa_assentos = {f"Poltrona {a['numero']} ({a['classe']})": a["numero"] for a in assentos}

    col3, col4, col5 = st.columns(3)
    passageiro_label = col3.selectbox("Passageiro Titular", list(mapa_pessoas.keys()))
    assento_label = col4.selectbox("Assento", list(mapa_assentos.keys()))
    valor_pago = col5.number_input(
        "Valor Efetivamente Pago (R$)",
        min_value=0.0,
        value=float(viagem_sel["preco_base"]),
        step=5.0,
    )

    enviado = st.form_submit_button("Finalizar Compra", type="primary")

if enviado:
    itens_payload = [
        {
            "codigo_catalogo": viagem_sel["codigo_catalogo"],
            "num_viagem": viagem_sel["num_viagem"],
            "cpf_passageiro": mapa_pessoas[passageiro_label],
            "placa_veiculo": viagem_sel["placa_veiculo"],
            "numero_assento": mapa_assentos[assento_label],
            "valor": valor_pago,
        }
    ]

    try:
        resp = supabase.rpc(
            "realizar_compra",
            {
                "p_cpf_comprador": mapa_pessoas[comprador_label],
                "p_forma_pagto": forma_pagto,
                "p_itens": itens_payload,
            },
        ).execute()
        st.success(f"Compra #{resp.data} registrada com sucesso! Bilhete emitido.")
    except Exception as e:
        st.error(f"Operação bloqueada pelo banco de dados: {e}")