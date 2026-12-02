from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pandas as pd
import streamlit as st

from db import error_message, fetch_rows, get_supabase

st.set_page_config(page_title="Comprar Passagem", page_icon="🎫", layout="wide")
st.title("Comprar passagem")
st.caption("Selecione uma viagem e adicione os passageiros ao carrinho. A compra é emitida em uma única transação.")

supabase = get_supabase()
CART_KEY = "purchase_cart"
TRIP_KEY = "purchase_trip"
RECEIPT_KEY = "purchase_receipt"
st.session_state.setdefault(CART_KEY, [])
if st.session_state.get(RECEIPT_KEY):
    st.success("Última compra concluída.")
    st.json(st.session_state[RECEIPT_KEY])
    if st.button("Fechar comprovante"):
        st.session_state.pop(RECEIPT_KEY, None)
        st.rerun()
if st.session_state[CART_KEY] and st.button("Esvaziar carrinho e buscar outra viagem"):
    st.session_state[CART_KEY] = []
    st.session_state.pop(TRIP_KEY, None)
    st.rerun()


def _trip_id(trip: dict[str, Any]) -> tuple[str, str]:
    return str(trip.get("codigo_catalogo")), str(trip.get("num_viagem"))


def _trip_label(
    trip: dict[str, Any],
    catalog_by_code: dict[str, dict[str, Any]],
    terminal_by_sigla: dict[str, dict[str, Any]],
) -> str:
    catalog = catalog_by_code.get(str(trip.get("codigo_catalogo")), {})
    origin = terminal_by_sigla.get(str(catalog.get("sigla_origem")), {})
    destination = terminal_by_sigla.get(str(catalog.get("sigla_destino")), {})
    return (
        f"{origin.get('nome', catalog.get('sigla_origem', '?'))} → "
        f"{destination.get('nome', catalog.get('sigla_destino', '?'))} | "
        f"{trip.get('partida')} | Viagem {trip.get('num_viagem')} | "
        f"R$ {float(trip.get('preco_base') or 0):.2f}"
    )


try:
    terminals = fetch_rows("terminal", order_by="nome")
    catalogs = fetch_rows("catalogo", order_by="codigo")
    trips = fetch_rows("viagem", order_by="partida")
    people = fetch_rows("pessoa", order_by="nome")
    passages = fetch_rows("passagem")
except Exception as error:
    st.error(f"Falha ao carregar os dados para a compra: {error_message(error)}")
    st.stop()

if not terminals or not catalogs or not trips:
    st.info("Cadastre terminais, trechos e viagens antes de iniciar uma compra.")
    st.stop()
if not people:
    st.info("Cadastre ao menos um comprador e passageiro na página Cadastros.")
    st.stop()

terminal_by_sigla = {str(row["sigla"]): row for row in terminals if row.get("sigla")}
catalog_by_code = {str(row["codigo"]): row for row in catalogs if row.get("codigo")}
catalogs_by_route = {
    (str(row.get("sigla_origem")), str(row.get("sigla_destino"))): row
    for row in catalogs
}
now = datetime.now(timezone.utc)
future_trips = []
for trip in trips:
    departure = pd.to_datetime(trip.get("partida"), errors="coerce", utc=True)
    if trip.get("status") == "programada" and not pd.isna(departure) and departure.to_pydatetime() > now:
        future_trips.append(trip)

cart = st.session_state[CART_KEY]
if cart:
    locked_trip = tuple(st.session_state.get(TRIP_KEY, ()))
    trip = next(
        (trip for trip in future_trips if _trip_id(trip) == locked_trip),
        None,
    )
    if trip is None:
        st.error("A viagem do carrinho não está mais disponível. Esvazie o carrinho para continuar.")
        st.stop()
    st.info(
        "O carrinho está vinculado a esta viagem: "
        f"{_trip_label(trip, catalog_by_code, terminal_by_sigla)}"
    )
