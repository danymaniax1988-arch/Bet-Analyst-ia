import streamlit as st
import pandas as pd
import os
import requests
from io import StringIO
from datetime import datetime, timedelta
from nba_api.stats.endpoints import scoreboardv2, boxscoretraditionalv2

FILE_REGISTRO = "registro_scommesse.csv"
DOMINIO_FD = "https://" + "www.football-data.co.uk"
BASE_FD = DOMINIO_FD + "/mmz4281/2627/"
CODICI_FD = ["I1", "E0", "SP1", "D1", "F1", "N1", "P1", "B1", "T1"]

def carica_registro():
    if os.path.exists(FILE_REGISTRO):
        try:
            return pd.read_csv(FILE_REGISTRO)
        except:
            pass
    return pd.DataFrame(columns=["Data", "Sport", "Partita", "Giocata", "Quota", "Puntata (€)", "Esito", "Profitto (€)"])

def salva_registro(df):
    df.to_csv(FILE_REGISTRO, index=False)

def aggiungi_da_autopilot(sport, partita, giocata, quota, puntata=10.0):
    df = carica_registro()
    oggi = datetime.now().strftime("%Y-%m-%d")
    duplicato = df[(df["Data"] == oggi) & (df["Partita"] == partita) & (df["Giocata"] == giocata)]
    if not duplicato.empty:
        return False
    nuova_riga = pd.DataFrame([{
        "Data": oggi, "Sport": sport, "Partita": partita,
        "Giocata": giocata, "Quota": float(quota),
        "Puntata (€)": float(puntata), "Esito": "In Attesa", "Profitto (€)": 0.0
    }])
    df = pd.concat([df, nuova_riga], ignore_index=True)
    salva_registro(df)
    return True

def classifica_mercato(row):
    s = str(row["Sport"])
    g = str(row["Giocata"])
    if "Multipla" in s:
        return "🎟️ Multiple Su Misura"
    if "NBA" in s:
        if "Punti+Rimb+Ass" in g: return "🏀 NBA Combo PRA"
        if "Doppia Doppia" in g: return "🏀 NBA Doppia Doppia"
        if "Punti" in g: return "🏀 NBA Punti"
        if "Rimbalzi" in g: return "🏀 NBA Rimbalzi"
        if "Assist" in g: return "🏀 NBA Assist"
        return "🏀 NBA Altro"
    if "Combo" in g: return "⚽ Calcio Combo"
    if "Multigol" in g: return "⚽ Calcio Multigol"
    if "Doppia Chance" in g: return "⚽ Calcio Doppia Chance"
    if "Gol" in g or "Over" in g: return "⚽ Calcio Gol / Over"
    return "⚽ Calcio 1X2"

def verifica_esiti_automatici(df):
    aggiornati = 0
    in_attesa = df[df["Esito"] == "In Attesa"]
    if in_attesa.empty:
        return df, 0

    storico_calcio = pd.DataFrame()
    for cod in CODICI_FD:
        try:
            r = requests.get(BASE_FD + cod + ".csv", timeout=8)
            if r.status_code != 200:
                r = requests.get(BASE_FD.replace("2627", "2526") + cod + ".csv", timeout=8)
            if r.status_code == 200:
                storico_calcio = pd.concat([storico_calcio, pd.read_csv(StringIO(r.text))], ignore_index=True)
        except:
            pass

    for idx, row in in_attesa.iterrows():
        partita = str(row["Partita"])
        giocata = str(row["Giocata"])
        sport = str(row["Sport"])

        if "NBA" not in sport and " vs " in partita and not storico_calcio.empty:
            cn, tn = [x.strip() for x in partita.split(" vs ", 1)]
            m = storico_calcio[(storico_calcio["HomeTeam"] == cn) & (storico_calcio["AwayTeam"] == tn)].tail(1)
            if not m.empty and pd.notna(m.iloc[0].get("FTHG")) and pd.notna(m.iloc[0].get("FTAG")):
                hg, ag = int(m.iloc[0]["FTHG"]), int(m.iloc[0]["FTAG"])
                tot = hg + ag
                vinta = None
                if giocata.startswith("1 ("): vinta = hg > ag
                elif giocata.startswith("2 ("): vinta = ag > hg
                elif "Doppia Chance 1X" in giocata: vinta = hg >= ag
                elif "Doppia Chance X2" in giocata: vinta = ag >= hg
                elif "Gol (GG)" in giocata: vinta = (hg >= 1 and ag >= 1)
                elif "Over 2.5" in giocata: vinta = tot >= 3
                elif "Multigol 2-4" in giocata: vinta = (2 <= tot <= 4)
                elif "Multigol 2-5" in giocata: vinta = (2 <= tot <= 5)
                elif "1X + Over 1.5" in giocata: vinta = (hg >= ag and tot >= 2)
                elif "X2 + Over 1.5" in giocata: vinta = (ag >= hg and tot >= 2)
                elif "1 + Multigol 2-5" in giocata: vinta = (hg > ag and 2 <= tot <= 5)
                elif "Gol + Over 2.5" in giocata: vinta = (hg >= 1 and ag >= 1 and tot >= 3)

                if vinta is not None:
                    df.at[idx, "Esito"] = "Vinta" if vinta else "Persa"
                    df.at[idx, "Profitto (€)"] = round(row["Puntata (€)"] * (row["Quota"] - 1.0), 2) if vinta else -round(row["Puntata (€)"], 2)
                    aggiornati += 1

        elif "NBA" in sport and ("Over " in giocata or "Doppia Doppia" in giocata):
            try:
                data_g = datetime.strptime(str(row["Data"]), "%Y-%m-%d")
                for d_off in range(2):
                    g_check = (data_g + timedelta(days=d_off)).strftime("%Y-%m-%d")
                    sb = scoreboardv2.ScoreboardV2(game_date=g_check).get_data_frames()[0]
                    for _, g in sb[sb["GAME_STATUS_TEXT"].str.contains("Final", na=False)].iterrows():
                        box = boxscoretraditionalv2.BoxScoreTraditionalV2(game_id=g["GAME_ID"]).get_data_frames()[0]
                        for _, pl in box.iterrows():
                            nome_pl = str(pl["PLAYER_NAME"])
                            if nome_pl in giocata:
                                min_str = str(pl.get("MIN", ""))
                                if not min_str or min_str == "None" or min_str == "0:00":
                                    df.at[idx, "Esito"] = "Rimborsata"
                                    df.at[idx, "Profitto (€)"] = 0.0
                                    aggiornati += 1
                                else:
                                    pts, reb, ast = float(pl["PTS"] or 0), float(pl["REB"] or 0), float(pl["AST"] or 0)
                                    vinta = False
                                    if "Doppia Doppia" in giocata:
                                        vinta = sum(1 for v in [pts, reb, ast] if v >= 10) >= 2
                                    elif "Punti+Rimb+Ass" in giocata:
                                        soglia = float(giocata.split("Over ")[1].split(" ")[0])
                                        vinta = (pts + reb + ast) > soglia
                                    elif "Punti" in giocata:
                                        soglia = float(giocata.split("Over ")[1].split(" ")[0])
                                        vinta = pts > soglia
                                    elif "Rimbalzi" in giocata:
                                        soglia = float(giocata.split("Over ")[1].split(" ")[0])
                                        vinta = reb > soglia
                                    elif "Assist" in giocata:
                                        soglia = float(giocata.split("Over ")[1].split(" ")[0])
                                        vinta = ast > soglia
                                    df.at[idx, "Esito"] = "Vinta" if vinta else "Persa"
                                    df.at[idx, "Profitto (€)"] = round(row["Puntata (€)"] * (row["Quota"] - 1.0), 2) if vinta else -round(row["Puntata (€)"], 2)
                                    aggiornati += 1
                                break
            except:
                pass

    if aggiornati > 0:
        salva_registro(df)
    return df, aggiornati
