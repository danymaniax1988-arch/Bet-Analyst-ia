import streamlit as st
import pandas as pd
import os
import base64
import random
from datetime import datetime, timedelta
from autopilot import mostra_autopilot, _esegui_scansione
from calcio import mostra_modulo_calcio
from nba import mostra_modulo_nba
from registro import mostra_registro

icona_pagina = "logo.png" if os.path.exists("logo.png") else "🔥"

st.set_page_config(
    page_title="Bet Analyst IA - Auto-Pilot & Analisi",
    page_icon=icona_pagina,
    layout="wide",
    initial_sidebar_state="expanded"
)

def get_logo_base64(path):
    if os.path.exists(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return None

logo_b64 = get_logo_base64("logo.png")
img_html = f'<img src="data:image/png;base64,{logo_b64}" style="height:82px; border-radius:14px; border:2px solid #FFB800; box-shadow: 0 0 22px rgba(255,184,0,0.85); margin-bottom:8px;"><br>' if logo_b64 else ""

st.markdown("""
<style>
    .stApp {
        background-color: #040914 !important;
        background-image: 
            radial-gradient(circle at 15% 22%, rgba(0, 212, 255, 0.34) 0%, transparent 42%),
            radial-gradient(circle at 85% 78%, rgba(255, 184, 0, 0.24) 0%, transparent 45%),
            radial-gradient(2px 2px at 25% 35%, rgba(0,229,255,0.7), transparent),
            radial-gradient(2px 2px at 78% 28%, rgba(255,215,0,0.8), transparent),
            radial-gradient(2px 2px at 65% 72%, rgba(255,184,0,0.7), transparent),
            radial-gradient(ellipse at top, #0d2347 0%, #03060d 100%) !important;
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
        background-color: #112240 !important;
        border: 1px solid #00D4FF !important;
        border-radius: 8px !important;
        color: #FFFFFF !important;
    }
    [data-testid="stAlert"], [data-testid="stAlertContainer"], div[role="alert"] {
        background-color: #09172e !important;
        border: 2px solid #00D4FF !important;
        border-radius: 10px !important;
    }
    .stButton > button {
        background: linear-gradient(180deg, #13284c 0%, #0b1830 100%) !important;
        color: #FFFFFF !important;
        border: 1px solid #00A2FF !important;
        border-radius: 10px !important;
        transition: all 0.2s ease;
    }
    .stButton > button:hover {
        border-color: #FFD700 !important;
        box-shadow: 0 0 14px rgba(255, 215, 0, 0.55);
        transform: translateY(-1px);
    }
    .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #b30000 0%, #e61919 50%, #990000 100%) !important;
        border: 1px solid #FFD700 !important;
        box-shadow: 0 0 16px rgba(230, 25, 25, 0.55);
        font-weight: bold !important;
    }
    a[data-testid="stBaseLinkButton-secondary"], a[data-testid="stBaseLinkButton-primary"] {
        background: linear-gradient(180deg, #13284c 0%, #0b1830 100%) !important;
        color: #FFFFFF !important;
        border: 1px solid #FFB800 !important;
        border-radius: 10px !important;
        font-weight: bold !important;
        box-shadow: 0 0 10px rgba(0, 162, 255, 0.35) !important;
        transition: all 0.2s ease !important;
    }
    a[data-testid="stBaseLinkButton-secondary"]:hover, a[data-testid="stBaseLinkButton-primary"]:hover {
        background: linear-gradient(90deg, #b30000 0%, #e61919 100%) !important;
        border-color: #FFD700 !important;
        box-shadow: 0 0 14px rgba(230, 25, 25, 0.55) !important;
    }
    [data-baseweb="select"] > div, [data-baseweb="input"] > div, ul[role="listbox"] {
        background-color: #0d1b33 !important;
        color: #FFFFFF !important;
        border-color: rgba(0, 162, 255, 0.45) !important;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #060f20 0%, #091833 100%) !important;
        border-right: 1px solid rgba(0, 212, 255, 0.45);
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: rgba(12, 25, 48, 0.88) !important;
        border: 1px solid rgba(0, 195, 255, 0.55) !important;
        border-radius: 14px !important;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.45);
    }
    .fulmine-sx {
        position: fixed; top: 8%; left: 3%; width: 175px; height: 430px;
        background: linear-gradient(180deg, rgba(0,229,255,0.34), rgba(0,140,255,0.06));
        clip-path: polygon(55% 0%, 15% 48%, 48% 48%, 22% 100%, 88% 40%, 52% 40%);
        filter: drop-shadow(0 0 14px rgba(0, 229, 255, 0.45));
        pointer-events: none; z-index: 0;
    }
    .fulmine-dx {
        position: fixed; bottom: 5%; right: 3%; width: 195px; height: 460px;
        background: linear-gradient(180deg, rgba(255,215,0,0.36), rgba(255,165,0,0.08));
        clip-path: polygon(55% 0%, 15% 48%, 48% 48%, 22% 100%, 88% 40%, 52% 40%);
        filter: drop-shadow(0 0 16px rgba(255, 215, 0, 0.50));
        pointer-events: none; z-index: 0;
    }
</style>
<div class="fulmine-sx"></div>
<div class="fulmine-dx"></div>
""", unsafe_allow_html=True)
NOMI_PAGINE = [
    "⚡ Auto-Pilot",
    "🎟️ Generatore Schedine",
    "🛠️ Costruttore Su Misura",
    "🎲 Random Bet IA",
    "⚽ Analisi Calcio",
    "🏀 Analisi NBA",
    "📒 Registro Storico",
]

if "pagina_idx" not in st.session_state:
    st.session_state["pagina_idx"] = 0

if "ultimi_pronostici" not in st.session_state:
    with st.spinner("Caricamento istantaneo palinsesto Calcio, NBA & Tennis..."):
        _esegui_scansione(1.42)

with st.sidebar:
    if img_html:
        st.markdown(f"<div style='text-align:center;'>{img_html}</div>", unsafe_allow_html=True)
    st.markdown("### 🧭 Navigazione")
    scelta = st.radio(
        "Seleziona sezione:",
        NOMI_PAGINE,
        index=st.session_state["pagina_idx"],
        label_visibility="collapsed",
    )
    st.session_state["pagina_idx"] = NOMI_PAGINE.index(scelta)

    st.divider()
    st.markdown("### 🎰 Random Bet IA")
    if st.button("🎲 Pesca 1 Pronostico", use_container_width=True):
        pool = st.session_state.get("ultimi_pronostici", [])
        if pool:
            st.session_state["random_bet"] = random.choice(pool)
        else:
            st.warning("Nessun pronostico in memoria al momento.")
    if "random_bet" in st.session_state:
        rb = st.session_state["random_bet"]
        st.info(f"**{rb['Partita']}**\n\n{rb['Giocata IA Consigliata']} (@{rb['Quota Bookmaker']})")

st.html(f"""
<div style="background: linear-gradient(90deg, #3b0000 0%, #b30000 30%, #e01b1b 50%, #b30000 70%, #3b0000 100%); padding: 22px 18px; border-radius: 14px; border: 2px solid #FFB800; box-shadow: 0 8px 30px rgba(224, 27, 27, 0.55); text-align: center; margin-bottom: 16px;">
    {img_html}
    <h1 style="color: #FFFFFF; margin: 0; font-size: 30px; letter-spacing: 1px; text-shadow: 0 2px 8px rgba(0,0,0,0.85);">🔥 BET ANALYST IA — 100% AUTO-PILOT</h1>
    <p style="color: #FFE066; margin: 6px 0 0 0; font-weight: bold; font-size: 15px;">Analisi Autonoma Totale: Calcio Europeo, Expected Goals &amp; NBA Player Props</p>
</div>
""")

VOCI_MENU = [
    "⚡ AUTO-PILOT (Tutto in 1 Clic)",
    "🎟️ Generatore Schedine (Alta %)",
    "🛠️ Costruttore Su Misura",
    "📊 Registro & Budget"
]

if "pagina_idx" not in st.session_state:
    st.session_state["pagina_idx"] = 0

if "ultimi_pronostici" not in st.session_state:
    with st.spinner("Caricamento istantaneo palinsesto Calcio, NBA & Tennis..."):
        _esegui_scansione(1.42)

nav1, nav2, nav3, nav4 = st.columns(4)
if nav1.button("⚡ AUTO-PILOT", use_container_width=True, type="primary" if st.session_state["pagina_idx"] == 0 else "secondary"):
    st.session_state["pagina_idx"] = 0
    st.rerun()
if nav2.button("🎟️ Generatore Schedine", use_container_width=True, type="primary" if st.session_state["pagina_idx"] == 1 else "secondary"):
    st.session_state["pagina_idx"] = 1
    st.rerun()
if nav3.button("🛠️ Costruttore Su Misura", use_container_width=True, type="primary" if st.session_state["pagina_idx"] == 2 else "secondary"):
    st.session_state["pagina_idx"] = 2
    st.rerun()
if nav4.button("📊 Registro & Budget", use_container_width=True, type="primary" if st.session_state["pagina_idx"] == 3 else "secondary"):
    st.session_state["pagina_idx"] = 3
    st.rerun()

ora_ita = datetime.utcnow() + timedelta(hours=1)
st.sidebar.html(f"""
<div style="background: linear-gradient(135deg, #08152b, #152e59); border: 1px solid #00D4FF; box-shadow: 0 0 14px rgba(0, 212, 255, 0.25); border-radius: 12px; padding: 12px; text-align: center; margin-bottom: 14px;">
    <div style="font-size:24px; font-weight:bold; color:#00E5FF; letter-spacing:2px;">🕒 {ora_ita.strftime('%H:%M')}</div>
    <div style="font-size:13px; color:#FFB800; font-weight:bold;">📅 {ora_ita.strftime('%d/%m/%Y')}</div>
</div>
""")

if os.path.exists("logo.png"):
    st.sidebar.image("logo.png", use_container_width=True)

scelta_sidebar = st.sidebar.radio("Sezione:", VOCI_MENU, index=st.session_state["pagina_idx"])
if VOCI_MENU.index(scelta_sidebar) != st.session_state["pagina_idx"]:
    st.session_state["pagina_idx"] = VOCI_MENU.index(scelta_sidebar)
    st.rerun()

st.sidebar.html('<div style="height:3px; background:linear-gradient(90deg,transparent,#00D4FF,#FFB800,#E61919,transparent); border-radius:2px; margin:12px 0 14px 0;"></div>')

st.sidebar.markdown("### 🎲 Random Bet IA")
c_rb1, c_rb2 = st.sidebar.columns(2)
q_target_rnd = c_rb1.number_input("Quota Target:", min_value=1.80, max_value=200.0, value=5.00, step=0.50)
imp_rnd = c_rb2.number_input("Importo €:", min_value=1.0, max_value=1000.0, value=5.0, step=1.0)
sport_rnd = st.sidebar.selectbox("Filtro Sport:", ["Tutti (Calcio + NBA + Tennis)", "Solo Calcio", "Solo NBA", "Solo Tennis"], label_visibility="collapsed")

if st.sidebar.button("🎲 GENERA RANDOM BET IA", type="primary", use_container_width=True):
    pron_disp = st.session_state.get("ultimi_pronostici", [])
    if not pron_disp:
        st.sidebar.warning("⚠️ Nessun pronostico in memoria al momento.")
    else:
        df_rnd = pd.DataFrame(pron_disp).drop_duplicates(subset=["Partita"])
        if sport_rnd == "Solo Calcio":
            df_rnd = df_rnd[~df_rnd["Sport"].str.contains("NBA|Tennis")]
        elif sport_rnd == "Solo NBA":
            df_rnd = df_rnd[df_rnd["Sport"].str.contains("NBA")]
        elif sport_rnd == "Solo Tennis":
            df_rnd = df_rnd[df_rnd["Sport"].str.contains("Tennis")]

        pool_rnd = df_rnd.to_dict("records")
        if not pool_rnd:
            st.sidebar.info("Nessuna partita disponibile per questo sport.")
        else:
            miglior_rnd = None
            min_scarto = 9999.0
            for _ in range(60):
                random.shuffle(pool_rnd)
                scelte, q_acc = [], 1.0
                for item in pool_rnd:
                    if len(scelte) >= 8:
                        break
                    nuova_q = q_acc * float(item["Quota Bookmaker"])
                    if abs(nuova_q - q_target_rnd) <= abs(q_acc - q_target_rnd) or len(scelte) == 0:
                        scelte.append(item)
                        q_acc = nuova_q
                    if q_acc >= q_target_rnd * 0.88:
                        break
                scarto = abs(q_acc - q_target_rnd)
                if scarto < min_scarto:
                    min_scarto = scarto
                    miglior_rnd = (scelte, round(q_acc, 2))
            st.session_state["random_bet_attiva"] = miglior_rnd

if "random_bet_attiva" in st.session_state and st.session_state["random_bet_attiva"]:
    scelte_r, q_tot_r = st.session_state["random_bet_attiva"]
    vinc_r = round(q_tot_r * imp_rnd, 2)
    righe_html = "".join([
        f"<div style='font-size:11px; border-bottom:1px solid rgba(255,255,255,0.12); padding:4px 0;'>"
        f"<strong>{x['Partita']}</strong><br><span style='color:#00E5FF;'>🎯 {x['Giocata IA Consigliata']}</span> (~{x['Quota Bookmaker']})</div>"
        for x in scelte_r
    ])
    st.sidebar.html(f"""
    <div style="background:linear-gradient(145deg,#0b1930,#13294e); border:1px solid #FFB800; border-radius:10px; padding:10px; margin-top:8px; margin-bottom:8px;">
        <div style="font-size:12px; color:#FFB800; font-weight:bold; margin-bottom:4px;">🎟️ RANDOM BET ({len(scelte_r)} eventi)</div>
        {righe_html}
        <div style="margin-top:6px; font-size:12px; text-align:center;">
            Quota: <strong style="color:#00FF88;">~{q_tot_r:.2f}</strong> | Vincita: <strong style="color:#00FF88;">{vinc_r:.2f} €</strong>
        </div>
    </div>
    """)

st.sidebar.link_button("📲 Gioca su Betpassion", "https://betpassion.it", use_container_width=True)
st.sidebar.link_button("⚡ Risultati Live (Diretta)", "https://diretta.it", use_container_width=True)

st.html('<div style="height:3px; background:linear-gradient(90deg,transparent,#00D4FF,#FFB800,#E61919,transparent); border-radius:2px; margin:12px 0 18px 0;"></div>')

if st.session_state["pagina_idx"] == 0:
    mostra_autopilot()
elif st.session_state["pagina_idx"] == 1:
    mostra_modulo_calcio()
elif st.session_state["pagina_idx"] == 2:
    mostra_modulo_nba()
else:
    mostra_registro()
