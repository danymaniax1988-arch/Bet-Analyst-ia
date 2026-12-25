import streamlit as st
import pandas as pd
import numpy as np
from scipy.stats import poisson
from registro import aggiungi_da_autopilot
from autopilot import LEGHE, scarica_csv_calcio, calcola_stats_squadra

def mostra_modulo_nba():
    st.subheader("🛠️ LABORATORIO PARTITE — Costruttore & Radiografia Match")

    tab_costruttore, tab_radiografia = st.tabs([
        "🛠️ Costruttore Schedina Su Misura",
        "🔍 Radiografia Match & Risultati Esatti"
    ])

    pronostici = st.session_state.get("ultimi_pronostici", [])

    with tab_costruttore:
        st.write("Attingi dal **Pool dei migliori pronostici consigliati dall'IA** per assemblare la tua bolletta personale.")
        if not pronostici:
            st.warning("⚠️ Prima vai su **⚡ AUTO-PILOT** e premi **'AVVIA SCANSIONE'**, così avrai il pool aggiornato di oggi!")
        else:
            df = pd.DataFrame(pronostici)
            df["ChiaveUnica"] = df["Partita"] + " | " + df["Giocata IA Consigliata"]
            df = df.drop_duplicates(subset=["ChiaveUnica"]).sort_values(by="Probabilità IA %", ascending=False).reset_index(drop=True)

            df["Etichetta"] = df.apply(
                lambda r: f"{r['Sport']} | {r['Partita']} -> {r['Giocata IA Consigliata']} (Prob: {r['Probabilità IA %']}% | Quota: ~{r['Quota Bookmaker']})",
                axis=1
            )

            selezionate = st.multiselect(
                "🎯 Scegli dal Pool IA le giocate per la tua schedina personalizzata:",
                options=df["Etichetta"].tolist(),
                placeholder="Tocca qui per aggiungere partite alla tua bolletta..."
            )

            if selezionate:
                df_scelte = df[df["Etichetta"].isin(selezionate)]
                q_totale = 1.0
                prob_combinata = 1.0
                for _, r in df_scelte.iterrows():
                    q_totale *= float(r["Quota Bookmaker"])
                    prob_combinata *= (float(r["Probabilità IA %"]) / 100.0)

                with st.container(border=True):
                    st.markdown("### 🧾 La Tua Schedina Personalizzata")
                    c1, c2, c3, c4 = st.columns(4)
                    puntata = c1.number_input("💶 Puntata (€):", min_value=1.0, max_value=5000.0, value=10.0, step=1.0)
                    vincita_pot = round(puntata * q_totale, 2)
                    c2.metric("Quota Totale", f"~{q_totale:.2f}")
                    c3.metric("Affidabilità IA", f"{prob_combinata*100:.1f}%")
                    c4.metric("Vincita Potenziale", f"{vincita_pot:.2f} €", f"+{vincita_pot - puntata:.2f} €")

                    if st.button("💾 Salva la Mia Schedina nel Registro", type="primary", use_container_width=True):
                        riepilogo_partite = " + ".join(df_scelte["Partita"].tolist())[:85]
                        riepilogo_giocate = " | ".join(df_scelte["Giocata IA Consigliata"].tolist())[:120]
                        if aggiungi_da_autopilot("🛠️ Multipla Su Misura", riepilogo_partite, riepilogo_giocate, round(q_totale, 2), puntata):
                            st.success("✅ Schedina salvata nel Registro!")
                        else:
                            st.warning("Questa schedina è già stata salvata oggi nel Registro.")

            st.markdown("---")
            st.markdown("### 📋 Bacheca Pool Migliori Consigli IA di Oggi")
            tab_c, tab_n = st.tabs(["⚽ Pool Consigli Calcio", "🏀 Pool Consigli NBA"])

            with tab_c:
                df_c = df[~df["Sport"].str.contains("NBA")]
                if df_c.empty:
                    st.info("Nessun consiglio Calcio disponibile al momento.")
                for _, r in df_c.iterrows():
                    with st.container(border=True):
                        st.markdown(f"**{r['Sport']}** | {r['Data']} — **{r['Partita']}**\n* 🎯 **{r['Giocata IA Consigliata']}** | Quota: **~{r['Quota Bookmaker']}** | Probabilità IA: **{r['Probabilità IA %']}%**")
                        st.caption(r["Motivazione Tecnica IA"])

            with tab_n:
                df_n = df[df["Sport"].str.contains("NBA")]
                if df_n.empty:
                    st.info("Nessun consiglio NBA disponibile al momento.")
                for _, r in df_n.iterrows():
                    with st.container(border=True):
                        st.markdown(f"**{r['Sport']}** | {r['Data']} — **{r['Partita']}**\n* 🎯 **{r['Giocata IA Consigliata']}** | Quota: **~{r['Quota Bookmaker']}** | Probabilità IA: **{r['Probabilità IA %']}%**")
                        st.caption(r["Motivazione Tecnica IA"])

    with tab_radiografia:
        st.write("Analizza qualsiasi sfida tra due squadre dei campionati europei: **ultimi 5 risultati**, **scontri diretti** e **Top 4 Risultati Esatti** calcolati con la distribuzione di Poisson.")
        lega_scelta = st.selectbox("Scegli Campionato:", list(LEGHE.keys()))
        df_lega = scarica_csv_calcio(LEGHE[lega_scelta])

        if df_lega.empty:
            st.warning("Dati campionato non disponibili al momento.")
        else:
            squadre = sorted(list(set(df_lega["HomeTeam"].dropna()).union(set(df_lega["AwayTeam"].dropna()))))
            col_s1, col_s2 = st.columns(2)
            casa = col_s1.selectbox("🏠 Squadra in Casa:", squadre, index=0)
            ospite = col_s2.selectbox("✈️ Squadra in Trasferta:", squadre, index=min(1, len(squadre)-1))

            if casa == ospite:
                st.warning("Seleziona due squadre diverse per avviare la radiografia.")
            else:
                sc = calcola_stats_squadra(df_lega, casa)
                st_osp = calcola_stats_squadra(df_lega, ospite)
                if sc and st_osp:
                    xgc = round((sc["gf_m"] + st_osp["gs_m"]) / 2 * 1.12, 2)
                    xgt = round((st_osp["gf_m"] + sc["gs_m"]) / 2 * 0.92, 2)
                    mat = np.outer(poisson.pmf(range(6), xgc), poisson.pmf(range(6), xgt))

                    p1 = np.sum(np.tril(mat, -1)) * 100
                    px = np.sum(np.diag(mat)) * 100
                    p2 = np.sum(np.triu(mat, 1)) * 100

                    k1, k2, k3, k4 = st.columns(4)
                    k1.metric(f"1 ({casa})", f"{p1:.1f}%", f"xG: {xgc:.2f}")
                    k2.metric("Pareggio (X)", f"{px:.1f}%")
                    k3.metric(f"2 ({ospite})", f"{p2:.1f}%", f"xG: {xgt:.2f}")
                    k4.metric("Forma L5 (Pt)", f"{sc['pts5']} vs {st_osp['pts5']}")

                    risultati_esatti = []
                    for i in range(6):
                        for j in range(6):
                            risultati_esatti.append((f"{i}-{j}", mat[i, j] * 100))
                    risultati_esatti.sort(key=lambda x: x[1], reverse=True)

                    st.markdown("#### 🎯 Top 4 Risultati Esatti Più Probabili")
                    rc1, rc2, rc3, rc4 = st.columns(4)
                    for col_r, (ris, prob_r) in zip([rc1, rc2, rc3, rc4], risultati_esatti[:4]):
                        col_r.info(f"**Risultato {ris}**\n\nProbabilità: **{prob_r:.1f}%** *(Quota Equa: ~{round(100/max(prob_r,1), 2)})*")

                    st.markdown("#### 📜 Ultime 5 Partite Giocate in Campionato")
                    u1, u2 = st.columns(2)
                    with u1:
                        st.markdown(f"**🏠 Ultimi 5 match di {casa}:**")
                        sub_c = df_lega[(df_lega["HomeTeam"] == casa) | (df_lega["AwayTeam"] == casa)].tail(5)
                        for _, r in sub_c.iterrows():
                            if pd.notna(r.get("FTHG")):
                                st.caption(f"{r.get('Date','')}: {r['HomeTeam']} **{int(r['FTHG'])} - {int(r['FTAG'])}** {r['AwayTeam']}")
                    with u2:
                        st.markdown(f"**✈️ Ultimi 5 match di {ospite}:**")
                        sub_o = df_lega[(df_lega["HomeTeam"] == ospite) | (df_lega["AwayTeam"] == ospite)].tail(5)
                        for _, r in sub_o.iterrows():
                            if pd.notna(r.get("FTHG")):
                                st.caption(f"{r.get('Date','')}: {r['HomeTeam']} **{int(r['FTHG'])} - {int(r['FTAG'])}** {r['AwayTeam']}")
