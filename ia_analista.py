import os
import requests
import streamlit as st

FILE_KEY_GROQ = "groq_api_key.txt"
FILE_KEY_ODDS = "odds_api_key.txt"

GROQ_H1 = "https://" + "api."
GROQ_H2 = "groq.com"
GROQ_PATH = "/openai/v1/chat/completions"

ODDS_H1 = "https://" + "api."
ODDS_H2 = "the-odds-api.com"
ODDS_PATH = "/v4/sports/"

def carica_chiave_gemini():
    try:
        if "GROQ_API_KEY" in st.secrets:
            return str(st.secrets["GROQ_API_KEY"]).strip()
    except Exception:
        pass
    if st.session_state.get("groq_key"):
        return st.session_state["groq_key"].strip()
    if os.path.exists(FILE_KEY_GROQ):
        try:
            with open(FILE_KEY_GROQ, "r", encoding="utf-8") as f:
                k = f.read().strip()
                if k:
                    st.session_state["groq_key"] = k
                    return k
        except Exception:
            pass
    return ""

def salva_chiave_groq(chiave):
    chiave = chiave.strip()
    st.session_state["groq_key"] = chiave
    try:
        with open(FILE_KEY_GROQ, "w", encoding="utf-8") as f:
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
    st.sidebar.markdown("### 🧠 Groq IA (Auto-Model)")
    chiave_att = carica_chiave_gemini()
    if chiave_att:
        st.sidebar.success("🟢 Groq IA Attivo")
        with st.sidebar.expander("🔑 Cambia Key Groq"):
            nuova = st.text_input("Nuova API Key Groq:", type="password", key="inp_new_groq")
            if st.button("Salva Key Groq", key="btn_upd_groq"):
                if len(nuova.strip()) > 10:
                    salva_chiave_groq(nuova)
                    st.rerun()
    else:
        st.sidebar.warning("🔴 Inserisci chiave gratuita Groq")
        k_in = st.sidebar.text_input("Incolla API Key Groq:", type="password", key="inp_groq_key")
        if st.sidebar.button("💾 Attiva Groq IA", type="primary", use_container_width=True):
            if len(k_in.strip()) > 10:
                salva_chiave_groq(k_in)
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
        st.sidebar.info("🟡 Inserisci Odds API Key per quote reali 100%")
        ko_in = st.sidebar.text_input("Incolla Odds API Key:", type="password", key="inp_odds_key")
        if st.sidebar.button("💾 Attiva Quote Reali", use_container_width=True):
            if len(ko_in.strip()) > 10:
                salva_chiave_odds(ko_in)
                st.cache_data.clear()
                st.toast("✅ Quote reali bookmaker attivate!", icon="💹")
                st.rerun()
def _scegli_modello_groq(api_key):
    if st.session_state.get("groq_modello_valido"):
        return st.session_state["groq_modello_valido"]
    try:
        url_mod = GROQ_H1 + GROQ_H2 + "/openai/v1/models"
        r = requests.get(url_mod, headers={"Authorization": f"Bearer {api_key}"}, timeout=8)
        if r.status_code == 200:
            ids = [
                m["id"]
                for m in r.json().get("data", [])
                if "whisper" not in m["id"].lower()
                and "guard" not in m["id"].lower()
                and "tts" not in m["id"].lower()
            ]
            preferiti = [
                "llama-3.3-70b-versatile",
                "llama-3.1-70b-versatile",
                "meta-llama/llama-4-scout-17b-16e-instruct",
                "qwen/qwen3-32b",
                "llama-3.1-8b-instant",
            ]
            for p in preferiti:
                if p in ids:
                    st.session_state["groq_modello_valido"] = p
                    return p
            if ids:
                st.session_state["groq_modello_valido"] = ids[0]
                return ids[0]
    except Exception:
        pass
    return "llama-3.1-8b-instant"

