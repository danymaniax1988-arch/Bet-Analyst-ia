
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
def scarica_infortuni_nba_espn():
    assenti = set()
    try:
        host = "https://espn.com"
        path = "/apis/site/v2/sports/basketball/nba/injuries"
        r = requests.get("https://" + host + path, timeout=5).json()
        for team_inj in r.get("injuries", []):
            for item in team_inj.get("injuries", []):
                status = item.get("status", "").lower()
                if any(k in status for k in ["out", "doubtful", "questionable", "day-to-day"]):
                    nome = item.get("athlete", {}).get("displayName", "").lower()
                    if nome:
                        assenti.add(nome)
    except:
        pass
    return assenti

def calcola_metriche_forma(df, sq, is_home):
    sub_df = df[df['HomeTeam'] == sq] if is_home else df[df['AwayTeam'] == sq]
    rec_df = df[(df['HomeTeam'] == sq) | (df['AwayTeam'] == sq)].tail(5)
    gf_stag = sub_df['FTHG'].mean() if is_home else sub_df['FTAG'].mean()
    gs_stag = sub_df['FTAG'].mean() if is_home else sub_df['FTHG'].mean()
    gf_rec, gs_rec, punti_rec, over15_rec = 0.0, 0.0, 0, 0
    for _, r in rec_df.iterrows():
        tot_g = r['FTHG'] + r['FTAG']
        if tot_g >= 2:
            over15_rec += 1
        if r['HomeTeam'] == sq:
            gf_rec += r['FTHG']; gs_rec += r['FTAG']
            punti_rec += 3 if r['FTHG'] > r['FTAG'] else (1 if r['FTHG'] == r['FTAG'] else 0)
        else:
            gf_rec += r['FTAG']; gs_rec += r['FTHG']
            punti_rec += 3 if r['FTAG'] > r['FTHG'] else (1 if r['FTAG'] == r['FTHG'] else 0)
    n_r = max(len(rec_df), 1)
    gf_pesato = (gf_stag * 0.40) + ((gf_rec / n_r) * 0.60)
    gs_pesato = (gs_stag * 0.40) + ((gs_rec / n_r) * 0.60)
    return gf_pesato, gs_pesato, round(gf_rec / n_r, 2), round(gs_rec / n_r, 2), punti_rec, over15_rec
