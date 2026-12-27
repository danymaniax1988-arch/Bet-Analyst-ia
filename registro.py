import streamlit as st
import pandas as pd
import os
import requests
from io import StringIO
from datetime import datetime

FILE_REGISTRO = "registro_scommesse.csv"
DOMINIO_FD = "https://football-data.co.uk"
BASE_FD = DOMINIO_FD + "/mmz4281/2627/"
CODICI_FD = ["I1", "I2", "E0", "E1", "E2", "E3", "SC0", "SP1", "SP2", "D1", "D2", "F1", "F2", "N1", "P1", "B1", "T1", "G1"]


def carica_registro():
    if os.path.exists(FILE_REGISTRO):
        try:
            return pd.read_csv(FILE_REGISTRO)
        except Exception:
            pass
    return pd.DataFrame(columns=["Data", "Sport", "Partita", "Giocata", "Quota", "Puntata (€)", "Esito", "Profitto (€)"])


def salva_registro(df):
    df.to_csv(FILE_REGISTRO, index=False)


def svuota_registro():
    df_vuoto = pd.DataFrame(columns=["Data", "Sport", "Partita", "Giocata", "Quota", "Puntata (€)", "Esito", "Profitto (€)"])
    salva_registro(df_vuoto)
    if os.path.exists("storico_giocate.csv"):
        try:
            os.remove("storico_giocate.csv")
        except Exception:
            pass


def aggiungi_da_autopilot(sport, partita, giocata, quota, puntata=5.0):
    df = carica_registro()
    oggi = datetime.now().strftime("%Y-%m-%d")
    duplicato = df[(df["Data"] == oggi) & (df["Partita"] == partita) & (df["Giocata"] == giocata)]
    if not duplicato.empty:
        return False
    nuova_riga = pd.DataFrame([{
        "Data": oggi,
        "Sport": sport,
        "Partita": partita,
        "Giocata": giocata,
        "Quota": float(quota),
        "Puntata (€)": float(puntata),
        "Esito": "In Attesa",
        "Profitto (€)": 0.0
    }])
    df = pd.concat([df, nuova_riga], ignore_index=True)
    salva_registro(df)
    return True


def classifica_mercato(row):
    s = str(row["Sport"])
    g = str(row["Giocata"])
    if "Poker Over" in s:
        return "🔥 Poker Over 2.5"
    if "Bomba" in s:
        return "💣 Bomba delle X"
    if "Cluster" in s:
        return "🎯 Cluster Risultati"
    if "1° Tempo" in s or "1T" in g:
        return "⚡ Over 0.5 1° Tempo"
    if "Sotto-Quota" in s:
        return "💎 Sotto-Quota IA"
    if "Combo" in g:
        return "⚽ Calcio Combo"
    if "Multigol" in g:
        return "⚽ Calcio Multigol"
    if "Doppia Chance" in g:
        return "⚽ Calcio Doppia Chance"
    if "Over" in g or "Gol" in g:
        return "⚽ Calcio Over / Gol"
    return "⚽ Calcio 1X2"
def verifica_esiti_automatici(df):
    aggiornati = 0
    in_attesa = df[df["Esito"] == "In Attesa"]
    if in_attesa.empty:
        return df, 0

    storico_calcio = pd.DataFrame()
    for cod in CODICI_FD:
        try:
            r = requests.get(BASE_FD + cod + ".csv", timeout=6)
            if r.status_code != 200:
                r = requests.get(BASE_FD.replace("2627", "2526") + cod + ".csv", timeout=6)
            if r.status_code == 200:
                storico_calcio = pd.concat([storico_calcio, pd.read_csv(StringIO(r.text))], ignore_index=True)
        except Exception:
            pass

    if storico_calcio.empty:
        return df, 0

    for idx, row in in_attesa.iterrows():
        partita = str(row["Partita"])
        giocata = str(row["Giocata"])

        if " vs " in partita and "+" not in partita:
            cn, tn = [x.strip() for x in partita.split(" vs ", 1)]
            m = storico_calcio[(storico_calcio["HomeTeam"] == cn) & (storico_calcio["AwayTeam"] == tn)].tail(1)
            if not m.empty and pd.notna(m.iloc[0].get("FTHG")) and pd.notna(m.iloc[0].get("FTAG")):
                hg, ag = int(m.iloc[0]["FTHG"]), int(m.iloc[0]["FTAG"])
                tot = hg + ag
                vinta = None
                if giocata.startswith("1 ("):
                    vinta = hg > ag
                elif giocata.startswith("2 ("):
                    vinta = ag > hg
                elif "Combo 1 + Over 1.5" in giocata:
                    vinta = (hg > ag and tot >= 2)
                elif "Doppia Chance 1X" in giocata:
                    vinta = hg >= ag
                elif "Doppia Chance X2" in giocata:
                    vinta = ag >= hg
                elif "Combo Gol + Over 2.5" in giocata:
                    vinta = (hg >= 1 and ag >= 1 and tot >= 3)
                elif "Gol (GG)" in giocata:
                    vinta = (hg >= 1 and ag >= 1)
                elif "Over 2.5" in giocata:
                    vinta = tot >= 3
                elif "Multigol Partita 2-4" in giocata:
                    vinta = (2 <= tot <= 4)
                elif "Multigol Partita 2-5" in giocata:
                    vinta = (2 <= tot <= 5)
                elif "Multigol Casa 1-3" in giocata:
                    vinta = (1 <= hg <= 3)
                elif "Multigol Ospite 1-3" in giocata:
                    vinta = (1 <= ag <= 3)

                if vinta is not None:
                    df.at[idx, "Esito"] = "Vinta" if vinta else "Persa"
                    df.at[idx, "Profitto (€)"] = round(row["Puntata (€)"] * (row["Quota"] - 1.0), 2) if vinta else -round(row["Puntata (€)"], 2)
                    aggiornati += 1

    if aggiornati > 0:
        salva_registro(df)
    return df, aggiornati


