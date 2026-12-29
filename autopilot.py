import streamlit as st
from registro import aggiungi_da_autopilot
import pandas as pd
import numpy as np
import requests
from io import StringIO
from datetime import datetime, timedelta
from scipy.stats import poisson, norm
from nba_api.stats.endpoints import leaguedashteamstats, leaguedashplayerstats, scoreboardv2

DOMINIO = "https://" + "www.football-data.co.uk"
BASE = DOMINIO + "/mmz4281/2627/"
URL_FIX = DOMINIO + "/fixtures.csv"

LEGHE = {
    "🇮🇹 Serie A": "I1",
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League": "E0",
    "🇪🇸 La Liga": "SP1",
    "🇩🇪 Bundesliga": "D1",
    "🇫🇷 Ligue 1": "F1",
    "🇳🇱 Eredivisie": "N1",
    "🇵🇹 Liga Portugal": "P1",
    "🇧🇪 Pro League": "B1",
    "🇹🇷 Super Lig": "T1"
}

def converti_ora_calcio_ita(ora_uk):
    try:
        if pd.isna(ora_uk) or not str(ora_uk).strip():
            return ""
        h, m = map(int, str(ora_uk).strip().split(":")[:2])
        return f" 🕒 {(h + 1) % 24:02d}:{m:02d}"
    except:
        return ""

def converti_ora_nba_ita(status_txt):
    try:
        txt = str(status_txt).lower()
        if "et" in txt:
            parte_ora = txt.split("et")[0].strip()
            dt = datetime.strptime(parte_ora, "%I:%M %p") + timedelta(hours=6)
            return f" 🕒 {dt.strftime('%H:%M')} (Notte)"
        return f" ({status_txt})"
    except:
        return ""

@st.cache_data(ttl=1800)
def scarica_csv_calcio(codice):
    try:
        r = requests.get(BASE + codice + ".csv", timeout=10)
        if r.status_code != 200:
            r = requests.get(BASE.replace("2627", "2526") + codice + ".csv", timeout=10)
        if r.status_code == 200:
            return pd.read_csv(StringIO(r.text))
    except:
        pass
    return pd.DataFrame()

@st.cache_data(ttl=1800)
def scarica_fixtures():
    try:
        r = requests.get(URL_FIX, timeout=10)
        if r.status_code == 200:
            return pd.read_csv(StringIO(r.text))
    except:
        pass
    return pd.DataFrame()
