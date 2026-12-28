import os
import json
import urllib.parse
import xml.etree.ElementTree as ET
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

HEADERS_WEB = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}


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
    st.sidebar.markdown("### 🧠 Cervello IA (Groq + Web)")
    chiave_att = carica_chiave_gemini()
    if chiave_att:
        st.sidebar.success("🟢 Cervello IA & Sensore News Attivi")
        with st.sidebar.expander("🔑 Cambia Key Groq"):
            nuova = st.text_input("Nuova API Key Groq:", type="password", key="inp_new_groq")
            if st.button("Salva Key Groq", key="btn_upd_groq"):
                if len(nuova.strip()) > 10:
                    salva_chiave_groq(nuova)
                    st.rerun()
    else:
        st.sidebar.warning("🔴 Inserisci chiave gratuita Groq")
        k_in = st.sidebar.text_input("Incolla API Key Groq:", type="password", key="inp_groq_key")
        if st.sidebar.button("💾 Attiva Cervello IA", type="primary", use_container_width=True):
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
                "qwen/qwen3-32b",
                "meta-llama/llama-4-scout-17b-16e-instruct",
                "llama-3.1-70b-versatile",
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
    return "llama-3.3-70b-versatile"


def _chiama_groq_llm(chiave_api, prompt_testo, max_tok=450, temp=0.35):
    chiave_pulita = chiave_api.strip()
    if not chiave_pulita:
        return "⚠️ Chiave API Groq mancante."

    headers = {
        "Authorization": f"Bearer {chiave_pulita}",
        "Content-Type": "application/json",
    }

    base_groq = "https://" + "api." + "groq.com" + "/openai/v1"
    modelli_candidati = []

    try:
        r_mod = requests.get(f"{base_groq}/models", headers=headers, timeout=8)
        if r_mod.status_code == 200:
            tutti = [m.get("id", "") for m in r_mod.json().get("data", []) if m.get("id")]
            esclusi = ("whisper", "orpheus", "tts", "guard", "embed", "vision")
            validi = [m for m in tutti if not any(k in m.lower() for k in esclusi)]
            # Ordina dando priorità a llama / qwen / gemma / deepseek / gpt
            priorita = [m for m in validi if any(k in m.lower() for k in ("llama", "qwen", "gemma", "deepseek", "gpt", "mixtral"))]
            modelli_candidati = priorita + [m for m in validi if m not in priorita]
    except Exception:
        pass

    if not modelli_candidati:
        modelli_candidati = ["llama-3.3-70b-versatile", "qwen-qwq-32b", "gemma2-9b-it"]

    ultimo_err = ""
    for mod_id in modelli_candidati[:5]:
        payload = {
            "model": mod_id,
            "messages": [{"role": "user", "content": prompt_testo}],
            "temperature": temp,
            "max_tokens": max_tok,
        }
        try:
            r = requests.post(
                f"{base_groq}/chat/completions",
                headers=headers,
                json=payload,
                timeout=14,
            )
            if r.status_code == 200:
                data = r.json()
                return data["choices"][0]["message"]["content"].strip()
            ultimo_err = f"Errore Groq ({r.status_code}): {r.text[:160]}"
        except Exception as e:
            ultimo_err = f"Errore connessione Groq: {e}"

    return ultimo_err





