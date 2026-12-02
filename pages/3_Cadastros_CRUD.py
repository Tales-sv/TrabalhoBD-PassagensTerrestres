from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import streamlit as st

from db import apply_key, error_message, fetch_rows, get_supabase, key_columns, key_label

st.set_page_config(page_title="Cadastros CRUD", page_icon="🗂️", layout="wide")
st.title("Cadastros gerais — CRUD")
st.caption("Inclusão, consulta, alteração e remoção das nove tabelas do sistema.")

supabase = get_supabase()
PAYMENT_METHODS = ["pix", "cartao_credito", "cartao_debito", "dinheiro", "boleto"]
STATUSES = ["programada", "cancelada", "realizada"]
PASSAGE_STATUSES = ["ativa", "utilizada", "cancelada"]
CLASSES = ["convencional", "executivo", "leito"]

TABLES: dict[str, dict[str, Any]] = {
    "empresa": {
        "label": "Empresas",
        "fields": [("cnpj", "text"), ("nome", "text")],
        "keys": ["cnpj"],
        "order": "nome",
    },
    "veiculo": {
        "label": "Veículos",
        "fields": [("placa", "text"), ("modelo", "text"), ("cnpj_empresa", "empresa")],
        "keys": ["placa"],
        "order": "placa",
    },
    "assento": {
        "label": "Assentos",
        "fields": [("placa_veiculo", "veiculo"), ("numero", "text"), ("classe", "classe")],
        "keys": ["placa_veiculo", "numero"],
        "order": "numero",
    },
    "terminal": {
        "label": "Terminais",
        "fields": [("sigla", "text"), ("nome", "text"), ("endereco", "text")],
        "keys": ["sigla"],
        "order": "sigla",
    },
    "catalogo": {
        "label": "Catálogo de trechos",
        "fields": [
            ("codigo", "text"),
            ("sigla_origem", "terminal"),
            ("sigla_destino", "terminal"),
        ],
        "keys": ["codigo"],
        "order": "codigo",
    },
    "viagem": {
        "label": "Viagens",
        "fields": [
            ("codigo_catalogo", "catalogo"),
            ("num_viagem", "text"),
            ("placa_veiculo", "veiculo"),
            ("partida", "datetime"),
            ("chegada", "datetime"),
            ("preco_base", "money"),
            ("status", "trip_status"),
        ],
        "keys": ["codigo_catalogo", "num_viagem"],
        "order": "partida",
    },
    "pessoa": {
        "label": "Pessoas",
        "fields": [
            ("cpf", "text"),
            ("nome", "text"),
            ("data_nasc", "date"),
            ("email", "text"),
            ("telefone", "text"),
        ],
        "keys": ["cpf"],
        "order": "nome",
    },
    "compra": {
        "label": "Compras",
        "fields": [("cpf_comprador", "pessoa"), ("forma_pagto", "payment")],
        "keys": [],
        "order": None,
    },
    "passagem": {
        "label": "Passagens",
        "fields": [
            ("codigo_catalogo", "catalogo"),
            ("num_viagem", "text"),
            ("cpf_passageiro", "pessoa"),
            ("placa_veiculo", "veiculo"),
            ("numero_assento", "text"),
            ("valor", "money"),
            ("status", "passage_status"),
        ],
        "keys": [],
        "order": None,
    },
}

def _choices(kind: str) -> list[tuple[str, Any]]:
    if kind == "classe":
        return [(value, value) for value in CLASSES]
    if kind == "trip_status":
        return [(value, value) for value in STATUSES]
    if kind == "passage_status":
        return [(value, value) for value in PASSAGE_STATUSES]
    if kind == "payment":
        return [(value, value) for value in PAYMENT_METHODS]
    if kind == "empresa":
        rows = fetch_rows("empresa", order_by="nome")
        return [(f"{row.get('nome')} ({row.get('cnpj')})", row.get("cnpj")) for row in rows]
    if kind == "veiculo":
        rows = fetch_rows("veiculo", order_by="placa")
        return [(f"{row.get('placa')} — {row.get('modelo')}", row.get("placa")) for row in rows]
    if kind == "terminal":
        rows = fetch_rows("terminal", order_by="sigla")
        return [(f"{row.get('sigla')} — {row.get('nome')}", row.get("sigla")) for row in rows]
    if kind == "catalogo":
        rows = fetch_rows("catalogo", order_by="codigo")
        return [(str(row.get("codigo")), row.get("codigo")) for row in rows]
    if kind == "pessoa":
        rows = fetch_rows("pessoa", order_by="nome")
        return [(f"{row.get('nome')} ({row.get('cpf')})", row.get("cpf")) for row in rows]
    return []


def _value_input(
    field: str,
    kind: str,
    current: Any,
    *,
    widget_key: str,
) -> Any:
    if kind in {
        "classe",
        "trip_status",
        "passage_status",
        "payment",
        "empresa",
        "veiculo",
        "terminal",
        "catalogo",
        "pessoa",
    }:
        options = _choices(kind)
        if current is not None and current not in [value for _, value in options]:
            options.append((str(current), current))
        if not options:
            st.warning(f"Cadastre primeiro os registros necessários para {field}.")
            return None
        values = [value for _, value in options]
        selected = current if current in values else values[0]
        return st.selectbox(
            field,
            values,
            index=values.index(selected),
            format_func=lambda value: next(label for label, option in options if option == value),
            key=widget_key,
        )
    if kind == "money":
        number = float(current or 0)
        return st.number_input(
            field,
            min_value=0.0,
            value=max(number, 0.0),
            step=5.0,
            format="%.2f",
            key=widget_key,
        )
    if kind == "date":
        if current:
            try:
                default_date = date.fromisoformat(str(current)[:10])
            except ValueError:
                default_date = date.today()
        else:
            default_date = date.today()
        selected_date = st.date_input(field, value=default_date, key=widget_key)
        return selected_date.isoformat()
    if kind == "datetime":
        return st.text_input(
            f"{field} (ISO 8601)",
            value=str(current or ""),
            placeholder="2026-12-01T14:30:00-03:00",
            key=widget_key,
        ).strip()
    return st.text_input(
        field,
        value="" if current is None else str(current),
        key=widget_key,
    ).strip()