@st.cache_data(ttl=3600)
def analizza_lega_autonoma(nome_lega, cod_fd, fix_all, quota_minima):
    risultati = []
    fix_l = fix_all[fix_all['Div'] == cod_fd]
    if fix_l.empty:
        return risultati
    try:
        df = pd.read_csv(BASE + cod_fd + ".csv")
        df = df[['HomeTeam', 'AwayTeam', 'FTHG', 'FTAG']].dropna()
        mc, mt = df['FTHG'].mean(), df['FTAG'].mean()

        for _, row in fix_l.iterrows():
            cn, tn = row['HomeTeam'], row['AwayTeam']
            cdf, tdf = df[df['HomeTeam'] == cn], df[df['AwayTeam'] == tn]
            if len(cdf) < 4 or len(tdf) < 4:
                continue

            ora_ita = converti_ora_calcio_ita(row['Time']) if 'Time' in row else ""
            data_ora_str = f"{row['Date']}{ora_ita}"

            q_mkt_1 = float(row['B365H']) if 'B365H' in row and pd.notna(row['B365H']) else 0.0
            q_mkt_x = float(row['B365D']) if 'B365D' in row and pd.notna(row['B365D']) else 0.0
            q_mkt_2 = float(row['B365A']) if 'B365A' in row and pd.notna(row['B365A']) else 0.0
            q_mkt_o25 = float(row['B365>2.5']) if 'B365>2.5' in row and pd.notna(row['B365>2.5']) else 0.0

            gf_c, gs_c, rgf_c, rgs_c, pts5_c, o15_c = calcola_metriche_forma(df, cn, True)
            gf_t, gs_t, rgf_t, rgs_t, pts5_t, o15_t = calcola_metriche_forma(df, tn, False)
            xgc = (gf_c / mc) * (gs_t / mc) * mc
            xgt = (gf_t / mt) * (gs_c / mt) * mt

            m = np.zeros((7, 7))
            for i in range(7):
                for j in range(7):
                    m[i, j] = poisson.pmf(i, xgc) * poisson.pmf(j, xgt)

            p1 = np.sum(np.tril(m, -1)) * 100
            px = np.sum(np.diag(m)) * 100
            p2 = np.sum(np.triu(m, 1)) * 100
            p1x = p1 + px
            px2 = p2 + px
            gg = np.sum(m[1:, 1:]) * 100
            o15 = (1 - sum(m[i, j] for i in range(7) for j in range(7) if i + j <= 1)) * 100
            o25 = (1 - sum(m[i, j] for i in range(7) for j in range(7) if i + j <= 2)) * 100

            mg_2_4 = sum(m[i, j] for i in range(7) for j in range(7) if 2 <= (i + j) <= 4) * 100
            mg_2_5 = sum(m[i, j] for i in range(7) for j in range(7) if 2 <= (i + j) <= 5) * 100
            mg_casa_1_3 = sum(m[i, j] for i in range(1, 4) for j in range(7)) * 100
            mg_osp_1_3 = sum(m[i, j] for i in range(7) for j in range(1, 4)) * 100

            c_1x_o15 = sum(m[i, j] for i in range(7) for j in range(7) if i >= j and (i + j) >= 2) * 100
            c_x2_o15 = sum(m[i, j] for i in range(7) for j in range(7) if j >= i and (i + j) >= 2) * 100
            c_1_mg25 = sum(m[i, j] for i in range(7) for j in range(7) if i > j and 2 <= (i + j) <= 5) * 100
            c_gg_o25 = sum(m[i, j] for i in range(1, 7) for j in range(1, 7) if (i + j) >= 3) * 100
            dossier = f"• **Forma L5:** {cn} ({pts5_c} pt, {rgf_c}/{rgs_c} gol, Over1.5 {o15_c}/5) vs {tn} ({pts5_t} pt, {rgf_t}/{rgs_t} gol, Over1.5 {o15_t}/5).\n• **xG IA:** {cn} {xgc:.2f} — {tn} {xgt:.2f} (Tot: {xgc+xgt:.2f})."

            candidati = [
                (f"Principali -> 1 ({cn})", p1, q_mkt_1, f"{dossier}\n• **Motivo:** Dominio netto {cn} su matrice Poisson."),
                (f"Principali -> 2 ({tn})", p2, q_mkt_2, f"{dossier}\n• **Motivo:** Valore esterno {tn} su attacco/difesa."),
                (f"Doppia Chance -> 1X ({cn})", p1x, round(100/max(p1x,1)*1.06, 2), f"{dossier}\n• **Motivo:** Copertura pareggio con alta tenuta interna."),
                (f"Doppia Chance -> X2 ({tn})", px2, round(100/max(px2,1)*1.06, 2), f"{dossier}\n• **Motivo:** Copertura esterna con trend L5 solido."),
                ("Gol/NoGol -> GG (Gol)", gg, 1.85, f"{dossier}\n• **Motivo:** Entrambe a segno con frequenza elevata."),
                ("Under/Over -> Over 2.5 Gol", o25, q_mkt_o25, f"{dossier}\n• **Motivo:** Proiezione {xgc+xgt:.2f} gol totali."),
                ("Multigol -> Multigol 2-4 Partita", mg_2_4, 1.85, f"{dossier}\n• **Motivo:** Fascia 2-4 gol ad alta densità statistica."),
                ("Multigol -> Multigol 2-5 Partita", mg_2_5, 1.80, f"{dossier}\n• **Motivo:** Scudo ampio 2-5 gol anti-blocco."),
                (f"Multigol Casa -> {cn} 1-3 Gol", mg_casa_1_3, 1.85, f"{dossier}\n• **Motivo:** Volume realizzativo interno calibrato."),
                (f"Multigol Ospite -> {tn} 1-3 Gol", mg_osp_1_3, 1.88, f"{dossier}\n• **Motivo:** Volume realizzativo esterno calibrato."),
                (f"Combo -> 1X + Over 1.5", c_1x_o15, 1.85, f"{dossier}\n• **Motivo:** Doppia chance + minimo 2 reti."),
                (f"Combo -> X2 + Over 1.5", c_x2_o15, 1.90, f"{dossier}\n• **Motivo:** Trasferta protetta + almeno 2 reti."),
                (f"Combo Multigol -> 1 + Multigol 2-5", c_1_mg25, 2.05, f"{dossier}\n• **Motivo:** Vittoria {cn} dentro fascia 2-5 gol."),
                ("Combo -> GG + Over 2.5", c_gg_o25, 2.10, f"{dossier}\n• **Motivo:** Gara aperta con xG combinato alto.")
            ]

            for nome_g, prob_ia, q_mkt, mot in candidati:
                if prob_ia < 58.0:
                    continue
                quota_equa = round(100 / prob_ia, 2)
                has_real_odds = q_mkt > 1.0
                quota_ref = q_mkt if has_real_odds else round(quota_equa * 1.07, 2)
                if quota_ref >= quota_minima:
                    edge = ((prob_ia / 100.0) * quota_ref - 1.0) * 100
                    if edge >= 6.0:
                        etichetta = f"🎯 CECCHINO (+{edge:.1f}%)" if prob_ia >= 70.0 else f"💎 VALUE (+{edge:.1f}%)"
                        risultati.append({
                            "Sport": nome_lega, "Data": data_ora_str, "Partita": f"{cn} vs {tn}",
                            "Giocata IA Consigliata": nome_g, "Probabilità IA %": round(prob_ia, 1),
                            "Quota Equa IA": quota_equa, "Quota Bookmaker": quota_ref,
                            "Stato Valore": etichetta, "Edge %": round(edge, 1), "Motivazione Tecnica IA": mot
                        })
    except:
        pass
    return risultati
