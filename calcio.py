import streamlit as st
import pandas as pd

def renderizza_tre_schedine(df_sport, etichetta_sport):
    if len(df_sport) < 2:
        st.info(f"Servono almeno 2 partite diverse di **{etichetta_sport}** sopra la soglia scelta. Prova ad abbassare leggermente il cursore.")
        return

    col1, col2, col3 = st.columns(3)

    # 1. RADDOPPIO SICUREZZA (Le 2 più probabili)
    with col1:
        with st.container(border=True):
            st.markdown(f"### 🛡️ RADDOPPIO {etichetta_sport.upper()}")
            s1 = df_sport.head(2)
            q_tot1, prob1 = 1.0, 1.0
            for _, r in s1.iterrows():
                q_tot1 *= r["Quota Bookmaker"]
                prob1 *= (r["Probabilità IA %"] / 100.0)
                st.markdown(f"**{r['Partita']}**\n* 🎯 {r['Giocata IA Consigliata']}\n* 📊 Prob. IA: **{r['Probabilità IA %']}%** | Quota: **{r['Quota Bookmaker']}**")
                with st.expander("📋 Vedi Analisi IA"):
                    st.write(r["Motivazione Tecnica IA"])
            st.success(f"**Quota Totale: ~{q_tot1:.2f}**\n\nAffidabilità Stimata: **{prob1*100:.1f}%**")

    # 2. TRIPLA CECCHINO (Le 3 migliori per probabilità)
    with col2:
        with st.container(border=True):
            st.markdown(f"### 🎯 TRIPLA {etichetta_sport.upper()}")
            if len(df_sport) >= 3:
                s2 = df_sport.head(3)
                q_tot2, prob2 = 1.0, 1.0
                for _, r in s2.iterrows():
                    q_tot2 *= r["Quota Bookmaker"]
                    prob2 *= (r["Probabilità IA %"] / 100.0)
                    st.markdown(f"**{r['Partita']}**\n* 🎯 {r['Giocata IA Consigliata']}\n* 📊 Prob. IA: **{r['Probabilità IA %']}%** | Quota: **{r['Quota Bookmaker']}**")
                    with st.expander("📋 Vedi Analisi IA"):
                        st.write(r["Motivazione Tecnica IA"])
                st.success(f"**Quota Totale: ~{q_tot2:.2f}**\n\nAffidabilità Stimata: **{prob2*100:.1f}%**")
            else:
                st.info("Servono almeno 3 eventi sopra soglia per la Tripla.")

    # 3. BOMBA VALUE (4 eventi o migliori quote ad alto margine)
    with col3:
        with st.container(border=True):
            st.markdown(f"### 🚀 BOMBA {etichetta_sport.upper()}")
            df_val = df_sport.sort_values(by=["Edge %", "Probabilità IA %"], ascending=False)
            n_bomba = min(len(df_val), 4)
            if n_bomba >= 3:
                s3 = df_val.head(n_bomba)
                q_tot3, prob3 = 1.0, 1.0
                for _, r in s3.iterrows():
                    q_tot3 *= r["Quota Bookmaker"]
                    prob3 *= (r["Probabilità IA %"] / 100.0)
                    st.markdown(f"**{r['Partita']}**\n* 🎯 {r['Giocata IA Consigliata']}\n* 📊 Prob. IA: **{r['Probabilità IA %']}%** | Quota: **{r['Quota Bookmaker']}**")
                    with st.expander("📋 Vedi Analisi IA"):
                        st.write(r["Motivazione Tecnica IA"])
                st.warning(f"**Quota Totale ({n_bomba} eventi): ~{q_tot3:.2f}**\n\nAffidabilità Stimata: **{prob3*100:.1f}%**")
            else:
                st.info("Servono almeno 3 eventi sopra soglia per la Bomba.")

def mostra_modulo_calcio():
    st.subheader("🎟️ GENERATORE SCHEDINE — Solo Calcio o Solo NBA (Mai Miste)")
    st.write("Scegli lo sport qui sotto per generare **Raddoppio**, **Tripla** e **Bomba** separati (massimo 1 giocata per partita).")

    pronostici = st.session_state.get("ultimi_pronostici", [])
    if not pronostici:
        st.warning("⚠️ Prima vai su **⚡ AUTO-PILOT** e premi **'AVVIA SCANSIONE'**, così il Generatore avrà i dati freschi di oggi!")
        return

    df = pd.DataFrame(pronostici).drop_duplicates(subset=["Partita", "Giocata IA Consigliata"])
    df = df.sort_values(by="Probabilità IA %", ascending=False)

    soglia_prob = st.slider("🛡️ Probabilità Minima IA per entrare in schedina (%):", 60.0, 80.0, 65.0, 1.0)
    df_filtrato = df[df["Probabilità IA %"] >= soglia_prob].drop_duplicates(subset=["Partita"])

    tab_calcio, tab_nba = st.tabs(["⚽ SCHEDINE SOLO CALCIO", "🏀 SCHEDINE SOLO NBA"])

    with tab_calcio:
        df_c = df_filtrato[~df_filtrato["Sport"].str.contains("NBA")]
        renderizza_tre_schedine(df_c, "Calcio")

    with tab_nba:
        df_n = df_filtrato[df_filtrato["Sport"].str.contains("NBA")]
        renderizza_tre_schedine(df_n, "NBA")

