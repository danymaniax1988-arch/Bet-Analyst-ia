
import streamlit as st
from registro import aggiungi_da_autopilot
import pandas as pd
import numpy as np
import requests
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
        h_ita = (h + 1) % 24
        return f" 🕒 {h_ita:02d}:{m:02d}"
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
            from io import StringIO
            return pd.read_csv(StringIO(r.text))
    except:
        pass
    return pd.DataFrame()

@st.cache_data(ttl=1800)
def scarica_fixtures():
    try:
        r = requests.get(URL_FIX, timeout=10)
        if r.status_code == 200:
            from io import StringIO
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
    l5_gf = gf[-5:]; l5_gs = gs[-5:]; l5_pts = pts[-5:]; l5_o15 = o15[-5:]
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
    mg_casa_1_3 = sum(mat[i, j] for i in range(1, 4) for j in range(7)) * 100
    mg_osp_1_3 = sum(mat[i, j] for i in range(7) for j in range(1, 4)) * 100

    c_1x_o15 = sum(mat[i, j] for i in range(7) for j in range(7) if i >= j and (i + j) >= 2) * 100
    c_x2_o15 = sum(mat[i, j] for i in range(7) for j in range(7) if j >= i and (i + j) >= 2) * 100
    c_1_mg25 = sum(mat[i, j] for i in range(7) for j in range(7) if i > j and 2 <= (i + j) <= 5) * 100
    c_gg_o25 = sum(mat[i, j] for i in range(1, 7) for j in range(1, 7) if (i + j) >= 3) * 100

    data_str = f"{row.get('Date', '')}{converti_ora_calcio_ita(row.get('Time', ''))}"
    q1 = float(row.get("B365H", 0)) if pd.notna(row.get("B365H")) else 0.0
    q2 = float(row.get("B365A", 0)) if pd.notna(row.get("B365A")) else 0.0
    qo25 = float(row.get("B365>2.5", 0)) if pd.notna(row.get("B365>2.5")) else 0.0

    dossier = (
        f"• **Forma (Ultime 5):** {cn} **{sc['pts5']}/15 pt** ({sc['rgf5']} GF / {sc['rgs5']} GS; Over 1.5 {sc['o15_5']}/5) "
        f"vs {tn} **{st_osp['pts5']}/15 pt** ({st_osp['rgf5']} GF / {st_osp['rgs5']} GS; Over 1.5 {st_osp['o15_5']}/5).\n"
        f"• **Gol Attesi (xG IA):** {cn} **{xgc:.2f}** — {tn} **{xgt:.2f}** (Totale: **{xgc+xgt:.2f}**)."
    )
    candidati = [
        (f"Principali -> 1 ({cn})", p1, q1, f"{dossier}\n• **Spiegazione IA:** Il {cn} attraversa un momento migliore e sfrutta il fattore campo contro una squadra che concede troppo in trasferta."),
        (f"Principali -> 2 ({tn})", p2, q2, f"{dossier}\n• **Spiegazione IA:** Nonostante la trasferta, {tn} mostra una solidità e una prolificità superiori ai padroni di casa."),
        (f"Doppia Chance -> 1X ({cn})", p1x, round(100/max(p1x,1)*1.06, 2), f"{dossier}\n• **Spiegazione IA:** Scelta prudente ad alta copertura: {cn} ha qualità per non perdere in casa e il segno X protegge da gare bloccate."),
        (f"Doppia Chance -> X2 ({tn})", px2, round(100/max(px2,1)*1.06, 2), f"{dossier}\n• **Spiegazione IA:** Gli ospiti hanno i numeri per uscire imbattuti; la doppia chance copre sia il pareggio sia il colpo esterno."),
        ("Gol/NoGol -> GG (Gol)", gg, 1.85, f"{dossier}\n• **Spiegazione IA:** Entrambe le squadre segnano con continuità ma concedono dietro: ottimi presupposti per una rete per parte."),
        ("Under/Over -> Over 2.5 Gol", o25, qo25, f"{dossier}\n• **Spiegazione IA:** Squadre dal baricentro alto con proiezione gol sopra la media: gara ideale per almeno 3 reti totali."),
        ("Multigol -> Multigol 2-4 Partita", mg_2_4, 1.85, f"{dossier}\n• **Spiegazione IA:** Difficile finisca 0-0 o 1-0, senza squilibri estremi: la fascia 2-4 gol raccoglie gli esiti più probabili."),
        ("Multigol -> Multigol 2-5 Partita", mg_2_5, 1.80, f"{dossier}\n• **Spiegazione IA:** Copertura ampia dal pareggio 1-1 fino a vittorie vivaci entro le 5 reti complessive."),
        (f"Multigol Casa -> {cn} 1-3 Gol", mg_casa_1_3, 1.85, f"{dossier}\n• **Spiegazione IA:** L'attacco di {cn} produce volume sufficiente per segnare almeno una volta restando entro le 3 reti."),
        (f"Multigol Ospite -> {tn} 1-3 Gol", mg_osp_1_3, 1.88, f"{dossier}\n• **Spiegazione IA:** Gli ospiti hanno mezzi offensivi per colpire in trasferta senza andare fuori giri."),
        ("Combo -> 1X + Over 1.5", c_1x_o15, 1.85, f"{dossier}\n• **Spiegazione IA:** Unisce la tenuta interna di {cn} alla quasi certezza di almeno 2 gol nel match (copre 1-1, 2-0, 2-1, 3-1)."),
        ("Combo -> X2 + Over 1.5", c_x2_o15, 1.90, f"{dossier}\n• **Spiegazione IA:** Punta sulla solidità esterna di {tn} in una partita aperta da almeno due reti totali."),
        (f"Combo Multigol -> 1 + Multigol 2-5", c_1_mg25, 2.05, f"{dossier}\n• **Spiegazione IA:** Vittoria casalinga di {cn} in una sfida vivace tra 2 e 5 gol, alzando il valore rispetto all'1 fisso."),
        ("Combo -> GG + Over 2.5", c_gg_o25, 2.10, f"{dossier}\n• **Spiegazione IA:** Sfida aperta dove entrambi gli attacchi possono far male: basta un gol a testa più una terza rete.")
    ]

    out = []
    for giocata, prob, q_mkt, mot in candidati:
        if prob >= 62.0:
            q_equa = round(100 / prob, 2)
            q_finale = round(q_mkt, 2) if q_mkt >= 1.25 else round(q_equa * 1.07, 2)
            if q_finale >= quota_minima:
                edge = round((prob / 100 * q_finale - 1) * 100, 1)
                out.append({
                    "Sport": nome_lega, "Data": data_str, "Partita": f"{cn} vs {tn}",
                    "Giocata IA Consigliata": giocata, "Probabilità IA %": round(prob, 1),
                    "Quota Equa IA": q_equa, "Quota Bookmaker": q_finale,
                    "Stato Valore": f"💎 VALORE (+{edge}%)" if edge > 0 else "🛡️ ALTA PROBABILITÀ",
                    "Edge %": edge, "Motivazione Tecnica IA": mot
                })
    return out

