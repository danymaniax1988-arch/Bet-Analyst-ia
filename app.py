import streamlit as st
import pandas as pd
import os
import base64
import random
from datetime import datetime, timedelta
from dati_motore import (
    scarica_palinsesto_espn_calcio,
    esegui_scansione_globale,
    badge_affidabilita,
    esegui_backtest_storico,
)
from schedine_view import mostra_generatore_schedine, mostra_sala_analisi
from registro import mostra_registro, aggiungi_da_autopilot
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
<div style="background: linear-gradient(90deg, #3b0000 0%, #b30000 30%, #e01b1b 50%, #b30000 70%, #3b0000 100%); padding: 20px 18px; border-radius: 14px; border: 2px solid #FFB800; box-shadow: 0 8px 30px rgba(224, 27, 27, 0.55); text-align: center; margin-bottom: 14px;">
    {img_html}
    <h1 style="color: #FFFFFF; margin: 0; font-size: 28px; letter-spacing: 1px; text-shadow: 0 2px 8px rgba(0,0,0,0.85);">🔥 BET ANALYST IA — CALCIO PRO (3 CERVELLI + GROQ)</h1>
    <p style="color: #FFE066; margin: 6px 0 0 0; font-weight: bold; font-size: 14px;">Gradient Boosting + Dixon-Coles Tiri Porta + Elo • Logica WinnerOdds • Groq Llama 3.3 70B • Backtest Storico</p>
</div>
""")

VOCI_MENU = [
    "📅 Diretta & Palinsesto (Oggi/Domani)",
    "⚡ Auto-Pilot Pronostici IA",
    "🎟️ Generatore Schedine & Integrali",
    "🔬 Sala Analisi Groq IA",
    "📊 Registro & Resa Mercati"
]

if "pagina_idx" not in st.session_state:
    st.session_state["pagina_idx"] = 0

if "ultimi_pronostici" not in st.session_state:
    with st.spinner("Addestramento Gradient Boosting & scansione 27 campionati..."):
        esegui_scansione_globale(1.38)

n1, n2, n3, n4, n5 = st.columns(5)
for idx_b, (col_b, lbl_b) in enumerate(zip([n1, n2, n3, n4, n5], ["📅 Diretta", "⚡ Auto-Pilot", "🎟️ Schedine", "🔬 Sala Analisi", "📊 Registro"])):
    if col_b.button(lbl_b, use_container_width=True, type="primary" if st.session_state["pagina_idx"] == idx_b else "secondary"):
        st.session_state["pagina_idx"] = idx_b
        st.rerun()
ora_ita = datetime.utcnow() + timedelta(hours=1)
st.sidebar.html(f"""
<div style="background: linear-gradient(135deg, #08152b, #152e59); border: 1px solid #00D4FF; box-shadow: 0 0 14px rgba(0, 212, 255, 0.25); border-radius: 12px; padding: 12px; text-align: center; margin-bottom: 12px;">
    <div style="font-size:24px; font-weight:bold; color:#00E5FF; letter-spacing:2px;">🕒 {ora_ita.strftime('%H:%M')}</div>
    <div style="font-size:13px; color:#FFB800; font-weight:bold;">📅 {ora_ita.strftime('%d/%m/%Y')}</div>
