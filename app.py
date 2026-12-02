from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pandas as pd
import streamlit as st

from db import error_message, fetch_rows

st.set_page_config(
    page_title="Passagens Terrestres",
    page_icon="🚌",
    layout="wide",
)

st.title("Sistema de Vendas de Passagens Terrestres")
st.caption("CEFET-MG — Banco de Dados I e Laboratório de Banco de Dados I")


def _route_names(catalog: dict[str, Any], terminals: dict[str, dict[str, Any]]) -> str:
    origin = terminals.get(str(catalog.get("sigla_origem")), {})
    destination = terminals.get(str(catalog.get("sigla_destino")), {})
    return (
        f"{origin.get('nome', catalog.get('sigla_origem', '?'))} → "
        f"{destination.get('nome', catalog.get('sigla_destino', '?'))}"
    )


try:
    trips = fetch_rows("viagem", order_by="partida")
    purchases = fetch_rows("vw_compra")
    vehicles = fetch_rows("vw_veiculo", order_by="placa")
    seats = fetch_rows("assento", order_by="numero")
    passages = fetch_rows("passagem")
    catalogs = fetch_rows("catalogo")
    terminals_data = fetch_rows("terminal")
except Exception as error:
    st.error(f"Não foi possível carregar o painel: {error_message(error)}")
    st.stop()

terminals = {str(row["sigla"]): row for row in terminals_data if row.get("sigla")}
catalog_by_code = {str(row["codigo"]): row for row in catalogs if row.get("codigo")}
seats_by_vehicle: dict[str, list[dict[str, Any]]] = {}
for seat in seats:
    seats_by_vehicle.setdefault(str(seat.get("placa_veiculo")), []).append(seat)

now = datetime.now(timezone.utc)
upcoming: list[dict[str, Any]] = []
available_seat_total = 0
for trip in trips:
    if trip.get("status") != "programada" or not trip.get("partida"):
        continue
    departure = pd.to_datetime(trip["partida"], errors="coerce", utc=True)
    if pd.isna(departure) or departure.to_pydatetime() < now:
        continue

    catalog = catalog_by_code.get(str(trip.get("codigo_catalogo")), {})
    trip_seats = seats_by_vehicle.get(str(trip.get("placa_veiculo")), [])
    occupied = {
        str(passage.get("numero_assento"))
        for passage in passages
        if str(passage.get("codigo_catalogo")) == str(trip.get("codigo_catalogo"))
        and str(passage.get("num_viagem")) == str(trip.get("num_viagem"))
        and passage.get("status") != "cancelada"
    }
    used = sum(str(seat.get("numero")) in occupied for seat in trip_seats)
    free = max(len(trip_seats) - used, 0)
    available_seat_total += free
    upcoming.append(
        {
            "Trecho": _route_names(catalog, terminals),
            "Partida": trip.get("partida"),
            "Chegada": trip.get("chegada"),
            "Viagem": f"{trip.get('codigo_catalogo')} / {trip.get('num_viagem')}",
            "Veículo": trip.get("placa_veiculo"),
            "Tarifa base (R$)": trip.get("preco_base"),
            "Assentos livres": free,
            "Assentos ocupados": used,
        }
    )

fleet_seats = sum(
    int(vehicle.get("capacidade") or len(seats_by_vehicle.get(str(vehicle.get("placa")), [])))
    for vehicle in vehicles
)
revenue = sum(float(purchase.get("valor_total") or 0) for purchase in purchases)

col1, col2, col3, col4, col5, col6 = st.columns(6)
col1.metric("Viagens programadas", sum(row.get("status") == "programada" for row in trips))
col2.metric("Frota cadastrada", len(vehicles))
col3.metric("Poltronas na frota", fleet_seats)
col4.metric("Poltronas livres (próximas viagens)", available_seat_total)
col5.metric("Compras realizadas", len(purchases))
col6.metric("Faturamento total", f"R$ {revenue:,.2f}")

st.divider()
st.subheader("Próximas partidas")
if upcoming:
    upcoming.sort(key=lambda row: str(row["Partida"]))
    st.dataframe(pd.DataFrame(upcoming), width="stretch", hide_index=True)
else:
    st.info("Não há viagens programadas futuras.")
