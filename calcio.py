import streamlit as st
import pandas as pd

def mostra_modulo_calcio():
    st.subheader("🎟️ GENERATORE SCHEDINE — Solo Alta Probabilità IA")
    st.write("Assembla automaticamente le giocate trovate dall'**Auto-Pilot** filtrando **solo gli eventi ad altissima probabilità** e selezionando **massimo 1 esito per partita**.")

    pronostici = st.session_state.get("ultimi_pronostici", [])
    if not pronostici:
        st.warning("⚠️ Prima vai su **⚡ AUTO-PILOT** e premi **'AVVIA SCANSIONE'**, così il Generatore avrà i dati freschi di oggi!")
        return

    df = pd.DataFrame(pronostici).drop_duplicates(subset=["Partita", "Giocata IA Consigliata"])
    df = df.sort_values(by="Probabilità IA %", ascending=False)

    soglia_prob = st.slider("🛡️ Probabilità Minima IA per entrare in schedina (%):", 60.0, 80.0, 66.0, 1.0)
    df_top = df[df["Probabilità IA %"] >= soglia_prob].drop_duplicates(subset=["Partita"])

    if len(df_top) < 2:
        st.info(f"Con soglia minima {soglia_prob:.0f}% ci sono meno di 2 partite diverse disponibili. Prova ad abbassare leggermente il cursore (es. a 62%).")
        return

    col_s1, col_s2, col_s3 = st.columns(3)

    # 1. DOPPIA PRUDENTE (Le 2 più probabili in assoluto)
    with col_s1:
        with st.container(border=True):
            st.markdown("### 🛡️ DOPPIA SICUREZZA")
            s1 = df_top.head(2)
            q_tot1 = 1.0
            prob_comb1 = 1.0
            for _, r in s1.iterrows():
                q_tot1 *= r["Quota Bookmaker"]
                prob_comb1 *= (r["Probabilità IA %"] / 100.0)
                st.markdown(f"**{r['Partita']}**\n* 🎯 {r['Giocata IA Consigliata']}\n* 📊 Prob. IA: **{r['Probabilità IA %']}%** | Quota: **{r['Quota Bookmaker']}**")
            st.success(f"**Quota Totale: ~{q_tot1:.2f}**\n\nAffidabilità Stimata: **{prob_comb1*100:.1f}%**")

    # 2. TRIPLA CECCHINO (Le 3 migliori in assoluto)
    with col_s2:
        with st.container(border=True):
            st.markdown("### 🎯 TRIPLA CECCHINO")
            if len(df_top) >= 3:
                s2 = df_top.head(3)
                q_tot2 = 1.0
                prob_comb2 = 1.0
                for _, r in s2.iterrows():
                    q_tot2 *= r["Quota Bookmaker"]
                    prob_comb2 *= (r["Probabilità IA %"] / 100.0)
                    st.markdown(f"**{r['Partita']}**\n* 🎯 {r['Giocata IA Consigliata']}\n* 📊 Prob. IA: **{r['Probabilità IA %']}%** | Quota: **{r['Quota Bookmaker']}**")
                st.success(f"**Quota Totale: ~{q_tot2:.2f}**\n\nAffidabilità Stimata: **{prob_comb2*100:.1f}%**")
            else:
                st.info("Servono almeno 3 partite sopra soglia per la Tripla.")

    # 3. MISTA CALCIO + NBA (Bilanciamento tra i due sport)
    with col_s3:
        with st.container(border=True):
            st.markdown("### ⚡ MISTA CALCIO + NBA")
            calcio_top = df_top[~df_top["Sport"].str.contains("NBA")].head(2)
            nba_top = df_top[df_top["Sport"].str.contains("NBA")].head(2)
            mista = pd.concat([calcio_top, nba_top])
            if len(mista) >= 2:
                q_tot3 = 1.0
                prob_comb3 = 1.0
                for _, r in mista.iterrows():
                    q_tot3 *= r["Quota Bookmaker"]
                    prob_comb3 *= (r["Probabilità IA %"] / 100.0)
                    st.markdown(f"**{r['Partita']}**\n* 🎯 {r['Giocata IA Consigliata']}\n* 📊 Prob. IA: **{r['Probabilità IA %']}%** | Quota: **{r['Quota Bookmaker']}**")
                st.success(f"**Quota Totale: ~{q_tot3:.2f}**\n\nAffidabilità Stimata: **{prob_comb3*100:.1f}%**")
            else:
                st.info("In attesa di partite di entrambi gli sport sopra soglia.")