def _record_data(
    table: str,
    record: dict[str, Any] | None,
    *,
    include_keys: bool,
    suffix: str,
) -> dict[str, Any]:
    config = TABLES[table]
    key_fields = config["keys"] or key_columns(table, record or {})
    result: dict[str, Any] = {}
    for field, kind in config["fields"]:
        if not include_keys and field in key_fields:
            continue
        current = (record or {}).get(field)
        value = _value_input(
            field,
            kind,
            current,
            widget_key=f"{table}_{suffix}_{field}",
        )
        result[field] = value
    return result


def _show_table(table: str) -> None:
    config = TABLES[table]
    st.subheader(config["label"])
    try:
        records = fetch_rows(table, order_by=config["order"])
    except Exception as error:
        st.error(f"Não foi possível consultar {table}: {error_message(error)}")
        return

    st.dataframe(pd.DataFrame(records), width="stretch", hide_index=True)
    if table in {"veiculo", "assento", "viagem"} and records:
        view_name = {"veiculo": "vw_veiculo"}.get(table)
        if view_name:
            try:
                st.caption("Capacidade calculada pela view vw_veiculo.")
                st.dataframe(
                    pd.DataFrame(fetch_rows(view_name, order_by="placa")),
                    width="stretch",
                    hide_index=True,
                )
            except Exception as error:
                st.warning(f"A view {view_name} não está disponível: {error_message(error)}")

    with st.expander(f"Incluir {config['label'].lower()}"):
        if table in {"compra", "passagem"}:
            st.info(
                "A inclusão de compras e passagens deve ocorrer pelo fluxo de venda, "
                "que grava ambas atomicamente através de realizar_compra."
            )
            st.caption("Para incluir, use Comprar passagem no menu lateral; a operação cria compra e bilhetes atomicamente.")
        else:
            with st.form(f"insert_{table}"):
                new_record = _record_data(table, None, include_keys=True, suffix="new")
                submit = st.form_submit_button("Incluir registro")
            if submit:
                if any(value is None for value in new_record.values()):
                    st.error("Preencha as referências obrigatórias antes de incluir.")
                elif any(value == "" for value in new_record.values()):
                    st.error("Os campos obrigatórios não podem ficar vazios.")
                else:
                    try:
                        supabase.table(table).insert(new_record).execute()
                        st.success("Registro incluído.")
                        st.rerun()
                    except Exception as error:
                        st.error(f"Não foi possível incluir: {error_message(error)}")

    if not records:
        st.info("Nenhum registro cadastrado.")
        return

    selected_label = st.selectbox(
        "Selecionar registro para editar ou excluir",
        [key_label(table, record) for record in records],
        key=f"select_{table}",
    )
    selected = records[[key_label(table, record) for record in records].index(selected_label)]

    with st.expander("Alterar registro selecionado"):
        with st.form(f"update_{table}"):
            updated = _record_data(table, selected, include_keys=False, suffix="edit")
            update_submit = st.form_submit_button("Salvar alterações")
        if update_submit:
            if any(value is None for value in updated.values()):
                st.error("Selecione valores válidos para todas as referências.")
            else:
                try:
                    query = apply_key(supabase.table(table).update(updated), table, selected)
                    query.execute()
                    st.success("Registro atualizado.")
                    st.rerun()
                except Exception as error:
                    st.error(f"Não foi possível atualizar: {error_message(error)}")

    with st.expander("Excluir registro selecionado"):
        st.warning("A exclusão pode ser impedida pelas regras de integridade e auditoria do banco.")
        confirm = st.checkbox(
            f"Confirmo a exclusão de {selected_label}",
            key=f"confirm_delete_{table}",
        )
        if st.button("Excluir registro", key=f"delete_{table}", disabled=not confirm):
            try:
                apply_key(supabase.table(table).delete(), table, selected).execute()
                st.success("Solicitação de exclusão executada.")
                st.rerun()
            except Exception as error:
                st.error(f"Não foi possível excluir: {error_message(error)}")


tabs = st.tabs(
    [
        "Empresas",
        "Frota e assentos",
        "Terminais e catálogo",
        "Viagens",
        "Pessoas",
        "Compras e passagens",
    ]
)
with tabs[0]:
    _show_table("empresa")
with tabs[1]:
    vehicle_tab, seat_tab = st.tabs(["Veículos", "Assentos"])
    with vehicle_tab:
        _show_table("veiculo")
    with seat_tab:
        _show_table("assento")
with tabs[2]:
    terminal_tab, catalog_tab = st.tabs(["Terminais", "Catálogo"])
    with terminal_tab:
        _show_table("terminal")
    with catalog_tab:
        _show_table("catalogo")
with tabs[3]:
    _show_table("viagem")
with tabs[4]:
    _show_table("pessoa")
with tabs[5]:
    purchase_tab, passage_tab = st.tabs(["Compras", "Passagens"])
    with purchase_tab:
        _show_table("compra")
    with passage_tab:
        _show_table("passagem")
