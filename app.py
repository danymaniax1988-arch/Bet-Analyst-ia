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

icona_pagina = "logo.png" if os.path.exists("logo.png") else "⚽"

st.set_page_config(
    page_title="Bet Analyst IA — Edizione Calcio Pro",
    page_icon=icona_pagina,
    layout="wide",
    initial_sidebar_state="expanded",
)

def get_file_base64(path):
    if os.path.exists(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return None

logo_b64 = get_file_base64("logo.png")
img_html = (
    f'<img src="data:image/png;base64,{logo_b64}" style="height:82px; border-radius:14px; border:2px solid #FBBF24; box-shadow: 0 0 22px rgba(251,191,36,0.75); margin-bottom:8px;"><br>'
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
        background-color: #0e2240 !important;
        background-image:
            radial-gradient(ellipse 75% 45% at 25% 0%, rgba(147, 197, 253, 0.26) 0%, transparent 70%),
            radial-gradient(ellipse 75% 45% at 75% 15%, rgba(96, 165, 250, 0.20) 0%, transparent 70%),
            linear-gradient(155deg, #0b1b33 0%, #193866 48%, #0d203d 100%) !important;
        background-attachment: fixed !important;
        color: #FFFFFF !important;
        font-size: 16px !important;
    }

    .stApp p, .stApp li, .stApp label, .stApp span {
        color: #FFFFFF !important;
        font-size: 15.5px !important;
        line-height: 1.5 !important;
    }

    .stApp h1 {
        color: #FFFFFF !important;
        font-size: 30px !important;
    }

    .stApp h2 {
        color: #FFFFFF !important;
        font-size: 23px !important;
    }

    .stApp h3 {
        color: #FFFFFF !important;
        font-size: 19px !important;
    }

        .stApp small, .stCaption, [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p, [data-testid="stCaptionContainer"] span {
        font-size: 14.5px !important;
        color: #F8FAFC !important;
        opacity: 1 !important;
    }

    }

    header[data-testid="stHeader"] {
        background-color: transparent !important;
    }

    [data-testid="collapsedControl"] {
        background-color: #13294b !important;
        border: 1.5px solid #FBBF24 !important;
        border-radius: 10px !important;
        box-shadow: 0 0 12px rgba(251, 191, 36, 0.45) !important;
    }

    [data-testid="stVerticalBlockBorderWrapper"] {
        background: linear-gradient(145deg, rgba(16, 36, 68, 0.88) 0%, rgba(11, 26, 50, 0.94) 100%) !important;
        backdrop-filter: blur(12px) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        border: 1px solid rgba(147, 197, 253, 0.38) !important;
        border-radius: 16px !important;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.38), inset 0 1px 0 rgba(255, 255, 255, 0.16) !important;
        transition: all 0.25s ease !important;
    }

    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: #FBBF24 !important;
        box-shadow: 0 10px 28px rgba(251, 191, 36, 0.26), 0 0 16px rgba(147, 197, 253, 0.32) !important;
        transform: translateY(-2px);
    }

    button[data-baseweb="tab"] {
        background: rgba(15, 34, 64, 0.88) !important;
        border: 1px solid rgba(147, 197, 253, 0.42) !important;
        border-radius: 12px !important;
        padding: 9px 18px !important;
        margin-right: 6px !important;
        margin-bottom: 6px !important;
        font-weight: bold !important;
        font-size: 15px !important;
        transition: all 0.2s ease !important;
    }

    button[data-baseweb="tab"]:hover {
        border-color: #FBBF24 !important;
        background: rgba(24, 52, 96, 0.94) !important;
    }

    button[data-baseweb="tab"][aria-selected="true"] {
        background: linear-gradient(90deg, #181c24 0%, #2b3240 50%, #181c24 100%) !important;
        border: 2px solid #FBBF24 !important;
        box-shadow: 0 0 16px rgba(251, 191, 36, 0.45) !important;
        color: #FFFFFF !important;
    }

    div[data-baseweb="tab-highlight"] {
        display: none !important;
    }

    .stButton > button {
        background: linear-gradient(180deg, #1a3868 0%, #102446 100%) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(147, 197, 253, 0.5) !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
        font-size: 15px !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
        transition: all 0.22s ease !important;
    }

    .stButton > button:hover {
        border-color: #FBBF24 !important;
        box-shadow: 0 0 16px rgba(251, 191, 36, 0.55) !important;
        transform: translateY(-1px);
    }

    .stButton > button[kind="primary"] {
        background: linear-gradient(110deg, #161b24 20%, #2a3242 45%, #3b465c 50%, #2a3242 55%, #161b24 80%) !important;
        background-size: 200% auto !important;
        animation: shimmerGlow 4s linear infinite !important;
        border: 1.5px solid #FBBF24 !important;
        box-shadow: 0 0 18px rgba(251, 191, 36, 0.45) !important;
        font-weight: bold !important;
    }

    [data-testid="stAlert"], [data-testid="stAlertContainer"], div[role="alert"] {
        background: linear-gradient(135deg, rgba(15, 34, 64, 0.92), rgba(22, 48, 88, 0.92)) !important;
        border: 1px solid rgba(147, 197, 253, 0.45) !important;
        border-left: 5px solid #FBBF24 !important;
        border-radius: 12px !important;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35) !important;
    }

    [data-testid="stExpander"] {
        background-color: rgba(13, 30, 58, 0.86) !important;
        border: 1px solid rgba(147, 197, 253, 0.38) !important;
        border-radius: 12px !important;
    }

    [data-baseweb="select"] > div, [data-baseweb="input"] > div, ul[role="listbox"] {
        background-color: #102546 !important;
        color: #FFFFFF !important;
        border-color: rgba(147, 197, 253, 0.5) !important;
        border-radius: 10px !important;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #091529 0%, #11274a 100%) !important;
        border-right: 1px solid rgba(251, 191, 36, 0.45) !important;
        box-shadow: 4px 0 24px rgba(0, 0, 0, 0.45) !important;
    }

    .match-row-live {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 8px;
        padding: 11px 13px;
        margin-bottom: 7px;
        background: linear-gradient(90deg, rgba(20,44,82,0.95) 0%, rgba(13,30,58,0.95) 100%);
        border-left: 4px solid #60A5FA;
        border-radius: 8px;
    }
    .match-teams-box {
        flex: 1;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        min-width: 0;
        font-size: 16.5px;
        color: #FFFFFF;
    }
    .team-name-txt {
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        max-width: 38%;
        font-weight: 700;
    }
    .score-pill-box {
        background: #091529;
        border: 1px solid #FBBF24;
        padding: 3px 11px;
        border-radius: 6px;
        font-weight: bold;
        font-size: 15.5px;
        white-space: nowrap;
        flex-shrink: 0;
    }
    @media (max-width: 640px) {
        .match-row-live {
            padding: 8px 8px;
            gap: 5px;
        }
        .match-teams-box {
            font-size: 14px;
            gap: 5px;
        }
        .team-name-txt {
            max-width: 34%;
        }
        .score-pill-box {
            font-size: 13.5px;
            padding: 2px 7px;
        }
    }
</style>
""", unsafe_allow_html=True)

st.html(f"""
<div style="background: linear-gradient(110deg, #78350f 0%, #d97706 22%, #fbbf24 42%, #f1f5f9 50%, #fbbf24 58%, #d97706 78%, #78350f 100%); padding: 22px 18px; border-radius: 14px; border: 2px solid #FFFFFF; box-shadow: 0 8px 28px rgba(251, 191, 36, 0.45); text-align: center; margin-bottom: 16px;">
    {img_html}
    <h1 style="color: #0b1324 !important; margin: 0; font-size: 31px; font-weight: 900; letter-spacing: 1px; text-shadow: 0 1px 0 rgba(255,255,255,0.75);">⚽ BET ANALYST IA — CALCIO PRO</h1>
    <p style="color: #111827 !important; margin: 7px 0 0 0; font-weight: 800; font-size: 15px; text-shadow: 0 1px 0 rgba(255,255,255,0.6);">Motore Quantitativo Anti-Favorita • 34 Campionati (inclusi Scandinavi & Svizzera) • Raddoppio • Triplicazione • Poker Over • Multipla Top 6</p>
</div>
""")


VOCI_MENU = [
    "🎟️ Schedine Mirate IA",
    "⚡ Top Pronostici & Palinsesto IA",
    "📅 Diretta Match (Oggi/Domani)",
    "🔬 Sala Analisi (Stile ScoreAI)",
    "📊 Registro & Rendimento"
]

if "pagina_idx" not in st.session_state:
    st.session_state["pagina_idx"] = 0

if "ultimi_pronostici" not in st.session_state:
    with st.spinner("Analisi quantitativa e scansione news dei 34 campionati in corso..."):
        esegui_scansione_globale(1.42)

n1, n2, n3, n4, n5 = st.columns(5)
for idx_b, (col_b, lbl_b) in enumerate(zip([n1, n2, n3, n4, n5], ["🎟️ Schedine", "⚡ Top Pronostici", "📅 Diretta", "🔬 Sala Analisi", "📊 Registro"])):
    if col_b.button(lbl_b, use_container_width=True, type="primary" if st.session_state["pagina_idx"] == idx_b else "secondary"):
        st.session_state["pagina_idx"] = idx_b
        st.rerun()

# --- SIDEBAR PULITA (CENTRO DI CONTROLLO) ---
ora_ita = datetime.utcnow() + timedelta(hours=1)
st.sidebar.html(f"""
<div style="background: linear-gradient(135deg, #092730, #11434c); border: 1px solid #10B981; box-shadow: 0 0 14px rgba(16, 185, 129, 0.25); border-radius: 12px; padding: 12px; text-align: center; margin-bottom: 12px;">
    <div style="font-size:24px; font-weight:bold; color:#FFFFFF; letter-spacing:2px;">🕒 {ora_ita.strftime('%H:%M')}</div>
    <div style="font-size:13px; color:#FBBF24; font-weight:bold;">📅 {ora_ita.strftime('%d/%m/%Y')}</div>
</div>
""")

scelta_sb = st.sidebar.radio("Navigazione:", VOCI_MENU, index=st.session_state["pagina_idx"])
if VOCI_MENU.index(scelta_sb) != st.session_state["pagina_idx"]:
    st.session_state["pagina_idx"] = VOCI_MENU.index(scelta_sb)
    st.rerun()

st.sidebar.html('<div style="height:2px; background:linear-gradient(90deg,transparent,#10B981,#FBBF24,#38BDF8,transparent); margin:10px 0;"></div>')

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

mercato_sel = st.sidebar.selectbox(
    "🎯 Tipo di Giocata (Mercato):",
    options=["Tutti i Mercati", "Gol (GG) & Over/Under", "Doppie Chance (1X / X2)", "1X2, Combo & Multigol"],
    index=0
)
confidenza_min = st.sidebar.slider("🛡️ Affidabilità Minima IA (%):", min_value=44, max_value=75, value=46, step=1)
stake_utente = st.sidebar.number_input("💶 Puntata Base (€) per calcolo vincite:", min_value=1.0, max_value=1000.0, value=5.0, step=1.0, key="sb_stake")

pronostici_filtrati = []
for r in pron_grezzi:
    if camp_inclusi and r["Sport"] not in camp_inclusi:
        continue
    if r["Casa"] in squadre_nere or r["Ospite"] in squadre_nere:
        continue
    if float(r["Probabilità IA %"]) < confidenza_min:
        continue
    g_txt = r["Giocata IA Consigliata"]
    if mercato_sel == "Gol (GG) & Over/Under" and not any(k in g_txt for k in ["Gol (GG)", "Over 2.5", "Under 2.5", "Combo Gol"]):
        continue
    elif mercato_sel == "Doppie Chance (1X / X2)" and "Doppia Chance" not in g_txt:
        continue
    elif mercato_sel == "1X2, Combo & Multigol" and any(k in g_txt for k in ["Gol (GG)", "Over 2.5", "Under 2.5", "Doppia Chance"]):
        continue
    pronostici_filtrati.append(r)

st.sidebar.caption(f"📡 Match di valore attivi dopo i filtri: **{len(pronostici_filtrati)}** su {len(pron_grezzi)}")
if st.sidebar.button("🔄 Aggiorna Dati, News & Quote", use_container_width=True):
    st.cache_data.clear()
    with st.spinner("Ricalcolo statistico e controllo news in corso..."):
        esegui_scansione_globale(1.42)
    st.rerun()

st.sidebar.html('<div style="height:2px; background:linear-gradient(90deg,transparent,#10B981,#FBBF24,#38BDF8,transparent); margin:10px 0;"></div>')

box_chiave_sidebar()
st.sidebar.link_button("📲 Apri Bet365", "https://bet365.it", use_container_width=True)
st.html('<div style="height:2px; background:linear-gradient(90deg,transparent,#10B981,#FBBF24,#38BDF8,transparent); margin:10px 0 16px 0;"></div>')

idx_att = st.session_state["pagina_idx"]

if idx_att == 0:
    mostra_generatore_schedine(pronostici_filtrati)

elif idx_att == 1:
    st.subheader("⚡ TOP PRONOSTICI DI VALORE — Selezione Anti-Favorita")

    with st.expander("🧪 Verifica Storica Rigorosa: Test Cronologico su 120 Partite Reali"):
        st.caption("Simulazione 'Point-in-Time' senza sbirciate al futuro: calcola Elo e statistiche aggiornandoli partita per partita in ordine cronologico.")
        if st.button("▶️ Avvia Test Storico (120 Partite)", key="btn_run_bt"):
            with st.spinner("Simulazione cronologica su 120 partite in corso..."):
                df_bt = esegui_backtest_storico(120)
            if not df_bt.empty:
                prese = len(df_bt[df_bt["Esito"] == "✅ Presa"])
                tot_bt = len(df_bt)
                prof_bt = df_bt["Profitto_5€"].sum()
                roi_bt = (prof_bt / (tot_bt * 5.0)) * 100.0
                b1, b2, b3, b4 = st.columns(4)
                b1.metric("Partite Testate", f"{tot_bt}")
                b2.metric("Percentuale Presa", f"{(prese/tot_bt)*100:.1f}%", f"{prese} su {tot_bt}")
                b3.metric("Bilancio (Puntata 5€)", f"{prof_bt:+.2f} €")
                b4.metric("ROI Storico", f"{roi_bt:+.1f}%")
                st.dataframe(df_bt, use_container_width=True, hide_index=True)

    if not pronostici_filtrati:
        st.info("Nessun pronostico trovato con i filtri impostati nella barra laterale.")
    else:
        st.markdown("#### 🏆 Le 5 Migliori Occasioni di Valore Reale di Oggi")
        top5 = pronostici_filtrati[:5]
        for r in top5:
            with st.container(border=True):
                col1, col2, col3 = st.columns([3, 2, 1])
                col1.markdown(f"**{r['Sport']}** | {r['Data']}\n\n### {r['Partita']}")
                col2.success(
                    f"🎯 **{r['Giocata IA Consigliata']}**\n\n"
                    f"Quota: **~{r['Quota Bookmaker']}** | {r['Stato Valore']}"
                )
                col3.markdown(f"**{badge_affidabilita(r['Probabilità IA %'])}**")
                st.markdown(r["Motivazione Tecnica IA"])

        if len(pronostici_filtrati) > 5:
            with st.expander(f"📋 Vedi tutte le altre {len(pronostici_filtrati) - 5} partite selezionate oggi"):
                for r in pronostici_filtrati[5:]:
                    with st.container(border=True):
                        c_a, c_b = st.columns([3, 1])
                        c_a.markdown(
                            f"**{r['Partita']}** *({r['Sport']} — {r['Data']})*\n\n"
                            f"🎯 **{r['Giocata IA Consigliata']}** (~{r['Quota Bookmaker']}) | *{r['Stato Valore']}*"
                        )
                        c_b.markdown(f"**{badge_affidabilita(r['Probabilità IA %'])}**")
                        st.markdown(r["Motivazione Tecnica IA"])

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
                    badge_html = "<span style='background:#E61919; color:#FFFFFF; padding:3px 7px; border-radius:6px; font-weight:bold; font-size:11px; white-space:nowrap;'>🔴 LIVE</span>"
                    ris_col = "#00FF88"
                elif m["Stato"] == "post":
                    badge_html = "<span style='background:#059669; color:#FFFFFF; padding:3px 7px; border-radius:6px; font-weight:bold; font-size:11px; white-space:nowrap;'>✅ FIN</span>"
                    ris_col = "#FBBF24"
                else:
                    badge_html = f"<span style='background:#0f3a47; border:1px solid #10B981; color:#6EE7B7; padding:3px 7px; border-radius:6px; font-weight:bold; font-size:11px; white-space:nowrap;'>🕒 {m['Ora']}</span>"
                    ris_col = "#FFFFFF"

                righe_match_html += f"""
                <div class="match-row-live">
                    <div style="flex-shrink:0;">{badge_html}</div>
                    <div class="match-teams-box">
                        <span class="team-name-txt" style="text-align:right;">{m['Casa']}</span>
                        <span class="score-pill-box" style="color:{ris_col};">{m['Risultato']}</span>
                        <span class="team-name-txt" style="text-align:left;">{m['Ospite']}</span>
                    </div>
                    <div style="flex-shrink:0; text-align:right; font-size:11px; color:#FDE047; font-weight:bold; white-space:nowrap;">{m['DettaglioStato']}</div>
                </div>
                """

            st.html(f"""
            <div style="background:linear-gradient(145deg, #0b2934, #061820); border:1px solid #FBBF24; border-radius:12px; padding:12px; margin-bottom:14px; box-shadow:0 4px 18px rgba(0,0,0,0.4);">
                <div style="font-size:17px; font-weight:bold; color:#FDE047; border-bottom:1px solid rgba(251,191,36,0.35); padding-bottom:6px; margin-bottom:10px;">
                    {camp} <span style="font-size:13px; color:#6EE7B7;">({len(grp)} partite)</span>
                </div>
                {righe_match_html}
            </div>
            """)

elif idx_att == 3:
    mostra_sala_analisi(pronostici_filtrati)

else:
    mostra_registro()