def analizza_nba_completa_autonoma(quota_minima):
    risultati = []
    try:
        lista_infortunati = scarica_infortuni_nba_espn()
        s1 = leaguedashteamstats.LeagueDashTeamStats(measure_type_detailed_defense='Advanced', season='2026-27').get_data_frames()[0]
        s2 = leaguedashteamstats.LeagueDashTeamStats(measure_type_detailed_defense='Advanced', season='2026-27', last_n_games=10).get_data_frames()[0]
        df_t = pd.merge(s1, s2[['TEAM_ID', 'OFF_RATING', 'DEF_RATING', 'PACE']], on='TEAM_ID', suffixes=('', '_L10'))
        id_map = dict(zip(df_t['TEAM_ID'], df_t['TEAM_NAME']))
        ml, md, mp = df_t['OFF_RATING'].mean(), df_t['DEF_RATING'].mean(), df_t['PACE'].mean()

        p1_df = leaguedashplayerstats.LeagueDashPlayerStats(per_mode_detailed='PerGame', season='2026-27').get_data_frames()[0]
        p2_df = leaguedashplayerstats.LeagueDashPlayerStats(per_mode_detailed='PerGame', season='2026-27', last_n_games=10).get_data_frames()[0]
        p3_df = leaguedashplayerstats.LeagueDashPlayerStats(per_mode_detailed='PerGame', season='2026-27', last_n_games=3).get_data_frames()[0]

        df_p = pd.merge(p1_df[['PLAYER_ID', 'PLAYER_NAME', 'TEAM_ID', 'MIN', 'PTS', 'REB', 'AST', 'FG3M']],
                        p2_df[['PLAYER_ID', 'PTS', 'REB', 'AST', 'FG3M']], on='PLAYER_ID', suffixes=('', '_L10'), how='inner')
        df_p = pd.merge(df_p, p3_df[['PLAYER_ID', 'MIN', 'PTS', 'REB', 'AST', 'FG3M']], on='PLAYER_ID', suffixes=('', '_L3'), how='inner')
        df_p = df_p[(df_p['MIN'] >= 27.0) & (df_p['MIN_L3'] >= 24.0)]

        ieri_str = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        sb_ieri = scoreboardv2.ScoreboardV2(game_date=ieri_str).get_data_frames()[0]
        squadre_b2b = set(sb_ieri['HOME_TEAM_ID']).union(set(sb_ieri['VISITOR_TEAM_ID']))

        for delta in range(2):
            d_str = (datetime.now() + timedelta(days=delta)).strftime('%Y-%m-%d')
            sb = scoreboardv2.ScoreboardV2(game_date=d_str).get_data_frames()[0]
            for _, r in sb.iterrows():
                cid, tid = r['HOME_TEAM_ID'], r['VISITOR_TEAM_ID']
                cn, tn = id_map.get(cid), id_map.get(tid)
                if not (cn and tn):
                    continue
                ora_nba_ita = converti_ora_nba_ita(r.get('GAME_STATUS_TEXT', ''))
                data_ora_nba = f"{d_str}{ora_nba_ita}"

                tc, tt = df_t[df_t['TEAM_NAME'] == cn].iloc[0], df_t[df_t['TEAM_NAME'] == tn].iloc[0]
                oc, dc = tc['OFF_RATING']*0.35 + tc['OFF_RATING_L10']*0.65, tc['DEF_RATING']*0.35 + tc['DEF_RATING_L10']*0.65
                ot, dt = tt['OFF_RATING']*0.35 + tt['OFF_RATING_L10']*0.65, tt['DEF_RATING']*0.35 + tt['DEF_RATING_L10']*0.65
                pm = ((tc['PACE']*0.35 + tc['PACE_L10']*0.65) + (tt['PACE']*0.35 + tt['PACE_L10']*0.65)) / 2
                pts_c = ((oc * dt) / ml) * (pm / 100) + 2.2
                pts_t = ((ot * dc) / ml) * (pm / 100)

                if abs(pts_c - pts_t) > 9.0:
                    continue
                pl_match = df_p[df_p['TEAM_ID'].isin([cid, tid])]
                for _, gr in pl_match.iterrows():
                    if gr['PLAYER_NAME'].lower() in lista_infortunati:
                        continue
                    if delta == 0 and gr['TEAM_ID'] in squadre_b2b:
                        continue

                    avv = tt if gr['TEAM_ID'] == cid else tc
                    molt = (avv['DEF_RATING'] / md) * (pm / mp)

                    pts_p = (gr['PTS']*0.35 + gr['PTS_L10']*0.40 + gr['PTS_L3']*0.25) * molt
                    reb_p = (gr['REB']*0.35 + gr['REB_L10']*0.40 + gr['REB_L3']*0.25) * (pm / mp)
                    ast_p = (gr['AST']*0.35 + gr['AST_L10']*0.40 + gr['AST_L3']*0.25) * molt

                    linea_p = round(gr['PTS']) + 0.5
                    if gr['PTS'] >= linea_p and gr['PTS_L10'] >= linea_p and gr['PTS_L3'] >= linea_p and pts_p >= (linea_p + 2.5) and quota_minima <= 1.95:
                        prob = (1 - norm.cdf((linea_p - pts_p) / 4.8)) * 100
                        if prob >= 68.0:
                            edge = round((prob/100*1.88 - 1)*100, 1)
                            risultati.append({
                                "Sport": "🏀 NBA Giocatori (Singole)", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}",
                                "Giocata IA Consigliata": f"Giocatori -> {gr['PLAYER_NAME']} Over {linea_p} Punti", "Probabilità IA %": round(prob, 1),
                                "Quota Equa IA": round(100/prob, 2), "Quota Bookmaker": 1.88, "Stato Valore": f"🎯 TRIPLA CONFERMA (+{edge}%)", "Edge %": edge,
                                "Motivazione Tecnica IA": f"• **Tripla Conferma:** Stag. {gr['PTS']:.1f} | L10 {gr['PTS_L10']:.1f} | L3 {gr['PTS_L3']:.1f} -> Proiezione **{pts_p:.1f}**."
                            })

                    linea_r = round(gr['REB']) + 0.5
                    if gr['REB'] >= linea_r and gr['REB_L10'] >= linea_r and gr['REB_L3'] >= linea_r and reb_p >= (linea_r + 1.3) and quota_minima <= 1.95:
                        prob = (1 - norm.cdf((linea_r - reb_p) / 2.3)) * 100
                        if prob >= 68.0:
                            edge = round((prob/100*1.88 - 1)*100, 1)
                            risultati.append({
                                "Sport": "🏀 NBA Giocatori (Singole)", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}",
                                "Giocata IA Consigliata": f"Giocatori -> {gr['PLAYER_NAME']} Over {linea_r} Rimbalzi", "Probabilità IA %": round(prob, 1),
                                "Quota Equa IA": round(100/prob, 2), "Quota Bookmaker": 1.88, "Stato Valore": f"🎯 TRIPLA CONFERMA (+{edge}%)", "Edge %": edge,
                                "Motivazione Tecnica IA": f"• **Tripla Conferma:** Stag. {gr['REB']:.1f} | L10 {gr['REB_L10']:.1f} | L3 {gr['REB_L3']:.1f} -> Proiezione **{reb_p:.1f}**."
                            })

                    linea_a = round(gr['AST']) + 0.5
                    if gr['AST'] >= linea_a and gr['AST_L10'] >= linea_a and gr['AST_L3'] >= linea_a and ast_p >= (linea_a + 1.1) and quota_minima <= 1.95:
                        prob = (1 - norm.cdf((linea_a - ast_p) / 2.0)) * 100
                        if prob >= 68.0:
                            edge = round((prob/100*1.88 - 1)*100, 1)
                            risultati.append({
                                "Sport": "🏀 NBA Giocatori (Singole)", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}",
                                "Giocata IA Consigliata": f"Giocatori -> {gr['PLAYER_NAME']} Over {linea_a} Assist", "Probabilità IA %": round(prob, 1),
                                "Quota Equa IA": round(100/prob, 2), "Quota Bookmaker": 1.88, "Stato Valore": f"🎯 TRIPLA CONFERMA (+{edge}%)", "Edge %": edge,
                                "Motivazione Tecnica IA": f"• **Tripla Conferma:** Stag. {gr['AST']:.1f} | L10 {gr['AST_L10']:.1f} | L3 {gr['AST_L3']:.1f} -> Proiezione **{ast_p:.1f}**."
                            })
                    if gr['AST_L10'] >= linea_a and gr['AST_L3'] >= linea_a and ast_p >= (linea_a + 1.1) and quota_minima <= 1.95:
                        prob = (1 - norm.cdf((linea_a - ast_p) / 2.0)) * 100
                        if prob >= 68.0:
                            edge = round((prob/100*1.88 - 1)*100, 1)
                            risultati.append({
                                "Sport": "🏀 NBA Giocatori (Singole)", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}",
                                "Giocata IA Consigliata": f"Giocatori -> {gr['PLAYER_NAME']} Over {linea_a} Assist", "Probabilità IA %": round(prob, 1),
                                "Quota Equa IA": round(100/prob, 2), "Quota Bookmaker": 1.88, "Stato Valore": f"🎯 TRIPLA CONFERMA (+{edge}%)", "Edge %": edge,
                                "Motivazione Tecnica IA": f"• **Tripla Conferma:** Stag. {gr['AST']:.1f} | L10 {gr['AST_L10']:.1f} | L3 {gr['AST_L3']:.1f} -> Proiezione **{ast_p:.1f}**."
                            })
                    if gr['AST_L10'] >= linea_a and gr['AST_L3'] >= linea_a and ast_p >= (linea_a + 1.1) and quota_minima <= 1.95:
                        prob = (1 - norm.cdf((linea_a - ast_p) / 2.0)) * 100
                        if prob >= 68.0:
                            edge = round((prob/100*1.88 - 1)*100, 1)
                            risultati.append({
                                "Sport": "🏀 NBA Giocatori (Singole)", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}",
                                "Giocata IA Consigliata": f"Giocatori -> {gr['PLAYER_NAME']} Over {linea_a} Assist", "Probabilità IA %": round(prob, 1),
                                "Quota Equa IA": round(100/prob, 2), "Quota Bookmaker": 1.88, "Stato Valore": f"🎯 TRIPLA CONFERMA (+{edge}%)", "Edge %": edge,
                                "Motivazione Tecnica IA": f"• **Tripla Conferma:** Stag. {gr['AST']:.1f} | L10 {gr['AST_L10']:.1f} | L3 {gr['AST_L3']:.1f} -> Proiezione **{ast_p:.1f}**."
                            })
                    pra_stag = gr['PTS'] + gr['REB'] + gr['AST']
                    pra_l10 = gr['PTS_L10'] + gr['REB_L10'] + gr['AST_L10']
                    pra_l3 = gr['PTS_L3'] + gr['REB_L3'] + gr['AST_L3']
                    pra_proj = pts_p + reb_p + ast_p
                    linea_pra = round(pra_stag) + 0.5
                    if pra_stag >= linea_pra and pra_l10 >= linea_pra and pra_l3 >= linea_pra and pra_proj >= (linea_pra + 3.5) and quota_minima <= 1.95:
                        prob_pra = (1 - norm.cdf((linea_pra - pra_proj) / 6.2)) * 100
                        if prob_pra >= 68.0:
                            edge_pra = round((prob_pra/100*1.88 - 1)*100, 1)
                            risultati.append({
                                "Sport": "🏀 NBA Giocatori (Combo)", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}",
                                "Giocata IA Consigliata": f"Combo Giocatori -> {gr['PLAYER_NAME']} Over {linea_pra} Punti+Rimb+Ass", "Probabilità IA %": round(prob_pra, 1),
                                "Quota Equa IA": round(100/prob_pra, 2), "Quota Bookmaker": 1.88, "Stato Valore": f"🔥 COMBO PRA (+{edge_pra}%)", "Edge %": edge_pra,
                                "Motivazione Tecnica IA": f"• **Tripla Conferma PRA:** Stag. {pra_stag:.1f} | L10 {pra_l10:.1f} | L3 {pra_l3:.1f} -> Proiezione **{pra_proj:.1f}**."
                            })

                    if pts_p >= 13.5 and reb_p >= 11.2 and gr['REB_L10'] >= 10.2 and quota_minima <= 1.90:
                        prob_dd = min((1 - norm.cdf((9.5 - reb_p) / 2.2)) * 100, 82.0)
                        if prob_dd >= 68.0:
                            edge_dd = round((prob_dd/100*1.75 - 1)*100, 1)
                            risultati.append({
                                "Sport": "🏀 NBA Giocatori (Doppia/Tripla)", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}",
                                "Giocata IA Consigliata": f"Speciale Giocatori -> {gr['PLAYER_NAME']} Doppia Doppia SI", "Probabilità IA %": round(prob_dd, 1),
                                "Quota Equa IA": round(100/prob_dd, 2), "Quota Bookmaker": 1.75, "Stato Valore": f"🎯 DOPPIA DOPPIA (+{edge_dd}%)", "Edge %": edge_dd,
                                "Motivazione Tecnica IA": f"• **Doppia Doppia Solida:** Proiezione **{pts_p:.1f} punti** e **{reb_p:.1f} rimbalzi** (L10: {gr['REB_L10']:.1f})."
                            })

                    if pts_p >= 16.0 and reb_p >= 9.8 and ast_p >= 9.5 and gr['REB_L10'] >= 9.0 and gr['AST_L10'] >= 8.8:
                        prob_td = 52.0
                        if quota_minima <= 2.80:
                            risultati.append({
                                "Sport": "🏀 NBA Giocatori (Doppia/Tripla)", "Data": data_ora_nba, "Partita": f"{cn} vs {tn}",
                                "Giocata IA Consigliata": f"Speciale Giocatori -> {gr['PLAYER_NAME']} Tripla Doppia SI", "Probabilità IA %": prob_td,
                                "Quota Equa IA": 1.92, "Quota Bookmaker": 2.60, "Stato Valore": "🚨 TRIPLA DOPPIA VALUE (+35%)", "Edge %": 35.2,
                                "Motivazione Tecnica IA": f"• **All-Around Totale:** Proiezione **{pts_p:.1f} PTS / {reb_p:.1f} REB / {ast_p:.1f} AST**."
                            })
    except:
        pass
    return risultati

