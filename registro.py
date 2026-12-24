
import streamlit as st
import pandas as pd
import os
import requests
from datetime import datetime, timedelta
from nba_api.stats.endpoints import scoreboardv2, leaguedashteamstats, boxscoretraditionalv2

FILE_STORICO = "storico_giocate.csv"
DOMINIO = "https://" + "www.football-data.co.uk"
BASE_CALCIO = DOMINIO + "/mmz4281/2627/"

MAPPA_LEGHE_INV = {
    "🇮🇹 Serie A": ("I1", "ita.1"), "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League": ("E0", "eng.1"),
    "🇪🇸 La Liga": ("SP1", "esp.1"), "🇩🇪 Bundesliga": ("D1", "ger.1"),
    "🇫🇷 Ligue 1": ("F1", "fra.1"), "🇳🇱 Eredivisie": ("N1", "ned.1"),
    "🇵🇹 Liga Portugal": ("P1", "por.1"), "🇧🇪 Pro League": ("B1", "bel.1"),
    "🇹🇷 Super Lig": ("T1", "tur.1")
}

def carica_storico():
    if os.path.exists(FILE_STORICO):
        return pd.read_csv(FILE_STORICO)
    return pd.DataFrame(columns=["Data", "Sport", "Partita", "Giocata", "Quota_BP", "Importo", "Esito", "Profitto"])

def salva_storico(df):
    df.to_csv(FILE_STORICO, index=False)

def aggiungi_da_autopilot(sport, partita, giocata, quota, importo=10.0):
    df = carica_storico()
    oggi = datetime.now().strftime("%d/%m/%Y")
    if not df[(df["Data"] == oggi) & (df["Partita"] == partita) & (df["Giocata"] == giocata)].empty:
        return False
    nuova = pd.DataFrame([{
        "Data": oggi, "Sport": sport, "Partita": partita,
        "Giocata": giocata, "Quota_BP": quota, "Importo": importo,
        "Esito": "In Corso ⏳", "Profitto": 0.0
    }])
    df = pd.concat([nuova, df], ignore_index=True)
    salva_storico(df)
    return True

def scarica_risultati_espn_calcio(codice_espn):
    res_map = {}
    try:
        host = "https://espn.com"
        for delta in range(-3, 1):
            d_espn = (datetime.now() + timedelta(days=delta)).strftime('%Y%m%d')
            url = "https://" + host + f"/apis/site/v2/sports/soccer/{codice_espn}/scoreboard?dates={d_espn}"
            r = requests.get(url, timeout=5).json()
            for ev in r.get("events", []):
                comp = ev.get("competitions", [{}])[0]
                stato = comp.get("status", {}).get("type", {}).get("completed", False)
                comps = comp.get("competitors", [])
                if stato and len(comps) == 2:
                    h_name = comps[0]["team"]["shortDisplayName"].lower()
                    a_name = comps[1]["team"]["shortDisplayName"].lower()
                    res_map[(h_name, a_name)] = (int(comps[0].get("score", 0)), int(comps[1].get("score", 0)))
    except:
        pass
    return res_map

