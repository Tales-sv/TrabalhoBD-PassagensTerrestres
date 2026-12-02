from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from db import apply_key, error_message, fetch_rows, get_supabase, key_label

st.set_page_config(page_title="Gerenciar compras", page_icon="🧾", layout="wide")
st.title("Gerenciar compras e passagens")
st.caption("Consulte compras, atualize bilhetes e demonstre as regras de auditoria do banco.")

supabase = get_supabase()


def _purchase_id(row: dict[str, Any]) -> tuple[str, Any] | None:
    for column in ("numero_compra", "num_compra", "id_compra", "codigo_compra", "id"):
        if column in row:
            return column, row[column]
    return None


def _passenger_cpf(row: dict[str, Any]) -> str:
    return str(row.get("cpf_passageiro", ""))


try:
    purchase_view = fetch_rows("vw_compra")
    purchases = fetch_rows("compra")
    passages = fetch_rows("passagem")
    trips = fetch_rows("viagem", order_by="partida")
    people = fetch_rows("pessoa", order_by="nome")
except Exception as error:
    st.error(f"Não foi possível carregar os dados: {error_message(error)}")
    st.stop()

st.subheader("Compras")
if purchase_view:
    st.dataframe(pd.DataFrame(purchase_view), width="stretch", hide_index=True)
else:
    st.info("Nenhuma compra encontrada.")

if purchases:
    purchase_labels = [key_label("compra", row) for row in purchases]
    purchase_label = st.selectbox("Compra para editar", purchase_labels)
    selected_purchase = purchases[purchase_labels.index(purchase_label)]

    with st.expander("Alterar comprador ou forma de pagamento"):
        person_options = {
            f"{person.get('nome')} ({person.get('cpf')})": person.get("cpf")
            for person in people
        }
        cpf_column = next(
            (column for column in ("cpf_comprador", "cpf_pagador") if column in selected_purchase),
            None,
        )
        payment_column = next(
            (column for column in ("forma_pagto", "forma_pagamento") if column in selected_purchase),
            None,
        )
        if cpf_column or payment_column:
            with st.form("update_purchase"):
                updated_purchase: dict[str, Any] = {}
                if cpf_column and person_options:
                    current_cpf = selected_purchase.get(cpf_column)
                    buyer_label = next(
                        (
                            label
                            for label, cpf in person_options.items()
                            if str(cpf) == str(current_cpf)
                        ),
                        next(iter(person_options)),
                    )
                    buyer = st.selectbox(
                        "Comprador",
                        list(person_options),
                        index=list(person_options).index(buyer_label),
                    )
                    updated_purchase[cpf_column] = person_options[buyer]
                if payment_column:
                    payment_methods = ["pix", "cartao_credito", "cartao_debito", "dinheiro", "boleto"]
                    current_method = selected_purchase.get(payment_column) or payment_methods[0]
                    if current_method not in payment_methods:
                        payment_methods.append(str(current_method))
                    updated_purchase[payment_column] = st.selectbox(
                        "Forma de pagamento",
                        payment_methods,
                        index=payment_methods.index(current_method),
                    )
                update_purchase = st.form_submit_button("Salvar compra")
            if update_purchase:
                try:
                    apply_key(
                        supabase.table("compra").update(updated_purchase),
                        "compra",
                        selected_purchase,
                    ).execute()
                    st.success("Compra atualizada.")
                    st.rerun()
                except Exception as error:
                    st.error(f"Não foi possível atualizar a compra: {error_message(error)}")
        else:
            st.warning("As colunas de comprador/forma de pagamento não foram encontradas na compra.")
else:
    st.info("Não há compras para gerenciar.")

st.divider()
st.subheader("Filtrar passagens")
filter_col1, filter_col2, filter_col3 = st.columns(3)
cpf_filter = filter_col1.text_input("CPF do passageiro")
trip_filter_values = ["Todas"] + [
    f"{trip.get('codigo_catalogo')} / {trip.get('num_viagem')}" for trip in trips
]
trip_filter = filter_col2.selectbox("Viagem", trip_filter_values)
purchase_filter_values = ["Todas"] + [key_label("compra", row) for row in purchases]
purchase_filter = filter_col3.selectbox("Número da compra", purchase_filter_values)

visible_passages = passages
if cpf_filter.strip():
    visible_passages = [
        row for row in visible_passages
        if cpf_filter.strip() in _passenger_cpf(row)
    ]
if trip_filter != "Todas":
    trip_code, trip_number = trip_filter.split(" / ", 1)
    visible_passages = [
        row for row in visible_passages
        if str(row.get("codigo_catalogo")) == trip_code
        and str(row.get("num_viagem")) == trip_number
    ]
if purchase_filter != "Todas":
    purchase = purchases[purchase_filter_values.index(purchase_filter) - 1]
    purchase_key = _purchase_id(purchase)
    if purchase_key:
        visible_passages = [
            row for row in visible_passages
            if str(row.get(purchase_key[0])) == str(purchase_key[1])
        ]

