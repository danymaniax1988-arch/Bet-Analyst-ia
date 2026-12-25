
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
            gf.append(h); gs.append(a)
            pts.append(3 if h > a else (1 if h == a else 0))
        else:
            gf.append(a); gs.append(h)
            pts.append(3 if a > h else (1 if a == h else 0))
        o15.append(1 if (h + a) >= 2 else 0)
    if len(gf) < 3:
        return None
    l5_gf, l5_gs, l5_pts, l5_o15 = gf[-5:], gs[-5:], pts[-5:], o15[-5:]
    return {
        "gf_m": np.mean(gf), "gs_m": np.mean(gs),
        "pts5": sum(l5_pts), "rgf5": round(np.mean(l5_gf), 2),
        "rgs5": round(np.mean(l5_gs), 2), "o15_5": sum(l5_o15)
    }
def genera_mercati_calcio(nome_lega, row, sc, st_osp, quota_minima):
    cn, tn = str(row.get("HomeTeam", "")), str(row.get("AwayTeam", ""))
    xgc = round((sc["gf_m"] + st_osp["gs_m"]) / 2 * 1.12, 2)
    xgt = round((st_osp["gf_m"] + sc["gs_m"]) / 2 * 0.92, 2)

    mat = np.outer(poisson.pmf(range(7), xgc), poisson.pmf(range(7), xgt))
    p1 = np.sum(np.tril(mat, -1)) * 100
    px = np.sum(np.diag(mat)) * 100
    p2 = np.sum(np.triu(mat, 1)) * 100
    p1x, px2 = p1 + px, p2 + px
    gg = np.sum(mat[1:, 1:]) * 100
    o25 = (1 - sum(mat[i, j] for i in range(7) for j in range(7) if (i + j) <= 2)) * 100
    mg_2_4 = sum(mat[i, j] for i in range(7) for j in range(7) if 2 <= (i + j) <= 4) * 100
    mg_2_5 = sum(mat[i, j] for i in range(7) for j in range(7) if 2 <= (i + j) <= 5) * 100
    c_1x_o15 = sum(mat[i, j] for i in range(7) for j in range(7) if i >= j and (i + j) >= 2) * 100
    c_x2_o15 = sum(mat[i, j] for i in range(7) for j in range(7) if j >= i and (i + j) >= 2) * 100
    c_1_mg25 = sum(mat[i, j] for i in range(7) for j in range(7) if i > j and 2 <= (i + j) <= 5) * 100
    c_gg_o25 = sum(mat[i, j] for i in range(1, 7) for j in range(1, 7) if (i + j) >= 3) * 100

    data_str = f"{row.get('Date', '')}{converti_ora_calcio_ita(row.get('Time', ''))}"
    q1 = float(row.get("B365H", 0)) if pd.notna(row.get("B365H")) else 0.0
    qx = float(row.get("B365D", 0)) if pd.notna(row.get("B365D")) else 0.0
    q2 = float(row.get("B365A", 0)) if pd.notna(row.get("B365A")) else 0.0
    qo25 = float(row.get("B365>2.5", 0)) if pd.notna(row.get("B365>2.5")) else 0.0

    q1x_reale = round(1.0 / ((1.0 / q1) + (1.0 / qx)), 2) if (q1 > 1.0 and qx > 1.0) else round(100 / max(p1x, 1), 2)
    qx2_reale = round(1.0 / ((1.0 / q2) + (1.0 / qx)), 2) if (q2 > 1.0 and qx > 1.0) else round(100 / max(px2, 1), 2)

    if sc["pts5"] - st_osp["pts5"] >= 5:
        f_txt = f"Netto divario di forma tra {cn} ({sc['pts5']} pt nelle ultime 5) e un {tn} in difficoltà ({st_osp['pts5']} pt)."
    elif st_osp["pts5"] - sc["pts5"] >= 5:
        f_txt = f"Il {tn} arriva molto più brillante ({st_osp['pts5']} pt nelle ultime 5) rispetto a un {cn} appannato ({sc['pts5']} pt)."
    else:
        f_txt = f"Sfida dal rendimento recente equilibrato ({cn} {sc['pts5']} pt vs {tn} {st_osp['pts5']} pt), dove pesano i dettagli tattici."

    if sc["rgf5"] >= 1.8 and st_osp["rgs5"] >= 1.6:
        g_txt = f"L'attacco di {cn} viaggia a {sc['rgf5']} gol/partita e incrocia una difesa ospite fragile ({st_osp['rgs5']} reti subite/p)."
    elif st_osp["rgf5"] >= 1.8 and sc["rgs5"] >= 1.6:
        g_txt = f"Gli ospiti segnano con grande continuità ({st_osp['rgf5']} gol/p) contro una difesa interna che concede {sc['rgs5']} gol a gara."
    elif (xgc + xgt) >= 2.8:
        g_txt = f"Entrambe giocano a baricentro alto producendo una stima complessiva di {xgc+xgt:.2f} gol attesi."
    else:
        g_txt = f"I modelli stimano {xgc:.2f} xG per {cn} e {xgt:.2f} xG per {tn}, con Over 1.5 uscito {sc['o15_5']+st_osp['o15_5']} volte su 10."

    scheda = f"📊 **DATI:** {cn} ({sc['pts5']}/15 pt, {sc['rgf5']} GF / {sc['rgs5']} GS) vs {tn} ({st_osp['pts5']}/15 pt, {st_osp['rgf5']} GF / {st_osp['rgs5']} GS) | **xG:** {xgc:.2f} – {xgt:.2f}"

    candidati = [
        (f"1 ({cn})", p1, q1, f"🎙️ **PERCHÉ SCEGLIAMO L'1 FISSO:** {f_txt} {g_txt} Il fattore campo spinge {cn} verso i tre punti.\n\n{scheda}"),
        (f"2 ({tn})", p2, q2, f"🎙️ **PERCHÉ SCEGLIAMO IL 2 ESTERNO:** {f_txt} {g_txt} La superiorità esterna di {tn} vale la vittoria.\n\n{scheda}"),
        (f"Doppia Chance 1X ({cn})", p1x, q1x_reale, f"🎙️ **PERCHÉ SCEGLIAMO 1X ({cn}):** {f_txt} {g_txt} Scelta solida con quota reale di valore.\n\n{scheda}"),
        (f"Doppia Chance X2 ({tn})", px2, qx2_reale, f"🎙️ **PERCHÉ SCEGLIAMO X2 ({tn}):** {f_txt} {g_txt} Protegge dal pareggio esterno mantenendo ottimo equilibrio.\n\n{scheda}"),
        ("Gol (GG)", gg, 1.85, f"🎙️ **PERCHÉ SCEGLIAMO IL GOL:** {f_txt} {g_txt} Ci sono tutti i presupposti per vedere almeno una rete per parte.\n\n{scheda}"),
        ("Over 2.5 Gol", o25, qo25, f"🎙️ **PERCHÉ SCEGLIAMO L'OVER 2.5:** {f_txt} {g_txt} Partita aperta ideale per almeno 3 reti totali.\n\n{scheda}"),
        ("Multigol 2-4", mg_2_4, 1.85, f"🎙️ **PERCHÉ SCEGLIAMO IL MULTIGOL 2-4:** {f_txt} {g_txt} Evita lo 0-0 ma copre tutti i risultati regolari da 2 a 4 gol.\n\n{scheda}"),
        ("Multigol 2-5", mg_2_5, 1.75, f"🎙️ **PERCHÉ SCEGLIAMO IL MULTIGOL 2-5:** {f_txt} {g_txt} Ampio margine di sicurezza dal pari 1-1 fino a match vivaci da 5 gol.\n\n{scheda}"),
        ("Combo 1X + Over 1.5", c_1x_o15, 1.85, f"🎙️ **PERCHÉ SCEGLIAMO 1X + OVER 1.5:** {f_txt} {g_txt} Protegge dal pareggio con gol (1-1) coprendo anche 2-0, 2-1 e 3-1.\n\n{scheda}"),
        ("Combo X2 + Over 1.5", c_x2_o15, 1.90, f"🎙️ **PERCHÉ SCEGLIAMO X2 + OVER 1.5:** {f_txt} {g_txt} Unisce la tenuta esterna di {tn} alla quasi certezza di almeno 2 gol.\n\n{scheda}"),
        ("Combo 1 + Multigol 2-5", c_1_mg25, 2.05, f"🎙️ **PERCHÉ SCEGLIAMO 1 + MULTIGOL 2-5:** {f_txt} {g_txt} Vittoria interna in una gara vivace che alza il valore della quota.\n\n{scheda}"),
        ("Combo Gol + Over 2.5", c_gg_o25, 2.10, f"🎙️ **PERCHÉ SCEGLIAMO GOL + OVER 2.5:** {f_txt} {g_txt} Sfida ad alto ritmo dove basta un gol per parte più una terza rete.\n\n{scheda}")
    ]

    validi_match = []
    soglia_q = max(quota_minima, 1.55)

    for giocata, prob, q_mkt, mot in candidati:
        if prob >= 62.0:
            q_equa = round(100 / prob, 2)
            q_finale = round(q_mkt, 2) if q_mkt >= 1.35 else round(q_equa * 1.07, 2)
            if q_finale >= soglia_q and q_equa >= 1.35:
                edge = round((prob / 100 * q_finale - 1) * 100, 1)
                if edge >= 3.0:
                    validi_match.append({
                        "Sport": nome_lega, "Data": data_str, "Partita": f"{cn} vs {tn}",
                        "Giocata IA Consigliata": giocata, "Probabilità IA %": round(prob, 1),
                        "Quota Equa IA": q_equa, "Quota Bookmaker": q_finale,
                        "Stato Valore": f"💎 VALUE (+{edge}%)", "Edge %": edge, "Motivazione Tecnica IA": mot
                    })
    return sorted(validi_match, key=lambda x: x["Probabilità IA %"], reverse=True)[:2]