def verifica_esiti_automatica(df):
    aggiornate = 0
    in_corso = df[df["Esito"] == "In Corso ⏳"]
    if in_corso.empty:
        return df, 0

    archivi_calcio, live_espn_calcio = {}, {}
    for nome_l, (cod_fd, cod_espn) in MAPPA_LEGHE_INV.items():
        if not in_corso[in_corso["Sport"] == nome_l].empty:
            try:
                archivi_calcio[nome_l] = pd.read_csv(BASE_CALCIO + cod_fd + ".csv")
            except:
                pass
            live_espn_calcio[nome_l] = scarica_risultati_espn_calcio(cod_espn)

    risultati_nba_squadre, boxscore_nba_giocatori = {}, {}
    if not in_corso[in_corso["Sport"].str.contains("NBA")].empty:
        try:
            teams = leaguedashteamstats.LeagueDashTeamStats(season='2026-27').get_data_frames()[0]
            id_map = dict(zip(teams['TEAM_ID'], teams['TEAM_NAME']))
            for delta in range(-3, 1):
                d_str = (datetime.now() + timedelta(days=delta)).strftime('%Y-%m-%d')
                sb = scoreboardv2.ScoreboardV2(game_date=d_str)
                header, lines = sb.get_data_frames()[0], sb.get_data_frames()[1]
                for _, r in header.iterrows():
                    if r['GAME_STATUS_ID'] == 3:
                        gid = r['GAME_ID']
                        cn, tn = id_map.get(r['HOME_TEAM_ID']), id_map.get(r['VISITOR_TEAM_ID'])
                        gl = lines[lines['GAME_ID'] == gid]
                        if len(gl) == 2 and cn and tn:
                            pts_h = int(gl[gl['TEAM_ID'] == r['HOME_TEAM_ID']]['PTS'].values[0])
                            pts_v = int(gl[gl['TEAM_ID'] == r['VISITOR_TEAM_ID']]['PTS'].values[0])
                            risultati_nba_squadre[f"{cn} vs {tn}"] = (pts_h, pts_v)
                            try:
                                bs = boxscoretraditionalv2.BoxScoreTraditionalV2(game_id=gid).get_data_frames()[0]
                                for _, pr in bs.iterrows():
                                    p_name = pr['PLAYER_NAME'].lower()
                                    minuti = str(pr['MIN']) if pd.notna(pr['MIN']) else ""
                                    if minuti == "" or minuti == "0:00" or minuti == "None":
                                        boxscore_nba_giocatori[p_name] = {"giocato": False}
                                    else:
                                        boxscore_nba_giocatori[p_name] = {
                                            "giocato": True,
                                            "PTS": float(pr['PTS']) if pd.notna(pr['PTS']) else 0.0,
                                            "REB": float(pr['REB']) if pd.notna(pr['REB']) else 0.0,
                                            "AST": float(pr['AST']) if pd.notna(pr['AST']) else 0.0,
                                            "FG3M": float(pr['FG3M']) if pd.notna(pr['FG3M']) else 0.0
                                        }
                            except:
                                pass
        except:
            pass

    for idx, row in in_corso.iterrows():
        sport, part, gioc = row["Sport"], row["Partita"], row["Giocata"]
        esito_trovato = None

        if sport in MAPPA_LEGHE_INV and " vs " in part:
            cn, tn = part.split(" vs ")
            hg, ag, m_csv = None, None, None
            if sport in archivi_calcio:
                dfc = archivi_calcio[sport]
                mf = dfc[(dfc["HomeTeam"] == cn) & (dfc["AwayTeam"] == tn)].tail(1)
                if not mf.empty:
                    m_csv = mf.iloc[0]
                    hg, ag = int(m_csv["FTHG"]), int(m_csv["FTAG"])
            if hg is None and sport in live_espn_calcio:
                for (eh, ea), (sh, sa) in live_espn_calcio[sport].items():
                    if (cn.lower()[:4] in eh or eh[:4] in cn.lower()) and (tn.lower()[:4] in ea or ea[:4] in tn.lower()):
                        hg, ag = sh, sa
                        break
            if hg is not None and ag is not None:
                if "Principali -> 1" in gioc: esito_trovato = "Vinta ✅" if hg > ag else "Persa ❌"
                elif "Principali -> 2" in gioc: esito_trovato = "Vinta ✅" if ag > hg else "Persa ❌"
                elif "Principali -> X" in gioc: esito_trovato = "Vinta ✅" if hg == ag else "Persa ❌"
                elif "Over 2.5" in gioc: esito_trovato = "Vinta ✅" if (hg + ag) >= 3 else "Persa ❌"
                elif "Under 2.5" in gioc: esito_trovato = "Vinta ✅" if (hg + ag) <= 2 else "Persa ❌"
                elif "GG (Gol)" in gioc: esito_trovato = "Vinta ✅" if (hg > 0 and ag > 0) else "Persa ❌"
                elif m_csv is not None:
                    if "Corner -> Over" in gioc and "HC" in m_csv and "AC" in m_csv:
                        soglia = float(gioc.split("Over ")[1].split(" ")[0])
                        esito_trovato = "Vinta ✅" if (m_csv["HC"] + m_csv["AC"]) > soglia else "Persa ❌"
                    elif "Cartellini -> Over" in gioc and "HY" in m_csv and "AY" in m_csv:
                        soglia = float(gioc.split("Over ")[1].split(" ")[0])
                        tot_c = m_csv["HY"] + m_csv["AY"] + (m_csv["HR"] if "HR" in m_csv else 0) + (m_csv["AR"] if "AR" in m_csv else 0)
                        esito_trovato = "Vinta ✅" if tot_c > soglia else "Persa ❌"
                    elif "Tiri -> Over" in gioc and "HS" in m_csv and "AS" in m_csv:
                        soglia = float(gioc.split("Over ")[1].split(" ")[0])
                        esito_trovato = "Vinta ✅" if (m_csv["HS"] + m_csv["AS"]) > soglia else "Persa ❌"
                    elif "Tiri in Porta -> Over" in gioc and "HST" in m_csv and "AST" in m_csv:
                        soglia = float(gioc.split("Over ")[1].split(" ")[0])
                        esito_trovato = "Vinta ✅" if (m_csv["HST"] + m_csv["AST"]) > soglia else "Persa ❌"

        elif "NBA Squadre" in sport and part in risultati_nba_squadre:
            ph, pv = risultati_nba_squadre[part]
            if "1 Testa a Testa" in gioc: esito_trovato = "Vinta ✅" if ph > pv else "Persa ❌"
            elif "2 Testa a Testa" in gioc: esito_trovato = "Vinta ✅" if pv > ph else "Persa ❌"
            elif "Over " in gioc and "Punti" in gioc:
                soglia = float(gioc.split("Over ")[1].split(" ")[0])
                esito_trovato = "Vinta ✅" if (ph + pv) > soglia else "Persa ❌"

        elif "NBA Giocatori" in sport and "Giocatori -> " in gioc:
            parte_g = gioc.split("Giocatori -> ")[1]
            nome_gioc = parte_g.split(" Over ")[0].strip().lower()
            soglia = float(parte_g.split(" Over ")[1].split(" ")[0])
            if nome_gioc in boxscore_nba_giocatori:
                stats_g = boxscore_nba_giocatori[nome_gioc]
                if not stats_g["giocato"]:
                    esito_trovato = "Rimborso 🔄"
                else:
                    if "Triple" in gioc: val = stats_g["FG3M"]
                    elif "Punti" in gioc: val = stats_g["PTS"]
                    elif "Rimbalzi" in gioc: val = stats_g["REB"]
                    elif "Assist" in gioc: val = stats_g["AST"]
                    else: val = 0.0
                    esito_trovato = "Vinta ✅" if val > soglia else "Persa ❌"

        if esito_trovato:
            imp, q = row["Importo"], row["Quota_BP"]
            df.loc[idx, "Esito"] = esito_trovato
            df.loc[idx, "Profitto"] = round((imp * q - imp) if esito_trovato == "Vinta ✅" else (-imp if esito_trovato == "Persa ❌" else 0.0), 2)
            aggiornate += 1

    if aggiornate > 0:
        salva_storico(df)
    return df, aggiornate

