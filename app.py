from __future__ import annotations

import base64
import json
import io
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import requests
import streamlit as st

REPO = st.secrets.get("GITHUB_REPO", "evandrojr0758/10sul-estoque-cocb-dados")
DATA_PATH = "dados/estoque_cocb.json"
DATA_BRANCH = st.secrets.get("GITHUB_DATA_BRANCH", "main")
GITHUB_TOKEN = st.secrets.get("GITHUB_TOKEN", "")
APP_PASSWORD = st.secrets.get("APP_PASSWORD", "")
UNIDADES_PADRAO = ["ARA", "MUC", "COCB", "NAM"]

st.set_page_config(page_title="Estoque Socorro — COCB", page_icon="📦", layout="wide")

def api_headers():
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

def local_data():
    caminho = Path(__file__).parent / DATA_PATH
    with caminho.open("r", encoding="utf-8") as f:
        return json.load(f), None

@st.cache_data(ttl=20, show_spinner=False)
def remote_data():
    url = f"https://api.github.com/repos/{REPO}/contents/{DATA_PATH}"
    r = requests.get(url, headers=api_headers(), params={"ref": DATA_BRANCH}, timeout=30)
    r.raise_for_status()
    payload = r.json()
    raw = base64.b64decode(payload["content"])
    return json.loads(raw.decode("utf-8")), payload["sha"]

def load_data():
    if GITHUB_TOKEN:
        return remote_data()
    return local_data()

def save_data(data, sha):
    if not GITHUB_TOKEN:
        raise RuntimeError("Falta configurar GITHUB_TOKEN nos Secrets da Streamlit.")
    url = f"https://api.github.com/repos/{REPO}/contents/{DATA_PATH}"
    body = {
        "message": "Atualiza dados do Estoque Socorro",
        "content": base64.b64encode(
            json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
        ).decode("ascii"),
        "branch": DATA_BRANCH,
        "sha": sha,
    }
    r = requests.put(url, headers=api_headers(), json=body, timeout=30)
    r.raise_for_status()
    remote_data.clear()

def unit_names(data):
    names = set(UNIDADES_PADRAO)
    for item in data.get("itens", {}).values():
        names.update((item.get("unidades") or {}).keys())
    return sorted(names)

def ensure_unit(item, unidade):
    item.setdefault("unidades", {})
    item["unidades"].setdefault(
        unidade, {"saldo": 0, "estoque_inicial": 0, "minimo": 0, "maximo": 0}
    )
    return item["unidades"][unidade]

def update_totals(item):
    unidades = item.get("unidades") or {}
    for key in ("saldo", "estoque_inicial", "minimo", "maximo"):
        item[key] = sum(float(v.get(key, 0) or 0) for v in unidades.values())

def item_frame(data, unidade):
    rows = []
    for ni, item in (data.get("itens") or {}).items():
        u = (item.get("unidades") or {}).get(unidade, {})
        saldo = float(u.get("saldo", 0) or 0)
        minimo = float(u.get("minimo", 0) or 0)
        maximo = float(u.get("maximo", 0) or 0)
        rows.append({
            "NI": str(ni),
            "Descrição": item.get("descricao", ""),
            "Saldo": saldo,
            "Mínimo": minimo,
            "Máximo": maximo,
            "Situação": "REPOR" if saldo <= minimo else "OK",
        })
    return pd.DataFrame(rows)

def movement_frame(data, unidade=None):
    rows = data.get("movimentos") or []
    if unidade:
        rows = [m for m in rows if m.get("unidade") == unidade]
    return pd.DataFrame(rows)

def gate():
    if not APP_PASSWORD:
        st.error("Acesso ainda não configurado.")
        st.info("O responsável deve definir APP_PASSWORD e GITHUB_TOKEN nos Secrets da Streamlit antes de liberar este aplicativo.")
        st.stop()
    if st.session_state.get("estoque_auth"):
        return
    st.title("Estoque Socorro — COCB")
    senha = st.text_input("Senha de acesso", type="password")
    if st.button("Entrar", type="primary"):
        if senha and senha == APP_PASSWORD:
            st.session_state["estoque_auth"] = True
            st.rerun()
        st.error("Senha incorreta.")
    st.stop()