@st.cache_data(ttl=3600, show_spinner=False)
def estrai_contesto_prematch_ia(api_key, casa, ospite):
    default_ctx = {
        "assenti_casa": 0,
        "assenti_ospite": 0,
        "manca_chiave_casa": False,
        "manca_chiave_ospite": False,
        "turnover_casa": False,
        "turnover_ospite": False,
        "sintesi_news": "Nessuna criticità rilevante segnalata nelle ultime ore; formazioni tipo attese.",
        "news_trovate": False,
    }
    news = cerca_news_prematch_web(casa, ospite)
    if not news or not api_key:
        return default_ctx

    testo_news = "\n".join([f"- {n}" for n in news])
    prompt = (
        f"Sei un analista calcistico oggettivo. Analizza SOLO questi titoli di cronaca pre-partita per {casa} vs {ospite}:\n"
        f"{testo_news}\n\n"
        f"Estrai i fatti reali su infortuni, squalifiche o turnover e rispondi ESCLUSIVAMENTE con un oggetto JSON valido con queste chiavi esatte:\n"
        f'{{"assenti_casa": int (0-5), "assenti_ospite": int (0-5), '
        f'"manca_chiave_casa": bool, "manca_chiave_ospite": bool, '
        f'"turnover_casa": bool, "turnover_ospite": bool, '
        f'"sintesi_news": "frase breve in italiano (max 25 parole) che riassume assenze o stato delle squadre"}}'
    )
    try:
        raw = _chiama_groq_llm(api_key, prompt, temp=0.1, json_mode=True, max_tok=250)
        parsed = json.loads(raw)
        return {
            "assenti_casa": int(parsed.get("assenti_casa", 0)),
            "assenti_ospite": int(parsed.get("assenti_ospite", 0)),
            "manca_chiave_casa": bool(parsed.get("manca_chiave_casa", False)),
            "manca_chiave_ospite": bool(parsed.get("manca_chiave_ospite", False)),
            "turnover_casa": bool(parsed.get("turnover_casa", False)),
            "turnover_ospite": bool(parsed.get("turnover_ospite", False)),
            "sintesi_news": str(parsed.get("sintesi_news", default_ctx["sintesi_news"])),
            "news_trovate": True,
        }
    except Exception:
        default_ctx["sintesi_news"] = f"Ultime dal web: {news[0][:110]}"
        default_ctx["news_trovate"] = True
        return default_ctx


@st.cache_data(ttl=120)
def scarica_quote_reali_sport(chiave_api, sport_key):
    out = {}
    if not chiave_api or not sport_key:
        return out
    try:
        url = "https://" + "api." + "the-odds-api.com" + f"/v4/sports/{sport_key}/odds"
        params = {
            "apiKey": chiave_api.strip(),
            "regions": "eu,uk",
            "markets": "h2h,totals",
            "oddsFormat": "decimal",
        }
        r = requests.get(url, params=params, timeout=8)
        if r.status_code != 200:
            return out

        preferiti = ["bet365", "pinnacle", "williamhill", "betfair", "unibet", "marathonbet"]
        for ev in r.json():
            home = ev.get("home_team", "").strip().lower()
            away = ev.get("away_team", "").strip().lower()
            if not home or not away:
                continue

            bks = ev.get("bookmakers", [])
            if not bks:
                continue

            def _rank_bk(b):
                k = b.get("key", "").lower()
                for idx_p, nome_p in enumerate(preferiti):
                    if nome_p in k:
                        return idx_p
                return 99

            bks_sorted = sorted(bks, key=_rank_bk)

            q1, qx, q2, qo25 = None, None, None, None
            fonte_bk = "MKT-EU"
            for bk in bks_sorted:
                bk_key = bk.get("key", "").lower()
                for mkt in bk.get("markets", []):
                    m_key = mkt.get("key", "")
                    if m_key == "h2h" and q1 is None:
                        t1, tx, t2 = None, None, None
                        for oc in mkt.get("outcomes", []):
                            nm = oc.get("name", "").strip().lower()
                            pr = float(oc.get("price", 0))
                            if pr <= 1.01:
                                continue
                            if nm == home:
                                t1 = pr
                            elif nm == away:
                                t2 = pr
                            elif nm in ("draw", "pareggio", "x"):
                                tx = pr
                        if t1 and t2:
                            q1, qx, q2 = t1, tx, t2
                            fonte_bk = "BET365" if "bet365" in bk_key else bk_key.upper()[:8]
                    elif m_key == "totals" and qo25 is None:
                        for oc in mkt.get("outcomes", []):
                            if oc.get("name", "").lower() == "over" and float(oc.get("point", 0)) == 2.5:
                                pr = float(oc.get("price", 0))
                                if pr > 1.01:
                                    qo25 = pr

            if q1 or q2 or qo25:
                out[f"{home}|{away}"] = {
                    "1": q1,
                    "X": qx,
                    "2": q2,
                    "O25": qo25,
                    "GG": None,
                    "Fonte": fonte_bk,
                }
    except Exception:
        pass
    return out



