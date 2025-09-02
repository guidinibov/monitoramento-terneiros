# ================================
# Arquivo: app_terneiros.py
# Sistema Inteligente de Monitoramento de Terneiros
# ================================

import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="Monitoramento de Terneiros", layout="wide")
st.title("Sistema Inteligente de Acompanhamento de Terneiros")

# Upload de dados
uploaded_file = st.file_uploader("Escolha o CSV com os dados dos terneiros", type="csv")

if uploaded_file:
    df = pd.read_csv(uploaded_file, parse_dates=["date"])
    df = df.sort_values(by=["animal_id", "date"]).reset_index(drop=True)

    # Cálculos principais
    df["prev_weight"] = df.groupby("animal_id")["weight_kg"].shift(1)
    df["prev_date"] = df.groupby("animal_id")["date"].shift(1)
    df["days_diff"] = (df["date"] - df["prev_date"]).dt.days
    df["gmd"] = (df["weight_kg"] - df["prev_weight"]) / df["days_diff"]
    df["ca"] = df["feed_intake_kg"] / df["gmd"]
    df["weight_7d"] = df.groupby("animal_id")["weight_kg"].shift(7)
    df["delta_7d_%"] = ((df["weight_kg"] - df["weight_7d"]) / df["weight_7d"]) * 100

    # Alertas com cores
    def alerta_color(row):
        msgs = []
        color = "green"
        if pd.notnull(row["gmd"]) and row["gmd"] < 0.5:
            msgs.append("GMD baixo (<0.5 kg/dia)")
            color = "orange"
        if pd.notnull(row["delta_7d_%"]) and row["delta_7d_%"] < -3:
            msgs.append("Perda >3% em 7 dias")
            color = "red"
        if pd.notnull(row["temp_c"]):
            if row["temp_c"] < 18:
                msgs.append("Temperatura baixa (<18°C)")
                color = "orange" if color=="green" else color
            elif row["temp_c"] > 25:
                msgs.append("Temperatura alta (>25°C)")
                color = "orange" if color=="green" else color
        if not msgs:
            msgs.append("OK")
        return "; ".join(msgs), color

    alerta_results = df.apply(alerta_color, axis=1)
    df["alerta"] = [x[0] for x in alerta_results]
    df["alerta_color"] = [x[1] for x in alerta_results]

    # Mostrar tabela
    st.subheader("Indicadores e alertas")
    st.dataframe(df[["animal_id","date","weight_kg","feed_intake_kg","temp_c","gmd","ca","delta_7d_%","alerta"]])

    # Gráficos individuais de peso e GMD
    st.subheader("Peso ao longo do tempo por animal")
    for animal in df["animal_id"].unique():
        df_animal = df[df["animal_id"]==animal]
        st.line_chart(df_animal.set_index("date")["weight_kg"], height=200, use_container_width=True)

    st.subheader("GMD diário por animal")
    for animal in df["animal_id"].unique():
        df_animal = df[df["animal_id"]==animal]
        st.line_chart(df_animal.set_index("date")["gmd"], height=200, use_container_width=True)

    # Comparativos
    st.subheader("Comparativo de GMD médio por animal (últimos 7 dias)")
    df_recent = df.groupby("animal_id").tail(7)
    gmd_mean = df_recent.groupby("animal_id")["gmd"].mean()
    st.bar_chart(gmd_mean)

    st.subheader("Comparativo de Conversão Alimentar (CA) média")
    ca_mean = df_recent.groupby("animal_id")["ca"].mean()
    st.bar_chart(ca_mean)

    # Download do relatório
    csv = df.to_csv(index=False).encode('utf-8')
    st.download_button("Baixar relatório CSV", csv, "relatorio_terneiros.csv", "text/csv")

    st.success("Dashboard atualizado! Analise indicadores, alertas e gráficos para cada terneiro.")
