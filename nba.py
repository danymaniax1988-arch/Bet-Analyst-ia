
import streamlit as st

def mostra_modulo_nba():
    st.subheader("🧮 CALCOLATORE GESTIONE CASSA & VALORE REALE")
    st.write("Inserisci il tuo budget e i dati della giocata che vedi su **Betpassion** per calcolare l'importo matematico ottimale (*Criterio di Kelly Prudente*).")

    c1, c2, c3 = st.columns(3)
    budget = c1.number_input("💰 Il tuo Budget Totale (€):", min_value=10.0, max_value=10000.0, value=100.0, step=10.0)
    quota_bp = c2.number_input("🏷️ Quota Reale su Betpassion:", min_value=1.10, max_value=20.0, value=1.85, step=0.05)
    prob_ia = c3.slider("📊 Probabilità IA della giocata (%):", 40.0, 90.0, 68.0, 1.0)

    p = prob_ia / 100.0
    b = quota_bp - 1.0
    valore_atteso = (p * quota_bp - 1.0) * 100
    kelly_pieno = max(((b * p) - (1.0 - p)) / b, 0.0)
    # Kelly prudente (un quarto del Kelly pieno, tetto massimo 5% del budget)
    perc_consigliata = min(kelly_pieno * 0.25 * 100, 5.0)
    puntata_euro = round((budget * perc_consigliata) / 100.0, 2)

    st.markdown("---")
    r1, r2, r3 = st.columns(3)
    r1.metric("Valore Matematico (Edge)", f"{valore_atteso:+.1f}%", "Positivo ✅" if valore_atteso > 0 else "Negativo ❌")
    r2.metric("% Budget Consigliata", f"{perc_consigliata:.1f}%")
    r3.metric("Puntata Ottimale (€)", f"{puntata_euro:.2f} €")

    if valore_atteso > 3.0:
        st.success(f"✅ **GIOCATA APPROVATA:** La quota **{quota_bp:.2f}** paga più del rischio statistico ({prob_ia:.0f}%). Importo suggerito per proteggere la cassa: **{puntata_euro:.2f} €**.")
    elif valore_atteso > 0:
        st.info(f"⚖️ **MARGINE STRETTO:** C'è un piccolo vantaggio (+{valore_atteso:.1f}%), mantieni una puntata prudente (**{puntata_euro:.2f} €**).")
    else:
        st.error(f"⛔ **QUOTA TROPPO BASSA:** A probabilità {prob_ia:.0f}%, la quota minima equa dovrebbe essere **{100/prob_ia:.2f}**. Meglio saltare o cercare un mercato alternativo.")