def mostra_registro():
    st.subheader("📊 REGISTRO STORICO, ROI & PIANO PROGRESSIONE")

    tab_storico, tab_progressione = st.tabs([
        "📋 Registro & Resa per Mercato",
        "📉 Piano Progressione Raddoppi"
    ])

    with tab_storico:
        df = carica_registro()

        if st.button("🔄 Verifica Risultati Automaticamente (Calcio & NBA)", type="primary", use_container_width=True):
            with st.spinner("Controllo referti ufficiali e minuti giocati..."):
                df, n_agg = verifica_esiti_automatici(df)
            if n_agg > 0:
                st.success(f"✅ Aggiornati **{n_agg}** referti ufficiali!")
            else:
                st.info("Nessun nuovo referto concluso trovato al momento.")

        if df.empty:
            st.info("Il Registro è vuoto. Vai su **⚡ AUTO-PILOT** e clicca su **'SALVA TUTTI I PRONOSTICI SELEZIONATI'** per iniziare il test!")
        else:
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
                st.markdown("### 📈 Analisi Resa per Tipologia di Mercato")
                validi_copy = validi.copy()
                validi_copy["Categoria"] = validi_copy.apply(classifica_mercato, axis=1)
                riepilogo_cat = []
                for cat, grp in validi_copy.groupby("Categoria"):
                    v_cat = len(grp[grp["Esito"] == "Vinta"])
                    tot_cat = len(grp)
                    p_cat = grp["Profitto (€)"].sum()
                    st_cat = grp["Puntata (€)"].sum()
                    riepilogo_cat.append({
                        "Mercato": cat,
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

    with tab_progressione:
        st.write("Calcola una **progressione controllata a recupero** (ideale per i **Raddoppi a quota ~2.00**): appena centri un raddoppio recuperi gli step precedenti e chiudi il ciclo in attivo.")
        p1, p2, p3 = st.columns(3)
        utile_target = p1.number_input("🎯 Utile Netto Obiettivo per Ciclo (€):", min_value=2.0, max_value=500.0, value=10.0, step=2.0)
        quota_prog = p2.number_input("📊 Quota Media Raddoppio:", min_value=1.50, max_value=5.00, value=2.00, step=0.05)
        n_step = p3.slider("🔢 Numero Massimo Step di Copertura:", 3, 7, 5)

        righe_prog = []
        spesa_cumulata = 0.0
        for step in range(1, n_step + 1):
            puntata_step = round((spesa_cumulata + utile_target) / (quota_prog - 1.0), 2)
            spesa_cumulata = round(spesa_cumulata + puntata_step, 2)
            vincita_lorda = round(puntata_step * quota_prog, 2)
            netto_reale = round(vincita_lorda - spesa_cumulata, 2)
            righe_prog.append({
                "Step": f"Step {step}",
                "Puntata Consigliata (€)": puntata_step,
                "Esposizione Totale (€)": spesa_cumulata,
                "Vincita Lorda (€)": vincita_lorda,
                "Guadagno Netto Finale (€)": netto_reale
            })

        st.dataframe(pd.DataFrame(righe_prog), use_container_width=True, hide_index=True)
        st.warning(f"⚠️ **Gestione Budget:** Per coprire fino allo **Step {n_step}** serve una cassa dedicata di **{spesa_cumulata:.2f} €**. Non superare mai il numero di step prefissato.")