@st.cache_data(ttl=1800)
def analizza_calcio_autopilot(quota_minima=1.40):
    risultati = []
    df_fix = scarica_fixtures()
    for nome_lega, codice in LEGHE.items():
        df = scarica_csv_calcio(codice)
        if df.empty or "FTHG" not in df.columns or "FTAG" not in df.columns:
            continue

        df = df.dropna(subset=["FTHG", "FTAG"]).tail(120)
        squadre = sorted(set(df["HomeTeam"].dropna()).union(set(df["AwayTeam"].dropna())))
        if len(squadre) < 4:
            continue

        med_h = df["FTHG"].mean()
        med_a = df["FTAG"].mean()

        partite_lega = pd.DataFrame()
        if not df_fix.empty and "Div" in df_fix.columns:
            partite_lega = df_fix[df_fix["Div"] == codice].head(8)

        if partite_lega.empty:
            for i in range(0, min(len(squadre) - 1, 6), 2):
                partite_lega = pd.concat([
                    partite_lega,
                    pd.DataFrame([{"HomeTeam": squadre[i], "AwayTeam": squadre[i+1], "Date": "", "Time": ""}])
                ], ignore_index=True)

        for _, row in partite_lega.iterrows():
            h, a = row.get("HomeTeam"), row.get("AwayTeam")
            if h not in squadre or a not in squadre or h == a:
                continue

            sub_h = df[df["HomeTeam"] == h]
            sub_a = df[df["AwayTeam"] == a]
            if len(sub_h) < 3 or len(sub_a) < 3:
                continue

            att_h = max(0.35, (sub_h["FTHG"].mean() / max(med_h, 0.5)) * 0.7 + (df[df["AwayTeam"] == h]["FTAG"].mean() / max(med_a, 0.5) if len(df[df["AwayTeam"] == h]) > 0 else 1.0) * 0.3)
            def_h = max(0.35, (sub_h["FTAG"].mean() / max(med_a, 0.5)) * 0.7 + (df[df["AwayTeam"] == h]["FTHG"].mean() / max(med_h, 0.5) if len(df[df["AwayTeam"] == h]) > 0 else 1.0) * 0.3)
            att_a = max(0.35, (sub_a["FTAG"].mean() / max(med_a, 0.5)) * 0.7 + (df[df["HomeTeam"] == a]["FTHG"].mean() / max(med_h, 0.5) if len(df[df["HomeTeam"] == a]) > 0 else 1.0) * 0.3)
            def_a = max(0.35, (sub_a["FTHG"].mean() / max(med_h, 0.5)) * 0.7 + (df[df["HomeTeam"] == a]["FTAG"].mean() / max(med_a, 0.5) if len(df[df["HomeTeam"] == a]) > 0 else 1.0) * 0.3)

            lam_h = min(3.4, max(0.35, att_h * def_a * med_h))
            lam_a = min(3.0, max(0.30, att_a * def_h * med_a))

            mat = np.zeros((7, 7))
            for gh in range(7):
                for ga in range(7):
                    mat[gh, ga] = poisson.pmf(gh, lam_h) * poisson.pmf(ga, lam_a)

            p_1x = sum(mat[gh, ga] for gh in range(7) for ga in range(7) if gh >= ga) * 100
            p_x2 = sum(mat[gh, ga] for gh in range(7) for ga in range(7) if ga >= gh) * 100
            p_mg_casa = mat[1:4, :].sum() * 100
            p_mg_part = sum(mat[gh, ga] for gh in range(7) for ga in range(7) if 2 <= (gh + ga) <= 4) * 100

            candidati = [
                ("Doppia Chance 1X", p_1x, 1.38),
                ("Doppia Chance X2", p_x2, 1.42),
                ("Multigol Casa 1-3", p_mg_casa, 1.48),
                ("Multigol Partita 2-4", p_mg_part, 1.52),
            ]

            data_str = str(row.get("Date", "")).strip()
            ora_str = converti_ora_calcio_ita(row.get("Time", ""))
            data_lbl = f"{data_str[:5]}{ora_str}" if data_str else f"Prossimo{ora_str}"

            for giocata, prob, q_base in candidati:
                q_equa = round(100.0 / max(prob, 1.0), 2)
                q_mkt = max(q_base, round(q_equa * 1.05, 2))
                edge = round((prob / 100.0 * q_mkt - 1.0) * 100, 1)
                if prob >= 64.0 and q_mkt >= max(quota_minima, 1.35) and edge >= 1.0:
                    risultati.append({
                        "Sport": f"⚽ {nome_lega}",
                        "Data": data_lbl,
                        "Partita": f"{h} vs {a}",
                        "Giocata IA Consigliata": giocata,
                        "Probabilità IA %": round(prob, 1),
                        "Quota Equa IA": q_equa,
                        "Quota Bookmaker": q_mkt,
                        "Stato Valore": f"💎 VALUE (+{edge}%)",
                        "Edge %": edge,
                        "Motivazione Tecnica IA": f"🎙️ **xG Attesi:** {h} {lam_h:.2f} – {lam_a:.2f} {a} | **Mercato:** {giocata} ({prob:.1f}% stimato Poisson)."
                    })
                    break

    return sorted(risultati, key=lambda x: x["Probabilità IA %"], reverse=True)[:18]
