import streamlit as st
import pandas as pd
from registro import aggiungi_da_autopilot
from dati_motore import badge_affidabilita
from ia_analista import (
    carica_chiave_gemini,
    analisi_profonda_partita_gemini,
    analisi_schedina_gemini,
    domanda_diretta_gemini,
)

def _box_copia_whatsapp(titolo, righe, q_tot, stake):
    testo = (
        f"🔥 {titolo} — BET ANALYST IA\n"
        + "\n".join(righe)
        + f"\n\n💰 Quota Tot: ~{q_tot:.2f} | Vincita ({stake:.0f}€): {q_tot*stake:.2f} €"
    )
    with st.expander("📲 Copia testo schedina per WhatsApp / Telegram"):
        st.code(testo, language="text")

def _render_barre_scoreai(r):
    p1 = float(r.get("Prob1", 34.0))
    px = float(r.get("ProbX", 32.0))
    p2 = float(r.get("Prob2", 34.0))
    tot_p = max(1.0, p1 + px + p2)
    w1, wx, w2 = (p1 / tot_p) * 100, (px / tot_p) * 100, (p2 / tot_p) * 100

    xgc = float(r.get("XGCasa", 1.3))
    xgt = float(r.get("XGOspite", 1.1))
    eloc = float(r.get("EloCasa", 1500))
    eloo = float(r.get("EloOspite", 1500))
    ptc = int(r.get("Pts5Casa", 7))
    pto = int(r.get("Pts5Ospite", 7))
    stake_k = float(r.get("StakeKelly", 2.0))

    st.html(f"""
    <div style="background:rgba(10,22,44,0.88); border:1px solid rgba(147,197,253,0.4); border-radius:10px; padding:10px 12px; margin:8px 0;">
        <div style="display:flex; justify-content:space-between; font-size:13px; color:#BFDBFE; margin-bottom:4px;">
            <span><strong>1:</strong> {p1:.1f}%</span>
            <span><strong>X:</strong> {px:.1f}%</span>
            <span><strong>2:</strong> {p2:.1f}%</span>
        </div>
        <div style="display:flex; height:8px; border-radius:6px; overflow:hidden; margin-bottom:10px;">
            <div style="width:{w1:.1f}%; background:#38BDF8;" title="1"></div>
            <div style="width:{wx:.1f}%; background:#FBBF24;" title="X"></div>
            <div style="width:{w2:.1f}%; background:#F87171;" title="2"></div>
        </div>
        <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; font-size:13px; color:#FFFFFF;">
            <span>⚽ <strong>xG Attesi:</strong> {xgc:.2f} - {xgt:.2f}</span>
            <span>📈 <strong>Elo:</strong> {eloc:.0f} vs {eloo:.0f}</span>
            <span>🔥 <strong>Forma 5G:</strong> {ptc}pt vs {pto}pt</span>
            <span style="color:#34D399;">💰 <strong>Stake Consigliato:</strong> {stake_k:.1f}% cassa</span>
        </div>
    </div>
    """)

def _render_card_evento_schedina(r, giocata_lbl, quota_val, prob_val, extra_info=""):
    with st.container(border=True):
        c1, c2 = st.columns([3, 1])
        c1.markdown(
            f"**{r['Partita']}** *({r['Sport']} — {r['Data']})*\n\n"
            f"🎯 **{giocata_lbl}** {extra_info}"
        )
        c2.markdown(f"**{badge_affidabilita(prob_val)}**\n\nQuota: **~{quota_val:.2f}**")
        _render_barre_scoreai(r)
        with st.expander("🗣️ Lettura dell'Analista (Stile ScoreAI)"):
            st.markdown(r["Motivazione Tecnica IA"])
