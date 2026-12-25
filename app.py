import streamlit as st
import os
import base64
from datetime import datetime, timedelta
from autopilot import mostra_autopilot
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

st.sidebar.html('<div style="height:3px; background:linear-gradient(90deg,transparent,#00D4FF,#FFB800,#E61919,transparent); border-radius:2px; margin:12px 0 16px 0;"></div>')

st.sidebar.html("""
<div style="background:linear-gradient(145deg,#0b1930,#13294e); border:1px solid rgba(0,212,255,0.45); border-left:4px solid #FFB800; border-radius:10px; padding:12px; margin-bottom:12px;">
    <div style="font-size:13px; color:#00E5FF; font-weight:bold; margin-bottom:6px;">🎯 SCALA QUOTE IA</div>
    <div style="font-size:12px; color:#FFFFFF; margin-bottom:3px;">🛡️ <strong>Raddoppio:</strong> 1.80 – 2.35</div>
    <div style="font-size:12px; color:#FFFFFF; margin-bottom:3px;">🎯 <strong>Tripla:</strong> 2.80 – 3.60</div>
    <div style="font-size:12px; color:#FFFFFF; margin-bottom:3px;">🃏 <strong>Poker:</strong> 4.60 – 6.50</div>
    <div style="font-size:12px; color:#FFFFFF;">🚀 <strong>Bombetta:</strong> ~10.00+</div>
</div>
<div style="background:linear-gradient(145deg,#0b1930,#13294e); border:1px solid rgba(0,212,255,0.45); border-left:4px solid #E61919; border-radius:10px; padding:12px; margin-bottom:12px;">
    <div style="font-size:13px; color:#FFB800; font-weight:bold; margin-bottom:6px;">📡 COPERTURA CAMPIONATI</div>
    <div style="font-size:12px; color:#FFFFFF;">⚽ Serie A, Premier, Liga, Bundes, Ligue 1, Eredivisie, Liga Portugal</div>
    <div style="font-size:12px; color:#FFFFFF; margin-top:4px;">🏀 NBA Regular Season &amp; Player Props</div>
</div>
""")

st.sidebar.link_button("📲 Apri Betpassion", "https://betpassion.it", use_container_width=True)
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