def set_query_page(page):
    try:
        st.query_params["acesso"] = page
    except Exception:
        pass

gate()
try:
    data, sha = load_data()
except Exception as exc:
    st.error("Não consegui carregar a base do estoque.")
    st.caption(f"Detalhe: {exc}")
    st.stop()

if not isinstance(data.get("itens"), dict):
    data["itens"] = {}
if not isinstance(data.get("movimentos"), list):
    data["movimentos"] = []

acesso = str(st.query_params.get("acesso", st.query_params.get("pagina", "painel"))).lower()
pagina_inicial = "Movimentação" if "moviment" in acesso else "Painel"
st.title("📦 Estoque Socorro — COCB")
st.caption("Base de itens e movimentações recuperada do repositório do estoque.")

with st.sidebar:
    st.header("Navegação")
    pagina = st.radio(
        "Tela",
        ["Painel", "Movimentação", "Cadastro de itens", "Histórico e exportação"],
        index=["Painel", "Movimentação", "Cadastro de itens", "Histórico e exportação"].index(pagina_inicial),
    )
    unidade = st.selectbox("Unidade", unit_names(data), index=unit_names(data).index("COCB") if "COCB" in unit_names(data) else 0)
    if not GITHUB_TOKEN:
        st.warning("Modo de consulta. Para gravar alterações, configure GITHUB_TOKEN nos Secrets.")

if pagina == "Painel":
    df = item_frame(data, unidade)
    if df.empty:
        st.info("Nenhum item cadastrado.")
    else:
        baixo = df[df["Situação"] == "REPOR"]
        c1, c2, c3 = st.columns(3)
        c1.metric("Itens cadastrados", len(df))
        c2.metric("Itens para repor", len(baixo))
        c3.metric("Unidades em estoque", int(df["Saldo"].sum()))
        st.subheader(f"Saldo atual — {unidade}")
        st.dataframe(df, use_container_width=True, hide_index=True)
        if not baixo.empty:
            st.subheader("Itens no mínimo ou abaixo")
            st.dataframe(baixo, use_container_width=True, hide_index=True)

elif pagina == "Movimentação":
    st.subheader(f"Registrar movimentação — {unidade}")
    itens = data["itens"]
    if not itens:
        st.info("Cadastre um item antes de movimentar.")
    else:
        ni_sel = st.selectbox("Item", list(itens.keys()), format_func=lambda n: f"{n} — {itens[n].get('descricao','')}")
        item = itens[ni_sel]
        u = (item.get("unidades") or {}).get(unidade, {})
        st.caption(f"Saldo atual: {float(u.get('saldo', 0) or 0):g}")
        with st.form("form_movimentacao", clear_on_submit=True):
            tipo = st.selectbox("Tipo", ["ENTRADA", "SAÍDA", "INVENTÁRIO"])
            quantidade = st.number_input("Quantidade", min_value=0.0, step=1.0)
            go = st.text_input("GO / frota (quando aplicável)")
            usuario = st.selectbox("Responsável", data.get("usuarios") or ["Não informado"])
            observacao = st.text_input("Observação")
            salvar = st.form_submit_button("Registrar")
        if salvar:
            if quantidade <= 0:
                st.error("Informe uma quantidade maior que zero.")
            elif not GITHUB_TOKEN:
                st.error("O aplicativo ainda não está conectado ao repositório para salvar.")
            else:
                u = ensure_unit(item, unidade)
                saldo_ant = float(u.get("saldo", 0) or 0)
                if tipo == "ENTRADA":
                    saldo_novo = saldo_ant + quantidade
                elif tipo == "SAÍDA":
                    if quantidade > saldo_ant:
                        st.error("A quantidade de saída é maior que o saldo disponível.")
                        st.stop()
                    saldo_novo = saldo_ant - quantidade
                else:
                    saldo_novo = quantidade
                u["saldo"] = saldo_novo
                update_totals(item)
                data["movimentos"].append({
                    "data_hora": datetime.now(timezone.utc).isoformat(),
                    "ni": str(ni_sel),
                    "descricao": item.get("descricao", ""),
                    "unidade": unidade,
                    "movimento": tipo,
                    "quantidade": quantidade,
                    "saldo_apos": saldo_novo,
                    "primeira_entrada": bool(tipo == "ENTRADA" and saldo_ant == 0),
                    "go_carreta": go.strip(),
                    "observacao": observacao.strip(),
                    "usuario": usuario,
                })
                try:
                    save_data(data, sha)
                    st.success("Movimentação registrada.")
                    st.rerun()
                except Exception as exc:
                    st.error("Não foi possível salvar a movimentação.")
                    st.caption(f"Detalhe: {exc}")