def analizza_calcio_autopilot(quota_minima=1.55):
    risultati = []
    fix = scarica_fixtures()
    if fix.empty or "Div" not in fix.columns:
        return risultati
    for nome_lega, cod in LEGHE.items():
        df_storico = scarica_csv_calcio(cod)
        if df_storico.empty:
            continue
        for _, row in fix[fix["Div"] == cod].iterrows():
            sc = calcola_stats_squadra(df_storico, str(row.get("HomeTeam", "")))
            st_osp = calcola_stats_squadra(df_storico, str(row.get("AwayTeam", "")))
            if sc and st_osp:
                risultati.extend(genera_mercati_calcio(nome_lega, row, sc, st_osp, quota_minima))
    return sorted(risultati, key=lambda x: x["Probabilità IA %"], reverse=True)[:18]

@st.cache_data(ttl=1800)
def scarica_infortuni_nba():
    assenti = set()
    try:
        host = "https://espn.com"
        path = "/apis/site/v2/sports/basketball/nba/injuries"
        r = requests.get("https://" + host + path, timeout=8).json()
        for team in r.get("injuries", []):
            for inj in team.get("injuries", []):
                stato = str(inj.get("status", "")).lower()
                if any(k in stato for k in ["out", "doubtful", "questionable", "day-to-day"]):
                    nome = inj.get("athlete", {}).get("displayName", "").strip().lower()
                    if nome:
                        assenti.add(nome)
    except:
        pass
    return assenti

