import streamlit as st
import pandas as pd
from itertools import combinations
from registro import aggiungi_da_autopilot
from dati_motore import badge_affidabilita
from ia_analista import (
    carica_chiave_gemini,
    analisi_profonda_partita_gemini,
    analisi_schedina_gemini,
    domanda_diretta_gemini,
)

def _trova_combo_blindata(df_pool, lista_n, q_min, q_max, q_ideale, preferisci_quote_alte=False):
    if df_pool.empty:
        return None
    pool = df_pool.head(26).to_dict("records")
    miglior_combo = None
    miglior_score = -9999.0

    for n_ev in lista_n:
        if len(pool) < n_ev:
            continue
        cont = 0
        for combo in combinations(pool, n_ev):
            cont += 1
            if cont > 4500:
                break
            partite = {r["Partita"].strip().lower() for r in combo}
            if len(partite) < n_ev:
                continue

            q_tot, prob_tot = 1.0, 1.0
            for r in combo:
                q_tot *= float(r["Quota Bookmaker"])
                prob_tot *= (float(r["Probabilità IA %"]) / 100.0)

            if q_min <= q_tot <= q_max:
                dist = abs(q_tot - q_ideale)
                score = (prob_tot * 100.0) - (dist * (0.14 if preferisci_quote_alte else 0.9))
                if score > miglior_score:
                    miglior_score = score
                    miglior_combo = combo
    return miglior_combo

def _mostra_sistema_integrale(df):
    st.markdown("### 📐 SISTEMA INTEGRALE A CORREZIONE D'ERRORE (4–5 Partite a Quota Alta)")
    st.write("L'algoritmo seleziona le migliori partite a quota medio-alta e sviluppa automaticamente le combinazioni per proteggerti anche in caso di 1 o 2 errori.")

    c1, c2, c3 = st.columns(3)
    n_partite_sis = c1.radio("Numero partite nel sistema:", [4, 5], horizontal=True)
    stake_col = c2.number_input("Puntata per colonna (€):", min_value=0.50, max_value=50.0, value=1.0, step=0.50)
    includi_quintupla = c3.checkbox("Includi anche 4uple / 5upla", value=True)

    pool_alto = []
    for _, r in df.iterrows():
        q_curr = float(r["Quota Bookmaker"])
        g_curr = r["Giocata IA Consigliata"]
        p_curr = float(r["Probabilità IA %"])

        if q_curr >= 1.72:
            pool_alto.append({
                "Partita": r["Partita"],
                "Sport": r["Sport"],
                "Data": r["Data"],
                "Giocata": g_curr,
                "Quota": q_curr,
                "Prob": p_curr,
                "Motivo": r["Motivazione Tecnica IA"],
            })
        elif float(r.get("QuotaOver25", 0)) >= 1.72 and float(r.get("ProbOver25", 0)) >= 52.0:
            pool_alto.append({
                "Partita": r["Partita"],
                "Sport": r["Sport"],
                "Data": r["Data"],
                "Giocata": "Over 2.5 Gol",
                "Quota": float(r["QuotaOver25"]),
                "Prob": float(r["ProbOver25"]),
                "Motivo": r["Motivazione Tecnica IA"],
            })

    df_sis = pd.DataFrame(pool_alto).drop_duplicates(subset=["Partita"]).sort_values(by="Prob", ascending=False).head(n_partite_sis) if pool_alto else pd.DataFrame()

    if len(df_sis) < n_partite_sis:
        st.info(f"Oggi ci sono solo **{len(df_sis)}** partite con quote alte che superano i filtri statistici (ne servono {n_partite_sis}). Abbassa leggermente la quota minima in Auto-Pilot per ampliare il pool.")
        return

    eventi_sis = df_sis.to_dict("records")
    for idx_e, ev in enumerate(eventi_sis):
        with st.container(border=True):
            col_a, col_b = st.columns([3, 1])
            col_a.markdown(f"**{idx_e+1}. {ev['Partita']}** *({ev['Sport']} — {ev['Data']})*\n\n🎯 **{ev['Giocata']}**")
            col_b.markdown(f"**{badge_affidabilita(ev['Prob'])}**\n\nQuota: **~{ev['Quota']:.2f}**")

    quote_lista = [ev["Quota"] for ev in eventi_sis]
    colonne_sviluppate = []
    ordini = [3, 4, 5] if includi_quintupla else [3]
    for k in ordini:
        if k <= n_partite_sis:
            for comb_q in combinations(quote_lista, k):
                prod = 1.0
                for q_val in comb_q:
                    prod *= q_val
                colonne_sviluppate.append((k, round(prod, 2)))

    n_colonne = len(colonne_sviluppate)
    spesa_totale = round(n_colonne * stake_col, 2)

    triple_sorted = sorted([q for (k, q) in colonne_sviluppate if k == 3])
    vincita_min_3 = round(triple_sorted[0] * stake_col, 2) if triple_sorted else 0.0
    vincita_max_tot = round(sum(q * stake_col for (_, q) in colonne_sviluppate), 2)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Colonne Sviluppate", f"{n_colonne} col.")
    m2.metric("Costo Totale", f"{spesa_totale:.2f} €")
    m3.metric(f"Vincita Minima (3 su {n_partite_sis})", f"{vincita_min_3:.2f} €")
    m4.metric(f"Vincita Massima ({n_partite_sis} su {n_partite_sis})", f"{vincita_max_tot:.2f} €")

    if st.button("💾 Salva Sistema Integrale nel Registro", type="primary", use_container_width=True):
        nomi_p = " + ".join([x["Partita"] for x in eventi_sis])[:95]
        nomi_g = f"Sistema Integrale {n_partite_sis}P ({n_colonne} col.): " + " | ".join([x["Giocata"] for x in eventi_sis])[:110]
        quota_media_eq = round(vincita_max_tot / max(spesa_totale, 0.1), 2)
        if aggiungi_da_autopilot("📐 Sistema Integrale", nomi_p, nomi_g, quota_media_eq, spesa_totale):
            st.toast("✅ Sistema Integrale salvato nel Registro!", icon="💾")
        else:
            st.warning("Già salvato oggi nel Registro.")