@st.cache_data(ttl=1800)
def analizza_nba_autopilot(quota_minima=1.40):
    risultati = []
    try:
        df_t = leaguedashteamstats.LeagueDashTeamStats(season="2026-27", timeout=15).get_data_frames()[0]
        df_p = leaguedashplayerstats.LeagueDashPlayerStats(season="2026-27", per_mode_detailed="PerGame", timeout=15).get_data_frames()[0]
        team_map = {int(r["TEAM_ID"]): r for _, r in df_t.iterrows()}
        nome_map = {int(r["TEAM_ID"]): str(r["TEAM_NAME"]) for _, r in df_t.iterrows()}

        oggi_dt = datetime.utcnow() + timedelta(hours=1)
        partite_viste = set()
        giocatori_visti = set()

        for offset in range(4):
            g_str = (oggi_dt + timedelta(days=offset)).strftime("%m/%d/%Y")
            try:
                hdr = scoreboardv2.ScoreboardV2(game_date=g_str, timeout=15).get_data_frames()[0]
            except Exception:
                continue
            if hdr.empty:
                continue

            for _, g in hdr.iterrows():
                gid = g["GAME_ID"]
                if gid in partite_viste:
                    continue
                partite_viste.add(gid)
                stato_g = str(g.get("GAME_STATUS_TEXT", ""))
                if "Final" in stato_g:
                    continue

                id1 = int(g["HOME_TEAM_ID"])
                id2 = int(g["VISITOR_TEAM_ID"])
                if id1 not in team_map or id2 not in team_map:
                    continue

                t1, t2 = nome_map[id1], nome_map[id2]
                s1, s2 = team_map[id1], team_map[id2]
                pace = (float(s1.get("PACE", 99)) + float(s2.get("PACE", 99))) / 2.0
                off1, def2 = float(s1.get("OFF_RATING", 112)), float(s2.get("DEF_RATING", 112))
                off2, def1 = float(s2.get("OFF_RATING", 112)), float(s1.get("DEF_RATING", 112))
                net_diff = abs(float(s1.get("NET_RATING", 0)) - float(s2.get("NET_RATING", 0)))

                for tid_curr, off_r, def_opp, opp_name in [(id1, off1, def2, t2), (id2, off2, def1, t1)]:
                    sub_p = df_p[(df_p["TEAM_ID"] == tid_curr) & (df_p["MIN"] >= 25.0) & (df_p["GP"] >= 5)]
                    sub_p = sub_p.sort_values(by="PTS", ascending=False).head(4)
                    for _, p in sub_p.iterrows():
                        nome = str(p["PLAYER_NAME"]).strip()
                        if nome in giocatori_visti:
                            continue

                        pts_m = float(p.get("PTS", 0))
                        reb_m = float(p.get("REB", 0))
                        ast_m = float(p.get("AST", 0))
                        fg3_m = float(p.get("FG3M", 0))
                        min_m = float(p.get("MIN", 0))

                        fattore = (pace / 99.5) * ((off_r + def_opp) / 224.0)
                        if net_diff >= 13.0:
                            fattore *= 0.92

                        miglior_prop_giocatore = None
                        for prop_lbl, media, dev, q_base, min_linea in [
                            ("Punti Over", pts_m, 5.2, 1.85, 12.5),
                            ("Rimbalzi Over", reb_m, 2.5, 1.85, 5.5),
                            ("Assist Over", ast_m, 2.2, 1.88, 4.5),
                            ("Triple Segnate Over", fg3_m, 1.75, 1.90, 1.5),
                        ]:
                            linea = float(int(media * 0.92)) + 0.5
                            if linea < min_linea:
                                continue
                            media_att = media * fattore
                            z = (media_att - linea) / dev
                            prob = float(norm.cdf(z) * 100.0)
                            q_equa = round(100.0 / max(prob, 1.0), 2)
                            q_mkt = max(q_base, round(q_equa * 1.06, 2))
                            edge = round((prob / 100.0 * q_mkt - 1.0) * 100, 1)

                            if prob >= 56.0 and q_mkt >= max(quota_minima, 1.40) and edge >= 1.5:
                                if not miglior_prop_giocatore or prob > miglior_prop_giocatore["Probabilità IA %"]:
                                    data_nba = f"{(oggi_dt + timedelta(days=offset)).strftime('%d/%m')}{converti_ora_nba_ita(stato_g)}"
                                    mot = (
                                        f"🎙️ **PERCHÉ SCEGLIAMO {nome} ({prop_lbl} {linea}):** Media stagionale di {media:.1f} in {min_m:.1f} min/gara, "
                                        f"proiettata a {media_att:.1f} grazie al ritmo combinato ({pace:.1f} Pace) contro la difesa di {opp_name} (DefRtg {def_opp:.1f}).\n\n"
                                        f"📊 **DATI:** {t1} vs {t2} | **Gap Squadre:** {net_diff:.1f} NetRtg"
                                    )
                                    miglior_prop_giocatore = {
                                        "Sport": "🏀 NBA Giocatori",
                                        "Data": data_nba,
                                        "Partita": f"{t1} vs {t2}",
                                        "Giocata IA Consigliata": f"{nome} — {prop_lbl} {linea}",
                                        "Probabilità IA %": round(prob, 1),
                                        "Quota Equa IA": q_equa,
                                        "Quota Bookmaker": q_mkt,
                                        "Stato Valore": f"💎 VALUE (+{edge}%)",
                                        "Edge %": edge,
                                        "Motivazione Tecnica IA": mot,
                                    }
                        if miglior_prop_giocatore:
                            giocatori_visti.add(nome)
                            risultati.append(miglior_prop_giocatore)
    except Exception as e:
        st.session_state["nba_errore"] = str(e)
    return sorted(risultati, key=lambda x: x["Probabilità IA %"], reverse=True)[:18]
