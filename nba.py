
import streamlit as st
import pandas as pd
from registro import aggiungi_da_autopilot

def mostra_modulo_nba():
    st.subheader("🛠️ COSTRUTTORE & ANALIZZATORE SCHEDINA SU MISURA")
    st.write("Seleziona tu a mano gli eventi tra quelli scansionati dall'**Auto-Pilot**: l'IA calcola in tempo reale la **Quota Totale**, l'**Affidabilità Combinata %** e la **Vincita Potenziale**.")

    pronostici = st.session_state.get("ultimi_pronostici", [])
    if not pronostici:
        st.warning("⚠️ Prima vai su **⚡ AUTO-PILOT** e premi **'AVVIA SCANSIONE'**, così avrai tutti gli eventi disponibili da selezionare!")
        return

    df = pd.DataFrame(pronostici).drop_duplicates(subset=["Partita", "Giocata IA Consigliata"])
    df = df.sort_values(by="Probabilità IA %", ascending=False).reset_index(drop=True)

    df["Etichetta"] = df.apply(
        lambda r: f"{r['Sport']} | {r['Partita']} -> {r['Giocata IA Consigliata']} (Prob: {r['Probabilità IA %']}% | Quota: ~{r['Quota Bookmaker']})",
        axis=1
    )

    selezionate = st.multiselect(
        "🎯 Scegli le giocate da inserire nella tua bolletta personalizzata:",
        options=df["Etichetta"].tolist(),
        placeholder="Tocca qui per scegliere 2 o più partite..."
    )

    if not selezionate:
        st.info("👆 Seleziona almeno 1 o 2 giocate dall'elenco qui sopra per analizzare la tua schedina personalizzata.")
        return

    df_scelte = df[df["Etichetta"].isin(selezionate)]

    # Avviso se ci sono due giocate sulla stessa partita
    if df_scelte["Partita"].nunique() < len(df_scelte):
        st.warning("⚠️ Attenzione: hai selezionato più di un esito sulla stessa partita. Su alcuni bookmaker non sono cumulabili nella stessa multipla.")

    q_totale = 1.0
    prob_combinata = 1.0
    for _, r in df_scelte.iterrows():
        q_totale *= float(r["Quota Bookmaker"])
        prob_combinata *= (float(r["Probabilità IA %"]) / 100.0)

    st.markdown("---")
    c1, c2 = st.columns([1, 2])
    puntata = c1.number_input("💶 Importo che vuoi giocare (€):", min_value=1.0, max_value=5000.0, value=10.0, step=1.0)
    vincita_pot = round(puntata * q_totale, 2)

    m1, m2, m3 = st.columns(3)
    m1.metric("Quota Totale Multipla", f"~{q_totale:.2f}")
    m2.metric("Affidabilità Combinata IA", f"{prob_combinata*100:.1f}%")
    m3.metric("Vincita Potenziale (€)", f"{vincita_pot:.2f} €", f"+{vincita_pot - puntata:.2f} € netti")

    if prob_combinata * 100 >= 45.0:
        st.success("✅ **BOLLETTA EQUILIBRATA:** Buona tenuta matematica tra quota totale e probabilità reale stimata.")
    elif prob_combinata * 100 >= 25.0:
        st.info("⚖️ **BOLLETTA A RISCHIO MEDIO:** Quota interessante, mantieni una puntata prudente.")
    else:
        st.warning("🔥 **BOLLETTA AD ALTO RISCHIO (BOMBA):** Molti eventi combinati: consigliato giocarsi solo una piccola cifra di divertimento.")

    st.markdown("### 📋 Riepilogo Eventi Scelti")
    for _, r in df_scelte.iterrows():
        with st.container(border=True):
            st.markdown(f"**{r['Partita']}** ({r['Data']})\n* 🎯 **{r['Giocata IA Consigliata']}** — Quota: **~{r['Quota Bookmaker']}** | Probabilità IA: **{r['Probabilità IA %']}%**")
            with st.expander("📋 Vedi Motivazione IA"):
                st.write(r["Motivazione Tecnica IA"])

    if st.button("💾 Salva questa Schedina nel Registro Storico", type="primary", use_container_width=True):
        riepilogo_partite = " + ".join(df_scelte["Partita"].tolist())
        riepilogo_giocate = " | ".join(df_scelte["Giocata IA Consigliata"].tolist())
        ok = aggiungi_da_autopilot("🎟️ Multipla Su Misura", riepilogo_partite[:80], riepilogo_giocate[:120], round(q_totale, 2), puntata)
        if ok:
            st.success("✅ Schedina salvata nel Registro! Potrai aggiornarne l'esito dalla scheda Registro & Budget.")
        else:
            st.warning("Questa schedina è già stata salvata oggi nel Registro.")