def mostra_registro():
    st.subheader("📊 Registro Affidabilità IA & Gestione Budget")
    df = carica_storico()

    tot_giocate = len(df)
    vinte = len(df[df["Esito"] == "Vinta ✅"])
    perse = len(df[df["Esito"] == "Persa ❌"])
    chiuse = vinte + perse
    win_rate = (vinte / chiuse * 100) if chiuse > 0 else 0.0
    profitto_netto = df["Profitto"].sum() if tot_giocate > 0 else 0.0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Pronostici Salvati", tot_giocate)
    c2.metric("Presi / Sbagliati", f"{vinte} / {perse}")
    c3.metric("Affidabilità Reale IA", f"{win_rate:.1f}%")
    c4.metric("Bilancio Simulato (€)", f"{profitto_netto:+.2f} €")

    if st.button("🔄 VERIFICA RISULTATI AUTOMATICAMENTE", type="primary", use_container_width=True):
        with st.spinner("Controllo tabellini ufficiali Calcio & NBA (inclusi Giocatori)..."):
            df, n_agg = verifica_esiti_automatica(df)
            if n_agg > 0:
                st.success(f"✅ Aggiornati automaticamente **{n_agg} risultati**!")
                st.rerun()
            else:
                st.info("Nessun nuovo risultato definitivo trovato per le partite ancora 'In Corso ⏳'.")

    st.markdown("---")
    if not df.empty:
        st.markdown("### 📋 Storico Pronostici IA")
        st.dataframe(df, use_container_width=True, hide_index=True)

        in_corso = df[df["Esito"] == "In Corso ⏳"]
        if not in_corso.empty:
            with st.expander("✏️ Chiudi manualmente un pronostico (es. Marcatori Calcio)"):
                idx_s = st.selectbox("Seleziona pronostico:", in_corso.index, format_func=lambda x: f"{df.loc[x, 'Partita']} -> {df.loc[x, 'Giocata']}")
                col_u1, col_u2 = st.columns(2)
                nuovo_es = col_u1.radio("Esito:", ["Vinta ✅", "Persa ❌", "Rimborso 🔄"], horizontal=True)
                if col_u2.button("Conferma Esito"):
                    imp, q = df.loc[idx_s, "Importo"], df.loc[idx_s, "Quota_BP"]
                    df.loc[idx_s, "Esito"] = nuovo_es
                    df.loc[idx_s, "Profitto"] = round((imp * q - imp) if nuovo_es == "Vinta ✅" else (-imp if nuovo_es == "Persa ❌" else 0.0), 2)
                    salva_storico(df)
                    st.rerun()
    else:
        st.info("Nessun pronostico ancora salvato. Vai su **AUTO-PILOT**, lancia la scansione e clicca **'💾 Salva nel Registro'** sotto le giocate che vuoi testare!")
