
import streamlit as st
import pandas as pd
from itertools import combinations
from registro import aggiungi_da_autopilot

def scegli_migliore_schedina(df_disponibili, n_eventi, quota_target, tol_quota):
    if len(df_disponibili) < n_eventi:
        return None
    pool = df_disponibili.head(12).to_dict("records")
    miglior_combo = None
    miglior_punteggio = -999.0

    for combo in combinations(pool, n_eventi):
        q_tot = 1.0
        prob_tot = 1.0
        for r in combo:
            q_tot *= float(r["Quota Bookmaker"])
            prob_tot *= (float(r["Probabilità IA %"]) / 100.0)
        dist = abs(q_tot - quota_target)
        if dist <= tol_quota:
            # Premia la massima probabilita reale restando vicino alla quota target
            punteggio = (prob_tot * 100.0) - (dist * 4.0)
            if punteggio > miglior_punteggio:
                miglior_punteggio = punteggio
                miglior_combo = combo
    return miglior_combo

def renderizza_schedine_ufficiali(df_sport, etichetta_sport):
    if len(df_sport) < 2:
        st.info(f"Oggi ci sono poche partite affidabili di **{etichetta_sport}**: l'IA preferisce non forzare bollette rischiose.")
        return

    schedine_ufficiali = [
        ("🛡️ RADDOPPIO DEL GIORNO (~2.00)", 2, 2.00, 0.55, "success"),
        ("🎯 TRIPLA DEL GIORNO (~3.00)", 3, 3.00, 0.85, "success"),
        ("🃏 POKER DEL GIORNO (~4.75)", 4, 4.75, 1.30, "info"),
        ("🚀 BOMBA DEL GIORNO (Quota Alta)", 4, 9.00, 6.00, "warning")
    ]

    partite_usate = set()
    cols = st.columns(2)
    almeno_una = False

    for idx, (titolo, n_ev, target, tol, stile) in enumerate(schedine_ufficiali):
        with cols[idx % 2]:
            with st.container(border=True):
                st.markdown(f"### {titolo}")
                df_libere = df_sport[~df_sport["Partita"].isin(partite_usate)]
                combo = scegli_migliore_schedina(df_libere, n_ev, target, tol)
                if not combo:
                    st.caption(f"⏸️ Non ci sono abbastanza partite diverse con quota adatta per comporre **{titolo}** senza forzare.")
                    continue

                almeno_una = True
                q_tot, prob_tot = 1.0, 1.0
                for r in combo:
                    partite_usate.add(r["Partita"])
                    q_tot *= float(r["Quota Bookmaker"])
                    prob_tot *= (float(r["Probabilità IA %"]) / 100.0)
                    st.markdown(f"**{r['Partita']}** *({r['Data']})*\n* 🎯 **{r['Giocata IA Consigliata']}**\n* 📊 Prob. IA: **{r['Probabilità IA %']}%** | Quota: **~{r['Quota Bookmaker']}**")
                    with st.expander("🎙️ Perché l'IA l'ha scelta"):
                        st.write(r["Motivazione Tecnica IA"])

                riepilogo = f"**Quota Totale: ~{q_tot:.2f}** | Probabilità Combinata IA: **{prob_tot*100:.1f}%**"
                if stile == "success":
                    st.success(riepilogo)
                elif stile == "info":
                    st.info(riepilogo)
                else:
                    st.warning(riepilogo)

                if st.button(f"💾 Salva {titolo.split(' (')[0]} nel Registro", key=f"save_sch_{etichetta_sport}_{idx}", use_container_width=True):
                    nomi_p = " + ".join([x["Partita"] for x in combo])[:85]
                    nomi_g = " | ".join([x["Giocata IA Consigliata"] for x in combo])[:120]
                    if aggiungi_da_autopilot(f"🎟️ {titolo.split(' (')[0]} ({etichetta_sport})", nomi_p, nomi_g, round(q_tot, 2), 10.0):
                        st.toast("✅ Schedina salvata nel Registro!", icon="💾")
                    else:
                        st.warning("Già salvata oggi nel Registro!")

    if not almeno_una:
        st.info("Giornata con palinsesto ridotto: controlla le singole migliori nell'Auto-Pilot o nel Costruttore Su Misura.")

def mostra_modulo_calcio():
    st.subheader("🎟️ SCHEDINE UFFICIALI DEL GIORNO (Consigliate dall'IA)")
    st.write("L'IA assembla in autonomia le sue **4 bollette ufficiali del giorno** (senza mai ripetere una partita e senza forzare se il palinsesto è povero).")

    pronostici = st.session_state.get("ultimi_pronostici", [])
    if not pronostici:
        st.warning("⚠️ Prima vai su **⚡ AUTO-PILOT** e premi **'AVVIA SCANSIONE'**, così l'IA analizzerà le partite di oggi!")
        return

    df = pd.DataFrame(pronostici).drop_duplicates(subset=["Partita"])
    df = df.sort_values(by="Probabilità IA %", ascending=False)

    tab_calcio, tab_nba = st.tabs(["⚽ SCHEDINE CALCIO DEL GIORNO", "🏀 SCHEDINE NBA DELLA NOTTE"])

    with tab_calcio:
        df_c = df[~df["Sport"].str.contains("NBA")]
        renderizza_schedine_ufficiali(df_c, "Calcio")

    with tab_nba:
        df_n = df[df["Sport"].str.contains("NBA")]
        renderizza_schedine_ufficiali(df_n, "NBA")
