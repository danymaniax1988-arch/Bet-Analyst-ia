import streamlit as st
import pandas as pd
import os
import base64
from datetime import datetime, timedelta
from dati_motore import (
    scarica_palinsesto_espn_calcio,
    esegui_scansione_globale,
    badge_affidabilita,
    esegui_backtest_storico,
)
from schedine_view import mostra_generatore_schedine, mostra_sala_analisi
from registro import mostra_registro
from ia_analista import box_chiave_sidebar

icona_pagina = "logo.png" if os.path.exists("logo.png") else "🔥"

st.set_page_config(
    page_title="Bet Analyst IA — Edizione Calcio Pro",
    page_icon=icona_pagina,
    layout="wide",
    initial_sidebar_state="expanded",
)

def get_logo_base64(path):
    if os.path.exists(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return None

logo_b64 = get_logo_base64("logo.png")
img_html = (
    f'<img src="data:image/png;base64,{logo_b64}" style="height:82px; border-radius:14px; border:2px solid #FFB800; box-shadow: 0 0 22px rgba(255,184,0,0.85); margin-bottom:8px;"><br>'
    if logo_b64
    else ""
)

st.markdown("""
<style>
    @keyframes shimmerGlow {
        0% { background-position: -200% center; }
        100% { background-position: 200% center; }
    }

    .stApp {
        background-color: #030712 !important;
        background-image: 
            linear-gradient(rgba(0, 212, 255, 0.04) 1px, transparent 1px),
            linear-gradient(90deg, rgba(0, 212, 255, 0.04) 1px, transparent 1px),
            radial-gradient(circle at 12% 18%, rgba(0, 212, 255, 0.28) 0%, transparent 42%),
            radial-gradient(circle at 88% 82%, rgba(255, 184, 0, 0.22) 0%, transparent 45%),
            radial-gradient(ellipse at top, #0d2347 0%, #02050c 100%) !important;
        background-size: 38px 38px, 38px 38px, 100% 100%, 100% 100%, 100% 100% !important;
        background-attachment: fixed !important;
        color: #FFFFFF !important;
    }

    .stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label, .stApp span, .stApp li, .stApp div {
        color: #FFFFFF !important;
    }

    header[data-testid="stHeader"] {
        background-color: transparent !important;
    }

    [data-testid="collapsedControl"] {
        background-color: #0f2140 !important;
        border: 1px solid #00D4FF !important;
        border-radius: 10px !important;
        box-shadow: 0 0 12px rgba(0, 212, 255, 0.4) !important;
    }

    /* Card con effetto Glassmorphism (Vetro Smerigliato) */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: linear-gradient(145deg, rgba(14, 30, 60, 0.72) 0%, rgba(7, 16, 36, 0.85) 100%) !important;
        backdrop-filter: blur(12px) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        border: 1px solid rgba(0, 212, 255, 0.38) !important;
        border-radius: 16px !important;
        box-shadow: 0 8px 26px rgba(0, 0, 0, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.12) !important;
        transition: all 0.25s ease !important;
    }

    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: #FFB800 !important;
        box-shadow: 0 10px 30px rgba(255, 184, 0, 0.25), 0 0 16px rgba(0, 212, 255, 0.3) !important;
        transform: translateY(-2px);
    }

    /* Tab trasformate in Pulsanti Moderni */
    button[data-baseweb="tab"] {
        background: rgba(12, 26, 54, 0.8) !important;
        border: 1px solid rgba(0, 195, 255, 0.35) !important;
        border-radius: 12px !important;
        padding: 8px 16px !important;
        margin-right: 6px !important;
        margin-bottom: 6px !important;
        font-weight: bold !important;
        transition: all 0.2s ease !important;
    }

    button[data-baseweb="tab"]:hover {
        border-color: #FFD700 !important;
        background: rgba(24, 48, 92, 0.9) !important;
    }

    button[data-baseweb="tab"][aria-selected="true"] {
        background: linear-gradient(90deg, #b30000 0%, #e61919 50%, #990000 100%) !important;
        border: 1px solid #FFD700 !important;
        box-shadow: 0 0 16px rgba(255, 184, 0, 0.55) !important;
        color: #FFFFFF !important;
    }

    div[data-baseweb="tab-highlight"] {
        display: none !important;
    }

    /* Pulsanti Standard e Primari con luce dinamica */
    .stButton > button {
        background: linear-gradient(180deg, #16305c 0%, #0b1830 100%) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(0, 195, 255, 0.65) !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.35);
        transition: all 0.22s ease !important;
    }

    .stButton > button:hover {
        border-color: #FFD700 !important;
        box-shadow: 0 0 16px rgba(255, 215, 0, 0.6) !important;
        transform: translateY(-1px);
    }

    .stButton > button[kind="primary"] {
        background: linear-gradient(110deg, #990000 20%, #e61919 45%, #ff4d4d 50%, #e61919 55%, #990000 80%) !important;
        background-size: 200% auto !important;
        animation: shimmerGlow 4s linear infinite !important;
        border: 1px solid #FFD700 !important;
        box-shadow: 0 0 18px rgba(230, 25, 25, 0.6) !important;
        font-weight: bold !important;
    }

    /* Box Alert e Successo in stile Neon */
    [data-testid="stAlert"], [data-testid="stAlertContainer"], div[role="alert"] {
        background: linear-gradient(135deg, rgba(9, 25, 52, 0.92), rgba(14, 38, 76, 0.92)) !important;
        border: 1px solid #00D4FF !important;
        border-left: 5px solid #FFB800 !important;
        border-radius: 12px !important;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.4) !important;
    }

    /* Expander (Lettura dell'Analista / Copia WhatsApp) */
    [data-testid="stExpander"] {
        background-color: rgba(8, 18, 38, 0.75) !important;
        border: 1px solid rgba(0, 212, 255, 0.3) !important;
        border-radius: 12px !important;
    }

    /* Input, Select e Sidebar */
    [data-baseweb="select"] > div, [data-baseweb="input"] > div, ul[role="listbox"] {
        background-color: #0b1830 !important;
        color: #FFFFFF !important;
        border-color: rgba(0, 195, 255, 0.5) !important;
        border-radius: 10px !important;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #040b18 0%, #091833 100%) !important;
        border-right: 1px solid rgba(0, 212, 255, 0.45) !important;
        box-shadow: 4px 0 24px rgba(0, 0, 0, 0.6) !important;
    }
</style>
""", unsafe_allow_html=True)

st.html(f"""
<div style="background: linear-gradient(90deg, #3b0000 0%, #b30000 30%, #e01b1b 50%, #b30000 70%, #3b0000 100%); padding: 20px 18px; border-radius: 14px; border: 2px solid #FFB800; box-shadow: 0 8px 30px rgba(224, 27, 27, 0.55); text-align: center; margin-bottom: 14px;">
    {img_html}
    <h1 style="color: #FFFFFF; margin: 0; font-size: 28px; letter-spacing: 1px; text-shadow: 0 2px 8px rgba(0,0,0,0.85);">🔥 BET ANALYST IA — CALCIO PRO</h1>
    <p style="color: #FFE066; margin: 6px 0 0 0; font-weight: bold; font-size: 14px;">Analisi Statistica Avanzata • Poker Over 2.5 • Bomba delle X • Cluster Risultati • Speciale 1° Tempo</p>
</div>
""")

VOCI_MENU = [
    "🎟️ I 5 Modelli Strategici IA",
    "⚡ Top Pronostici & Palinsesto IA",
    "📅 Diretta Match (Oggi/Domani)",
    "🔬 Sala Analisi Commentata",
    "📊 Registro & Rendimento"
]

if "pagina_idx" not in st.session_state:
    st.session_state["pagina_idx"] = 0

if "ultimi_pronostici" not in st.session_state:
    with st.spinner("Analisi statistica dei 27 campionati in corso..."):
        esegui_scansione_globale(1.38)

n1, n2, n3, n4, n5 = st.columns(5)
for idx_b, (col_b, lbl_b) in enumerate(zip([n1, n2, n3, n4, n5], ["🎟️ 5 Modelli IA", "⚡ Top Pronostici", "📅 Diretta", "🔬 Sala Analisi", "📊 Registro"])):
    if col_b.button(lbl_b, use_container_width=True, type="primary" if st.session_state["pagina_idx"] == idx_b else "secondary"):
        st.session_state["pagina_idx"] = idx_b
        st.rerun()

# --- SIDEBAR PULITA (CENTRO DI CONTROLLO) ---
ora_ita = datetime.utcnow() + timedelta(hours=1)
st.sidebar.html(f"""
<div style="background: linear-gradient(135deg, #08152b, #152e59); border: 1px solid #00D4FF; box-shadow: 0 0 14px rgba(0, 212, 255, 0.25); border-radius: 12px; padding: 12px; text-align: center; margin-bottom: 12px;">
    <div style="font-size:24px; font-weight:bold; color:#00E5FF; letter-spacing:2px;">🕒 {ora_ita.strftime('%H:%M')}</div>
    <div style="font-size:13px; color:#FFB800; font-weight:bold;">📅 {ora_ita.strftime('%d/%m/%Y')}</div>
</div>
""")

scelta_sb = st.sidebar.radio("Navigazione:", VOCI_MENU, index=st.session_state["pagina_idx"])
if VOCI_MENU.index(scelta_sb) != st.session_state["pagina_idx"]:
    st.session_state["pagina_idx"] = VOCI_MENU.index(scelta_sb)
    st.rerun()

st.sidebar.html('<div style="height:2px; background:linear-gradient(90deg,transparent,#00D4FF,#FFB800,#E61919,transparent); margin:10px 0;"></div>')

st.sidebar.markdown("### 🎛️ Controllo & Filtri IA")
pron_grezzi = st.session_state.get("ultimi_pronostici", [])

leghe_attive = sorted(list({r["Sport"] for r in pron_grezzi})) if pron_grezzi else []
camp_inclusi = st.sidebar.multiselect(
    "🏆 Filtra Campionati (vuoto = tutti):",
    options=leghe_attive,
    default=[]
)

squadre_attive = sorted(list({r["Casa"] for r in pron_grezzi}.union({r["Ospite"] for r in pron_grezzi}))) if pron_grezzi else []
squadre_nere = st.sidebar.multiselect(
    "🚫 Blacklist Squadre (escludi):",
    options=squadre_attive,
    default=[]
)
confidenza_min = st.sidebar.slider("🛡️ Affidabilità Minima IA (%):", min_value=45, max_value=75, value=48, step=1)
stake_utente = st.sidebar.number_input("💶 Puntata Base (€) per calcolo vincite:", min_value=1.0, max_value=1000.0, value=5.0, step=1.0, key="sb_stake")

pronostici_filtrati = []
for r in pron_grezzi:
    if camp_inclusi and r["Sport"] not in camp_inclusi:
        continue
    if r["Casa"] in squadre_nere or r["Ospite"] in squadre_nere:
        continue
    if float(r["Probabilità IA %"]) < confidenza_min:
        continue
    pronostici_filtrati.append(r)

st.sidebar.caption(f"📡 Match attivi dopo i filtri: **{len(pronostici_filtrati)}** su {len(pron_grezzi)}")
if st.sidebar.button("🔄 Aggiorna Dati & Quote", use_container_width=True):
    st.cache_data.clear()
    with st.spinner("Ricalcolo statistico in corso..."):
        esegui_scansione_globale(1.38)
    st.rerun()

st.sidebar.html('<div style="height:2px; background:linear-gradient(90deg,transparent,#00D4FF,#FFB800,#E61919,transparent); margin:10px 0;"></div>')

box_chiave_sidebar()
st.sidebar.link_button("📲 Apri Bookmaker", "https://betpassion.it", use_container_width=True)
st.html('<div style="height:2px; background:linear-gradient(90deg,transparent,#00D4FF,#FFB800,#E61919,transparent); margin:10px 0 16px 0;"></div>')

idx_att = st.session_state["pagina_idx"]

if idx_att == 0:
    mostra_generatore_schedine(pronostici_filtrati)

elif idx_att == 1:
    st.subheader("⚡ TOP PRONOSTICI DEL GIORNO — Selezione Pulita")

    with st.expander("🧪 Verifica Storica: Test su 40 partite reali già concluse"):
        if st.button("▶️ Avvia Test Storico (40 Partite)", key="btn_run_bt"):
            with st.spinner("Simulazione storica in corso..."):
                df_bt = esegui_backtest_storico(40)
            if not df_bt.empty:
                prese = len(df_bt[df_bt["Esito"] == "✅ Presa"])
                tot_bt = len(df_bt)
                prof_bt = df_bt["Profitto_5€"].sum()
                b1, b2, b3 = st.columns(3)
                b1.metric("Partite Testate", f"{tot_bt}")
                b2.metric("Percentuale Presa", f"{(prese/tot_bt)*100:.1f}%", f"{prese} su {tot_bt}")
                b3.metric("Bilancio (Puntata 5€)", f"{prof_bt:+.2f} €")
                st.dataframe(df_bt, use_container_width=True, hide_index=True)

    if not pronostici_filtrati:
        st.info("Nessun pronostico trovato con i filtri impostati nella barra laterale.")
    else:
        st.markdown("#### 🏆 Le 5 Migliori Occasioni Statistiche di Oggi")
        top5 = pronostici_filtrati[:5]
        for r in top5:
            with st.container(border=True):
                col1, col2, col3 = st.columns([3, 2, 1])
                col1.markdown(f"**{r['Sport']}** | {r['Data']}\n\n### {r['Partita']}")
                col2.success(f"🎯 **{r['Giocata IA Consigliata']}**\n\nQuota: **~{r['Quota Bookmaker']}** | Cluster: `{r['ClusterRisultati']}`")
                col3.markdown(f"**{badge_affidabilita(r['Probabilità IA %'])}**")
                st.write(r["Motivazione Tecnica IA"])

        if len(pronostici_filtrati) > 5:
            with st.expander(f"📋 Vedi tutte le altre {len(pronostici_filtrati) - 5} partite analizzate oggi"):
                for r in pronostici_filtrati[5:]:
                    with st.container(border=True):
                        c_a, c_b = st.columns([3, 1])
                        c_a.markdown(f"**{r['Partita']}** *({r['Sport']} — {r['Data']})*\n\n🎯 **{r['Giocata IA Consigliata']}** (~{r['Quota Bookmaker']})")
                        c_b.markdown(f"**{badge_affidabilita(r['Probabilità IA %'])}**")
                        st.caption(r["Motivazione Tecnica IA"])

elif idx_att == 2:
    st.subheader("📅 DIRETTA PALINSESTO CALCIO — Oggi & Domani")
    f1, f2, f3 = st.columns([2, 2, 1])
    giorno_sel = f1.radio("Giorno:", ["Oggi", "Domani"], horizontal=True)
    ev_c = scarica_palinsesto_espn_calcio()
    tutti_ev = [e for e in ev_c if e["Giorno"] == giorno_sel]

    leghe_oggi = ["Tutti i Campionati"] + sorted(list({e["Campionato"] for e in tutti_ev}))
    camp_sel = f2.selectbox("Filtra Campionato:", leghe_oggi)
    if f3.button("🔄 Aggiorna Live", type="primary", use_container_width=True):
        scarica_palinsesto_espn_calcio.clear()
        st.rerun()

    if camp_sel != "Tutti i Campionati":
        tutti_ev = [e for e in tutti_ev if e["Campionato"] == camp_sel]

    if not tutti_ev:
        st.info(f"Nessuna partita in programma per **{giorno_sel}** nei campionati selezionati.")
    else:
        df_dir = pd.DataFrame(tutti_ev).sort_values(by=["Campionato", "Timestamp"])
        for camp, grp in df_dir.groupby("Campionato", sort=False):
            righe_match_html = ""
            for _, m in grp.iterrows():
                if m["Stato"] == "in":
                    badge_html = "<span style='background:#E61919; color:#FFFFFF; padding:3px 9px; border-radius:6px; font-weight:bold; font-size:12px;'>🔴 LIVE</span>"
                    ris_col = "#00FF88"
                elif m["Stato"] == "post":
                    badge_html = "<span style='background:#00A859; color:#FFFFFF; padding:3px 9px; border-radius:6px; font-weight:bold; font-size:12px;'>✅ FINALE</span>"
                    ris_col = "#FFD700"
                else:
                    badge_html = f"<span style='background:#005599; border:1px solid #00E5FF; color:#00F0FF; padding:3px 9px; border-radius:6px; font-weight:bold; font-size:12px;'>🕒 {m['Ora']}</span>"
                    ris_col = "#FFB800"

                righe_match_html += f"""
                <div style="display:flex; justify-content:space-between; align-items:center; padding:10px 14px; margin-bottom:7px; background:linear-gradient(90deg, rgba(16,38,76,0.95) 0%, rgba(10,24,52,0.95) 100%); border-left:4px solid #00E5FF; border-radius:8px;">
                    <div style="min-width:95px;">{badge_html}</div>
                    <div style="flex:1; text-align:center; font-size:20px; letter-spacing:0.5px; color:#FFFFFF;">
                        <strong>{m['Casa']}</strong> &nbsp;
                        <span style="background:#061024; border:1px solid #FFB800; color:{ris_col}; padding:3px 12px; border-radius:6px; font-weight:bold; font-size:16px;">{m['Risultato']}</span>
                        &nbsp; <strong>{m['Ospite']}</strong>
                    </div>
                    <div style="min-width:90px; text-align:right; font-size:12px; color:#FFE066; font-weight:bold;">{m['DettaglioStato']}</div>
                </div>
                """

            st.html(f"""
            <div style="background:linear-gradient(145deg, #0b1c3a, #071329); border:1px solid #FFB800; border-radius:12px; padding:14px; margin-bottom:14px; box-shadow:0 4px 18px rgba(0,0,0,0.5);">
                <div style="font-size:18px; font-weight:bold; color:#FFD700; border-bottom:1px solid rgba(255,184,0,0.35); padding-bottom:6px; margin-bottom:10px;">
                    {camp} <span style="font-size:13px; color:#00E5FF;">({len(grp)} partite)</span>
                </div>
                {righe_match_html}
            </div>
            """)

elif idx_att == 3:
    mostra_sala_analisi(pronostici_filtrati)

else:
    mostra_registro()
