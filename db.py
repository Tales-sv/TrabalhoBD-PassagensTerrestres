from __future__ import annotations

import hashlib
import json
from typing import Any

import streamlit as st
from supabase import Client, create_client


@st.cache_resource
def get_supabase() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets.get("SUPABASE_PUBLISHABLE_KEY") or st.secrets["SUPABASE_KEY"]
    return create_client(url, key)


def fetch_rows(
    table: str,
    *,
    select: str = "*",
    order_by: str | None = None,
    limit: int = 1000,
) -> list[dict[str, Any]]:
    query = get_supabase().table(table).select(select)
    if order_by:
        query = query.order(order_by)
    return query.limit(limit).execute().data or []


def error_message(error: Exception) -> str:
    message = str(error).strip()
    return message or error.__class__.__name__


def key_columns(table: str, row: dict[str, Any]) -> list[str]:
    candidates = {
        "empresa": [["cnpj"]],
        "veiculo": [["placa"]],
        "assento": [["placa_veiculo", "numero"]],
        "terminal": [["sigla"]],
        "catalogo": [["codigo"]],
        "viagem": [["codigo_catalogo", "num_viagem"]],
        "pessoa": [["cpf"]],
        "compra": [
            ["numero_compra"],
            ["num_compra"],
            ["id_compra"],
            ["codigo_compra"],
            ["compra_id"],
            ["id"],
        ],
        "passagem": [
            ["numero_passagem"],
            ["num_passagem"],
            ["id_passagem"],
            ["codigo_passagem"],
            ["numero_bilhete"],
            ["num_bilhete"],
            ["id_bilhete"],
            ["passagem_id"],
            [
                "numero_compra",
                "codigo_catalogo",
                "num_viagem",
                "numero_assento",
            ],
            [
                "numero_compra",
                "codigo_catalogo",
                "num_viagem",
                "numero_assento",
                "cpf_passageiro",
            ],
            ["num_compra", "codigo_catalogo", "num_viagem", "numero_assento"],
            [
                "num_compra",
                "codigo_catalogo",
                "num_viagem",
                "numero_assento",
                "cpf_passageiro",
            ],
        ],
    }
    for candidate in candidates.get(table, []):
        if all(column in row for column in candidate):
            return candidate
    return []


def key_label(table: str, row: dict[str, Any]) -> str:
    columns = key_columns(table, row)
    if columns:
        return " | ".join(str(row[column]) for column in columns)
    digest = hashlib.sha1(
        json.dumps(row, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()[:8]
    return f"Registro {digest}"


def apply_key(query: Any, table: str, row: dict[str, Any]) -> Any:
    columns = key_columns(table, row)
    if not columns:
        columns = list(row)
    for column in columns:
        if row[column] is None:
            query = query.is_(column, "null")
        else:
            query = query.eq(column, row[column])
    return query