st.dataframe(pd.DataFrame(visible_passages), width="stretch", hide_index=True)
if visible_passages:
    passage_labels = [key_label("passagem", row) for row in visible_passages]
    selected_passage_label = st.selectbox("Passagem para alteração", passage_labels)
    selected_passage = visible_passages[passage_labels.index(selected_passage_label)]
    if selected_passage:
        current_status = str(selected_passage.get("status", "ativa"))
        status_options = list(dict.fromkeys([current_status, "ativa", "utilizada", "cancelada"]))
        trip = next(
            (
                item for item in trips
                if str(item.get("codigo_catalogo")) == str(selected_passage.get("codigo_catalogo"))
                and str(item.get("num_viagem")) == str(selected_passage.get("num_viagem"))
            ),
            {},
        )
        try:
            seats = fetch_rows("assento", order_by="numero")
        except Exception as error:
            st.error(f"Não foi possível carregar os assentos: {error_message(error)}")
            seats = []
        trip_seats = [
            seat for seat in seats
            if str(seat.get("placa_veiculo")) == str(trip.get("placa_veiculo"))
        ]
        used_seats = {
            str(row.get("numero_assento"))
            for row in passages
            if row.get("status") != "cancelada"
            and row.get("codigo_catalogo") == selected_passage.get("codigo_catalogo")
            and str(row.get("num_viagem")) == str(selected_passage.get("num_viagem"))
            and key_label("passagem", row) != selected_passage_label
        }
        available_seats = [
            seat for seat in trip_seats
            if str(seat.get("numero")) not in used_seats
        ]
        current_seat = str(selected_passage.get("numero_assento", ""))
        seat_values = list(
            dict.fromkeys(
                [current_seat]
                + [str(seat.get("numero")) for seat in available_seats]
            )
        )
        with st.form("update_passage"):
            new_status = st.selectbox(
                "Status",
                status_options,
                index=status_options.index(current_status),
            )
            seat_field = "numero_assento" if "numero_assento" in selected_passage else None
            if seat_field and seat_values:
                new_seat = st.selectbox(
                    "Assento",
                    seat_values,
                    index=seat_values.index(current_seat),
                )
            else:
                new_seat = current_seat
            value_field = "valor" if "valor" in selected_passage else None
            if value_field:
                new_value = st.number_input(
                    "Valor (R$)",
                    min_value=0.0,
                    value=float(selected_passage.get(value_field) or 0),
                    step=5.0,
                )
            else:
                new_value = None
            update_passage = st.form_submit_button("Atualizar passagem")
        if update_passage:
            changes: dict[str, Any] = {}
            if "status" in selected_passage:
                changes["status"] = new_status
            if seat_field:
                changes[seat_field] = new_seat
            if value_field:
                changes[value_field] = new_value
            try:
                apply_key(
                    supabase.table("passagem").update(changes),
                    "passagem",
                    selected_passage,
                ).execute()
                st.success("Passagem atualizada. As regras do banco validam status e ocupação.")
                st.rerun()
            except Exception as error:
                st.error(f"Não foi possível atualizar a passagem: {error_message(error)}")

        with st.expander("Teste de auditoria: exclusão física de passagem"):
            st.warning("O gatilho RN15 pode bloquear a exclusão, mantendo a trilha de auditoria.")
            confirm_passage_delete = st.checkbox(
                "Confirmo tentar excluir fisicamente esta passagem",
                key="confirm_passage_delete",
            )
            if st.button("Tentar excluir passagem", disabled=not confirm_passage_delete):
                try:
                    apply_key(
                        supabase.table("passagem").delete(),
                        "passagem",
                        selected_passage,
                    ).execute()
                    st.success("A solicitação de exclusão foi aceita pelo banco.")
                    st.rerun()
                except Exception as error:
                    st.error(f"Exclusão bloqueada ou inválida: {error_message(error)}")

st.divider()
st.subheader("Teste de auditoria: exclusão de viagem")
if trips:
    trip_labels = {
        f"{trip.get('codigo_catalogo')} / {trip.get('num_viagem')} — {trip.get('partida')}": trip
        for trip in trips
    }
    trip_label = st.selectbox("Viagem para teste de exclusão", list(trip_labels))
    selected_trip = trip_labels[trip_label]
    confirm_trip_delete = st.checkbox(
        "Confirmo tentar excluir fisicamente esta viagem",
        key="confirm_trip_delete",
    )
    if st.button("Tentar excluir viagem selecionada", disabled=not confirm_trip_delete):
        try:
            query = supabase.table("viagem").delete()
            query = query.eq("codigo_catalogo", selected_trip["codigo_catalogo"])
            query = query.eq("num_viagem", selected_trip["num_viagem"])
            query.execute()
            st.success("A solicitação de exclusão foi aceita pelo banco.")
            st.rerun()
        except Exception as error:
            st.error(f"Exclusão bloqueada ou inválida: {error_message(error)}")