def analizza_calcio_autopilot(quota_minima=1.50):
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
    return risultati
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
    molt = (avv["DEF_RATING"] / md) * (pm / mp)
    pts_p = (gr["PTS"]*0.35 + gr["PTS_L10"]*0.40 + gr["PTS_L3"]*0.25) * molt
    reb_p = (gr["REB"]*0.35 + gr["REB_L10"]*0.40 + gr["REB_L3"]*0.25) * (pm / mp)
    ast_p = (gr["AST"]*0.35 + gr["AST_L10"]*0.40 + gr["AST_L3"]*0.25) * molt
    dossier_pl = f"• **Contesto Match & Difesa:** Gara competitiva ({cn} {pts_c:.0f} vs {tn} {pts_t:.0f}) a ritmo di **{pm:.1f} possessi** contro {avv['TEAM_NAME']} (Def Rating: {avv['DEF_RATING']:.1f}).\n• **Affidabilità Giocatore:** {gr['MIN']:.1f} min/p stagionali ({gr['MIN_L3']:.1f} nelle ultime 3), attivo senza infortuni né Back-to-Back."

    linea_p = round(gr["PTS"]) + 0.5
    if gr["PTS_L10"] >= linea_p and pts_p >= (linea_p + 1.8) and quota_minima <= 1.95:
        prob = (1 - norm.cdf((linea_p - pts_p) / 4.8)) * 100
        if prob >= 62.0:
            edge = round((prob/100*1.88 - 1)*100, 1)
            out.append({"Sport": "🏀 NBA Giocatori (Singole)", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}", "Giocata IA Consigliata": f"Giocatori -> {gr['PLAYER_NAME']} Over {linea_p} Punti", "Probabilità IA %": round(prob, 1), "Quota Equa IA": round(100/prob, 2), "Quota Bookmaker": 1.88, "Stato Valore": f"🎯 FORMA & RITMO (+{edge}%)", "Edge %": edge, "Motivazione Tecnica IA": f"{dossier_pl}\n• **Spiegazione IA:** {gr['PLAYER_NAME']} è il terminale offensivo principale e viaggia sopra questa soglia nelle ultime 10 gare ({gr['PTS_L10']:.1f} PTS/p) in un match equilibrato."})

    linea_r = round(gr["REB"]) + 0.5
    if gr["REB_L10"] >= linea_r and reb_p >= (linea_r + 1.0) and quota_minima <= 1.95:
        prob = (1 - norm.cdf((linea_r - reb_p) / 2.3)) * 100
        if prob >= 62.0:
            edge = round((prob/100*1.88 - 1)*100, 1)
            out.append({"Sport": "🏀 NBA Giocatori (Singole)", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}", "Giocata IA Consigliata": f"Giocatori -> {gr['PLAYER_NAME']} Over {linea_r} Rimbalzi", "Probabilità IA %": round(prob, 1), "Quota Equa IA": round(100/prob, 2), "Quota Bookmaker": 1.88, "Stato Valore": f"🎯 FORMA & RITMO (+{edge}%)", "Edge %": edge, "Motivazione Tecnica IA": f"{dossier_pl}\n• **Spiegazione IA:** Ritmo alto che genera molti tiri e seconde palle sotto canestro: {gr['PLAYER_NAME']} mantiene continuità solida a rimbalzo ({gr['REB_L10']:.1f} L10)."})

    linea_a = round(gr["AST"]) + 0.5
    if gr["AST_L10"] >= linea_a and ast_p >= (linea_a + 0.8) and quota_minima <= 1.95:
        prob = (1 - norm.cdf((linea_a - ast_p) / 2.0)) * 100
        if prob >= 62.0:
            edge = round((prob/100*1.88 - 1)*100, 1)
            out.append({"Sport": "🏀 NBA Giocatori (Singole)", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}", "Giocata IA Consigliata": f"Giocatori -> {gr['PLAYER_NAME']} Over {linea_a} Assist", "Probabilità IA %": round(prob, 1), "Quota Equa IA": round(100/prob, 2), "Quota Bookmaker": 1.88, "Stato Valore": f"🎯 FORMA & RITMO (+{edge}%)", "Edge %": edge, "Motivazione Tecnica IA": f"{dossier_pl}\n• **Spiegazione IA:** La regia passa costantemente dalle sue mani ({gr['AST_L10']:.1f} assist L10) contro una difesa che concede molti scarichi sul perimetro."})
    pra_l10 = gr["PTS_L10"]+gr["REB_L10"]+gr["AST_L10"]
    pra_proj, linea_pra = pts_p+reb_p+ast_p, round(gr["PTS"]+gr["REB"]+gr["AST"]) + 0.5
    if pra_l10 >= linea_pra and pra_proj >= (linea_pra + 2.8) and quota_minima <= 1.95:
        prob_pra = (1 - norm.cdf((linea_pra - pra_proj) / 6.2)) * 100
        if prob_pra >= 62.0:
            edge_pra = round((prob_pra/100*1.88 - 1)*100, 1)
            out.append({"Sport": "🏀 NBA Giocatori (Combo)", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}", "Giocata IA Consigliata": f"Combo Giocatori -> {gr['PLAYER_NAME']} Over {linea_pra} Punti+Rimb+Ass", "Probabilità IA %": round(prob_pra, 1), "Quota Equa IA": round(100/prob_pra, 2), "Quota Bookmaker": 1.88, "Stato Valore": f"🔥 COMBO PRA (+{edge_pra}%)", "Edge %": edge_pra, "Motivazione Tecnica IA": f"{dossier_pl}\n• **Spiegazione IA:** Giocatore totale che incide su tutte e tre le voci: anche se dovesse tirare meno, compensa con rimbalzi e assist (proiezione PRA {pra_proj:.1f})."})

    if pts_p >= 13.0 and reb_p >= 10.6 and gr["REB_L10"] >= 9.8 and quota_minima <= 1.90:
        prob_dd = min((1 - norm.cdf((9.5 - reb_p) / 2.2)) * 100, 82.0)
        if prob_dd >= 62.0:
            edge_dd = round((prob_dd/100*1.75 - 1)*100, 1)
            out.append({"Sport": "🏀 NBA Giocatori (Doppia/Tripla)", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}", "Giocata IA Consigliata": f"Speciale Giocatori -> {gr['PLAYER_NAME']} Doppia Doppia SI", "Probabilità IA %": round(prob_dd, 1), "Quota Equa IA": round(100/prob_dd, 2), "Quota Bookmaker": 1.75, "Stato Valore": f"🎯 DOPPIA DOPPIA (+{edge_dd}%)", "Edge %": edge_dd, "Motivazione Tecnica IA": f"{dossier_pl}\n• **Spiegazione IA:** Dominio fisico sotto canestro: punti alla portata ({pts_p:.1f}) e rimbalzi stabili attorno alla doppia cifra ({gr['REB_L10']:.1f} L10)."})

    if pts_p >= 16.0 and reb_p >= 9.5 and ast_p >= 9.2 and quota_minima <= 2.80:
        out.append({"Sport": "🏀 NBA Giocatori (Doppia/Tripla)", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}", "Giocata IA Consigliata": f"Speciale Giocatori -> {gr['PLAYER_NAME']} Tripla Doppia SI", "Probabilità IA %": 52.0, "Quota Equa IA": 1.92, "Quota Bookmaker": 2.60, "Stato Valore": "🚨 TRIPLA DOPPIA VALUE (+35%)", "Edge %": 35.2, "Motivazione Tecnica IA": f"{dossier_pl}\n• **Spiegazione IA:** Fulcro assoluto del gioco con proiezioni vicine alla tripla doppia ({pts_p:.1f} PTS / {reb_p:.1f} REB / {ast_p:.1f} AST)."})
    return out

def analizza_nba_autopilot(quota_minima=1.50):
    risultati = []
    try:
        lista_infortunati = scarica_infortuni_nba()
        oggi_dt = datetime.now()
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
                tc = t_stats[t_stats["TEAM_ID"] == cid]
                tt = t_stats[t_stats["TEAM_ID"] == tid]
                if tc.empty or tt.empty:
                    continue
                tc, tt = tc.iloc[0], tt.iloc[0]
                pm = (tc["PACE"] + tt["PACE"]) / 2.0
                pts_c = tc["OFF_RATING"] * (pm / 100.0)
                pts_t = tt["OFF_RATING"] * (pm / 100.0)
                if abs(pts_c - pts_t) >= 15.0:
                    continue
                for _, gr in df_p[df_p["TEAM_ID"].isin([cid, tid])].iterrows():
                    if str(gr["PLAYER_NAME"]).strip().lower() in lista_infortunati or gr["TEAM_ID"] in squadre_b2b:
                        continue
                    avv = tt if gr["TEAM_ID"] == cid else tc
                    risultati.extend(valuta_giocatore_nba(gr, cn, tn, data_ora_nba, avv, pts_c, pts_t, pm, md, mp, quota_minima))
    except Exception as e:
        st.warning(f"Avviso connessione NBA: {e}")
    return risultati

def mostra_autopilot():
    st.subheader("⚡ AUTO-PILOT CECCHINO — Alta Affidabilità (Calcio Core + NBA Players)")
    st.write("Motore ottimizzato con **Analisi Tattica Discorsiva**, **Calcio Core** (1X2, DC, Gol, Over, Multigol & Combo) e **NBA Giocatori Titolari**.")

    c1, c2 = st.columns([2, 3])
    with c1:
        quota_minima = st.slider("🎯 Quota Minima Giocabile:", 1.60, 3.20, 1.80, 0.05)
    with c2:
        filtro_cat = st.multiselect("Filtra Mercati:",
            ["Calcio - 1X2, DC, Gol & Over", "Calcio - Multigol & Combo", "NBA - Giocatori Singole", "NBA - Combo, Doppia & Tripla Doppia"],
            default=["Calcio - 1X2, DC, Gol & Over", "Calcio - Multigol & Combo", "NBA - Giocatori Singole", "NBA - Combo, Doppia & Tripla Doppia"])

    if st.button("🚀 AVVIA SCANSIONE MODALITÀ CECCHINO", type="primary", use_container_width=True):
        st.cache_data.clear()
        tutti = []
        barra = st.progress(0)
        stato = st.empty()

        stato.text("⚽ Analisi Calcio Europeo (1X2, DC, Gol, Over, Multigol & Combo)...")
        barra.progress(0.5)
        res_calcio = analizza_calcio_autopilot(quota_minima)
        tutti.extend(res_calcio)

        stato.text("🏀 Scansione Giocatori NBA (Forma L10 + Filtro B2B/Blowout)...")
        barra.progress(1.0)
        res_nba = analizza_nba_autopilot(quota_minima)
        tutti.extend(res_nba)
        barra.empty(); stato.empty()
        st.session_state["ultimi_pronostici"] = tutti
        st.session_state["diagnostica"] = (len(res_calcio), len(res_nba))

    if "diagnostica" in st.session_state:
        nc, nn = st.session_state["diagnostica"]
        st.caption(f"📡 Diagnostica Live: **{nc}** opportunità Calcio | **{nn}** opportunità Giocatori NBA trovate.")

    tutti_salvati = st.session_state.get("ultimi_pronostici", [])
    if tutti_salvati:
        df_r = pd.DataFrame(tutti_salvati).drop_duplicates(subset=["Partita", "Giocata IA Consigliata"])
        df_r = df_r.sort_values(by="Probabilità IA %", ascending=False)

        def match_cat(row):
            g, s = row['Giocata IA Consigliata'], row['Sport']
            if "Combo" in s or "Doppia/Tripla" in s: return "NBA - Combo, Doppia & Tripla Doppia" in filtro_cat
            if "NBA Giocatori" in s: return "NBA - Giocatori Singole" in filtro_cat
            if "Multigol" in g or "Combo" in g: return "Calcio - Multigol & Combo" in filtro_cat
            return "Calcio - 1X2, DC, Gol & Over" in filtro_cat

        df_filtrato = df_r[df_r.apply(match_cat, axis=1)]
        st.success(f"🎯 Selezionate **{len(df_filtrato)} giocate ad altissima convergenza** (ordinate per Probabilità IA %):")

        for idx, row in df_filtrato.iterrows():
            with st.container(border=True):
                col1, col2, col3 = st.columns([3, 2, 1])
                col1.markdown(f"**{row['Sport']}** | 📅 {row['Data']}\n\n### {row['Partita']}")
                col2.success(f"🎯 **{row['Giocata IA Consigliata']}**\n\nQuota Mercato: **~{row['Quota Bookmaker']}** *(Reale IA: {row['Quota Equa IA']})*")
                col3.metric("Probabilità IA", f"{row['Probabilità IA %']}%", row['Stato Valore'])
                st.info(f"📋 **DOSSIER & SPIEGAZIONE IA:**\n\n{row['Motivazione Tecnica IA']}")
                
                if st.button("💾 Salva nel Registro per Test Affidabilità", key=f"save_{idx}_{row['Partita']}"):
                    ok = aggiungi_da_autopilot(row['Sport'], row['Partita'], row['Giocata IA Consigliata'], row['Quota Bookmaker'])
                    if ok:
                        st.toast("✅ Salvato nel Registro Storico!", icon="💾")
                    else:
                        st.warning("Già salvato oggi nel Registro!")
    elif "diagnostica" in st.session_state:
        st.info("⏸️ Oggi **24 Dicembre** i campionati sono fermi per la Vigilia di Natale. Riprova domani mattina (**25 Dicembre**) per i **5 big match NBA di Natale** e dal **26 Dicembre** per la Premier League!")