def mostra_generatore_schedine(pronostici):
    st.subheader("🎟️ SCHEDINE MIRATE — Raddoppio • Triplicazione • Poker Over • Multipla Top 6")
    if not pronostici:
        st.info("Esegui prima una scansione o allarga i filtri nella barra laterale.")
        return

    df_all = pd.DataFrame(pronostici).copy()
    if "Giorno" not in df_all.columns:
        df_all["Giorno"] = df_all["Data"].apply(lambda x: "Oggi" if str(x).startswith("Oggi") else "Domani")

    n_oggi = len(df_all[df_all["Giorno"] == "Oggi"])
    n_domani = len(df_all[df_all["Giorno"] == "Domani"])

    scelta_giorno = st.radio(
        "📅 Scegli su quali partite costruire le 4 schedine:",
        options=[
            f"🔥 Solo Oggi ({n_oggi} match)",
            f"📆 Solo Domani ({n_domani} match)",
            f"🌍 Tutti ({len(df_all)} match)"
        ],
        index=0 if n_oggi >= 2 else 2,
        horizontal=True
    )

    if scelta_giorno.startswith("🔥"):
        df = df_all[df_all["Giorno"] == "Oggi"].copy()
    elif scelta_giorno.startswith("📆"):
        df = df_all[df_all["Giorno"] == "Domani"].copy()
    else:
        df = df_all.copy()

    if df.empty:
        st.warning("Nessun match di valore trovato per questo giorno con i filtri attuali. Prova a selezionare '🌍 Tutti' o '📆 Solo Domani'.")
        return

    df["PartitaNorm"] = df["Partita"].str.strip().str.lower()
    df = df.drop_duplicates(subset=["PartitaNorm"])

    stake = float(st.session_state.get("sb_stake", 5.0))
    chiave_gem = carica_chiave_gemini()
    partite_usate = set()

    tab1, tab2, tab3, tab4 = st.tabs([
        "🛡️ Raddoppio Solido (2)",
        "🚀 Triplicazione (3)",
        "🔥 Poker Over 2.5 (4)",
        "🎯 Multipla del Giorno (Top 6)"
    ])

    with tab1:
        st.markdown("### 🛡️ IL RADDOPPIO SOLIDO (Le 2 Partite più Copertissime)")
        st.caption("Seleziona le 2 giocate con la più alta probabilità di uscita assoluta per puntare al raddoppio regolare.")

        df_rad = df.sort_values(by=["Probabilità IA %", "ScoreValore"], ascending=[False, False]).head(2)
        if len(df_rad) < 2:
            st.info("Servono almeno 2 partite disponibili nel palinsesto filtrato.")
        else:
            q_tot_r, prob_tot_r = 1.0, 1.0
            lista_rad = df_rad.to_dict("records")
            for x in lista_rad:
                partite_usate.add(x["PartitaNorm"])
            righe_wa_r = []

            for r in lista_rad:
                qr = float(r["Quota Bookmaker"])
                pr = float(r["Probabilità IA %"])
                q_tot_r *= qr
                prob_tot_r *= (pr / 100.0)
                righe_wa_r.append(f"🛡️ {r['Partita']} -> {r['Giocata IA Consigliata']} (@{qr:.2f})")
                _render_card_evento_schedina(r, r["Giocata IA Consigliata"], qr, pr, f"| *{r['Stato Valore']}*")

            st.success(
                f"**Quota Totale Raddoppio (2 eventi): ~{q_tot_r:.2f}** | "
                f"Vincita stimata ({stake:.0f}€): **{q_tot_r*stake:.2f} €** | "
                f"Prob. Combinata: **{prob_tot_r*100:.1f}%**"
            )
            _box_copia_whatsapp("RADDOPPIO SOLIDO (2 PARTITE)", righe_wa_r, q_tot_r, stake)

            col_r1, col_r2 = st.columns(2)
            if col_r1.button("💾 Salva Raddoppio nel Registro", key="sv_raddoppio", use_container_width=True, type="primary"):
                nomi_p = " + ".join([x["Partita"] for x in lista_rad])[:90]
                nomi_g = " | ".join([f"{x['Casa']}: {x['Giocata IA Consigliata']}" for x in lista_rad])[:130]
                if aggiungi_da_autopilot("🛡️ Raddoppio Solido", nomi_p, nomi_g, round(q_tot_r, 2), stake):
                    st.toast("✅ Raddoppio salvato nel Registro!", icon="💾")
                else:
                    st.warning("Già salvato oggi nel Registro!")

            if chiave_gem and col_r2.button("🧠 Chiedi parere al Cervello IA", key="btn_gem_rad", use_container_width=True):
                testo_ev_r = "\n".join(
                    [f"- {x['Partita']}: {x['Giocata IA Consigliata']} (@{x['Quota Bookmaker']}, Prob {x['Probabilità IA %']}%)" for x in lista_rad]
                )
                with st.spinner("Il Cervello IA sta valutando il Raddoppio..."):
                    st.session_state["gem_rad_resp"] = analisi_schedina_gemini(
                        chiave_gem, "Raddoppio Solido (2 Partite)", testo_ev_r, q_tot_r, prob_tot_r * 100
                    )
            if "gem_rad_resp" in st.session_state:
                st.info(st.session_state["gem_rad_resp"])

            with st.expander("🪜 Simulatore & Tracker Scalata a 3 Step (con Salvadanaio)"):
                st.caption("Progressione calcolata sulla quota reale del Raddoppio odierno. Dopo lo Step 1 puoi attivare il Salvadanaio per proteggere il capitale iniziale.")
                sc1, sc2 = st.columns(2)
                step_att = sc1.selectbox("Gradino attuale:", ["Step 1 (Partenza)", "Step 2", "Step 3 (Chiusura)"], key="sel_step_scalata")
                salvadanaio = sc2.checkbox("🛡️ Proteggi capitale iniziale dopo Step 1", value=True, key="chk_salvadanaio")

                vinc_s1 = round(stake * q_tot_r, 2)
                punt_s2 = round(max(stake, vinc_s1 - stake), 2) if salvadanaio else vinc_s1
                vinc_s2 = round(punt_s2 * q_tot_r, 2)
                punt_s3 = vinc_s2
                vinc_s3 = round(punt_s3 * q_tot_r, 2)

                df_scal = pd.DataFrame([
                    {"Gradino": "Step 1", "Puntata": f"{stake:.2f} €", "Quota": f"~{q_tot_r:.2f}", "Incasso Stimato": f"{vinc_s1:.2f} €", "Nota": "Start"},
                    {"Gradino": "Step 2", "Puntata": f"{punt_s2:.2f} €", "Quota": f"~{q_tot_r:.2f}", "Incasso Stimato": f"{vinc_s2:.2f} €", "Nota": f"Salvadanaio: {stake:.2f} € al sicuro" if salvadanaio else "Reinvestimento totale"},
                    {"Gradino": "Step 3", "Puntata": f"{punt_s3:.2f} €", "Quota": f"~{q_tot_r:.2f}", "Incasso Stimato": f"{vinc_s3:.2f} €", "Nota": "Obiettivo chiusura scalata"},
                ])
                st.dataframe(df_scal, use_container_width=True, hide_index=True)

                puntata_step_corrente = stake if "Step 1" in step_att else (punt_s2 if step_att == "Step 2" else punt_s3)
                lbl_step_breve = "Step 1" if "Step 1" in step_att else ("Step 2" if step_att == "Step 2" else "Step 3")

                if st.button(f"💾 Salva {lbl_step_breve} Scalata nel Registro ({puntata_step_corrente:.2f} €)", key="sv_step_scalata", use_container_width=True):
                    nomi_p = " + ".join([x["Partita"] for x in lista_rad])[:90]
                    nomi_g = " | ".join([f"{x['Casa']}: {x['Giocata IA Consigliata']}" for x in lista_rad])[:130]
                    if aggiungi_da_autopilot(f"🪜 Scalata {lbl_step_breve}", nomi_p, nomi_g, round(q_tot_r, 2), puntata_step_corrente):
                        st.toast(f"✅ Scalata {lbl_step_breve} ({puntata_step_corrente:.2f} €) salvata nel Registro!", icon="🪜")
                    else:
                        st.warning("Questo step risulta già salvato oggi nel Registro!")

    with tab2:
        st.markdown("### 🚀 LA TRIPLICAZIONE (3 Partite Bilanciate)")
        st.caption("Combina 3 pronostici diversi dal Raddoppio per bilanciare tenuta e moltiplicatore intorno a quota 3.00.")

        df_no_rad = df[~df["PartitaNorm"].isin(partite_usate)]
        if len(df_no_rad) < 3:
            df_no_rad = df

        df_trip_pool = df_no_rad[df_no_rad["Quota Bookmaker"].between(1.42, 1.78)].sort_values(
            by=["Probabilità IA %", "ScoreValore"], ascending=[False, False]
        )
        df_trip = (
            df_trip_pool.head(3)
            if len(df_trip_pool) >= 3
            else df_no_rad.sort_values(by=["Probabilità IA %", "ScoreValore"], ascending=[False, False]).head(3)
        )

        if len(df_trip) < 3:
            st.info("Meno di 3 partite disponibili nel palinsesto filtrato.")
        else:
            q_tot_t, prob_tot_t = 1.0, 1.0
            lista_trip = df_trip.to_dict("records")
            for x in lista_trip:
                partite_usate.add(x["PartitaNorm"])
            righe_wa_t = []

            for r in lista_trip:
                qt = float(r["Quota Bookmaker"])
                pt = float(r["Probabilità IA %"])
                q_tot_t *= qt
                prob_tot_t *= (pt / 100.0)
                righe_wa_t.append(f"🚀 {r['Partita']} -> {r['Giocata IA Consigliata']} (@{qt:.2f})")
                _render_card_evento_schedina(r, r["Giocata IA Consigliata"], qt, pt, f"| *{r['Stato Valore']}*")

            st.success(
                f"**Quota Totale Triplicazione (3 eventi): ~{q_tot_t:.2f}** | "
                f"Vincita stimata ({stake:.0f}€): **{q_tot_t*stake:.2f} €** | "
                f"Prob. Combinata: **{prob_tot_t*100:.1f}%**"
            )
            _box_copia_whatsapp("TRIPLICAZIONE (3 PARTITE)", righe_wa_t, q_tot_t, stake)

            col_t1, col_t2 = st.columns(2)
            if col_t1.button("💾 Salva Triplicazione nel Registro", key="sv_triplicazione", use_container_width=True, type="primary"):
                nomi_p = " + ".join([x["Partita"] for x in lista_trip])[:90]
                nomi_g = " | ".join([f"{x['Casa']}: {x['Giocata IA Consigliata']}" for x in lista_trip])[:130]
                if aggiungi_da_autopilot("🚀 Triplicazione (3 Partite)", nomi_p, nomi_g, round(q_tot_t, 2), stake):
                    st.toast("✅ Triplicazione salvata nel Registro!", icon="💾")
                else:
                    st.warning("Già salvata oggi nel Registro!")

            if chiave_gem and col_t2.button("🧠 Chiedi parere al Cervello IA", key="btn_gem_trip", use_container_width=True):
                testo_ev_t = "\n".join(
                    [f"- {x['Partita']}: {x['Giocata IA Consigliata']} (@{x['Quota Bookmaker']}, Prob {x['Probabilità IA %']}%)" for x in lista_trip]
                )
                with st.spinner("Il Cervello IA sta valutando la Triplicazione..."):
                    st.session_state["gem_trip_resp"] = analisi_schedina_gemini(
                        chiave_gem, "Triplicazione (3 Partite)", testo_ev_t, q_tot_t, prob_tot_t * 100
                    )
            if "gem_trip_resp" in st.session_state:
                st.info(st.session_state["gem_trip_resp"])

    with tab3:
        st.markdown("### 🔥 POKER OVER 2.5 (Le 4 Partite più Offensive)")
        st.caption("Seleziona i 4 match più offensivi evitando ripetizioni con Raddoppio e Triplicazione (quando il palinsesto lo consente).")

        df_no_prev = df[~df["PartitaNorm"].isin(partite_usate)]
        df_pool_o25 = df_no_prev if len(df_no_prev) >= 4 else df
        df_o25 = df_pool_o25.sort_values(by=["ProbOver25", "TotXG"], ascending=[False, False]).head(4)

        if len(df_o25) < 4:
            st.info("Meno di 4 partite disponibili con i filtri attuali.")
        else:
            q_tot_p, prob_tot_p = 1.0, 1.0
            lista_poker = df_o25.to_dict("records")
            righe_wa = []

            for r in lista_poker:
                qo = float(r["QuotaOver25"])
                po = float(r["ProbOver25"])
                q_tot_p *= qo
                prob_tot_p *= (po / 100.0)
                righe_wa.append(f"⚽ {r['Partita']} -> Over 2.5 (@{qo:.2f})")
                _render_card_evento_schedina(r, "Over 2.5 Gol", qo, po, f"*(xG Tot: {r['TotXG']})*")

            st.success(
                f"**Quota Totale Poker Over 2.5: ~{q_tot_p:.2f}** | "
                f"Vincita stimata ({stake:.0f}€): **{q_tot_p*stake:.2f} €** | "
                f"Prob. Combinata: **{prob_tot_p*100:.1f}%**"
            )
            _box_copia_whatsapp("POKER OVER 2.5", righe_wa, q_tot_p, stake)

            col_s1, col_s2 = st.columns(2)
            if col_s1.button("💾 Salva Poker Over nel Registro", key="sv_poker_o25", use_container_width=True, type="primary"):
                nomi_p = " + ".join([x["Partita"] for x in lista_poker])[:90]
                nomi_g = " | ".join([f"{x['Casa']} O2.5" for x in lista_poker])[:130]
                if aggiungi_da_autopilot("🔥 Poker Over 2.5", nomi_p, nomi_g, round(q_tot_p, 2), stake):
                    st.toast("✅ Poker Over 2.5 salvato nel Registro!", icon="💾")
                else:
                    st.warning("Già salvato oggi nel Registro!")

            if chiave_gem and col_s2.button("🧠 Chiedi parere al Cervello IA", key="btn_gem_poker", use_container_width=True):
                testo_ev = "\n".join(
                    [f"- {x['Partita']}: Over 2.5 Gol (@{x['QuotaOver25']}, Prob {x['ProbOver25']}%, xG {x['TotXG']})" for x in lista_poker]
                )
                with st.spinner("Il Cervello IA sta valutando il Poker Over..."):
                    st.session_state["gem_poker_resp"] = analisi_schedina_gemini(
                        chiave_gem, "Poker Over 2.5 (4 Partite)", testo_ev, q_tot_p, prob_tot_p * 100
                    )
            if "gem_poker_resp" in st.session_state:
                st.info(st.session_state["gem_poker_resp"])

    with tab4:
        st.markdown("### 🎯 LA MULTIPLA DEL GIORNO (I 6 Pronostici più Solidi del Giorno)")
        st.caption("Seleziona i 6 match con la più alta probabilità di uscita combinata per massimizzare la tenuta della bolletta.")

        df_top6 = df.sort_values(by=["Probabilità IA %", "ScoreValore"], ascending=[False, False]).head(6)
        if len(df_top6) < 2:
            st.info("Partite insufficienti nel palinsesto filtrato per comporre la Multipla del Giorno.")
        else:
            q_tot_m6, prob_tot_m6 = 1.0, 1.0
            lista_m6 = df_top6.to_dict("records")
            righe_wa_m6 = []

            for r in lista_m6:
                qm = float(r["Quota Bookmaker"])
                pm = float(r["Probabilità IA %"])
                q_tot_m6 *= qm
                prob_tot_m6 *= (pm / 100.0)
                righe_wa_m6.append(f"🎯 {r['Partita']} -> {r['Giocata IA Consigliata']} (@{qm:.2f})")
                _render_card_evento_schedina(r, r["Giocata IA Consigliata"], qm, pm, f"| *{r['Stato Valore']}*")

            st.success(
                f"**Quota Totale Multipla del Giorno ({len(lista_m6)} eventi): ~{q_tot_m6:.2f}** | "
                f"Vincita stimata ({stake:.0f}€): **{q_tot_m6*stake:.2f} €** | "
                f"Prob. Combinata: **{prob_tot_m6*100:.1f}%**"
            )
            _box_copia_whatsapp(f"MULTIPLA DEL GIORNO (TOP {len(lista_m6)})", righe_wa_m6, q_tot_m6, stake)

            col_m1, col_m2 = st.columns(2)
            if col_m1.button("💾 Salva Multipla del Giorno nel Registro", key="sv_multipla_top6", use_container_width=True, type="primary"):
                nomi_p = " + ".join([x["Partita"] for x in lista_m6])[:90]
                nomi_g = " | ".join([f"{x['Casa']}: {x['Giocata IA Consigliata']}" for x in lista_m6])[:130]
                if aggiungi_da_autopilot("🎯 Multipla del Giorno (Top 6)", nomi_p, nomi_g, round(q_tot_m6, 2), stake):
                    st.toast("✅ Multipla del Giorno salvata nel Registro!", icon="💾")
                else:
                    st.warning("Già salvata oggi nel Registro!")

            if chiave_gem and col_m2.button("🧠 Chiedi parere al Cervello IA", key="btn_gem_m6", use_container_width=True):
                testo_ev_m6 = "\n".join(
                    [f"- {x['Partita']}: {x['Giocata IA Consigliata']} (@{x['Quota Bookmaker']}, Prob {x['Probabilità IA %']}%, Edge {x['Edge %']:+.1f}%)" for x in lista_m6]
                )
                with st.spinner("Il Cervello IA sta valutando la Multipla del Giorno..."):
                    st.session_state["gem_m6_resp"] = analisi_schedina_gemini(
                        chiave_gem, f"Multipla del Giorno (Top {len(lista_m6)})", testo_ev_m6, q_tot_m6, prob_tot_m6 * 100
                    )
            if "gem_m6_resp" in st.session_state:
                st.info(st.session_state["gem_m6_resp"])