def mostra_generatore_schedine(pronostici):
    st.subheader("🎟️ GENERATORE SCHEDINE PRO — Poker Over 2.5, La Bomba & Sistema Integrale")
    if not pronostici:
        st.info("Esegui prima una scansione per generare le schedine.")
        return

    df = pd.DataFrame(pronostici).copy()
    df["PartitaNorm"] = df["Partita"].str.strip().str.lower()
    df = df.drop_duplicates(subset=["PartitaNorm"])

    chiave_gem = carica_chiave_gemini()

    tab_uff, tab_sis, tab_custom = st.tabs([
        "🔥 Poker Over 2.5 & 💣 La Bomba",
        "📐 Sistema Integrale (4–5 Partite)",
        "🛠️ Costruttore Su Misura"
    ])

    with tab_uff:
        col_poker, col_bomba = st.columns(2)
        partite_usate_poker = set()

        with col_poker:
            with st.container(border=True):
                st.markdown("### 🔥 POKER OVER 2.5 (4 Partite)")
                st.caption("Le 4 partite con i migliori indici offensivi e xG della giornata selezionate esclusivamente per l'Over 2.5 Gol.")

                df_o25 = df[df["ProbOver25"] >= 53.0].sort_values(by="ProbOver25", ascending=False).head(4)
                if len(df_o25) < 4:
                    df_o25 = df.sort_values(by="ProbOver25", ascending=False).head(4)

                if len(df_o25) < 4:
                    st.info("Meno di 4 partite disponibili oggi per comporre il Poker Over 2.5.")
                else:
                    q_tot_p, prob_tot_p = 1.0, 1.0
                    lista_poker = df_o25.to_dict("records")

                    for r in lista_poker:
                        partite_usate_poker.add(r["PartitaNorm"])
                        qo = float(r["QuotaOver25"])
                        po = float(r["ProbOver25"])
                        q_tot_p *= qo
                        prob_tot_p *= (po / 100.0)
                        st.markdown(f"**{r['Partita']}** *({r['Sport']} — {r['Data']})*\n* 🎯 **Over 2.5 Gol**\n* {badge_affidabilita(po)} | Quota: **~{qo:.2f}**")
                        with st.expander("🔬 Dati offensivi & xG"):
                            st.markdown(r["Motivazione Tecnica IA"])

                    st.success(f"**Quota Totale Poker Over 2.5: ~{q_tot_p:.2f}** | Prob. Combinata: **{prob_tot_p*100:.1f}%**")

                    if chiave_gem:
                        if st.button("🧠 Analisi Gemini sul Poker Over 2.5", key="btn_gem_poker", use_container_width=True):
                            testo_ev = "\n".join([f"- {x['Partita']}: Over 2.5 Gol (@{x['QuotaOver25']}, Prob {x['ProbOver25']}%)" for x in lista_poker])
                            with st.spinner("Gemini sta analizzando il Poker Over 2.5..."):
                                st.session_state["gem_poker_resp"] = analisi_schedina_gemini(chiave_gem, "Poker Over 2.5 (4 Partite)", testo_ev, q_tot_p, prob_tot_p * 100)
                        if "gem_poker_resp" in st.session_state:
                            st.info(st.session_state["gem_poker_resp"])

                    if st.button("💾 Salva Poker Over 2.5 nel Registro", key="sv_poker_o25", use_container_width=True):
                        nomi_p = " + ".join([x["Partita"] for x in lista_poker])[:90]
                        nomi_g = " | ".join([f"{x['Casa']} O2.5" for x in lista_poker])[:130]
                        if aggiungi_da_autopilot("🔥 Poker Over 2.5", nomi_p, nomi_g, round(q_tot_p, 2), 5.0):
                            st.toast("✅ Poker Over 2.5 salvato nel Registro!", icon="💾")
                        else:
                            st.warning("Già salvato oggi nel Registro!")

        with col_bomba:
            with st.container(border=True):
                st.markdown("### 💣 LA BOMBA (5–8 Partite Quota Alta)")
                st.caption("Multipla ambiziosa da 5 a 8 eventi a quota alta, selezionati solo tra i match che hanno superato i filtri statistici.")

                df_lib_bomba = df[~df["PartitaNorm"].isin(partite_usate_poker)]
                df_bomba_alte = df_lib_bomba[df_lib_bomba["Quota Bookmaker"] >= 1.62]
                combo_bomba = _trova_combo_blindata(df_bomba_alte, [5, 6, 7, 8], 14.0, 999.0, 35.0, preferisci_quote_alte=True)
                if not combo_bomba:
                    combo_bomba = _trova_combo_blindata(df_lib_bomba, [5, 6, 7, 8], 8.0, 999.0, 22.0, preferisci_quote_alte=True)

                if not combo_bomba:
                    st.info("Partite insufficienti oggi per comporre una Bomba da almeno 5 eventi senza duplicati.")
                else:
                    q_tot_b, prob_tot_b = 1.0, 1.0
                    for r in combo_bomba:
                        qb = float(r["Quota Bookmaker"])
                        pb = float(r["Probabilità IA %"])
                        q_tot_b *= qb
                        prob_tot_b *= (pb / 100.0)
                        st.markdown(f"**{r['Partita']}** *({r['Sport']} — {r['Data']})*\n* 🎯 **{r['Giocata IA Consigliata']}**\n* {badge_affidabilita(pb)} | Quota: **~{qb:.2f}**")
                        with st.expander("🔬 Dati statistici match"):
                            st.markdown(r["Motivazione Tecnica IA"])

                    st.warning(f"**Quota Totale Bomba ({len(combo_bomba)} eventi): ~{q_tot_b:.2f}** | Prob. Combinata: **{prob_tot_b*100:.1f}%**")

                    if chiave_gem:
                        if st.button("🧠 Analisi Gemini su La Bomba", key="btn_gem_bomba", use_container_width=True):
                            testo_ev = "\n".join([f"- {x['Partita']}: {x['Giocata IA Consigliata']} (@{x['Quota Bookmaker']}, Prob {x['Probabilità IA %']}%)" for x in combo_bomba])
                            with st.spinner("Gemini sta valutando La Bomba..."):
                                st.session_state["gem_bomba_resp"] = analisi_schedina_gemini(chiave_gem, f"La Bomba ({len(combo_bomba)} eventi)", testo_ev, q_tot_b, prob_tot_b * 100)
                        if "gem_bomba_resp" in st.session_state:
                            st.info(st.session_state["gem_bomba_resp"])

                    if st.button("💾 Salva La Bomba nel Registro", key="sv_bomba_pro", use_container_width=True):
                        nomi_p = " + ".join([x["Partita"] for x in combo_bomba])[:90]
                        nomi_g = " | ".join([x["Giocata IA Consigliata"] for x in combo_bomba])[:130]
                        if aggiungi_da_autopilot("💣 La Bomba", nomi_p, nomi_g, round(q_tot_b, 2), 2.0):
                            st.toast("✅ La Bomba salvata nel Registro!", icon="💾")
                        else:
                            st.warning("Già salvata oggi nel Registro!")

    with tab_sis:
        _mostra_sistema_integrale(df)

    with tab_custom:
        st.markdown("### 🛠️ Costruisci la tua Schedina Personalizzata")
        n_sel = st.slider("Numero di eventi:", min_value=1, max_value=10, value=3)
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
    st.subheader("🔬 SALA ANALISI APPROFONDITA — Lettura Tecnica Gemini IA")
    chiave_gem = carica_chiave_gemini()
    if not chiave_gem:
        st.warning("🔑 Inserisci la tua API Key gratuita di Google AI Studio nella barra laterale a sinistra per attivare il commento professionale di Gemini sui dati calcolati dall'algoritmo!")
    else:
        st.success("🧠 **Gemini Analista Capo attivo:** Clicca su qualsiasi partita per leggere la spiegazione dettagliata (4-5 righe) del perché l'algoritmo ha scelto quel pronostico.")

    if not pronostici:
        st.info("Nessun pronostico caricato. Avvia la scansione dalla scheda Auto-Pilot.")
        return

    leghe_disp = ["Tutti i Campionati"] + sorted(list({r["Sport"] for r in pronostici}))
    lega_sel = st.selectbox("Filtra per Campionato:", leghe_disp)
    lista = pronostici if lega_sel == "Tutti i Campionati" else [r for r in pronostici if r["Sport"] == lega_sel]

    for idx_a, r in enumerate(lista[:20]):
        with st.container(border=True):
            c1, c2 = st.columns([3, 1])
            with c1:
                st.markdown(f"### {r['Sport']} — {r['Partita']}")
                st.caption(f"🗓️ {r['Data']} | 🎯 Scelta Algoritmo: **{r['Giocata IA Consigliata']}**")
            with c2:
                st.markdown(f"**{badge_affidabilita(r['Probabilità IA %'])}**")
                st.caption(f"Quota ~**{r['Quota Bookmaker']}** | {r['Stato Valore']}")

            with st.expander("📊 Dossier Matematico Dixon-Coles (Numeri Calcolati)"):
                st.markdown(r["Motivazione Tecnica IA"])

            if chiave_gem:
                chiave_stato_ai = f"ai_resp_{idx_a}_{r['Partita']}_{r['Giocata IA Consigliata']}"
                if st.button("🧠 Leggi Spiegazione Convincente Gemini IA", key=f"btn_ai_{idx_a}_{r['Partita'][:10]}", type="primary"):
                    with st.spinner("Gemini sta leggendo i numeri dell'algoritmo..."):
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

                dom = st.text_input("💬 Chiedi un parere a Gemini su questa partita:", placeholder="Es. Meglio Over 2.5 o Multigol 2-4 qui?", key=f"q_ai_{idx_a}_{r['Partita'][:10]}")
                if dom:
                    with st.spinner("Gemini risponde..."):
                        risp_d = domanda_diretta_gemini(chiave_gem, r["Partita"], r["Motivazione Tecnica IA"], dom)
                        st.success(risp_d)
