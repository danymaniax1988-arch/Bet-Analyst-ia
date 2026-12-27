import streamlit as st
import pandas as pd
from itertools import combinations
from registro import aggiungi_da_autopilot

def scegli_schedina_flessibile(df_disponibili, lista_n_eventi, q_min, q_max, q_ideale):
    if df_disponibili.empty:
        return None
    # Prende al massimo 1 giocata per partita nella stessa bolletta (così è sempre giocabile come multipla)
    pool = df_disponibili.drop_duplicates(subset=["Partita"]).head(14).to_dict("records")
    miglior_combo = None
    miglior_punteggio = -999.0

    for n_ev in lista_n_eventi:
        if len(pool) < n_ev:
            continue
        for combo in combinations(pool, n_ev):
            q_tot = 1.0
            prob_tot = 1.0
            for r in combo:
                q_tot *= float(r["Quota Bookmaker"])
                prob_tot *= (float(r["Probabilità IA %"]) / 100.0)
            if q_min <= q_tot <= q_max:
                dist = abs(q_tot - q_ideale)
                punteggio = (prob_tot * 100.0) - (dist * 1.2)
                if punteggio > miglior_punteggio:
                    miglior_punteggio = punteggio
                    miglior_combo = combo
    return miglior_combo

def renderizza_schedine_ufficiali(df_sport, etichetta_sport):
    if df_sport.empty:
        st.info(f"Nessun pronostico disponibile per **{etichetta_sport}** al momento.")
        return

    schedine_ufficiali = [
        ("🛡️ RADDOPPIO DEL GIORNO (1.80 - 2.35)", [1, 2], 1.80, 2.35, 2.05, "success"),
        ("🎯 TRIPLA DEL GIORNO (2.80 - 3.60)", [2, 3], 2.80, 3.60, 3.10, "success"),
        ("🃏 POKER DEL GIORNO (4.60 - 6.50)", [3, 4], 4.60, 6.50, 5.50, "info"),
        ("🚀 BOMBETTA DEL GIORNO (~10.00+)", [4, 5, 6], 8.50, 999.0, 10.50, "warning")
    ]

    giocate_gia_usate = set()
    cols = st.columns(2)
    almeno_una = False

    for idx, (titolo, lista_n, q_min, q_max, q_ideale, stile) in enumerate(schedine_ufficiali):
        with cols[idx % 2]:
            with st.container(border=True):
                st.markdown(f"### {titolo}")
                df_libere = df_sport[~df_sport["ChiaveUnica"].isin(giocate_gia_usate)]
                combo = scegli_schedina_flessibile(df_libere, lista_n, q_min, q_max, q_ideale)
                if not combo:
                    st.caption(f"⏸️ Nessuna combinazione libera adatta per **{titolo}** senza ripetere pronostici già usati.")
                    continue

                almeno_una = True
                q_tot, prob_tot = 1.0, 1.0
                for r in combo:
                    giocate_gia_usate.add(r["ChiaveUnica"])
                    q_tot *= float(r["Quota Bookmaker"])
                    prob_tot *= (float(r["Probabilità IA %"]) / 100.0)
                    st.markdown(f"**{r['Partita']}** *({r['Data']})*\n* 🎯 **{r['Giocata IA Consigliata']}**\n* 📊 Prob. IA: **{r['Probabilità IA %']}%** | Quota: **~{r['Quota Bookmaker']}**")
                    with st.expander("🎙️ Perché l'IA l'ha scelta"):
                        st.write(r["Motivazione Tecnica IA"])

                riepilogo = f"**Quota Totale ({len(combo)} eventi): ~{q_tot:.2f}** | Probabilità Combinata IA: **{prob_tot*100:.1f}%**"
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
        st.info("Giornata con palinsesto ridotto: consulta le singole migliori nell'Auto-Pilot o nel Costruttore Su Misura.")

def mostra_modulo_calcio():
    st.subheader("🎟️ SCHEDINE UFFICIALI DEL GIORNO (Consigliate dall'IA)")
    st.write("Bollette flessibili (**Raddoppio**, **Tripla**, **Poker**, **Bombetta**) costruite con **partite tutte diverse nella stessa bolletta** e **senza mai ripetere lo stesso pronostico**.")

    pronostici = st.session_state.get("ultimi_pronostici", [])
    if not pronostici:
        st.warning("⚠️ Nessun pronostico disponibile al momento.")
        return

    df = pd.DataFrame(pronostici)
    df["ChiaveUnica"] = df["Partita"].str.strip().str.lower() + "|" + df["Giocata IA Consigliata"].str.strip().str.lower()
    df = df.drop_duplicates(subset=["ChiaveUnica"]).sort_values(by="Probabilità IA %", ascending=False)

    tab_calcio, tab_nba, tab_tennis = st.tabs([
        "⚽ SCHEDINE CALCIO DEL GIORNO",
        "🏀 SCHEDINE NBA DELLA NOTTE",
        "🎾 SCHEDINE TENNIS ATP/WTA"
    ])

    with tab_calcio:
        df_c = df[~df["Sport"].str.contains("NBA|Tennis")]
        renderizza_schedine_ufficiali(df_c, "Calcio")

    with tab_nba:
        df_n = df[df["Sport"].str.contains("NBA")]
        renderizza_schedine_ufficiali(df_n, "NBA")

    with tab_tennis:
        df_t = df[df["Sport"].str.contains("Tennis")]
        renderizza_schedine_ufficiali(df_t, "Tennis")
