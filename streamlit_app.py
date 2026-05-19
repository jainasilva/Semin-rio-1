from __future__ import annotations

import json
import uuid
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REGISTROS_FILE = DATA_DIR / "registros_residuos.json"

TIPOS_RESIDUO = [
    "Cinzas (CAL) industriais",
    "Lodo biologico",
    "Oleos lubrificantes",
    "Residuos quimicos",
    "Residuos reciclaveis",
    "Biomassa",
    "Solo contaminado",
    "Absorventes e EPIs contaminados",
]

CLASSES_RESIDUO = ["Classe I", "Classe IIA", "Classe IIB"]

DESTINACOES = [
    "Reciclagem",
    "Coprocessamento",
    "Reaproveitamento energetico",
    "Aterro industrial licenciado",
    "Tratamento externo especializado",
]

STATUS_REGISTRO = [
    "Aguardando coleta",
    "Em transporte",
    "Destinado",
    "Nao conformidade",
]

SAMPLE_REGISTROS = [
    {
        "id": "r1",
        "data": "2026-05-10",
        "tipo": "Cinzas (CAL) industriais",
        "classe": "Classe IIA",
        "origem": "Caldeira de recuperacao",
        "quantidade": 850.0,
        "destino": "Reaproveitamento energetico",
        "status": "Destinado",
    },
    {
        "id": "r2",
        "data": "2026-05-11",
        "tipo": "Residuos reciclaveis",
        "classe": "Classe IIB",
        "origem": "Area administrativa",
        "quantidade": 210.0,
        "destino": "Reciclagem",
        "status": "Destinado",
    },
    {
        "id": "r3",
        "data": "2026-05-12",
        "tipo": "Oleos lubrificantes",
        "classe": "Classe I",
        "origem": "Oficina mecanica",
        "quantidade": 120.0,
        "destino": "Tratamento externo especializado",
        "status": "Em transporte",
    },
    {
        "id": "r4",
        "data": "2026-05-13",
        "tipo": "Lodo biologico",
        "classe": "Classe IIA",
        "origem": "ETE industrial",
        "quantidade": 430.0,
        "destino": "Coprocessamento",
        "status": "Aguardando coleta",
    },
]

CORES_GRAFICOS = [
    "#0ea5e9",
    "#22c55e",
    "#06b6d4",
    "#10b981",
    "#38bdf8",
    "#4ade80",
]

RELATORIO_PRAD = {
    "indicadores": [
        ("Area total degradada", "14,2 ha"),
        ("Area em recuperacao", "9,8 ha"),
        ("Indice de cobertura vegetal", "68%"),
        ("Meta de sobrevivencia de mudas", "> 85%"),
    ],
    "diagnostico": [
        "Presenca de processos erosivos lineares em trechos de talude.",
        "Compactacao superficial em acessos operacionais desativados.",
        "Necessidade de reforco na drenagem e no controle de sedimentos.",
    ],
    "metas": [
        "Estabilizar 100% dos focos erosivos prioritarios em ate 6 meses.",
        "Restabelecer cobertura vegetal em no minimo 90% da area critica.",
        "Reduzir em 80% o carreamento de sedimentos para drenagens adjacentes.",
    ],
    "acoes": [
        ("Reconformacao de taludes", "Engenharia ambiental", "Alta", "Em andamento"),
        ("Implantacao de canaletas e dissipadores", "Infraestrutura", "Alta", "Planejada"),
        ("Plantio de especies nativas", "Equipe florestal", "Media", "Em andamento"),
        ("Monitoramento semestral de solo e agua", "Laboratorio", "Media", "Planejada"),
    ],
}