def _chiama_groq_llm(api_key, prompt, temp=0.35):
    url = GROQ_H1 + GROQ_H2 + GROQ_PATH
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    modello_attivo = _scegli_modello_groq(api_key)
    payload = {
        "model": modello_attivo,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temp,
        "max_tokens": 550,
    }
    r = requests.post(url, headers=headers, json=payload, timeout=15)
    if r.status_code != 200:
        st.session_state.pop("groq_modello_valido", None)
        raise RuntimeError(f"Errore Groq ({r.status_code}): {r.text[:180]}")
    data = r.json()
    return data["choices"][0]["message"]["content"].strip()

@st.cache_data(ttl=3600, show_spinner=False)
def scarica_quote_reali_sport(api_key, sport_key):
    if not api_key or not sport_key:
        return {}
    mappa_quote = {}
    try:
        url = ODDS_H1 + ODDS_H2 + ODDS_PATH + sport_key + "/odds"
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
        return "⚠️ Inserisci la tua API Key gratuita di Groq nella barra laterale."
    try:
        prompt = (
            f"Sei un tipster professionista e analista quantitativo di altissimo livello.\n"
            f"Il nostro motore a 3 algoritmi (Gradient Boosting + Dixon-Coles con Tiri in Porta + Rating Elo) ha selezionato questa giocata.\n"
            f"Leggi i numeri reali qui sotto e spiega in 4-5 righe incisive, autorevoli e convincenti PERCHÉ questa giocata è statisticamente solida:\n\n"
            f"PARTITA: {partita}\n"
            f"PRONOSTICO SCELTO: {giocata_suggerita} (Quota ~{quota})\n"
            f"DATI REALI CALCOLATI:\n{dati_match_testo}\n\n"
            f"Cita esplicitamente i numeri (Gradient Boosting %, tiri in porta, Elo, gol casa/trasferta, quota minima WinnerOdds) e chiudi con l'unico fattore tattico da monitorare."
        )
        return _chiama_groq_llm(api_key, prompt, temp=0.35)
    except Exception as e:
        return f"⚠️ Errore Groq IA: {e}"

@st.cache_data(ttl=1800, show_spinner=False)
def analisi_schedina_gemini(api_key, nome_schedina, elenco_eventi_testo, quota_tot, prob_comb):
    if not api_key:
        return "⚠️ Inserisci la tua API Key gratuita di Groq nella barra laterale."
    try:
        prompt = (
            f"Sei il Capo Analista di una redazione di pronostici calcistici.\n"
            f"Valuta questa bolletta generata dal sistema in italiano, con tono convincente, tecnico e trasparente:\n\n"
            f"TIPO SCHEDINA: {nome_schedina}\n"
            f"QUOTA TOTALE: ~{quota_tot:.2f} | PROBABILITÀ COMBINATA STIMATA: {prob_comb:.1f}%\n"
            f"EVENTI SELEZIONATI:\n{elenco_eventi_testo}\n\n"
            f"Rispondi in 3 punti brevi: 1. Perché la bolletta è ben costruita. 2. La colonna portante più solida. 3. La variabile chiave."
        )
        return _chiama_groq_llm(api_key, prompt, temp=0.35)
    except Exception as e:
        return f"⚠️ Errore Groq IA: {e}"

def domanda_diretta_gemini(api_key, partita, dati_match_testo, domanda_utente):
    if not api_key:
        return "⚠️ Inserisci prima la API Key di Groq nella barra laterale."
    try:
        prompt = (
            f"Sei un analista calcistico esperto. Rispondi in modo diretto, convincente e basato esclusivamente sui numeri reali:\n\n"
            f"PARTITA: {partita}\n"
            f"DATI DISPONIBILI: {dati_match_testo}\n"
            f"DOMANDA UTENTE: {domanda_utente}"
        )
        return _chiama_groq_llm(api_key, prompt, temp=0.4)
    except Exception as e:
        return f"⚠️ Errore: {e}"