else:
    origin_options = sorted(terminal_by_sigla)
    origin = st.selectbox(
        "Terminal de origem",
        origin_options,
        format_func=lambda sigla: f"{terminal_by_sigla[sigla].get('nome')} ({sigla})",
    )
    destinations = sorted(
        {
            destination
            for route_origin, destination in catalogs_by_route
            if route_origin == origin and destination != origin
        }
    )
    if not destinations:
        st.warning("Não há trechos cadastrados para este terminal de origem.")
        st.stop()
    destination = st.selectbox(
        "Terminal de destino",
        destinations,
        format_func=lambda sigla: f"{terminal_by_sigla[sigla].get('nome')} ({sigla})",
    )
    use_date_filter = st.checkbox("Filtrar por data")
    date_filter = st.date_input("Data da viagem") if use_date_filter else None

    route_catalog = catalogs_by_route.get((origin, destination))
    available_trips = [
        trip
        for trip in future_trips
        if route_catalog
        and str(trip.get("codigo_catalogo")) == str(route_catalog.get("codigo"))
        and (
            date_filter is None
            or pd.to_datetime(trip.get("partida"), errors="coerce").date() == date_filter
        )
    ]
    if not available_trips:
        st.info("Nenhuma viagem programada futura corresponde à busca.")
        st.stop()

    trip_labels = {
        _trip_label(trip, catalog_by_code, terminal_by_sigla): trip
        for trip in available_trips
    }
    selected_label = st.selectbox("Viagem", list(trip_labels))
    trip = trip_labels[selected_label]

trip_id = _trip_id(trip)
price = float(trip.get("preco_base") or 0)

try:
    seats = (
        supabase.table("assento")
        .select("placa_veiculo, numero, classe")
        .eq("placa_veiculo", trip["placa_veiculo"])
        .order("numero")
        .execute()
        .data
        or []
    )
except Exception as error:
    st.error(f"Falha ao carregar o mapa de assentos: {error_message(error)}")
    st.stop()

occupied = {
    str(row.get("numero_assento"))
    for row in passages
    if row.get("codigo_catalogo") == trip.get("codigo_catalogo")
    and str(row.get("num_viagem")) == str(trip.get("num_viagem"))
    and row.get("status") != "cancelada"
}
occupied_passengers = {
    str(row.get("cpf_passageiro"))
    for row in passages
    if row.get("codigo_catalogo") == trip.get("codigo_catalogo")
    and str(row.get("num_viagem")) == str(trip.get("num_viagem"))
    and row.get("status") != "cancelada"
}
cart_seats = {str(item["numero_assento"]) for item in cart}
cart_passengers = {str(item["cpf_passageiro"]) for item in cart}
free_seats = [
    seat for seat in seats
    if str(seat.get("numero")) not in occupied and str(seat.get("numero")) not in cart_seats
]

st.subheader("Mapa de assentos")
st.caption("🟢 Livre   🔴 Ocupado   🟡 No carrinho")
if seats:
    seat_columns = st.columns(4)
    for index, seat in enumerate(seats):
        number = str(seat.get("numero"))
        if number in occupied:
            color, status = "#b42318", "Ocupado"
        elif number in cart_seats:
            color, status = "#b54708", "No carrinho"
        else:
            color, status = "#067647", "Livre"
        seat_columns[index % 4].markdown(
            f"<div style='border:1px solid {color};border-radius:8px;padding:10px;"
            f"margin:4px;text-align:center;color:{color}'>"
            f"<strong>{number}</strong><br>{seat.get('classe', '')}<br>{status}</div>",
            unsafe_allow_html=True,
        )
else:
    st.warning("O veículo desta viagem ainda não possui assentos cadastrados.")
    st.stop()
if not free_seats and not cart:
    st.warning("Não há assentos livres para esta viagem.")
    st.stop()