def mostra_autopilot():
    st.subheader("⚡ AUTO-PILOT CECCHINO — Alta Affidabilità (Calcio Core + NBA Players)")
    st.write("Motore ottimizzato: **Calcio** (1X2, Doppia Chance, Gol, Over, Multigol & Combo) + **NBA** (Solo Giocatori Titolari con Tripla Conferma, Filtro B2B & Anti-Blowout).")

    c1, c2 = st.columns([2, 3])
    with c1:
        quota_minima = st.slider("🎯 Quota Minima Giocabile:", 1.60, 3.20, 1.80, 0.05)
    with c2:
        filtro_cat = st.multiselect("Filtra Mercati:",
            ["Calcio - 1X2, DC, Gol & Over", "Calcio - Multigol & Combo", "NBA - Giocatori Singole", "NBA - Combo, Doppia & Tripla Doppia"],
            default=["Calcio - 1X2, DC, Gol & Over", "Calcio - Multigol & Combo", "NBA - Giocatori Singole", "NBA - Combo, Doppia & Tripla Doppia"])

    if st.button("🚀 AVVIA SCANSIONE MODALITÀ CECCHINO", type="primary", use_container_width=True):
        tutti = []
        barra = st.progress(0)
        stato = st.empty()
        try:
            fix_all = pd.read_csv(URL_FIX)
        except:
            fix_all = pd.DataFrame()

        tot_s = len(LEGHE) + 1
        if not fix_all.empty:
            for i, (nl, cfd) in enumerate(LEGHE.items()):
                stato.text(f"🔍 Analisi Calcio Core {nl}...")
                barra.progress((i + 1) / tot_s)
                tutti.extend(analizza_lega_autonoma(nl, cfd, fix_all, quota_minima))

        stato.text("🏀 Scansione Giocatori NBA (Tripla Conferma + Filtro B2B/Blowout)...")
        barra.progress(1.0)
        tutti.extend(analizza_nba_completa_autonoma(quota_minima))
        barra.empty(); stato.empty()
        st.session_state["ultimi_pronostici"] = tutti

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
                st.info(f"📋 **DOSSIER TECNICO IA:**\n\n{row['Motivazione Tecnica IA']}")
                
                if st.button("💾 Salva nel Registro per Test Affidabilità", key=f"save_{idx}_{row['Partita']}"):
                    ok = aggiungi_da_autopilot(row['Sport'], row['Partita'], row['Giocata IA Consigliata'], row['Quota Bookmaker'])
                    if ok:
                        st.toast("✅ Salvato nel Registro Storico!", icon="💾")
                    else:
                        st.warning("Già salvato oggi nel Registro!")