def mostra_registro():
    st.subheader("📊 REGISTRO STORICO, ROI & RESA PER MERCATO")
    df = carica_registro()

    col_top1, col_top2 = st.columns([3, 1])
    if col_top1.button("🔄 Verifica Risultati Automaticamente (19 Leghe Europee)", type="primary", use_container_width=True):
        with st.spinner("Controllo referti ufficiali..."):
            df, n_agg = verifica_esiti_automatici(df)
        if n_agg > 0:
            st.success(f"✅ Aggiornati **{n_agg}** referti ufficiali!")
        else:
            st.info("Nessun nuovo referto concluso trovato al momento.")

    with col_top2.popover("🗑️ Svuota Registro", use_container_width=True):
        st.warning("Sei sicuro di voler eliminare tutte le giocate salvate?")
        if st.button("✅ Sì, cancella tutto", type="primary", use_container_width=True, key="btn_conferma_reset_reg"):
            svuota_registro()
            st.toast("🗑️ Registro svuotato con successo!", icon="✅")
            st.rerun()

    if df.empty:
        st.info("Il Registro è vuoto. Salva i tuoi pronostici dai **5 Modelli IA** per monitorare il rendimento reale!")
        return

    validi = df[df["Esito"].isin(["Vinta", "Persa"])]
    vinte = df[df["Esito"] == "Vinta"]
    rimborsate = df[df["Esito"] == "Rimborsata"]

    win_rate = (len(vinte) / len(validi) * 100) if len(validi) > 0 else 0.0
    tot_puntato = validi["Puntata (€)"].sum()
    profitto_netto = validi["Profitto (€)"].sum()
    roi = (profitto_netto / tot_puntato * 100) if tot_puntato > 0 else 0.0
    quota_media_vinta = vinte["Quota"].mean() if len(vinte) > 0 else 0.0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Affidabilità Reale", f"{win_rate:.1f}%", f"{len(vinte)} V / {len(validi)-len(vinte)} P ({len(rimborsate)} Rimborsi)")
    m2.metric("ROI % Reale", f"{roi:+.1f}%", f"{profitto_netto:+.2f} € netti")
    m3.metric("Quota Media Presa", f"{quota_media_vinta:.2f}")
    m4.metric("In Attesa Referto", f"{len(df[df['Esito'] == 'In Attesa'])}")

    if not validi.empty:
        st.markdown("### 📈 Analisi Resa per Tipologia di Giocata")
        validi_copy = validi.copy()
        validi_copy["Categoria"] = validi_copy.apply(classifica_mercato, axis=1)
        riepilogo_cat = []
        for cat, grp in validi_copy.groupby("Categoria"):
            v_cat = len(grp[grp["Esito"] == "Vinta"])
            tot_cat = len(grp)
            p_cat = grp["Profitto (€)"].sum()
            st_cat = grp["Puntata (€)"].sum()
            riepilogo_cat.append({
                "Tipologia": cat,
                "Giocate Valide": tot_cat,
                "Vinte": v_cat,
                "% Successo": round(v_cat / tot_cat * 100, 1),
                "Quota Media": round(grp["Quota"].mean(), 2),
                "ROI %": round(p_cat / st_cat * 100, 1) if st_cat > 0 else 0.0,
                "Bilancio (€)": round(p_cat, 2)
            })
        df_cat = pd.DataFrame(riepilogo_cat).sort_values(by="% Successo", ascending=False)
        st.dataframe(df_cat, use_container_width=True, hide_index=True)

    st.markdown("### 📋 Elenco Completo Pronostici Registrati")
    edited_df = st.data_editor(
        df,
        use_container_width=True,
        num_rows="dynamic",
        column_config={
            "Esito": st.column_config.SelectboxColumn("Esito", options=["In Attesa", "Vinta", "Persa", "Rimborsata"])
        }
    )
    c_salva, c_csv = st.columns(2)
    if c_salva.button("💾 Salva Modifiche Manuali", use_container_width=True):
        for i, r in edited_df.iterrows():
            if r["Esito"] == "Vinta":
                edited_df.at[i, "Profitto (€)"] = round(r["Puntata (€)"] * (r["Quota"] - 1.0), 2)
            elif r["Esito"] == "Persa":
                edited_df.at[i, "Profitto (€)"] = -round(r["Puntata (€)"], 2)
            else:
                edited_df.at[i, "Profitto (€)"] = 0.0
        salva_registro(edited_df)
        st.success("✅ Modifiche salvate!")
        st.rerun()

    c_csv.download_button(
        "📥 Scarica Report Completo (CSV)",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name=f"report_bet_analyst_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv",
        use_container_width=True
    )