</div>
""")

if os.path.exists("logo.png"):
    st.sidebar.image("logo.png", use_container_width=True)

scelta_sb = st.sidebar.radio("Sezione:", VOCI_MENU, index=st.session_state["pagina_idx"])
if VOCI_MENU.index(scelta_sb) != st.session_state["pagina_idx"]:
    st.session_state["pagina_idx"] = VOCI_MENU.index(scelta_sb)
    st.rerun()

st.sidebar.html('<div style="height:2px; background:linear-gradient(90deg,transparent,#00D4FF,#FFB800,#E61919,transparent); margin:10px 0;"></div>')

box_chiave_sidebar()
st.sidebar.html('<div style="height:2px; background:linear-gradient(90deg,transparent,#00D4FF,#FFB800,#E61919,transparent); margin:10px 0;"></div>')

st.sidebar.markdown("### 🎯 Radar Over & Multigol")
pron_sb = st.session_state.get("ultimi_pronostici", [])
if pron_sb:
    df_sb = pd.DataFrame(pron_sb)
    top_o25 = df_sb.sort_values(by="ProbOver25", ascending=False).iloc[0]
    top_mg = df_sb.sort_values(by="ProbMG24", ascending=False).iloc[0]
    st.sidebar.html(f"""
    <div style="background:linear-gradient(145deg,#0b1930,#13294e); border:1px solid #00D4FF; border-radius:10px; padding:9px; margin-bottom:8px;">
        <div style="font-size:11px; color:#FFB800; font-weight:bold;">🔥 TOP OVER 2.5 DEL GIORNO</div>
        <div style="font-size:12px; font-weight:bold;">{top_o25['Partita']}</div>
        <div style="font-size:11px; color:#00FF88;">Prob. {top_o25['ProbOver25']}% | Quota ~{top_o25['QuotaOver25']}</div>
        <hr style="border-color:rgba(255,255,255,0.12); margin:6px 0;">
        <div style="font-size:11px; color:#FFB800; font-weight:bold;">🛡️ TOP MULTIGOL 2-4</div>
        <div style="font-size:12px; font-weight:bold;">{top_mg['Partita']}</div>
        <div style="font-size:11px; color:#00E5FF;">Prob. {top_mg['ProbMG24']}% | Quota ~1.55</div>
    </div>
    """)
else:
    st.sidebar.caption("Avvia la scansione per attivare il Radar.")

st.sidebar.markdown("### 🎲 Random Bet IA")
c_rb1, c_rb2 = st.sidebar.columns(2)
q_target_rnd = c_rb1.number_input("Quota Target:", min_value=1.80, max_value=200.0, value=5.00, step=0.50)
imp_rnd = c_rb2.number_input("Importo €:", min_value=1.0, max_value=1000.0, value=5.0, step=1.0)

if st.sidebar.button("🎲 GENERA RANDOM BET IA", type="primary", use_container_width=True):
    pron_disp = st.session_state.get("ultimi_pronostici", [])
    if pron_disp:
        pool_rnd = pd.DataFrame(pron_disp).drop_duplicates(subset=["Partita"]).to_dict("records")
        if pool_rnd:
            miglior_rnd, min_scarto = None, 9999.0
            for _ in range(70):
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
                if abs(q_acc - q_target_rnd) < min_scarto:
                    min_scarto = abs(q_acc - q_target_rnd)
                    miglior_rnd = (scelte, round(q_acc, 2))
            st.session_state["random_bet_attiva"] = miglior_rnd

if st.session_state.get("random_bet_attiva"):
    scelte_r, q_tot_r = st.session_state["random_bet_attiva"]
    righe_html = "".join([
        f"<div style='font-size:11px; border-bottom:1px solid rgba(255,255,255,0.12); padding:3px 0;'>"
        f"<strong>{x['Partita']}</strong><br><span style='color:#00E5FF;'>🎯 {x['Giocata IA Consigliata']}</span> (~{x['Quota Bookmaker']})</div>"
        for x in scelte_r
    ])
    st.sidebar.html(f"""
    <div style="background:linear-gradient(145deg,#0b1930,#13294e); border:1px solid #FFB800; border-radius:10px; padding:9px; margin:6px 0;">
        <div style="font-size:12px; color:#FFB800; font-weight:bold;">🎟️ RANDOM BET ({len(scelte_r)} eventi)</div>
        {righe_html}
        <div style="margin-top:5px; font-size:12px; text-align:center;">
            Quota: <strong style="color:#00FF88;">~{q_tot_r:.2f}</strong> | Vincita: <strong style="color:#00FF88;">{q_tot_r*imp_rnd:.2f} €</strong>
        </div>
    </div>
    """)

st.sidebar.link_button("📲 Gioca su Betpassion", "https://betpassion.it", use_container_width=True)
st.html('<div style="height:2px; background:linear-gradient(90deg,transparent,#00D4FF,#FFB800,#E61919,transparent); margin:10px 0 16px 0;"></div>')

idx_att = st.session_state["pagina_idx"]
pronostici_correnti = st.session_state.get("ultimi_pronostici", [])

if idx_att == 0:
    st.subheader("📅 DIRETTA PALINSESTO CALCIO — Oggi & Domani (27 Campionati)")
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
                    badge_html = "<span style='background:#E61919; color:#FFFFFF; padding:3px 9px; border-radius:6px; font-weight:bold; font-size:12px; box-shadow:0 0 10px rgba(230,25,25,0.8);'>🔴 LIVE</span>"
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

elif idx_att == 1:
    st.subheader("⚡ AUTO-PILOT PRONOSTICI IA — Motore a 3 Cervelli (GB + Dixon-Coles Tiri Porta + Elo)")

    with st.expander("🧪 PROVA DEL 9: Backtest Algoritmi sulle ultime 40 partite reali già concluse"):
        st.caption("Simula il motore a 3 cervelli sulle ultime giornate già giocate dei Top 6 campionati europei.")
        if st.button("▶️ Avvia Simulazione Backtest (40 Partite)", key="btn_run_bt"):
            with st.spinner("Addestramento modelli e simulazione storica in corso..."):
                df_bt = esegui_backtest_storico(40)
            if not df_bt.empty:
                prese = len(df_bt[df_bt["Esito"] == "✅ Presa"])
                tot_bt = len(df_bt)
                prof_bt = df_bt["Profitto_5€"].sum()
                b1, b2, b3 = st.columns(3)
                b1.metric("Partite Simulate", f"{tot_bt}")
                b2.metric("Win Rate Reale", f"{(prese/tot_bt)*100:.1f}%", f"{prese} prese su {tot_bt}")
                b3.metric("Bilancio (Stake 5€)", f"{prof_bt:+.2f} €")
                st.dataframe(df_bt, use_container_width=True, hide_index=True)
            else:
                st.warning("Dati storici insufficienti al momento per la simulazione.")

    c1, c2, c3 = st.columns([2, 2, 1])
    q_min = c1.slider("🎯 Quota Minima Singola:", 1.35, 2.50, 1.40, 0.05)
    leghe_ap = ["Tutti i Campionati"] + sorted(list({r["Sport"] for r in pronostici_correnti}))
    f_sp = c2.selectbox("Filtra Campionato:", leghe_ap)
    if c3.button("🔄 Ricalcola IA", type="primary", use_container_width=True):
        st.cache_data.clear()
        with st.spinner("Addestramento Gradient Boosting & scansione 27 campionati..."):
            pronostici_correnti = esegui_scansione_globale(q_min)
        st.rerun()

    df_all_ap = pd.DataFrame(pronostici_correnti) if pronostici_correnti else pd.DataFrame()
    partite_poker_o25 = set()
    if not df_all_ap.empty and "ProbOver25" in df_all_ap.columns:
        top4_o25 = df_all_ap.drop_duplicates(subset=["Partita"]).sort_values(by="ProbOver25", ascending=False).head(4)
        partite_poker_o25 = set(top4_o25["Partita"].str.strip().str.lower())

    lista_raw = pronostici_correnti if f_sp == "Tutti i Campionati" else [r for r in pronostici_correnti if r["Sport"] == f_sp]
    lista_ap = []
    for r in lista_raw:
        r_copy = dict(r)
        p_low = r_copy["Partita"].strip().lower()
        if p_low in partite_poker_o25 and "Over 2.5" in r_copy["Giocata IA Consigliata"]:
            if r_copy.get("GiocataAlt"):
                r_copy["Giocata IA Consigliata"] = f"{r_copy['GiocataAlt']} (Alternativa a Over 2.5)"
                r_copy["Probabilità IA %"] = r_copy["ProbAlt"]
                r_copy["Quota Equa IA"] = r_copy["QuotaEquaAlt"]
                r_copy["Quota Bookmaker"] = r_copy["QuotaAlt"]
                r_copy["Stato Valore"] = f"🔄 DIVERSIFICATA ({r_copy.get('EdgeAlt', 0):+.1f}%)"
                lista_ap.append(r_copy)
        else:
            lista_ap.append(r_copy)

    nc = len(lista_ap)
    st.caption(f"📡 Partite validate (diversificate rispetto al Poker Over 2.5): **{nc}** | Aggiornato: **{st.session_state.get('ultima_scansione_ts', 'ora')}**")

    if lista_ap:
        if st.button("💾 SALVA TUTTI I PRONOSTICI NEL REGISTRO (IN 1 CLIC)", type="primary", use_container_width=True):
            salvati, dup = 0, 0
            for r in lista_ap:
                if aggiungi_da_autopilot(r["Sport"], r["Partita"], r["Giocata IA Consigliata"], float(r["Quota Bookmaker"]), float(r.get("StakeKelly", 2.0))):
                    salvati += 1
                else:
                    dup += 1
            st.toast(f"✅ Salvati {salvati} pronostici nel Registro ({dup} già presenti).", icon="💾")

        for r in lista_ap:
            with st.container(border=True):
                col1, col2, col3 = st.columns([3, 2, 1])
                col1.markdown(f"**{r['Sport']}** | {r['Data']}\n\n### {r['Partita']}")
                col2.success(f"🎯 **{r['Giocata IA Consigliata']}**\n\nQuota: **~{r['Quota Bookmaker']}** *(Equa: {r['Quota Equa IA']})*")
                col3.markdown(f"**{badge_affidabilita(r['Probabilità IA %'])}**\n\n{r['Stato Valore']}")
                with st.expander("🔬 Vedi Dossier 3 Cervelli (GB + Tiri Porta + Elo)"):
                    st.markdown(r["Motivazione Tecnica IA"])
    else:
        st.info("Nessun pronostico trovato con la quota minima selezionata.")

elif idx_att == 2:
    mostra_generatore_schedine(pronostici_correnti)

elif idx_att == 3:
    mostra_sala_analisi(pronostici_correnti)

else:
    mostra_registro()
