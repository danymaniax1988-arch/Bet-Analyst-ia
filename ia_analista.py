import os
import json
import streamlit as st
from google import genai
from google.genai import types

FILE_KEY = "gemini_api_key.txt"

def carica_chiave_gemini():
    # 1. Cerca nei Secrets di Streamlit Cloud
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        pass
    # 2. Cerca nella sessione corrente
    if st.session_state.get("gemini_key"):
        return st.session_state["gemini_key"].strip()
    # 3. Cerca nel file locale sul PC
    if os.path.exists(FILE_KEY):
        try:
            with open(FILE_KEY, "r", encoding="utf-8") as f:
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
        with open(FILE_KEY, "w", encoding="utf-8") as f:
            f.write(chiave)
    except Exception:
        pass

def box_chiave_sidebar():
    st.sidebar.markdown("### 🧠 Motore Gemini IA")
    chiave_att = carica_chiave_gemini()
    if chiave_att:
        st.sidebar.success("🟢 Gemini IA Attivo")
        with st.sidebar.expander("🔑 Cambia API Key"):
            nuova = st.text_input("Nuova API Key:", type="password", key="inp_new_gem")
            if st.button("Salva Chiave", key="btn_upd_gem"):
                if nuova.startswith("AIza"):
                    salva_chiave_gemini(nuova)
                    st.rerun()
    else:
        st.sidebar.warning("🔴 Inserisci la chiave gratuita Google AI Studio")
        k_in = st.sidebar.text_input("Incolla API Key (AIza...):", type="password", key="inp_gem_key")
        if st.sidebar.button("💾 Attiva Gemini IA", type="primary", use_container_width=True):
            if k_in.strip().startswith("AIza"):
                salva_chiave_gemini(k_in)
                st.toast("✅ Motore Gemini IA attivato!", icon="🧠")
                st.rerun()
            else:
                st.sidebar.error("Chiave non valida (deve iniziare con AIza).")

@st.cache_data(ttl=1800, show_spinner=False)
def analisi_profonda_partita_gemini(api_key, dati_match_testo, partita, giocata_suggerita, quota):
    if not api_key:
        return "⚠️ Inserisci la tua API Key gratuita di Google AI Studio nella barra laterale per sbloccare l'analisi profonda di Gemini."
    try:
        client = genai.Client(api_key=api_key)
        prompt = f"""Sei un analista professionista di scommesse sportive e modelli quantitativi.
Analizza questa partita in modo lucido, approfondito e concreto in italiano:

PARTITA: {partita}
MERCATO PROPOSTO: {giocata_suggerita} (Quota stimata ~{quota})
DATI STATISTICI REALI:
{dati_match_testo}

Struttura la risposta esattamente in 4 punti brevi e chiari:
1. **Lettura Tattica & Numerica:** Cosa dicono i numeri reali su attacchi, difese, ritmo, corner/cartellini o minutaggi.
2. **Perché questa quota ha Valore (Value Bet):** Spiega perché questo mercato offre un vantaggio statistico rispetto alla quota ~{quota}.
3. **Confronto con mercati alternativi:** Perché preferire questo esito rispetto ad altre opzioni (es. 1X2 secco, Over/Under o altre linee).
4. **Fattori di Rischio:** L'unico scenario concreto che potrebbe far saltare il pronostico."""

        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.35),
        )
        return resp.text or "Nessuna risposta generata."
    except Exception as e:
        return f"⚠️ Errore chiamata Gemini IA: {e}"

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
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.4),
        )
        return resp.text or "Nessuna risposta."
    except Exception as e:
        return f"⚠️ Errore: {e}"
