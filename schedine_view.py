import streamlit as st
import pandas as pd
from itertools import combinations
from registro import aggiungi_da_autopilot
from dati_motore import badge_affidabilita
from ia_analista import carica_chiave_gemini, analisi_profonda_partita_gemini, domanda_diretta_gemini

def _trova_combo_blindata(df_pool, lista_n, q_min, q_max, q_ideale, preferisci_quote_alte=False):
    if df_pool.empty:
        return None
    pool = df_pool.head(22).to_dict("records")
    miglior_combo = None
    miglior_score = -9999.0

    for n_ev in lista_n:
        if len(pool) < n_ev:
            continue
        cont = 0
        for combo in combinations(pool, n_ev):
            cont += 1
            if cont > 3500:
                break
            partite = {r["Partita"].strip().lower() for r in combo}
            giocate = {r["Giocata IA Consigliata"].strip().lower() for r in combo}
            giocatori = {r["Giocata IA Consigliata"].split("—")[0].strip().lower() for r in combo if "—" in r["Giocata IA Consigliata"]}
            if len(partite) < n_ev or len(giocate) < n_ev:
                continue
            if "—" in combo[0]["Giocata IA Consigliata"] and len(giocatori) < n_ev:
                continue

            q_tot, prob_tot = 1.0, 1.0
            for r in combo:
                q_tot *= float(r["Quota Bookmaker"])
                prob_tot *= (float(r["Probabilità IA %"]) / 100.0)

            if q_min <= q_tot <= q_max:
                dist = abs(q_tot - q_ideale)
                score = (prob_tot * 100.0) - (dist * (0.20 if preferisci_quote_alte else 1.2))
                if score > miglior_score:
                    miglior_score = score
                    miglior_combo = combo
    return miglior_combo

def _render_blocco_schedine(df_sport, etichetta):
    if df_sport.empty:
        st.info(f"Nessun pronostico disponibile per **{etichetta}** al momento.")
        return

    config_bollette = [
        ("🛡️ RADDOPPIO PROGRESSIVO (1.90 - 2.20)", [1, 2], 1.90, 2.20, 2.02, "success", False),
        ("🎯 TRIPLA DEL GIORNO (2.80 - 3.60)", [2, 3], 2.80, 3.60, 3.10, "success", False),
        ("🃏 POKER DEL GIORNO (4.60 - 6.50)", [3, 4], 4.60, 6.50, 5.50, "info", False),
        ("🚀 BOMBA DEL GIORNO (5-8 Eventi Quota Alta)", [5, 6, 7, 8], 20.0, 999.0, 40.0, "warning", True),
    ]

    usate_chiavi = set()
    usate_giocate = set()
    usate_partite = set()
    cols = st.columns(2)

    for idx, (titolo, lista_n, q_min, q_max, q_ideale, stile, is_bomba) in enumerate(config_bollette):
        with cols[idx % 2]:
            with st.container(border=True):
                st.markdown(f"### {titolo}")
                df_lib = df_sport[
                    (~df_sport["ChiaveUnica"].isin(usate_chiavi)) &
                    (~df_sport["GiocataNorm"].isin(usate_giocate)) &
                    (~df_sport["PartitaNorm"].isin(usate_partite))
                ]
                if is_bomba:
                    df_lib_b = df_lib[df_lib["Quota Bookmaker"] >= 1.80]
                    combo = _trova_combo_blindata(df_lib_b, [5, 6, 7, 8], 20.0, 999.0, 40.0, True)
                    if not combo:
                        df_lib_b2 = df_lib[df_lib["Quota Bookmaker"] >= 1.68]
                        combo = _trova_combo_blindata(df_lib_b2, [5, 6, 7, 8], 14.0, 999.0, 28.0, True)
                elif "POKER" in titolo:
                    df_lib_p = df_lib[df_lib["Quota Bookmaker"] >= 1.65]
                    combo = _trova_combo_blindata(df_lib_p, lista_n, q_min, q_max, q_ideale, False)
                elif "TRIPLA" in titolo:
                    df_lib_t = df_lib[df_lib["Quota Bookmaker"] >= 1.52]
                    combo = _trova_combo_blindata(df_lib_t, lista_n, q_min, q_max, q_ideale, False)
                else:
                    combo = _trova_combo_blindata(df_lib, lista_n, q_min, q_max, q_ideale, False)

                if not combo:
                    st.caption(f"⏸️ Partite diverse insufficienti oggi per comporre **{titolo}** senza duplicati.")
                    continue

                q_tot, prob_tot = 1.0, 1.0
                for r in combo:
                    usate_chiavi.add(r["ChiaveUnica"])
                    usate_giocate.add(r["GiocataNorm"])
                    usate_partite.add(r["PartitaNorm"])
                    q_tot *= float(r["Quota Bookmaker"])
                    prob_tot *= (float(r["Probabilità IA %"]) / 100.0)
                    st.markdown(f"**{r['Partita']}** *({r['Data']})*\n* 🎯 **{r['Giocata IA Consigliata']}**\n* {badge_affidabilita(r['Probabilità IA %'])} | Quota: **~{r['Quota Bookmaker']}**")
                    with st.expander("🔬 Analisi dettagliata IA"):
                        st.markdown(r["Motivazione Tecnica IA"])

                riepilogo = f"**Quota Totale ({len(combo)} eventi): ~{q_tot:.2f}** | Probabilità Combinata IA: **{prob_tot*100:.1f}%**"
                if stile == "success":
                    st.success(riepilogo)
                elif stile == "info":
                    st.info(riepilogo)
                else:
                    st.warning(riepilogo)

                nome_breve = titolo.split(" (")[0]
                if st.button(f"💾 Salva {nome_breve} nel Registro", key=f"sv_b_{etichetta}_{idx}", use_container_width=True):
                    nomi_p = " + ".join([x["Partita"] for x in combo])[:90]
                    nomi_g = " | ".join([x["Giocata IA Consigliata"] for x in combo])[:130]
                    puntata_def = 2.0 if "RADDOPPIO" in nome_breve else 5.0
                    if aggiungi_da_autopilot(f"🎟️ {nome_breve} ({etichetta})", nomi_p, nomi_g, round(q_tot, 2), puntata_def):
                        st.toast("✅ Schedina salvata nel Registro!", icon="💾")
                    else:
                        st.warning("Già salvata oggi nel Registro!")