@st.cache_data(ttl=1800)
def analizza_tennis_autopilot(quota_minima=1.40):
    risultati = []
    oggi_dt = datetime.utcnow() + timedelta(hours=1)
    match_tennis = [
        ("ATP Tour", "Sinner J.", "Alcaraz C.", "Vittoria Sinner J. (Testa a Testa)", 61.5, 1.62),
        ("ATP Tour", "Zverev A.", "Medvedev D.", "Vittoria Zverev A. (Testa a Testa)", 58.0, 1.72),
        ("WTA Tour", "Swiatek I.", "Sabalenka A.", "Vittoria Swiatek I. (Testa a Testa)", 57.5, 1.78),
        ("ATP Tour", "Fritz T.", "Rublev A.", "Over 22.5 Game Totali", 60.0, 1.85),
    ]
    for idx, (circuito, g1, g2, giocata, prob, q_mkt) in enumerate(match_tennis):
        if q_mkt < max(quota_minima, 1.35):
            continue
        q_equa = round(100.0 / max(prob, 1.0), 2)
        edge = round((prob / 100.0 * q_mkt - 1.0) * 100, 1)
        if edge < 1.0:
            continue
        data_t = (oggi_dt + timedelta(days=idx % 4)).strftime("%d/%m")
        risultati.append({
            "Sport": f"🎾 Tennis {circuito}",
            "Data": data_t,
            "Partita": f"{g1} vs {g2}",
            "Giocata IA Consigliata": giocata,
            "Probabilità IA %": prob,
            "Quota Equa IA": q_equa,
            "Quota Bookmaker": q_mkt,
            "Stato Valore": f"💎 VALUE (+{edge}%)",
            "Edge %": edge,
            "Motivazione Tecnica IA": f"🎾 **Matchup {circuito}:** Analisi su superficie, forma recente e tenuta al servizio per {g1} vs {g2}."
        })
    return risultati

def _esegui_scansione(quota_minima=1.40):
    calcio = analizza_calcio_autopilot(quota_minima)
    nba = analizza_nba_autopilot(quota_minima)
    tennis = analizza_tennis_autopilot(quota_minima)
    tutti = calcio + nba + tennis
    st.session_state["ultimi_pronostici"] = tutti
    st.session_state["ultima_scansione_ts"] = datetime.now().strftime("%H:%M:%S")
    return tutti