@st.cache_data(ttl=1800, show_spinner=False)
def analisi_profonda_partita_gemini(api_key, dati_match_testo, partita, giocata_suggerita, quota):
    if not api_key:
        return "⚠️ Inserisci la tua API Key gratuita di Groq nella barra laterale."
    try:
        prompt = (
            f"Sei il Capo Analista Calcistico di una redazione stile ScoreAI.\n"
            f"Il nostro motore quantitativo (Elo + Dixon-Coles + Gradient Boosting + Sensore News) ha scelto questa giocata perché ha VERO VALORE MATEMATICO (non è una favorita presa a caso).\n"
            f"Scrivi un'analisi persuasiva, chiara e professionale in 3 brevi paragrafi:\n"
            f"1. **Stato di Forma & Numeri Chiave** (cita gol fatti/subiti, xG, tiri in porta, punti ultimi 5 match).\n"
            f"2. **Situazione Squadre & Assenze** (integra le ultime dal web).\n"
            f"3. **Perché Giocare Questo Pronostico** (spiega il vantaggio rispetto alla quota ~{quota} e il fattore tattico decisivo).\n\n"
            f"PARTITA: {partita}\n"
            f"GIOCATA SCELTA: {giocata_suggerita} (@{quota})\n"
            f"SCHEDA TECNICA:\n{dati_match_testo}"
        )
        return _chiama_groq_llm(api_key, prompt, temp=0.35, max_tok=650)
    except Exception as e:
        return f"⚠️ Errore Cervello IA: {e}"


@st.cache_data(ttl=1800, show_spinner=False)
def analisi_schedina_gemini(api_key, nome_schedina, elenco_eventi_testo, quota_tot, prob_comb):
    if not api_key:
        return "⚠️ Inserisci la tua API Key gratuita di Groq nella barra laterale."
    try:
        prompt = (
            f"Sei il Capo Analista di una redazione di pronostici calcistici stile ScoreAI.\n"
            f"Valuta questa schedina generata dal sistema in italiano, con tono convincente, tecnico e trasparente:\n\n"
            f"TIPO SCHEDINA: {nome_schedina}\n"
            f"QUOTA TOTALE: ~{quota_tot:.2f} | PROBABILITÀ COMBINATA STIMATA: {prob_comb:.1f}%\n"
            f"EVENTI SELEZIONATI:\n{elenco_eventi_testo}\n\n"
            f"Rispondi in 3 punti brevi: 1. Perché la schedina ha valore reale. 2. La colonna portante più solida. 3. La variabile chiave da monitorare."
        )
        return _chiama_groq_llm(api_key, prompt, temp=0.35, max_tok=550)
    except Exception as e:
        return f"⚠️ Errore Cervello IA: {e}"


def domanda_diretta_gemini(api_key, partita, dati_match_testo, domanda_utente):
    if not api_key:
        return "⚠️ Inserisci prima la API Key di Groq nella barra laterale."
    try:
        prompt = (
            f"Sei un analista calcistico esperto. Rispondi in modo diretto, convincente e basato esclusivamente sui numeri reali e sulle news della partita:\n\n"
            f"PARTITA: {partita}\n"
            f"DATI DISPONIBILI: {dati_match_testo}\n"
            f"DOMANDA UTENTE: {domanda_utente}"
        )
        return _chiama_groq_llm(api_key, prompt, temp=0.4, max_tok=500)
    except Exception as e:
        return f"⚠️ Errore: {e}"