def mostra_sala_analisi(pronostici):
    st.subheader("🔬 SALA ANALISI APPROFONDITA — Stile ScoreAI")
    chiave_gem = carica_chiave_gemini()
    if not chiave_gem:
        st.warning("🔑 Inserisci la tua API Key gratuita di Groq nella barra laterale a sinistra per attivare il Sensore News e l'Analista Capo IA!")
    else:
        st.success("🧠 **Analista Capo IA attivo:** Schede visive basate su Elo, Dixon-Coles, Machine Learning e notizie pre-partita dal web.")

    if not pronostici:
        st.info("Nessun pronostico caricato. Controlla i filtri nella barra laterale.")
        return

    leghe_disp = ["Tutti i Campionati"] + sorted(list({r["Sport"] for r in pronostici}))
    lega_sel = st.selectbox("Filtra per Campionato:", leghe_disp)
    lista = pronostici if lega_sel == "Tutti i Campionati" else [r for r in pronostici if r["Sport"] == lega_sel]

    for idx_a, r in enumerate(lista[:25]):
        with st.container(border=True):
            c1, c2 = st.columns([3, 1])
            with c1:
                st.markdown(f"### {r['Sport']} — {r['Partita']}")
                st.caption(
                    f"🗓️ {r['Data']} | 🎯 Pronostico Scelto: **{r['Giocata IA Consigliata']}** | "
                    f"Valore: **{r['Stato Valore']}**"
                )
            with c2:
                st.markdown(f"**{badge_affidabilita(r['Probabilità IA %'])}**")
                st.caption(f"Quota ~**{r['Quota Bookmaker']}** *(Equa: {r['Quota Equa IA']})*")

            _render_barre_scoreai(r)
            st.markdown(r["Motivazione Tecnica IA"])

            if chiave_gem:
                chiave_stato_ai = f"ai_resp_{idx_a}_{r['Partita']}_{r['Giocata IA Consigliata']}"
                if st.button("🧠 Approfondisci con Analista Capo IA", key=f"btn_ai_{idx_a}_{r['Partita'][:10]}", type="primary"):
                    with st.spinner("L'Analista Capo sta scrivendo il report dettagliato..."):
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

                dom = st.text_input(
                    "💬 Chiedi un parere tattico su questa partita:",
                    placeholder="Es. Conviene più Over 2.5 o Doppia Chance qui?",
                    key=f"q_ai_{idx_a}_{r['Partita'][:10]}"
                )
                if dom:
                    with st.spinner("Analisi in corso..."):
                        risp_d = domanda_diretta_gemini(chiave_gem, r["Partita"], r["Motivazione Tecnica IA"], dom)
                        st.success(risp_d)