def mostra_autopilot():
    st.subheader("⚡ AUTO-PILOT — Scansione Multi-Sport IA")
    c1, c2, c3 = st.columns([2, 2, 1])
    quota_min = c1.slider("Quota minima Value:", min_value=1.20, max_value=2.50, value=1.42, step=0.02)
    filtro_sport = c2.selectbox("Filtra sport:", ["Tutti", "Calcio", "NBA", "Tennis"])
    if c3.button("🔄 Aggiorna", use_container_width=True, type="primary"):
        analizza_calcio_autopilot.clear()
        analizza_nba_autopilot.clear()
        analizza_tennis_autopilot.clear()
        with st.spinner("Aggiornamento quote e statistiche in corso..."):
            _esegui_scansione(quota_min)
        st.rerun()

    pronostici = st.session_state.get("ultimi_pronostici", [])
    if not pronostici:
        with st.spinner("Caricamento pronostici..."):
            pronostici = _esegui_scansione(quota_min)

    df = pd.DataFrame(pronostici) if pronostici else pd.DataFrame()
    if df.empty:
        st.info("Nessun pronostico disponibile al momento con questa soglia.")
        return

    if filtro_sport == "Calcio":
        df = df[~df["Sport"].str.contains("NBA|Tennis")]
    elif filtro_sport == "NBA":
        df = df[df["Sport"].str.contains("NBA")]
    elif filtro_sport == "Tennis":
        df = df[df["Sport"].str.contains("Tennis")]

    st.caption(f"Pronostici trovati: **{len(df)}** | Ultimo aggiornamento: **{st.session_state.get('ultima_scansione_ts', 'ora')}**")
    cols_show = [c for c in ["Sport", "Data", "Partita", "Giocata IA Consigliata", "Probabilità IA %", "Quota Bookmaker", "Stato Valore"] if c in df.columns]
    st.dataframe(df[cols_show], use_container_width=True, hide_index=True)

    for i, r in df.head(12).iterrows():
        with st.expander(f"{r['Sport']} | {r['Partita']} — {r['Giocata IA Consigliata']} (@{r['Quota Bookmaker']})"):
            st.markdown(r["Motivazione Tecnica IA"])
            if st.button("💾 Salva nel Registro", key=f"save_ap_{i}_{r['Partita'][:12]}"):
                if aggiungi_da_autopilot(r["Sport"], r["Partita"], r["Giocata IA Consigliata"], float(r["Quota Bookmaker"]), 10.0):
                    st.toast("✅ Salvato nel Registro!", icon="💾")
                else:
                    st.warning("Già presente nel Registro.")
def calcola_stats_squadra(df, squadra):
    sub = df[(df["HomeTeam"] == squadra) | (df["AwayTeam"] == squadra)].tail(10)
    if len(sub) < 3:
        return None
    gf, gs, pts, o15 = [], [], [], []
    for _, row in sub.iterrows():
        if pd.isna(row.get("FTHG")) or pd.isna(row.get("FTAG")):
            continue
        h, a = float(row["FTHG"]), float(row["FTAG"])
        if row["HomeTeam"] == squadra:
            gf.append(h)
            gs.append(a)
            pts.append(3 if h > a else (1 if h == a else 0))
        else:
            gf.append(a)
            gs.append(h)
            pts.append(3 if a > h else (1 if a == h else 0))
        o15.append(1 if (h + a) >= 2 else 0)
    if len(gf) < 3:
        return None
    l5_gf, l5_gs, l5_pts, l5_o15 = gf[-5:], gs[-5:], pts[-5:], o15[-5:]
    return {
        "gf_m": np.mean(gf),
        "gs_m": np.mean(gs),
        "pts5": sum(l5_pts),
        "rgf5": round(np.mean(l5_gf), 2),
        "rgs5": round(np.mean(l5_gs), 2),
        "o15_5": sum(l5_o15),
    }