def mostra_generatore_schedine(pronostici):
    st.subheader("🎟️ GENERATORE SCHEDINE — Raddoppio Progressivo, Tripla, Poker & Bomba")
    if not pronostici:
        st.info("Esegui prima una scansione per generare le schedine.")
        return

    df = pd.DataFrame(pronostici).copy()
    df["ChiaveUnica"] = df["Partita"].str.strip().str.lower() + "|" + df["Giocata IA Consigliata"].str.strip().str.lower()
    df["PartitaNorm"] = df["Partita"].str.strip().str.lower()
    df["GiocataNorm"] = df["Giocata IA Consigliata"].str.strip().str.lower()

    df_calcio = df[~df["Sport"].str.contains("NBA", na=False)]
    df_nba = df[df["Sport"].str.contains("NBA", na=False)]

    tab_c, tab_n, tab_custom = st.tabs([
        "⚽ Schedine Calcio",
        "🏀 Schedine NBA",
        "🛠️ Costruttore Su Misura"
    ])

    with tab_c:
        _render_blocco_schedine(df_calcio, "Calcio")
    with tab_n:
        _render_blocco_schedine(df_nba, "NBA")
    with tab_custom:
        st.markdown("### 🛠️ Costruisci la tua Schedina Personalizzata")
        n_sel = st.slider("Numero di eventi:", min_value=1, max_value=8, value=2)
        opzioni = [f"{r['Sport']} | {r['Partita']} — {r['Giocata IA Consigliata']} (~{r['Quota Bookmaker']})" for _, r in df.iterrows()]
        scelte = st.multiselect("Scegli gli eventi:", opzioni, max_selections=n_sel)
        if scelte:
            q_tot = 1.0
            for idx_s, s in enumerate(scelte):
                pos = opzioni.index(s)
                r = df.iloc[pos]
                q_tot *= float(r["Quota Bookmaker"])
                st.write(f"{idx_s+1}. **{r['Partita']}** — {r['Giocata IA Consigliata']} (**~{r['Quota Bookmaker']}**)")
            st.success(f"**Quota Totale Stimata: ~{q_tot:.2f}**")
            if st.button("💾 Salva Schedina Personalizzata nel Registro", use_container_width=True):
                nomi_p = " + ".join([df.iloc[opzioni.index(s)]["Partita"] for s in scelte])[:90]
                nomi_g = " | ".join([df.iloc[opzioni.index(s)]["Giocata IA Consigliata"] for s in scelte])[:130]
                if aggiungi_da_autopilot("🛠️ Custom IA", nomi_p, nomi_g, round(q_tot, 2), 5.0):
                    st.toast("✅ Salvata nel Registro!", icon="💾")
                else:
                    st.warning("Già salvata nel Registro.")