person_labels = {
    f"{person.get('nome')} ({person.get('cpf')})": person.get("cpf")
    for person in people
    if str(person.get("cpf")) not in occupied_passengers
    and str(person.get("cpf")) not in cart_passengers
}
if free_seats and person_labels:
    seat_labels = {
        f"{seat.get('numero')} — {seat.get('classe')}": seat
        for seat in free_seats
    }
    with st.form("add_ticket_to_cart"):
        passenger_label = st.selectbox("Passageiro titular", list(person_labels))
        seat_label = st.selectbox("Assento livre", list(seat_labels))
        amount = st.number_input(
            "Valor pago (R$)",
            min_value=0.0,
            max_value=price,
            value=price,
            step=5.0,
            format="%.2f",
        )
        add_ticket = st.form_submit_button("Adicionar ao carrinho")

    if add_ticket:
        passenger_cpf = str(person_labels[passenger_label])
        seat = seat_labels[seat_label]
        if any(str(item["cpf_passageiro"]) == passenger_cpf for item in cart):
            st.error("Este CPF já está no carrinho para a viagem selecionada.")
        elif any(str(item["numero_assento"]) == str(seat["numero"]) for item in cart):
            st.error("Este assento já está no carrinho.")
        else:
            st.session_state[TRIP_KEY] = trip_id
            cart.append(
                {
                    "codigo_catalogo": trip["codigo_catalogo"],
                    "num_viagem": trip["num_viagem"],
                    "cpf_passageiro": passenger_cpf,
                    "placa_veiculo": trip["placa_veiculo"],
                    "numero_assento": seat["numero"],
                    "valor": amount,
                }
            )
            st.session_state[CART_KEY] = cart
            st.rerun()
elif cart:
    if not free_seats:
        st.info("Todos os assentos livres já estão no carrinho.")
    else:
        st.info("Não há outros passageiros elegíveis para esta viagem.")
elif free_seats:
    st.info("Nenhuma pessoa cadastrada está elegível para receber outro bilhete nesta viagem.")

with st.expander("Cadastrar pessoa rapidamente"):
    with st.form("quick_person"):
        quick_cpf = st.text_input("CPF", max_chars=14)
        quick_name = st.text_input("Nome")
        quick_birth = st.date_input("Data de nascimento", value=None)
        quick_email = st.text_input("E-mail")
        quick_phone = st.text_input("Telefone")
        save_person = st.form_submit_button("Cadastrar pessoa")
    if save_person:
        if not quick_cpf.strip() or not quick_name.strip():
            st.error("CPF e nome são obrigatórios.")
        else:
            try:
                supabase.table("pessoa").insert(
                    {
                        "cpf": quick_cpf.strip(),
                        "nome": quick_name.strip(),
                        "data_nasc": quick_birth.isoformat() if quick_birth else None,
                        "email": quick_email.strip() or None,
                        "telefone": quick_phone.strip() or None,
                    }
                ).execute()
                st.success("Pessoa cadastrada.")
                st.rerun()
            except Exception as error:
                st.error(f"Não foi possível cadastrar a pessoa: {error_message(error)}")

st.subheader("Carrinho")
if cart:
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Passageiro": next(
                        (person.get("nome") for person in people if str(person.get("cpf")) == str(item["cpf_passageiro"])),
                        item["cpf_passageiro"],
                    ),
                    "Poltrona": item["numero_assento"],
                    "Valor (R$)": item["valor"],
                }
                for item in cart
            ]
        ),
        width="stretch",
        hide_index=True,
    )
    st.metric("Total da compra", f"R$ {sum(float(item['valor']) for item in cart):.2f}")
    buyer_labels = {
        f"{person.get('nome')} ({person.get('cpf')})": person.get("cpf")
        for person in people
    }
    buyer_label = st.selectbox("Comprador / pagador", list(buyer_labels), key="buyer")
    payment_method = st.selectbox(
        "Forma de pagamento",
        ["pix", "cartao_credito", "cartao_debito", "dinheiro", "boleto"],
        key="payment_method",
    )
    checkout_col, clear_col = st.columns(2)
    if checkout_col.button("Confirmar compra", type="primary"):
        try:
            response = supabase.rpc(
                "realizar_compra",
                {
                    "p_cpf_comprador": buyer_labels[buyer_label],
                    "p_forma_pagto": payment_method,
                    "p_itens": cart,
                },
            ).execute()
            receipt = {
                "compra": response.data,
                "valor_total": sum(float(item["valor"]) for item in cart),
            }
            st.session_state[CART_KEY] = []
            st.session_state.pop(TRIP_KEY, None)
            st.session_state[RECEIPT_KEY] = receipt
            st.rerun()
        except Exception as error:
            st.error(f"A compra não foi concluída e nenhum item foi confirmado: {error_message(error)}")
    if clear_col.button("Esvaziar carrinho"):
        st.session_state[CART_KEY] = []
        st.session_state.pop(TRIP_KEY, None)
        st.rerun()
else:
    st.caption("Nenhum bilhete adicionado.")