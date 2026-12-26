import os
import requests
import streamlit as st
from google import genai
from google.genai import types

FILE_KEY_GEMINI = "gemini_api_key.txt"
FILE_KEY_ODDS = "odds_api_key.txt"
HOST_ODDS = "https://" + "https://the-odds-api.com"

def carica_chiave_gemini():
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        pass
    if st.session_state.get("gemini_key"):
        return st.session_state["gemini_key"].strip()
    if os.path.exists(FILE_KEY_GEMINI):
        try:
            with open(FILE_KEY_GEMINI, "r", encoding="utf-8") as f:
                k = f.read().strip()
                if k:
                    st.session_state["gemini_key"] = k
                    return k
        except Exception:
            pass
    return ""

def salva_chiave_gemini(chiave):
    chiave = chiave.strip()
    st.session_state["gemini_key"] = chiave
    try:
        with open(FILE_KEY_GEMINI, "w", encoding="utf-8") as f:
            f.write(chiave)
    except Exception:
        pass

def carica_chiave_odds():
    try:
        if "ODDS_API_KEY" in st.secrets:
            return str(st.secrets["ODDS_API_KEY"]).strip()
    except Exception:
        pass
    if st.session_state.get("odds_key"):
        return st.session_state["odds_key"].strip()
    if os.path.exists(FILE_KEY_ODDS):
        try:
            with open(FILE_KEY_ODDS, "r", encoding="utf-8") as f:
                k = f.read().strip()
                if k:
                    st.session_state["odds_key"] = k
                    return k
        except Exception:
            pass
    return ""

def salva_chiave_odds(chiave):
    chiave = chiave.strip()
    st.session_state["odds_key"] = chiave
    try:
        with open(FILE_KEY_ODDS, "w", encoding="utf-8") as f:
            f.write(chiave)
    except Exception:
        pass

def box_chiave_sidebar():
    st.sidebar.markdown("### 🧠 Motore Gemini IA")
    chiave_att = carica_chiave_gemini()
    if chiave_att:
        st.sidebar.success("🟢 Gemini 3.5 Flash-Lite Attivo")
        with st.sidebar.expander("🔑 Cambia Key Gemini"):
            nuova = st.text_input("Nuova API Key:", type="password", key="inp_new_gem")
            if st.button("Salva Key Gemini", key="btn_upd_gem"):
                if len(nuova.strip()) > 10:
                    salva_chiave_gemini(nuova)
                    st.rerun()
    else:
        st.sidebar.warning("🔴 Inserisci chiave Google AI Studio")
        k_in = st.sidebar.text_input("Incolla API Key Gemini:", type="password", key="inp_gem_key")
        if st.sidebar.button("💾 Attiva Gemini IA", type="primary", use_container_width=True):
            if len(k_in.strip()) > 10:
                salva_chiave_gemini(k_in)
                st.rerun()

    st.sidebar.markdown("### 💹 Quote Reali Bookmaker")
    chiave_o = carica_chiave_odds()
    if chiave_o:
        st.sidebar.success("🟢 Quote Reali Live Attive")
        with st.sidebar.expander("🔑 Cambia Key Odds API"):
            nuova_o = st.text_input("Nuova Odds API Key:", type="password", key="inp_new_odds")
            if st.button("Salva Key Odds", key="btn_upd_odds"):
                if len(nuova_o.strip()) > 10:
                    salva_chiave_odds(nuova_o)
                    st.rerun()
    else:
        st.sidebar.info("🟡 Opzionale: inserisci chiave The Odds API per quote reali")
        ko_in = st.sidebar.text_input("Incolla Odds API Key:", type="password", key="inp_odds_key")
        if st.sidebar.button("💾 Attiva Quote Reali", use_container_width=True):
            if len(ko_in.strip()) > 10:
                salva_chiave_odds(ko_in)
                st.toast("✅ Quote reali bookmaker attivate!", icon="💹")
                st.rerun()
@st.cache_data(ttl=3600, show_spinner=False)
def scarica_quote_reali_sport(api_key, sport_key):
    if not api_key or not sport_key:
        return {}
    mappa_quote = {}
    try:
        url = f"{HOST_ODDS}/v4/sports/{sport_key}/odds"
        params = {
            "apiKey": api_key,
            "regions": "eu",
            "markets": "h2h,totals,btts",
            "oddsFormat": "decimal"
        }
        r = requests.get(url, params=params, timeout=8)
        if r.status_code != 200:
            return {}
        for ev in r.json():
            home = ev.get("home_team", "").strip().lower()
            away = ev.get("away_team", "").strip().lower()
            chiave_match = f"{home}|{away}"
            bms = ev.get("bookmakers", [])
            if not bms:
                continue
            qh_list, qd_list, qa_list, qo25_list, qgg_list = [], [], [], [], []
            for bm in bms:
                for mkt in bm.get("markets", []):
                    if mkt.get("key") == "h2h":
                        for out in mkt.get("outcomes", []):
                            nm = out.get("name", "").strip().lower()
                            pr = float(out.get("price", 0))
                            if pr <= 1.01:
                                continue
                            if nm == home:
                                qh_list.append(pr)
                            elif nm == away:
                                qa_list.append(pr)
                            elif nm == "draw":
                                qd_list.append(pr)
                    elif mkt.get("key") == "totals":
                        for out in mkt.get("outcomes", []):
                            if out.get("name") == "Over" and float(out.get("point", 0)) == 2.5:
                                pr = float(out.get("price", 0))
                                if pr > 1.01:
                                    qo25_list.append(pr)
                    elif mkt.get("key") == "btts":
                        for out in mkt.get("outcomes", []):
                            if out.get("name") == "Yes":
                                pr = float(out.get("price", 0))
                                if pr > 1.01:
                                    qgg_list.append(pr)

            mappa_quote[chiave_match] = {
                "1": round(sum(qh_list) / len(qh_list), 2) if qh_list else None,
                "X": round(sum(qd_list) / len(qd_list), 2) if qd_list else None,
                "2": round(sum(qa_list) / len(qa_list), 2) if qa_list else None,
                "O25": round(sum(qo25_list) / len(qo25_list), 2) if qo25_list else None,
                "GG": round(sum(qgg_list) / len(qgg_list), 2) if qgg_list else None,
            }
    except Exception:
        pass
    return mappa_quote