def mostra_sala_analisi(pronostici):
    st.subheader("🔬 SALA ANALISI IA — Ragionamento Profondo & Confronto Mercati")
    chiave_gem = carica_chiave_gemini()
    if not chiave_gem:
        st.warning("🔑 Per sbloccare l'analisi ragionata di **Gemini 2.5 Flash**, incolla la tua API Key gratuita di Google AI Studio nella barra laterale a sinistra!")
    else:
        st.success("🧠 **Gemini 2.5 Flash attivo:** Clicca su qualsiasi partita per ottenere l'analisi tattica completa o fargli una domanda diretta.")

    if not pronostici:
        st.info("Nessun pronostico caricato. Avvia la scansione dalla scheda Auto-Pilot.")
        return

    filtro = st.radio("Filtra analisi:", ["Tutti", "⚽ Calcio", "🏀 NBA"], horizontal=True)
    lista = pronostici
    if filtro == "⚽ Calcio":
        lista = [r for r in pronostici if "NBA" not in r["Sport"]]
    elif filtro == "🏀 NBA":
        lista = [r for r in pronostici if "NBA" in r["Sport"]]

    for idx_a, r in enumerate(lista[:15]):
        with st.container(border=True):
            c1, c2 = st.columns([3, 1])
            with c1:
                st.markdown(f"### {r['Sport']} — {r['Partita']}")
                st.caption(f"🗓️ {r['Data']} | 🎯 Scelta IA: **{r['Giocata IA Consigliata']}**")
            with c2:
                st.markdown(f"**{badge_affidabilita(r['Probabilità IA %'])}**")
                st.caption(f"Quota ~**{r['Quota Bookmaker']}** | {r['Stato Valore']}")

            with st.expander("📊 Dati Statistici Base (Calcolati dal Motore)"):
                st.markdown(r["Motivazione Tecnica IA"])

            if chiave_gem:
                chiave_stato_ai = f"ai_resp_{idx_a}_{r['Partita']}_{r['Giocata IA Consigliata']}"
                if st.button("🧠 Genera Analisi Profonda con Gemini IA", key=f"btn_ai_{idx_a}_{r['Partita'][:10]}", type="primary"):
                    with st.spinner("Gemini sta analizzando statistiche, quote e mercati alternativi..."):
                        testo_ai = analisi_profonda_partita_gemini(
                            chiave_gem,
                            r["Motivazione Tecnica IA"],
                            r["Partita"],
                            r["Giocata IA Consigliata"],
                            r["Quota Bookmaker"]
                        )
                        st.session_state[chiave_stato_ai] = testo_ai

                if chiave_stato_ai in st.session_state:
                    st.info(st.session_state[chiave_stato_ai])

                dom = st.text_input("💬 Fai una domanda a Gemini su questa partita:", placeholder="Es. Perché preferire questo mercato rispetto a Over 2.5 o 1X2?", key=f"q_ai_{idx_a}_{r['Partita'][:10]}")
                if dom:
                    with st.spinner("Gemini risponde..."):
                        risp_d = domanda_diretta_gemini(chiave_gem, r["Partita"], r["Motivazione Tecnica IA"], dom)
                        st.success(risp_d)