def aplicar_tema_css(tema: str) -> None:
    if tema == "dark":
        fundo = "#0b1324"
        cartao = "#13203a"
        texto = "#e2e8f0"
        borda = "#1d4ed8"
        subtexto = "#94a3b8"
    else:
        fundo = "#f0fdf4"
        cartao = "#ffffff"
        texto = "#0f172a"
        borda = "#0ea5e9"
        subtexto = "#334155"

    st.markdown(
        f"""
        <style>
            .stApp {{ background: linear-gradient(135deg, {fundo}, #e0f2fe); color: {texto}; }}
            .block-container {{ padding-top: 1.3rem; padding-bottom: 2rem; }}
            .app-card {{
                background: {cartao};
                border: 1px solid {borda};
                border-radius: 14px;
                padding: 16px;
                margin-bottom: 12px;
            }}
            .subtle {{ color: {subtexto}; }}
            .stButton > button {{ border-radius: 10px; }}
            .stMetric {{
                background: {cartao};
                border: 1px solid {borda};
                border-radius: 12px;
                padding: 8px;
            }}
            h1, h2, h3 {{ letter-spacing: 0.2px; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def carregar_registros() -> list[dict]:
    if REGISTROS_FILE.exists():
        try:
            data = json.loads(REGISTROS_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except (json.JSONDecodeError, OSError):
            pass

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REGISTROS_FILE.write_text(json.dumps(SAMPLE_REGISTROS, ensure_ascii=False, indent=2), encoding="utf-8")
    return SAMPLE_REGISTROS.copy()


def salvar_registros(registros: list[dict]) -> tuple[bool, str]:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        REGISTROS_FILE.write_text(json.dumps(registros, ensure_ascii=False, indent=2), encoding="utf-8")
        return True, ""
    except OSError as exc:
        return False, str(exc)


def registros_para_df(registros: list[dict]) -> pd.DataFrame:
    if not registros:
        return pd.DataFrame(columns=["id", "data", "tipo", "classe", "origem", "quantidade", "destino", "status"])

    df = pd.DataFrame(registros).copy()
    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce").fillna(0.0)
    df["data"] = pd.to_datetime(df["data"], errors="coerce")
    df = df.sort_values("data", ascending=False)
    return df


def formatar_data_br(valor: pd.Timestamp | None) -> str:
    if pd.isna(valor):
        return "-"
    return valor.strftime("%d/%m/%Y")


def obter_registro_por_id(registros: list[dict], registro_id: str | None) -> dict | None:
    if not registro_id:
        return None
    for registro in registros:
        if registro.get("id") == registro_id:
            return registro
    return None


def exibir_dashboard(df: pd.DataFrame) -> None:
    st.subheader("Dashboard de Indicadores")

    if df.empty:
        st.info("Sem registros para gerar indicadores. Cadastre ao menos um resíduo.")
        return

    total_registros = len(df)
    total_kg = float(df["quantidade"].sum())
    media_kg = float(df["quantidade"].mean())
    destinado_pct = float((df["status"] == "Destinado").mean() * 100)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Registros", f"{total_registros}")
    k2.metric("Volume total", f"{total_kg:,.1f} kg")
    k3.metric("Media por registro", f"{media_kg:,.1f} kg")
    k4.metric("Taxa destinado", f"{destinado_pct:.1f}%")

    graf1, graf2 = st.columns(2)

    with graf1:
        destino_df = df.groupby("destino", as_index=False)["quantidade"].sum().sort_values("quantidade", ascending=False)
        fig_destino = px.pie(
            destino_df,
            names="destino",
            values="quantidade",
            hole=0.5,
            color_discrete_sequence=CORES_GRAFICOS,
            title="Destinacao por volume (kg)",
        )
        fig_destino.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig_destino, use_container_width=True)

    with graf2:
        status_df = df.groupby("status", as_index=False).size().rename(columns={"size": "registros"})
        fig_status = px.bar(
            status_df,
            x="status",
            y="registros",
            color="status",
            color_discrete_sequence=CORES_GRAFICOS,
            title="Status dos registros",
        )
        fig_status.update_layout(showlegend=False, xaxis_title="", yaxis_title="Registros")
        st.plotly_chart(fig_status, use_container_width=True)

    classe_df = df.groupby("classe", as_index=False)["quantidade"].sum().sort_values("quantidade", ascending=False)
    fig_classe = px.bar(
        classe_df,
        x="classe",
        y="quantidade",
        color="classe",
        color_discrete_sequence=CORES_GRAFICOS,
        title="Volume por classe de resíduo",
    )
    fig_classe.update_layout(showlegend=False, xaxis_title="", yaxis_title="kg")
    st.plotly_chart(fig_classe, use_container_width=True)

    mensal = (
        df.assign(mes=df["data"].dt.to_period("M").astype(str))
        .groupby("mes", as_index=False)["quantidade"]
        .sum()
        .sort_values("mes")
    )
    fig_mensal = px.line(
        mensal,
        x="mes",
        y="quantidade",
        markers=True,
        title="Tendencia mensal de geracao (kg)",
        color_discrete_sequence=["#0ea5e9"],
    )
    fig_mensal.update_layout(xaxis_title="Mes", yaxis_title="kg")
    st.plotly_chart(fig_mensal, use_container_width=True)


def exibir_relatorio_prad() -> None:
    st.subheader("Relatorio de Recuperacao de Area Degradada (PRAD)")

    c1, c2, c3, c4 = st.columns(4)
    cards = [c1, c2, c3, c4]
    for idx, (titulo, valor) in enumerate(RELATORIO_PRAD["indicadores"]):
        cards[idx].metric(titulo, valor)

    d1, d2 = st.columns(2)
    with d1:
        st.markdown("**Diagnostico tecnico**")
        for item in RELATORIO_PRAD["diagnostico"]:
            st.write(f"- {item}")
    with d2:
        st.markdown("**Objetivos e metas**")
        for item in RELATORIO_PRAD["metas"]:
            st.write(f"- {item}")

    acoes_df = pd.DataFrame(RELATORIO_PRAD["acoes"], columns=["Acao", "Responsavel", "Prioridade", "Status"])
    st.markdown("**Plano de acao**")
    st.dataframe(acoes_df, use_container_width=True, hide_index=True)


def main() -> None:
    st.set_page_config(page_title="Gestao de Residuos", page_icon="♻", layout="wide")

    if "tema" not in st.session_state:
        st.session_state.tema = "light"
    if "registros" not in st.session_state:
        st.session_state.registros = carregar_registros()
    if "editando_id" not in st.session_state:
        st.session_state.editando_id = None
    if "flash" not in st.session_state:
        st.session_state.flash = ""

    aplicar_tema_css(st.session_state.tema)

    topo1, topo2 = st.columns([0.82, 0.18])
    with topo1:
        st.title("Gestao de Residuos Industriais")
        st.caption("Cadastro, indicadores ambientais e relatorio PRAD em um unico app.")
    with topo2:
        t1, t2 = st.columns(2)
        if t1.button("☀", use_container_width=True, help="Tema claro"):
            st.session_state.tema = "light"
            st.rerun()
        if t2.button("🌙", use_container_width=True, help="Tema escuro"):
            st.session_state.tema = "dark"
            st.rerun()

    if st.session_state.flash:
        st.success(st.session_state.flash)
        st.session_state.flash = ""

    abas = st.tabs(["Cadastro", "Dashboard", "Relatorio PRAD"])

    with abas[0]:
        st.subheader("Registro de novos residuos")

        editando = obter_registro_por_id(st.session_state.registros, st.session_state.editando_id)
        padrao_data = date.today()
        padrao_tipo = TIPOS_RESIDUO[0]
        padrao_classe = CLASSES_RESIDUO[0]
        padrao_origem = ""
        padrao_quantidade = 0.0
        padrao_destino = DESTINACOES[0]
        padrao_status = STATUS_REGISTRO[0]

        if editando:
            try:
                padrao_data = date.fromisoformat(str(editando.get("data", date.today().isoformat())))
            except ValueError:
                padrao_data = date.today()
            padrao_tipo = editando.get("tipo", padrao_tipo)
            padrao_classe = editando.get("classe", padrao_classe)
            padrao_origem = editando.get("origem", "")
            padrao_quantidade = float(editando.get("quantidade", 0.0))
            padrao_destino = editando.get("destino", padrao_destino)
            padrao_status = editando.get("status", padrao_status)
            st.info("Modo edicao ativo. Atualize os campos e clique em salvar.")

        with st.form("form_residuos", clear_on_submit=False):
            f1, f2, f3 = st.columns(3)
            data_registro = f1.date_input("Data", value=padrao_data)
            tipo = f2.selectbox(
                "Tipo de residuo",
                TIPOS_RESIDUO,
                index=TIPOS_RESIDUO.index(padrao_tipo) if padrao_tipo in TIPOS_RESIDUO else 0,
            )
            classe = f3.selectbox(
                "Classe",
                CLASSES_RESIDUO,
                index=CLASSES_RESIDUO.index(padrao_classe) if padrao_classe in CLASSES_RESIDUO else 0,
            )

            f4, f5, f6 = st.columns(3)
            origem = f4.text_input("Origem / Setor", value=padrao_origem)
            quantidade = f5.number_input("Quantidade (kg)", min_value=0.0, value=padrao_quantidade, step=0.1)
            destino = f6.selectbox(
                "Destinacao",
                DESTINACOES,
                index=DESTINACOES.index(padrao_destino) if padrao_destino in DESTINACOES else 0,
            )

            status = st.selectbox(
                "Status",
                STATUS_REGISTRO,
                index=STATUS_REGISTRO.index(padrao_status) if padrao_status in STATUS_REGISTRO else 0,
            )

            salvar = st.form_submit_button("Salvar registro", type="primary", use_container_width=True)

        if salvar:
            if not origem.strip():
                st.error("Preencha o campo de origem/setor antes de salvar.")
            else:
                novo_registro = {
                    "id": editando["id"] if editando else str(uuid.uuid4()),
                    "data": data_registro.isoformat(),
                    "tipo": tipo,
                    "classe": classe,
                    "origem": origem.strip(),
                    "quantidade": float(quantidade),
                    "destino": destino,
                    "status": status,
                }

                if editando:
                    atualizados = []
                    for registro in st.session_state.registros:
                        if registro.get("id") == editando["id"]:
                            atualizados.append(novo_registro)
                        else:
                            atualizados.append(registro)
                    st.session_state.registros = atualizados
                    st.session_state.editando_id = None
                    st.session_state.flash = "Registro atualizado com sucesso."
                else:
                    st.session_state.registros.append(novo_registro)
                    st.session_state.flash = "Registro salvo com sucesso."

                ok, erro = salvar_registros(st.session_state.registros)
                if not ok:
                    st.error(f"Registro salvo na sessao, mas nao foi possivel gravar em arquivo: {erro}")
                st.rerun()

        ac1, ac2 = st.columns([0.2, 0.8])
        if ac1.button("Cancelar edicao", use_container_width=True, disabled=st.session_state.editando_id is None):
            st.session_state.editando_id = None
            st.rerun()

        st.markdown("---")
        st.subheader("Registros cadastrados")

        df = registros_para_df(st.session_state.registros)

        p1, p2 = st.columns(2)
        termo_busca = p1.text_input("Buscar por tipo, origem ou destinacao")
        filtro_status = p2.selectbox("Filtrar por status", ["Todos"] + STATUS_REGISTRO)

        if termo_busca.strip():
            termo = termo_busca.strip().lower()
            mascara = (
                df["tipo"].str.lower().str.contains(termo, na=False)
                | df["origem"].str.lower().str.contains(termo, na=False)
                | df["destino"].str.lower().str.contains(termo, na=False)
            )
            df = df[mascara]

        if filtro_status != "Todos":
            df = df[df["status"] == filtro_status]

        if df.empty:
            st.warning("Nenhum registro encontrado para os filtros aplicados.")
        else:
            tabela = df.copy()
            tabela["data"] = tabela["data"].apply(formatar_data_br)
            st.dataframe(
                tabela[["data", "tipo", "classe", "origem", "quantidade", "destino", "status"]],
                use_container_width=True,
                hide_index=True,
            )

            registros_opcoes = df["id"].tolist()
            selecionado = st.selectbox(
                "Selecionar registro para editar ou excluir",
                registros_opcoes,
                format_func=lambda rid: (
                    f"{formatar_data_br(df.loc[df['id'] == rid, 'data'].iloc[0])} | "
                    f"{df.loc[df['id'] == rid, 'tipo'].iloc[0]} | "
                    f"{df.loc[df['id'] == rid, 'origem'].iloc[0]}"
                ),
            )

            b1, b2 = st.columns(2)
            if b1.button("Editar selecionado", use_container_width=True):
                st.session_state.editando_id = selecionado
                st.rerun()

            if b2.button("Excluir selecionado", use_container_width=True):
                st.session_state.registros = [
                    item for item in st.session_state.registros if item.get("id") != selecionado
                ]
                ok, erro = salvar_registros(st.session_state.registros)
                if ok:
                    st.session_state.flash = "Registro excluido com sucesso."
                    st.session_state.editando_id = None
                    st.rerun()
                else:
                    st.error(f"Falha ao excluir em arquivo: {erro}")

    with abas[1]:
        exibir_dashboard(registros_para_df(st.session_state.registros))

    with abas[2]:
        exibir_relatorio_prad()


if __name__ == "__main__":
    main()
