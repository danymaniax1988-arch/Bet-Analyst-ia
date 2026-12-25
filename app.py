
import streamlit as st
import os
import base64
from autopilot import mostra_autopilot
from calcio import mostra_modulo_calcio
from nba import mostra_modulo_nba
from registro import mostra_registro

icona_pagina = "logo.png" if os.path.exists("logo.png") else "⚡"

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
img_html = f'<img src="data:image/png;base64,{logo_b64}" style="height:82px; border-radius:12px; border:2px solid #00D4FF; box-shadow: 0 0 18px rgba(0,212,255,0.6); margin-bottom:8px;"><br>' if logo_b64 else ""

st.markdown(f"""
<style>
    .stApp {{
        background-color: #050b18;
        background-image: 
            radial-gradient(circle at 15% 20%, rgba(0, 162, 255, 0.28) 0%, transparent 42%),
            radial-gradient(circle at 85% 75%, rgba(230, 25, 25, 0.22) 0%, transparent 45%),
            linear-gradient(125deg, transparent 46%, rgba(0, 212, 255, 0.16) 48%, rgba(255, 255, 255, 0.30) 48.5%, rgba(0, 140, 255, 0.14) 49%, transparent 51%),
            linear-gradient(115deg, transparent 68%, rgba(0, 180, 255, 0.12) 70%, rgba(255, 255, 255, 0.20) 70.3%, transparent 72%),
            radial-gradient(ellipse at top, #0c1f3d 0%, #040812 100%);
        background-attachment: fixed;
        color: #FFFFFF !important;
    }}
    .stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label, .stApp span, .stApp li, .stApp div {{
        color: #FFFFFF !important;
    }}
    header[data-testid="stHeader"] {{
        background-color: transparent !important;
    }}
    [data-testid="collapsedControl"] {{
        background-color: #112240 !important;
        border: 1px solid #00D4FF !important;
        border-radius: 8px !important;
        color: #FFFFFF !important;
    }}
    [data-testid="stAlert"], [data-testid="stAlertContainer"], div[role="alert"] {{
        background-color: #09172e !important;
        border: 2px solid #00D4FF !important;
        border-radius: 10px !important;
    }}
    [data-testid="stAlert"] *, [data-testid="stAlertContainer"] *, div[role="alert"] * {{
        color: #FFFFFF !important;
    }}
    .stButton > button {{
        background-color: #112240 !important;
        color: #FFFFFF !important;
        border: 1px solid #00A2FF !important;
        border-radius: 8px !important;
    }}
    .stButton > button[kind="primary"] {{
        background-color: #C8102E !important;
        border: 1px solid #FFB800 !important;
        font-weight: bold !important;
    }}
    [data-baseweb="select"] > div, [data-baseweb="input"] > div, ul[role="listbox"] {{
        background-color: #0d1b33 !important;
        color: #FFFFFF !important;
        border-color: rgba(0, 162, 255, 0.45) !important;
    }}
    [data-testid="stSidebar"] {{
        background-color: #071021 !important;
        border-right: 1px solid rgba(0, 162, 255, 0.45);
    }}
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: #0c1930 !important;
        border: 1px solid rgba(0, 174, 255, 0.55) !important;
        border-radius: 12px !important;
    }}
    .banner-bp {{
        background: linear-gradient(90deg, #071936 0%, #1a1d24 35%, #8b0000 70%, #1a1d24 100%);
        padding: 18px;
        border-radius: 12px;
        border-left: 6px solid #00D4FF;
        border-right: 6px solid #FF5500;
        text-align: center;
        margin-bottom: 15px;
    }}
    .banner-bp h1 {{ color: #FFFFFF !important; margin: 0; font-size: 28px; }}
    .banner-bp p {{ color: #FFB800 !important; margin: 5px 0 0 0; font-weight: bold; }}
</style>

<div class="banner-bp">
    {img_html}
    <h1>🔥 BET ANALYST IA — 100% AUTO-PILOT</h1>
    <p>Analisi Autonoma Totale: Calcio Europeo, Arbitri Live, Marcatori & NBA Player Props</p>
</div>
""", unsafe_allow_html=True)

VOCI_MENU = [
    "⚡ AUTO-PILOT (Tutto in 1 Clic)",
    "🎟️ Generatore Schedine (Alta %)",
    "🛠️ Costruttore Su Misura",
    "📊 Registro & Budget"
]

if "pagina_idx" not in st.session_state:
    st.session_state["pagina_idx"] = 0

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

st.sidebar.markdown("## 🎯 Pannello di Controllo")
if os.path.exists("logo.png"):
    st.sidebar.image("logo.png", use_container_width=True)
scelta_sidebar = st.sidebar.radio("Sezione:", VOCI_MENU, index=st.session_state["pagina_idx"])
if VOCI_MENU.index(scelta_sidebar) != st.session_state["pagina_idx"]:
    st.session_state["pagina_idx"] = VOCI_MENU.index(scelta_sidebar)
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.link_button("📲 Apri Sito Betpassion", "https://betpassion.it", use_container_width=True)
st.markdown("---")

if st.session_state["pagina_idx"] == 0:
    mostra_autopilot()
elif st.session_state["pagina_idx"] == 1:
    mostra_modulo_calcio()
elif st.session_state["pagina_idx"] == 2:
    mostra_modulo_nba()
else:
    mostra_registro()