elif pagina == "Cadastro de itens":
    st.subheader("Cadastrar ou ajustar item")
    itens = data["itens"]
    modo = st.radio("Ação", ["Novo item", "Editar item"], horizontal=True)
    if modo == "Editar item" and not itens:
        st.info("Não há itens para editar.")
    else:
        ni_existente = st.selectbox(
            "Selecione o NI",
            list(itens.keys()) if itens else [""],
            format_func=lambda n: f"{n} — {itens.get(n, {}).get('descricao','')}" if n else "Selecione",
            disabled=(modo == "Novo item"),
        )
        ni_atual = ni_existente if modo == "Editar item" else ""
        item_atual = itens.get(ni_atual, {}) if ni_atual else {}
        with st.form("form_item"):
            ni = st.text_input("NI / código", value=ni_atual)
            descricao = st.text_input("Descrição", value=item_atual.get("descricao", ""))
            minimo = st.number_input("Mínimo para a unidade selecionada", min_value=0.0, value=float((item_atual.get("unidades", {}).get(unidade, {}) or {}).get("minimo", 0)), step=1.0)
            maximo = st.number_input("Máximo para a unidade selecionada", min_value=0.0, value=float((item_atual.get("unidades", {}).get(unidade, {}) or {}).get("maximo", 0)), step=1.0)
            salvar_item = st.form_submit_button("Salvar item")
        if salvar_item:
            ni = ni.strip()
            if not ni or not descricao.strip():
                st.error("Preencha NI e descrição.")
            elif modo == "Novo item" and ni in itens:
                st.error("Esse NI já está cadastrado.")
            elif not GITHUB_TOKEN:
                st.error("O aplicativo ainda está em modo de consulta.")
            else:
                item = itens.setdefault(ni, {"descricao": descricao.strip(), "estoque_inicial": 0, "saldo": 0, "minimo": 0, "maximo": 0, "unidades": {}})
                item["descricao"] = descricao.strip()
                u = ensure_unit(item, unidade)
                u["minimo"] = minimo
                u["maximo"] = maximo
                update_totals(item)
                try:
                    save_data(data, sha)
                    st.success("Item salvo.")
                    st.rerun()
                except Exception as exc:
                    st.error("Não foi possível salvar o item.")
                    st.caption(f"Detalhe: {exc}")

else:
    st.subheader(f"Histórico de movimentações — {unidade}")
    df = movement_frame(data, unidade)
    if df.empty:
        st.info("Não há movimentações para esta unidade.")
    else:
        df = df.sort_values("data_hora", ascending=False, na_position="last")
        tipos = ["Todos"] + sorted(str(x) for x in df["movimento"].dropna().unique())
        filtro_tipo = st.selectbox("Filtrar por tipo", tipos)
        if filtro_tipo != "Todos":
            df = df[df["movimento"] == filtro_tipo]
        pesquisa = st.text_input("Filtrar por NI, descrição ou GO")
        if pesquisa:
            mask = df.astype(str).apply(lambda col: col.str.contains(pesquisa, case=False, na=False)).any(axis=1)
            df = df[mask]
        st.dataframe(df, use_container_width=True, hide_index=True)
        excel_buffer = io.BytesIO()
        df.to_excel(excel_buffer, index=False, engine="openpyxl")
        st.download_button("Baixar Excel", data=excel_buffer.getvalue(), file_name=f"estoque_{unidade}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
