import streamlit as st
import pandas as pd
from registro import aggiungi_da_autopilot

def mostra_modulo_nba():
    st.subheader("🛠️ COSTRUTTORE SU MISURA — Attingi dal Pool Consigliato dall'IA")
    st.write("Consulta qui sotto la **bacheca dei migliori pronostici consigliati dall'IA** (con lettura tattica) e seleziona quelli che vuoi unire nella tua bolletta personale.")

    pronostici = st.session_state.get("ultimi_pronostici", [])
    if not pronostici:
        st.warning("⚠️ Prima vai su **⚡ AUTO-PILOT** e premi **'AVVIA SCANSIONE'**, così avrai il pool aggiornato di oggi!")
        return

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
    st.markdown("### 📋 Bacheca Pool Migliori Consigli IA di Oggi (Calcio & NBA)")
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