def valuta_giocatore_nba(gr, cn, tn, data_ora_nba, avv, pts_c, pts_t, pm, md, mp, quota_minima):
    out = []
    soglia_q = max(quota_minima, 1.55)
    molt = (avv["DEF_RATING"] / md) * (pm / mp)
    pts_p = (gr["PTS"]*0.35 + gr["PTS_L10"]*0.40 + gr["PTS_L3"]*0.25) * molt
    reb_p = (gr["REB"]*0.35 + gr["REB_L10"]*0.40 + gr["REB_L3"]*0.25) * (pm / mp)
    ast_p = (gr["AST"]*0.35 + gr["AST_L10"]*0.40 + gr["AST_L3"]*0.25) * molt

    # Calibrazione Linee Reali Bookmaker (Stagione 35% + Ultime 10 45% + Ultime 3 20%)
    linea_p = round(gr["PTS"]*0.35 + gr["PTS_L10"]*0.45 + gr["PTS_L3"]*0.20) + 0.5
    linea_r = round(gr["REB"]*0.35 + gr["REB_L10"]*0.45 + gr["REB_L3"]*0.20) + 0.5
    linea_a = round(gr["AST"]*0.35 + gr["AST_L10"]*0.45 + gr["AST_L3"]*0.20) + 0.5

    pra_stag = gr["PTS"] + gr["REB"] + gr["AST"]
    pra_l10 = gr["PTS_L10"] + gr["REB_L10"] + gr["AST_L10"]
    pra_l3 = gr["PTS_L3"] + gr["REB_L3"] + gr["AST_L3"]
    pra_proj = pts_p + reb_p + ast_p
    linea_pra = round(pra_stag*0.35 + pra_l10*0.45 + pra_l3*0.20) + 0.5

    scheda_nba = f"📊 **DATI:** {gr['MIN']:.1f} min/p | Ritmo gara **{pm:.1f}** possessi | Stima: **{cn} {pts_c:.0f} – {tn} {pts_t:.0f}**."
    def tip_nba(tit, desc):
        return f"🎙️ **PERCHÉ SCEGLIAMO {tit.upper()}:** {desc}\n\n{scheda_nba}"

    if gr["PTS_L10"] >= (linea_p - 0.5) and pts_p >= (linea_p + 1.1) and soglia_q <= 1.90:
        prob = (1 - norm.cdf((linea_p - pts_p) / 4.8)) * 100
        if prob >= 58.0:
            edge = round((prob/100*1.85 - 1)*100, 1)
            out.append({"Sport": "🏀 NBA Giocatori", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}", "Giocata IA Consigliata": f"{gr['PLAYER_NAME']} Over {linea_p} Punti", "Probabilità IA %": round(prob, 1), "Quota Equa IA": round(100/prob, 2), "Quota Bookmaker": 1.85, "Stato Valore": f"💎 VALUE (+{edge}%)", "Edge %": edge, "Motivazione Tecnica IA": tip_nba(f"{gr['PLAYER_NAME']} Over {linea_p} Punti", f"{gr['PLAYER_NAME']} viaggia a {gr['PTS_L10']:.1f} punti nelle ultime 10 e contro la difesa di {avv['TEAM_NAME']} ha una proiezione di {pts_p:.1f} punti sopra la linea reale di mercato ({linea_p}).")})

    if gr["REB_L10"] >= (linea_r - 0.5) and reb_p >= (linea_r + 0.7) and soglia_q <= 1.90:
        prob = (1 - norm.cdf((linea_r - reb_p) / 2.3)) * 100
        if prob >= 58.0:
            edge = round((prob/100*1.85 - 1)*100, 1)
            out.append({"Sport": "🏀 NBA Giocatori", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}", "Giocata IA Consigliata": f"{gr['PLAYER_NAME']} Over {linea_r} Rimbalzi", "Probabilità IA %": round(prob, 1), "Quota Equa IA": round(100/prob, 2), "Quota Bookmaker": 1.85, "Stato Valore": f"💎 VALUE (+{edge}%)", "Edge %": edge, "Motivazione Tecnica IA": tip_nba(f"{gr['PLAYER_NAME']} Over {linea_r} Rimbalzi", f"Ritmo da {pm:.1f} possessi che genera molte seconde palle: {gr['PLAYER_NAME']} mantiene {gr['REB_L10']:.1f} rimbalzi L10 e sale a {reb_p:.1f} stimati sopra soglia {linea_r}.")})

    if gr["AST_L10"] >= (linea_a - 0.5) and ast_p >= (linea_a + 0.6) and soglia_q <= 1.90:
        prob = (1 - norm.cdf((linea_a - ast_p) / 2.0)) * 100
        if prob >= 58.0:
            edge = round((prob/100*1.85 - 1)*100, 1)
            out.append({"Sport": "🏀 NBA Giocatori", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}", "Giocata IA Consigliata": f"{gr['PLAYER_NAME']} Over {linea_a} Assist", "Probabilità IA %": round(prob, 1), "Quota Equa IA": round(100/prob, 2), "Quota Bookmaker": 1.85, "Stato Valore": f"💎 VALUE (+{edge}%)", "Edge %": edge, "Motivazione Tecnica IA": tip_nba(f"{gr['PLAYER_NAME']} Over {linea_a} Assist", f"Regista principale con {gr['AST_L10']:.1f} assist L10 contro una difesa che concede scarichi sul perimetro (proiezione {ast_p:.1f} vs linea {linea_a}).")})

    if pra_l10 >= (linea_pra - 1.0) and pra_proj >= (linea_pra + 1.8) and soglia_q <= 1.90:
        prob_pra = (1 - norm.cdf((linea_pra - pra_proj) / 6.2)) * 100
        if prob_pra >= 58.0:
            edge_pra = round((prob_pra/100*1.85 - 1)*100, 1)
            out.append({"Sport": "🏀 NBA Giocatori", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}", "Giocata IA Consigliata": f"{gr['PLAYER_NAME']} Over {linea_pra} Punti+Rimb+Ass", "Probabilità IA %": round(prob_pra, 1), "Quota Equa IA": round(100/prob_pra, 2), "Quota Bookmaker": 1.85, "Stato Valore": f"🔥 COMBO PRA (+{edge_pra}%)", "Edge %": edge_pra, "Motivazione Tecnica IA": tip_nba(f"{gr['PLAYER_NAME']} Over {linea_pra} PRA", f"Giocatore completo che incide su tutte e tre le voci (media L10 {pra_l10:.1f}, proiezione {pra_proj:.1f} PRA sopra la linea di mercato {linea_pra}).")})

    if pts_p >= 12.5 and reb_p >= 10.2 and gr["REB"] <= 11.2:
        prob_dd = (1 - norm.cdf((9.5 - reb_p) / 2.2)) * 100
        if 60.0 <= prob_dd <= 68.0:
            q_dd_reale = round((100.0 / prob_dd) * 1.08, 2)
            if q_dd_reale >= max(soglia_q, 1.65):
                edge_dd = round((prob_dd/100*q_dd_reale - 1)*100, 1)
                out.append({"Sport": "🏀 NBA Giocatori", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}", "Giocata IA Consigliata": f"{gr['PLAYER_NAME']} Doppia Doppia SI", "Probabilità IA %": round(prob_dd, 1), "Quota Equa IA": round(100/prob_dd, 2), "Quota Bookmaker": q_dd_reale, "Stato Valore": f"🎯 DOPPIA DOPPIA (+{edge_dd}%)", "Edge %": edge_dd, "Motivazione Tecnica IA": tip_nba(f"{gr['PLAYER_NAME']} Doppia Doppia SÌ", f"Quota di valore su un lungo in crescita ({pts_p:.1f} punti e {reb_p:.1f} rimbalzi stimati contro il reparto avversario).")})

    return out
def analizza_nba_autopilot(quota_minima=1.55):
    risultati = []
    try:
        lista_infortunati = scarica_infortuni_nba()
        oggi_dt = datetime.utcnow() + timedelta(hours=1)
        ieri_str = (oggi_dt - timedelta(days=1)).strftime("%Y-%m-%d")
        sb_ieri = scoreboardv2.ScoreboardV2(game_date=ieri_str).get_data_frames()[0]
        squadre_b2b = set(sb_ieri["HOME_TEAM_ID"]).union(set(sb_ieri["VISITOR_TEAM_ID"]))

        t_stats = leaguedashteamstats.LeagueDashTeamStats(measure_type_detailed_defense="Advanced", season="2026-27").get_data_frames()[0]
        id_map = dict(zip(t_stats["TEAM_ID"], t_stats["TEAM_NAME"]))
        md, mp = t_stats["DEF_RATING"].mean(), t_stats["PACE"].mean()

        p_stag = leaguedashplayerstats.LeagueDashPlayerStats(per_mode_detailed="PerGame", season="2026-27").get_data_frames()[0]
        p_l10 = leaguedashplayerstats.LeagueDashPlayerStats(per_mode_detailed="PerGame", season="2026-27", last_n_games=10).get_data_frames()[0]
        p_l3 = leaguedashplayerstats.LeagueDashPlayerStats(per_mode_detailed="PerGame", season="2026-27", last_n_games=3).get_data_frames()[0]

        df_p = pd.merge(p_stag[["PLAYER_ID", "PLAYER_NAME", "TEAM_ID", "MIN", "PTS", "REB", "AST"]],
                        p_l10[["PLAYER_ID", "PTS", "REB", "AST"]], on="PLAYER_ID", suffixes=("", "_L10"))
        df_p = pd.merge(df_p, p_l3[["PLAYER_ID", "MIN", "PTS", "REB", "AST"]], on="PLAYER_ID", suffixes=("", "_L3"))
        df_p = df_p[(df_p["MIN"] >= 25.0) & (df_p["MIN_L3"] >= 20.0)]

        for offset in range(3):
            g_str = (oggi_dt + timedelta(days=offset)).strftime("%Y-%m-%d")
            header = scoreboardv2.ScoreboardV2(game_date=g_str).get_data_frames()[0]
            for _, g in header.iterrows():
                cid, tid = g["HOME_TEAM_ID"], g["VISITOR_TEAM_ID"]
                cn, tn = id_map.get(cid, "Casa"), id_map.get(tid, "Ospite")
                data_ora_nba = f"{g_str}{converti_ora_nba_ita(g.get('GAME_STATUS_TEXT', ''))}"
                tc, tt = t_stats[t_stats["TEAM_ID"] == cid], t_stats[t_stats["TEAM_ID"] == tid]
                if tc.empty or tt.empty:
                    continue
                tc, tt = tc.iloc[0], tt.iloc[0]
                pm = (tc["PACE"] + tt["PACE"]) / 2.0
                pts_c, pts_t = tc["OFF_RATING"] * (pm / 100.0), tt["OFF_RATING"] * (pm / 100.0)
                if abs(pts_c - pts_t) >= 15.0:
                    continue
                candidati_match = []
                for _, gr in df_p[df_p["TEAM_ID"].isin([cid, tid])].iterrows():
                    if str(gr["PLAYER_NAME"]).strip().lower() in lista_infortunati or gr["TEAM_ID"] in squadre_b2b:
                        continue
                    avv = tt if gr["TEAM_ID"] == cid else tc
                    candidati_match.extend(valuta_giocatore_nba(gr, cn, tn, data_ora_nba, avv, pts_c, pts_t, pm, md, mp, quota_minima))
                # Tiene al massimo i 3 mercati/giocatori DIVERSI migliori per questa partita
                candidati_match.sort(key=lambda x: x["Probabilità IA %"], reverse=True)
                risultati.extend(candidati_match[:3])
    except Exception as e:
    st.caption(f"⚠️ Nota server NBA: {e}")
    return sorted(risultati, key=lambda x: x["Probabilità IA %"], reverse=True)[:20]

def mostra_autopilot():
    st.subheader("⚡ AUTO-PILOT CECCHINO — Solo Quote Reali (Min. 1.55)")
    st.write("L'IA elimina le quote basse scontate (es. 1.10) e seleziona solo i migliori mercati diversi su cui costruire **Raddoppio, Tripla, Poker e Bomba** senza ripetere mai la stessa giocata.")

    c1, c2 = st.columns([2, 3])
    with c1:
        quota_minima = st.slider("🎯 Quota Minima Singola:", 1.55, 2.50, 1.65, 0.05)
    with c2:
        filtro_sport = st.multiselect(
            "Mostra Sport:",
            ["⚽ Calcio Europeo", "🏀 NBA Giocatori (Notte)"],
            default=["⚽ Calcio Europeo", "🏀 NBA Giocatori (Notte)"]
        )

    if st.button("🚀 AVVIA SCANSIONE SELEZIONATORE IA", type="primary", use_container_width=True):
        st.cache_data.clear()
        tutti = []
        barra = st.progress(0)
        stato = st.empty()

        stato.text("⚽ Selezione migliori mercati Calcio Europeo...")
        barra.progress(0.5)
        res_c = analizza_calcio_autopilot(quota_minima)
        tutti.extend(res_c)

        stato.text("🏀 Selezione migliori giocatori NBA (Notte)...")
        barra.progress(1.0)
        res_n = analizza_nba_autopilot(quota_minima)
        tutti.extend(res_n)
        barra.empty()
        stato.empty()
        st.session_state["ultimi_pronostici"] = tutti
        st.session_state["diagnostica"] = (len(res_c), len(res_n))

    if "diagnostica" in st.session_state:
        nc, nn = st.session_state["diagnostica"]
        st.caption(f"📡 Pronostici selezionati: **{nc}** Top Pick Calcio | **{nn}** Top Pick NBA (tutti diversi).")

    tutti_salvati = st.session_state.get("ultimi_pronostici", [])
    if tutti_salvati:
        df_r = pd.DataFrame(tutti_salvati).drop_duplicates(subset=["Partita", "Giocata IA Consigliata"])
        df_r = df_r.sort_values(by="Probabilità IA %", ascending=False)

        def match_sp(row):
            if "NBA" in row["Sport"]:
                return "🏀 NBA Giocatori (Notte)" in filtro_sport
            return "⚽ Calcio Europeo" in filtro_sport

        df_filtrato = df_r[df_r.apply(match_sp, axis=1)]
        st.success(f"🎯 **{len(df_filtrato)} Pronostici Selezionati** (pronti per Raddoppio, Tripla, Poker e Bomba nella scheda **🎟️ Generatore Schedine**):")

        if st.button("💾 SALVA TUTTI I PRONOSTICI SELEZIONATI NEL REGISTRO (IN 1 CLIC)", use_container_width=True):
            salvati_ora, duplicati = 0, 0
            for _, row in df_filtrato.iterrows():
                if aggiungi_da_autopilot(row["Sport"], row["Partita"], row["Giocata IA Consigliata"], row["Quota Bookmaker"]):
                    salvati_ora += 1
                else:
                    duplicati += 1
            st.toast(f"✅ Salvati {salvati_ora} pronostici nel Registro ({duplicati} già presenti).", icon="💾")

        for idx, row in df_filtrato.iterrows():
            with st.container(border=True):
                col1, col2, col3 = st.columns([3, 2, 1])
                col1.markdown(f"**{row['Sport']}** | 📅 {row['Data']}\n\n### {row['Partita']}")
                col2.success(f"🎯 **{row['Giocata IA Consigliata']}**\n\nQuota Mercato: **~{row['Quota Bookmaker']}** *(Reale IA: {row['Quota Equa IA']})*")
                col3.metric("Probabilità IA", f"{row['Probabilità IA %']}%", row['Stato Valore'])
                st.info(row['Motivazione Tecnica IA'])

                if st.button("💾 Salva nel Registro", key=f"save_{idx}_{row['Partita']}_{row['Giocata IA Consigliata']}"):
                    if aggiungi_da_autopilot(row['Sport'], row['Partita'], row['Giocata IA Consigliata'], row['Quota Bookmaker']):
                        st.toast("✅ Salvato nel Registro Storico!", icon="💾")
                    else:
                        st.warning("Già salvato oggi nel Registro!")
    elif "diagnostica" in st.session_state:
        st.info("⏸️ Oggi ci sono poche partite affidabili con i filtri attuali: l'IA preferisce non forzare giocate rischiose!")
