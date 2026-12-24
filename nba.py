
import streamlit as st

st.set_page_config(
    page_title="Bet Analyst IA - Privata",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- BLOCCO PASSWORD PRIVATA ---
PASSWORD_SEGRETA = "1234"  # <-- Metti qui il tuo PIN personale se lo avevi cambiato

if "autenticato" not in st.session_state:
    st.session_state["autenticato"] = False

if not st.session_state["autenticato"]:
    st.markdown("<h2 style='text-align:center; color:#FFB800;'>🔒 ACCESSO RISERVATO — BET ANALYST IA</h2>", unsafe_allow_html=True)
    pwd = st.text_input("Inserisci il tuo PIN / Password personale:", type="password")
    if st.button("Sblocca App", type="primary"):
        if pwd == PASSWORD_SEGRETA:
            st.session_state["autenticato"] = True
            st.rerun()
        else:
            st.error("Password errata!")
    st.stop()
# -------------------------------

from autopilot import mostra_autopilot
from calcio import mostra_modulo_calcio
from nba import mostra_modulo_nba
from registro import mostra_registro

st.markdown("""
<style>
    .stApp {
        background-color: #050b18;
        background-image: 
            radial-gradient(circle at 15% 20%, rgba(0, 162, 255, 0.28) 0%, transparent 42%),
            radial-gradient(circle at 85% 75%, rgba(230, 25, 25, 0.22) 0%, transparent 45%),
            linear-gradient(125deg, transparent 46%, rgba(0, 212, 255, 0.16) 48%, rgba(255, 255, 255, 0.30) 48.5%, rgba(0, 140, 255, 0.14) 49%, transparent 51%),
            linear-gradient(115deg, transparent 68%, rgba(0, 180, 255, 0.12) 70%, rgba(255, 255, 255, 0.20) 70.3%, transparent 72%),
            radial-gradient(ellipse at top, #0c1f3d 0%, #040812 100%);
        background-attachment: fixed;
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
    [data-testid="stAlert"] *, [data-testid="stAlertContainer"] *, div[role="alert"] * {
        color: #FFFFFF !important;
    }
    .stButton > button {
        background-color: #112240 !important;
        color: #FFFFFF !important;
        border: 1px solid #00A2FF !important;
        border-radius: 8px !important;
    }
    .stButton > button[kind="primary"] {
        background-color: #C8102E !important;
        border: 1px solid #FFB800 !important;
        font-weight: bold !important;
    }
    [data-baseweb="select"] > div, [data-baseweb="input"] > div, ul[role="listbox"] {
        background-color: #0d1b33 !important;
        color: #FFFFFF !important;
        border-color: rgba(0, 162, 255, 0.45) !important;
    }
    [data-testid="stSidebar"] {
        background-color: #071021 !important;
        border-right: 1px solid rgba(0, 162, 255, 0.45);
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #0c1930 !important;
        border: 1px solid rgba(0, 174, 255, 0.55) !important;
        border-radius: 12px !important;
    }
    .banner-bp {
        background: linear-gradient(90deg, #1a1d24 0%, #8b0000 50%, #1a1d24 100%);
        padding: 18px;
        border-radius: 12px;
        border-left: 6px solid #E61919;
        border-right: 6px solid #FFB800;
        text-align: center;
        margin-bottom: 15px;
    }
    .banner-bp h1 { color: #FFFFFF !important; margin: 0; font-size: 28px; }
    .banner-bp p { color: #FFB800 !important; margin: 5px 0 0 0; font-weight: bold; }
</style>

<div class="banner-bp">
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