@st.cache_data(ttl=1800, show_spinner=False)
def analisi_profonda_partita_gemini(api_key, dati_match_testo, partita, giocata_suggerita, quota):
    if not api_key:
        return "⚠️ Inserisci la tua API Key gratuita di Google AI Studio nella barra laterale."
    try:
        client = genai.Client(api_key=api_key)
        prompt = f"""Sei un analista professionista di scommesse sportive e modelli quantitativi.
Analizza questa partita in modo lucido, approfondito e concreto in italiano:

PARTITA: {partita}
MERCATO PROPOSTO: {giocata_suggerita} (Quota ~{quota})
DATI STATISTICI REALI:
{dati_match_testo}

Struttura la risposta esattamente in 4 punti brevi e chiari:
1. **Lettura Tattica & Numerica:** Cosa dicono i numeri reali su attacchi, difese, ritmo, corner/cartellini o minutaggi.
2. **Perché questa quota ha Valore (Value Bet):** Spiega perché questo mercato offre un vantaggio statistico rispetto alla quota ~{quota}.
3. **Confronto con mercati alternativi:** Perché preferire questo esito rispetto ad altre opzioni (es. 1X2 secco, Over/Under o altre linee).
4. **Fattori di Rischio:** L'unico scenario concreto che potrebbe far saltare il pronostico."""

        resp = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.35),
        )
        return resp.text or "Nessuna risposta generata."
    except Exception as e:
        return f"⚠️ Errore chiamata Gemini IA: {e}"

@st.cache_data(ttl=1800, show_spinner=False)
def analisi_schedina_gemini(api_key, nome_schedina, elenco_eventi_testo, quota_tot, prob_comb):
    if not api_key:
        return "⚠️ Inserisci la tua API Key gratuita nella barra laterale per attivare il commento IA sulla schedina."
    try:
        client = genai.Client(api_key=api_key)
        prompt = f"""Sei un tipster professionista e analista di gestione del rischio.
Valuta questa schedina proposta dal sistema in italiano, in modo diretto e trasparente:

TIPO SCHEDINA: {nome_schedina}
QUOTA TOTALE: ~{quota_tot:.2f} | PROBABILITÀ COMBINATA STIMATA: {prob_comb:.1f}%
EVENTI INSERITI:
{elenco_eventi_testo}

Rispondi in 3 punti chiari e sintetici:
1. **Perché questa combinazione ha senso:** Logica tecnica e coerenza delle quote scelte.
2. **L'evento più solido (Banca):** Quale pronostico della bolletta offre le garanzie maggiori e perché.
3. **L'anello più delicato (Rischio):** Quale evento richiede più attenzione e perché."""

        resp = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.35),
        )
        return resp.text or "Nessuna risposta generata."
    except Exception as e:
        return f"⚠️ Errore Gemini IA: {e}"

def domanda_diretta_gemini(api_key, partita, dati_match_testo, domanda_utente):
    if not api_key:
        return "⚠️ Inserisci prima la API Key nella barra laterale."
    try:
        client = genai.Client(api_key=api_key)
        prompt = f"""Sei un analista sportivo esperto. Rispondi in modo diretto, pratico e basato sui dati alla domanda dell'utente su questa partita.

PARTITA: {partita}
DATI DISPONIBILI: {dati_match_testo}
DOMANDA UTENTE: {domanda_utente}"""
        resp = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.4),
        )
        return resp.text or "Nessuna risposta."
    except Exception as e:
        return f"⚠️ Errore: {e}"
@st.cache_data(ttl=3600, show_spinner=False)
def selezione_intelligente_gemini_batch(api_key, dossier_partite_json):
    if not api_key or not dossier_partite_json:
        return {}
    try:
        import json
        client = genai.Client(api_key=api_key)
        prompt = f"""Sei il Capo Analista Quantitativo di un fondo di scommesse sportive.
Ti fornisco i dati statistici reali (forma ultime 5, rendimento specifico casa/trasferta, xG, corner, cartellini) e le quote reali di mercato delle partite di oggi/domani.

Per OGNI partita, scegli L'UNICO pronostico più solido, logico e con il miglior rapporto probabilità/quota (evitando trappole o squadre fuori forma).
Usa ESATTAMENTE la dicitura esatta del mercato tra quelli elencati nei dati della partita.

Rispondi SOLO con un oggetto JSON valido (nessun testo prima o dopo, niente markdown ```json) con questo schema:
{{
  "Nome Casa vs Nome Ospite": {{
    "mercato": "Nome esatto del mercato scelto",
    "prob": 64.5,
    "motivo": "Spiegazione tecnica sintetica in 2 righe basata su forma casa/trasferta, xG e valore quota."
  }}
}}

DOSSIER PARTITE:
{dossier_partite_json}"""

        resp = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.2),
        )
        txt = (resp.text or "").strip()
        if txt.startswith("```"):
            txt = txt.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        return json.loads(txt)
    except Exception:
        return {}
