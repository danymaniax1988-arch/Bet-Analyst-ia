import streamlit as st
import pandas as pd
import numpy as np
import requests
from io import StringIO
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from scipy.stats import poisson
from sklearn.ensemble import GradientBoostingClassifier
from ia_analista import (
    carica_chiave_odds,
    scarica_quote_reali_sport,
)

FD_H1 = "https://" + "www."
FD_H2 = "football-data.co.uk"
BASE_FD = FD_H1 + FD_H2 + "/mmz4281/2627/"

ESPN_H1 = "https://" + "site.api."
ESPN_H2 = "espn.com"
ESPN_PATH = "/apis/site/v2/sports/soccer/"

ODDS_H1 = "https://" + "api."
ODDS_H2 = "the-odds-api.com"
ODDS_PATH = "/v4/sports/"

HEADERS_HTTP = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}

CAMPIONATI_CONFIG = {
    "🇮🇹 Serie A": {"espn": "ita.1", "fd": "I1"},
    "🇮🇹 Serie B": {"espn": "ita.2", "fd": "I2"},
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League": {"espn": "eng.1", "fd": "E0"},
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Championship": {"espn": "eng.2", "fd": "E1"},
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 League One": {"espn": "eng.3", "fd": "E2"},
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 League Two": {"espn": "eng.4", "fd": "E3"},
    "🏴󠁧󠁢󠁳󠁣󠁴󠁿 Scottish Premiership": {"espn": "sco.1", "fd": "SC0"},
    "🇪🇸 La Liga": {"espn": "esp.1", "fd": "SP1"},
    "🇪🇸 La Liga 2": {"espn": "esp.2", "fd": "SP2"},
    "🇩🇪 Bundesliga": {"espn": "ger.1", "fd": "D1"},
    "🇩🇪 2. Bundesliga": {"espn": "ger.2", "fd": "D2"},
    "🇫🇷 Ligue 1": {"espn": "fra.1", "fd": "F1"},
    "🇫🇷 Ligue 2": {"espn": "fra.2", "fd": "F2"},
    "🇳🇱 Eredivisie": {"espn": "ned.1", "fd": "N1"},
    "🇵🇹 Liga Portugal": {"espn": "por.1", "fd": "P1"},
    "🇧🇪 Pro League": {"espn": "bel.1", "fd": "B1"},
    "🇹🇷 Super Lig": {"espn": "tur.1", "fd": "T1"},
    "🇬🇷 Super League Grecia": {"espn": "gre.1", "fd": "G1"},
    "🇨🇭 Super League Svizzera": {"espn": "sui.1", "fd": ""},
    "🇦🇹 Bundesliga Austria": {"espn": "aut.1", "fd": ""},
    "🇩🇰 Superliga Danimarca": {"espn": "den.1", "fd": ""},
    "🇵🇱 Ekstraklasa Polonia": {"espn": "pol.1", "fd": ""},
    "🇧🇷 Brasileirão Serie A": {"espn": "bra.1", "fd": ""},
    "🇦🇷 Liga Profesional Argentina": {"espn": "arg.1", "fd": ""},
    "🇪🇺 Champions League": {"espn": "uefa.champions", "fd": ""},
    "🇪🇺 Europa League": {"espn": "uefa.europa", "fd": ""},
    "🇪🇺 Conference League": {"espn": "uefa.europa.conf", "fd": ""},
}
ODDS_SPORT_MAP = {
    "🇮🇹 Serie A": "soccer_italy_serie_a",
    "🇮🇹 Serie B": "soccer_italy_serie_b",
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League": "soccer_epl",
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Championship": "soccer_efl_champ",
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 League One": "soccer_england_league1",
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 League Two": "soccer_england_league2",
    "🏴󠁧󠁢󠁳󠁣󠁴󠁿 Scottish Premiership": "soccer_spl",
    "🇪🇸 La Liga": "soccer_spain_la_liga",
    "🇪🇸 La Liga 2": "soccer_spain_segunda_division",
    "🇩🇪 Bundesliga": "soccer_germany_bundesliga",
    "🇩🇪 2. Bundesliga": "soccer_germany_bundesliga2",
    "🇫🇷 Ligue 1": "soccer_france_ligue_one",
    "🇫🇷 Ligue 2": "soccer_france_ligue_two",
    "🇳🇱 Eredivisie": "soccer_netherlands_eredivisie",
    "🇵🇹 Liga Portugal": "soccer_portugal_primeira_liga",
    "🇧🇪 Pro League": "soccer_belgium_first_div",
    "🇹🇷 Super Lig": "soccer_turkey_super_league",
    "🇬🇷 Super League Grecia": "soccer_greece_super_league",
    "🇨🇭 Super League Svizzera": "soccer_switzerland_superleague",
    "🇦🇹 Bundesliga Austria": "soccer_austria_bundesliga",
    "🇩🇰 Superliga Danimarca": "soccer_denmark_superliga",
    "🇵🇱 Ekstraklasa Polonia": "soccer_poland_ekstraklasa",
    "🇧🇷 Brasileirão Serie A": "soccer_brazil_campeonato",
    "🇦🇷 Liga Profesional Argentina": "soccer_argentina_primera_division",
    "🇪🇺 Champions League": "soccer_uefa_champs_league",
    "🇪🇺 Europa League": "soccer_uefa_europa_league",
    "🇪🇺 Conference League": "soccer_uefa_europa_conference_league",
}

ALIAS_SQUADRE = {
    "internazionale": "Inter", "inter milan": "Inter", "ac milan": "Milan", "as roma": "Roma",
    "ssc napoli": "Napoli", "hellas verona": "Verona", "manchester united": "Man United",
    "manchester city": "Man City", "tottenham hotspur": "Tottenham", "newcastle united": "Newcastle",
    "west ham united": "West Ham", "wolverhampton wanderers": "Wolves", "nottingham forest": "Nott'm Forest",
    "brighton & hove albion": "Brighton", "leicester city": "Leicester", "ipswich town": "Ipswich",
    "atletico madrid": "Ath Madrid", "athletic club": "Ath Bilbao", "real betis": "Betis",
    "real sociedad": "Sociedad", "celta vigo": "Celta", "rayo vallecano": "Vallecano",
    "bayern munich": "Bayern Munich", "borussia dortmund": "Dortmund", "bayer leverkusen": "Leverkusen",
    "rb leipzig": "RB Leipzig", "eintracht frankfurt": "Ein Frankfurt", "paris saint-germain": "Paris SG",
    "olympique lyonnais": "Lyon", "olympique marseille": "Marseille", "as monaco": "Monaco",
    "sporting cp": "Sp Lisbon", "fc porto": "Porto", "sl benfica": "Benfica", "celtic": "Celtic", "rangers": "Rangers"
}

def normalizza_nome_fd(nome_espn, lista_fd):
    low = nome_espn.strip().lower()
    if low in ALIAS_SQUADRE and ALIAS_SQUADRE[low] in lista_fd:
        return ALIAS_SQUADRE[low]
    for cand in lista_fd:
        if cand.lower() == low or cand.lower() in low or low in cand.lower():
            return cand
    return nome_espn

@st.cache_data(ttl=1800)
def scarica_storico_fd(codice_fd):
    if not codice_fd:
        return pd.DataFrame()
    try:
        r = requests.get(BASE_FD + codice_fd + ".csv", headers=HEADERS_HTTP, timeout=8)
        if r.status_code != 200:
            r = requests.get(BASE_FD.replace("2627", "2526") + codice_fd + ".csv", headers=HEADERS_HTTP, timeout=8)
        if r.status_code == 200:
            return pd.read_csv(StringIO(r.text))
    except Exception:
        pass
    return pd.DataFrame()
def _calcola_elo_lega(df):
    elo = {}
    if df.empty or "HomeTeam" not in df.columns:
        return elo
    for _, r in df.iterrows():
        if pd.isna(r.get("FTHG")) or pd.isna(r.get("FTAG")):
            continue
        h, a = r["HomeTeam"], r["AwayTeam"]
        hg, ag = float(r["FTHG"]), float(r["FTAG"])
        rh = elo.get(h, 1500.0)
        ra = elo.get(a, 1500.0)
        exp_h = 1.0 / (1.0 + 10.0 ** ((ra - (rh + 65.0)) / 400.0))
        res_h = 1.0 if hg > ag else (0.5 if hg == ag else 0.0)
        diff_g = abs(hg - ag)
        mult = 1.0 if diff_g <= 1 else (1.5 if diff_g == 2 else (1.75 + (diff_g - 3) * 0.125))
        delta = 24.0 * mult * (res_h - exp_h)
        elo[h] = round(rh + delta, 1)
        elo[a] = round(ra - delta, 1)
    return elo

def _stats_avanzate_fd(df, squadra):
    sub = df[(df["HomeTeam"] == squadra) | (df["AwayTeam"] == squadra)].tail(12)
    if len(sub) < 3:
        return None

    gf_tot, gs_tot, pts = [], [], []
    gf_casa, gs_casa, gf_trasf, gs_trasf = [], [], [], []
    sot_fatti, sot_subiti = [], []
    o25_count, gg_count, ht_o05_count = 0, 0, 0

    for _, r in sub.iterrows():
        if pd.isna(r.get("FTHG")) or pd.isna(r.get("FTAG")):
            continue
        h, a = float(r["FTHG"]), float(r["FTAG"])
        if (h + a) >= 3:
            o25_count += 1
        if h >= 1 and a >= 1:
            gg_count += 1

        if pd.notna(r.get("HTHG")) and pd.notna(r.get("HTAG")):
            if (float(r["HTHG"]) + float(r["HTAG"])) >= 1:
                ht_o05_count += 1
        elif (h + a) >= 2:
            ht_o05_count += 1

        hst = float(r["HST"]) if pd.notna(r.get("HST")) else (h * 2.8 + 1.8)
        ast = float(r["AST"]) if pd.notna(r.get("AST")) else (a * 2.8 + 1.5)

        if r["HomeTeam"] == squadra:
            gf_tot.append(h)
            gs_tot.append(a)
            gf_casa.append(h)
            gs_casa.append(a)
            sot_fatti.append(hst)
            sot_subiti.append(ast)
            pts.append(3 if h > a else (1 if h == a else 0))
        else:
            gf_tot.append(a)
            gs_tot.append(h)
            gf_trasf.append(a)
            gs_trasf.append(h)
            sot_fatti.append(ast)
            sot_subiti.append(hst)
            pts.append(3 if a > h else (1 if a == h else 0))

    n = len(gf_tot)
    if n < 3:
        return None

    return {
        "gf_m": float(np.mean(gf_tot)),
        "gs_m": float(np.mean(gs_tot)),
        "gf_casa_m": float(np.mean(gf_casa)) if gf_casa else float(np.mean(gf_tot)),
        "gs_casa_m": float(np.mean(gs_casa)) if gs_casa else float(np.mean(gs_tot)),
        "gf_trasf_m": float(np.mean(gf_trasf)) if gf_trasf else float(np.mean(gf_tot)),
        "gs_trasf_m": float(np.mean(gs_trasf)) if gs_trasf else float(np.mean(gs_tot)),
        "sot_f": round(float(np.mean(sot_fatti)), 1),
        "sot_s": round(float(np.mean(sot_subiti)), 1),
        "pts5": int(sum(pts[-5:])),
        "rgf5": round(float(np.mean(gf_tot[-5:])), 2),
        "rgs5": round(float(np.mean(gs_tot[-5:])), 2),
        "o25_pct": round((o25_count / n) * 100, 1),
        "gg_pct": round((gg_count / n) * 100, 1),
        "ht_o05_pct": round((ht_o05_count / n) * 100, 1),
    }

def _addestra_modelli_gb_lega(df):
    if df.empty or "FTHG" not in df.columns or len(df) < 45:
        return None
    df_clean = df.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"]).reset_index(drop=True)
    if len(df_clean) < 45:
        return None

    elo_temp = {}
    storico_sq = {}
    X, y_1x2, y_o25, y_gg = [], [], [], []

    for idx, r in df_clean.iterrows():
        h, a = r["HomeTeam"], r["AwayTeam"]
        hg, ag = float(r["FTHG"]), float(r["FTAG"])
        hst = float(r["HST"]) if pd.notna(r.get("HST")) else (hg * 2.8 + 1.8)
        ast = float(r["AST"]) if pd.notna(r.get("AST")) else (ag * 2.8 + 1.5)

        rh = elo_temp.get(h, 1500.0)
        ra = elo_temp.get(a, 1500.0)
        sh = storico_sq.get(h, [])
        sa = storico_sq.get(a, [])

        if len(sh) >= 4 and len(sa) >= 4:
            sh5 = sh[-5:]
            sa5 = sa[-5:]
            feat = [
                rh - ra,
                np.mean([x[0] for x in sh5]),
                np.mean([x[1] for x in sh5]),
                np.mean([x[0] for x in sa5]),
                np.mean([x[1] for x in sa5]),
                np.mean([x[2] for x in sh5]),
                np.mean([x[2] for x in sa5]),
                sum([x[3] for x in sh5]) - sum([x[3] for x in sa5]),
            ]
            X.append(feat)
            y_1x2.append(0 if hg > ag else (1 if hg == ag else 2))
            y_o25.append(1 if (hg + ag) >= 3 else 0)
            y_gg.append(1 if (hg >= 1 and ag >= 1) else 0)

        exp_h = 1.0 / (1.0 + 10.0 ** ((ra - (rh + 65.0)) / 400.0))
        res_h = 1.0 if hg > ag else (0.5 if hg == ag else 0.0)
        delta = 24.0 * (res_h - exp_h)
        elo_temp[h] = rh + delta
        elo_temp[a] = ra - delta

        sh.append((hg, ag, hst, 3 if hg > ag else (1 if hg == ag else 0)))
        sa.append((ag, hg, ast, 3 if ag > hg else (1 if ag == hg else 0)))
        storico_sq[h] = sh
        storico_sq[a] = sa

    if len(X) < 30 or len(set(y_1x2)) < 3 or len(set(y_o25)) < 2 or len(set(y_gg)) < 2:
        return None

    X_arr = np.array(X)
    gb_1x2 = GradientBoostingClassifier(n_estimators=45, max_depth=2, learning_rate=0.08, random_state=42)
    gb_o25 = GradientBoostingClassifier(n_estimators=45, max_depth=2, learning_rate=0.08, random_state=42)
    gb_gg = GradientBoostingClassifier(n_estimators=45, max_depth=2, learning_rate=0.08, random_state=42)

    gb_1x2.fit(X_arr, y_1x2)
    gb_o25.fit(X_arr, y_o25)
    gb_gg.fit(X_arr, y_gg)
    return {"1x2": gb_1x2, "o25": gb_o25, "gg": gb_gg}

def _matrice_dixon_coles(xgc, xgt, rho=-0.11):
    pmf_c = poisson.pmf(range(7), xgc)
    pmf_t = poisson.pmf(range(7), xgt)
    mat = np.outer(pmf_c, pmf_t)
    mat[0, 0] *= max(0.2, 1.0 - (xgc * xgt * rho))
    mat[1, 0] *= max(0.2, 1.0 + (xgt * rho))
    mat[0, 1] *= max(0.2, 1.0 + (xgc * rho))
    mat[1, 1] *= max(0.2, 1.0 - rho)
    mat /= np.sum(mat)
    return mat
def _costruisci_commento_analista(casa, ospite, giocata, p1, px, p2, o25, gg, prob_ht05, cluster_txt, xgc, xgt, pts5_c, pts5_o, elo_c, elo_o, sc, so):
    frasi = []

    if pts5_c >= 11 and pts5_o <= 5:
        frasi.append(f"**{casa}** arriva a questo appuntamento in un momento di forma strepitoso ({pts5_c} punti nelle ultime 5 giornate), mentre **{ospite}** attraversa una fase complicata ({pts5_o} punti nello stesso arco di gare).")
    elif pts5_o >= 11 and pts5_c <= 5:
        frasi.append(f"**{ospite}** sta volando nelle ultime settimane ({pts5_o} punti in 5 gare) e affronta un **{casa}** in evidente difficoltà di risultati ({pts5_c} punti).")
    elif abs(elo_c - elo_o) >= 110:
        fav = casa if elo_c > elo_o else ospite
        sfv = ospite if elo_c > elo_o else casa
        frasi.append(f"Il divario tecnico sulla carta pende nettamente dalla parte di **{fav}**, che dispone di una rosa più attrezzata e continua rispetto a **{sfv}**.")
    else:
        frasi.append(f"Si affrontano due squadre dai valori molto vicini: **{casa}** (reduce da {pts5_c} punti nelle ultime 5) e **{ospite}** ({pts5_o} punti), in una gara che si preannuncia combattuta.")

    tot_xg = xgc + xgt
    if sc and so:
        if tot_xg >= 2.75 or o25 >= 58.0:
            frasi.append(f"Entrambe le formazioni giocano a viso aperto e concedono spazi: **{casa}** segna con regolarità in casa ({sc['gf_casa_m']:.1f} gol a partita) e **{ospite}** in trasferta mantiene un atteggiamento propositivo ({so['gf_trasf_m']:.1f} gol fatti, {so['gs_trasf_m']:.1f} subiti).")
        elif tot_xg <= 2.10:
            frasi.append(f"Le due difese sono molto organizzate e tendono a chiudere gli spazi: la proiezione gol complessiva è contenuta (circa {tot_xg:.1f} reti attese), segnale di un match bloccato e tattico.")
        else:
            frasi.append(f"Sul piano tattico **{casa}** produce una buona mole di gioco davanti al proprio pubblico (media di {sc['sot_f']:.1f} tiri in porta a gara), mentre **{ospite}** risponde con {so['sot_f']:.1f} conclusioni nello specchio.")
    else:
        if tot_xg >= 2.70:
            frasi.append("I ritmi offensivi delle due squadre lasciano presagire una partita vivace e ricca di occasioni da rete.")
        else:
            frasi.append("L'equilibrio tattico tra i due reparti rende fondamentale la gestione degli episodi chiave.")

    if "Over 2.5" in giocata or "Gol" in giocata:
        frasi.append(f"Alla luce di questa predisposizione offensiva, la scelta **{giocata}** appare la lettura più naturale per la gara.")
    elif "1 (" in giocata or "1X" in giocata or "Combo 1" in giocata:
        frasi.append(f"Il fattore campo e la maggiore solidità complessiva rendono **{giocata}** la soluzione più logica e affidabile.")
    elif "2 (" in giocata or "X2" in giocata or "Combo 2" in giocata:
        frasi.append(f"La qualità in trasferta degli ospiti giustifica pienamente la giocata **{giocata}**.")
    else:
        frasi.append(f"In base all'andamento recente, **{giocata}** rappresenta l'opzione più equilibrata (scenari esatti più probabili: *{cluster_txt}*).")

    return " ".join(frasi)
def _analizza_singolo_match_calcio(ev, df_fd, quota_minima, q_match=None, modelli_gb=None):
    casa, ospite = ev["Casa"], ev["Ospite"]
    xgc, xgt = 1.45, 1.18
    pts5_c, pts5_o = 7, 7
    elo_c, elo_o = 1500.0, 1500.0
    o25_storico_comb = 52.0
    gg_storico_comb = 52.0
    ht05_storico_comb = 68.0
    sot_c, sot_o = 4.2, 3.6
    gb_attivo = False
    gb_p1, gb_px, gb_p2, gb_o25, gb_gg = 0.0, 0.0, 0.0, 0.0, 0.0
    sc, so = None, None

    if not df_fd.empty and "HomeTeam" in df_fd.columns:
        squadre_fd = list(set(df_fd["HomeTeam"].dropna()).union(set(df_fd["AwayTeam"].dropna())))
        c_fd = normalizza_nome_fd(casa, squadre_fd)
        o_fd = normalizza_nome_fd(ospite, squadre_fd)
        mappa_elo = _calcola_elo_lega(df_fd)
        elo_c = mappa_elo.get(c_fd, 1500.0)
        elo_o = mappa_elo.get(o_fd, 1500.0)

        sc = _stats_avanzate_fd(df_fd, c_fd)
        so = _stats_avanzate_fd(df_fd, o_fd)
        if sc and so:
            pts5_c, pts5_o = sc["pts5"], so["pts5"]
            sot_c, sot_o = sc["sot_f"], so["sot_f"]

            xg_sot_c = (sc["sot_f"] * 0.25 + so["sot_s"] * 0.15)
            xg_sot_o = (so["sot_f"] * 0.25 + sc["sot_s"] * 0.15)

            att_c = (sc["rgf5"] * 0.45) + (sc["gf_casa_m"] * 0.30) + (xg_sot_c * 0.25)
            dif_c = (sc["rgs5"] * 0.45) + (sc["gs_casa_m"] * 0.30) + (sc["sot_s"] * 0.28 * 0.25)
            att_o = (so["rgf5"] * 0.45) + (so["gf_trasf_m"] * 0.30) + (xg_sot_o * 0.25)
            dif_o = (so["rgs5"] * 0.45) + (so["gs_trasf_m"] * 0.30) + (so["sot_s"] * 0.28 * 0.25)

            diff_elo = max(-320.0, min(320.0, (elo_c - elo_o)))
            bonus_elo_c = 1.0 + (diff_elo * 0.00075)
            bonus_elo_o = 1.0 - (diff_elo * 0.00075)

            xgc = round(max(0.42, ((att_c + dif_o) / 2.0) * 1.08 * bonus_elo_c), 2)
            xgt = round(max(0.38, ((att_o + dif_c) / 2.0) * 0.94 * bonus_elo_o), 2)
            o25_storico_comb = round((sc["o25_pct"] + so["o25_pct"]) / 2.0, 1)
            gg_storico_comb = round((sc["gg_pct"] + so["gg_pct"]) / 2.0, 1)
            ht05_storico_comb = round((sc["ht_o05_pct"] + so["ht_o05_pct"]) / 2.0, 1)

            if modelli_gb:
                feat_now = np.array([[
                    elo_c - elo_o,
                    sc["rgf5"], sc["rgs5"],
                    so["rgf5"], so["rgs5"],
                    sc["sot_f"], so["sot_f"],
                    pts5_c - pts5_o
                ]])
                p_1x2_gb = modelli_gb["1x2"].predict_proba(feat_now)[0]
                gb_p1, gb_px, gb_p2 = float(p_1x2_gb[0] * 100), float(p_1x2_gb[1] * 100), float(p_1x2_gb[2] * 100)
                gb_o25 = float(modelli_gb["o25"].predict_proba(feat_now)[0][1] * 100)
                gb_gg = float(modelli_gb["gg"].predict_proba(feat_now)[0][1] * 100)
                gb_attivo = True
    else:
        try:
            w_c = int(str(ev["RecCasa"]).split("-")[0]) if "-" in str(ev["RecCasa"]) else 4
            w_o = int(str(ev["RecOspite"]).split("-")[0]) if "-" in str(ev["RecOspite"]) else 4
            diff = max(-0.55, min(0.55, (w_c - w_o) * 0.10))
            xgc = round(1.50 + diff, 2)
            xgt = round(1.20 - diff * 0.6, 2)
        except Exception:
            pass

    mat = _matrice_dixon_coles(xgc, xgt)
    pmf_c = np.sum(mat, axis=1)
    pmf_t = np.sum(mat, axis=0)

    CLUSTER_BOOKMAKER = [
        ("Multi Esiti A: 0-0 / 1-1", [(0, 0), (1, 1)]),
        ("Multi Esiti A: 1-0 / 2-0 / 2-1", [(1, 0), (2, 0), (2, 1)]),
        ("Multi Esiti A: 0-1 / 0-2 / 1-2", [(0, 1), (0, 2), (1, 2)]),
        ("Multi Esiti A: 3-0 / 3-1 / 3-2", [(3, 0), (3, 1), (3, 2)]),
        ("Multi Esiti A: 0-3 / 1-3 / 2-3", [(0, 3), (1, 3), (2, 3)]),
        ("Multi Esiti B: 0-0 / 1-0", [(0, 0), (1, 0)]),
        ("Multi Esiti B: 1-1 / 2-1", [(1, 1), (2, 1)]),
        ("Multi Esiti B: 0-1 / 0-2", [(0, 1), (0, 2)]),
        ("Multi Esiti B: 1-2 / 0-3", [(1, 2), (0, 3)]),
        ("Multi Esiti C: 0-0 / 0-1", [(0, 0), (0, 1)]),
        ("Multi Esiti C: 1-1 / 1-2", [(1, 1), (1, 2)]),
        ("Multi Esiti C: 1-0 / 2-0", [(1, 0), (2, 0)]),
        ("Multi Esiti D: 0-0 / 1-1 / 0-1 / 1-0", [(0, 0), (1, 1), (0, 1), (1, 0)]),
        ("Multi Esiti D: 2-0 / 2-1 / 3-0 / 3-1", [(2, 0), (2, 1), (3, 0), (3, 1)]),
        ("Multi Esiti D: 0-2 / 1-2 / 0-3 / 1-3", [(0, 2), (1, 2), (0, 3), (1, 3)]),
        ("Multi Esiti D: 2-2 / 2-3 / 3-2 / 3-3", [(2, 2), (2, 3), (3, 2), (3, 3)]),
        ("Multi Esiti E: 0-0 / 1-0 / 0-1", [(0, 0), (1, 0), (0, 1)]),
        ("Multi Esiti E: 1-1 / 2-1 / 1-2 / 2-2", [(1, 1), (2, 1), (1, 2), (2, 2)]),
    ]

    migliori_cluster = []
    for nome_cl, coord_list in CLUSTER_BOOKMAKER:
        prob_cl = sum(float(mat[r_c, r_t] * 100) for (r_c, r_t) in coord_list)
        score_cl = prob_cl - (len(coord_list) * 2.2)
        migliori_cluster.append((score_cl, nome_cl, round(prob_cl, 1)))

    migliori_cluster.sort(key=lambda x: x[0], reverse=True)
    _, cluster_risultati_str, prob_cluster_ris = migliori_cluster[0]
    quota_cluster_ris = round(min(5.50, max(2.15, 92.0 / max(prob_cluster_ris, 18.0))), 2)
    xg_ht = (xgc + xgt) * 0.44
    prob_ht05_poisson = (1.0 - np.exp(-xg_ht)) * 100.0
    prob_ht05 = round((prob_ht05_poisson * 0.60) + (ht05_storico_comb * 0.40), 1)
    quota_ht05 = round(min(1.65, max(1.25, 93.0 / max(prob_ht05, 58.0))), 2)

    p1_dc = float(np.sum(np.tril(mat, -1)) * 100)
    p2_dc = float(np.sum(np.triu(mat, 1)) * 100)
    exp_elo_1 = (1.0 / (1.0 + 10.0 ** ((elo_o - (elo_c + 65.0)) / 400.0))) * 100.0

    if gb_attivo:
        p1 = round((p1_dc * 0.40) + (exp_elo_1 * 0.75 * 0.25) + (gb_p1 * 0.35), 1)
        p2 = round((p2_dc * 0.40) + ((100.0 - exp_elo_1) * 0.75 * 0.25) + (gb_p2 * 0.35), 1)
        px = round(max(14.0, 100.0 - p1 - p2), 1)
        gg_dc = float(np.sum(mat[1:, 1:]) * 100)
        gg = round((gg_dc * 0.50) + (gb_gg * 0.35) + (gg_storico_comb * 0.15), 1)
        o25_dc = float((1.0 - sum(mat[i, j] for i in range(7) for j in range(7) if (i + j) <= 2)) * 100)
        o25 = round((o25_dc * 0.45) + (gb_o25 * 0.40) + (o25_storico_comb * 0.15), 1)
    else:
        p1 = round((p1_dc * 0.65) + (exp_elo_1 * 0.75 * 0.35), 1)
        p2 = round((p2_dc * 0.65) + ((100.0 - exp_elo_1) * 0.75 * 0.35), 1)
        px = round(max(14.0, 100.0 - p1 - p2), 1)
        gg = round((float(np.sum(mat[1:, 1:]) * 100) * 0.75) + (gg_storico_comb * 0.25), 1)
        o25_dc = float((1.0 - sum(mat[i, j] for i in range(7) for j in range(7) if (i + j) <= 2)) * 100)
        o25 = round((o25_dc * 0.70) + (o25_storico_comb * 0.30), 1)

    p1x, px2 = round(p1 + px, 1), round(p2 + px, 1)
    mg_2_4 = round(float(sum(mat[i, j] for i in range(7) for j in range(7) if 2 <= (i + j) <= 4) * 100), 1)
    mg_2_5 = round(float(sum(mat[i, j] for i in range(7) for j in range(7) if 2 <= (i + j) <= 5) * 100), 1)
    mg_c_13 = round(float(sum(pmf_c[1:4]) * 100), 1)
    mg_o_13 = round(float(sum(pmf_t[1:4]) * 100), 1)
    p_1_o15 = round(float(sum(mat[i, j] for i in range(7) for j in range(7) if i > j and (i + j) >= 2) * 100), 1)
    p_2_o15 = round(float(sum(mat[i, j] for i in range(7) for j in range(7) if j > i and (i + j) >= 2) * 100), 1)
    p_gg_o25 = round(float(sum(mat[i, j] for i in range(1, 7) for j in range(1, 7) if (i + j) >= 3) * 100), 1)

    q1_mkt = q_match["1"] if (q_match and q_match.get("1")) else round(min(4.80, max(1.38, 94.0 / max(p1, 18.0))), 2)
    q2_mkt = q_match["2"] if (q_match and q_match.get("2")) else round(min(5.50, max(1.45, 94.0 / max(p2, 16.0))), 2)
    qx_mkt = q_match["X"] if (q_match and q_match.get("X")) else round(min(4.30, max(2.90, 94.0 / max(px, 22.0))), 2)
    q1x_mkt = round(max(1.28, (1.0 / (1.0 / q1_mkt + 1.0 / qx_mkt)) * 0.96), 2)
    qx2_mkt = round(max(1.30, (1.0 / (1.0 / q2_mkt + 1.0 / qx_mkt)) * 0.96), 2)
    qo25_mkt = q_match["O25"] if (q_match and q_match.get("O25")) else round(min(2.40, max(1.52, 94.0 / max(o25, 36.0))), 2)
    qgg_mkt = q_match["GG"] if (q_match and q_match.get("GG")) else round(min(2.30, max(1.50, 94.0 / max(gg, 36.0))), 2)
    qmg24_mkt = round(min(1.75, max(1.42, 93.0 / max(mg_2_4, 52.0))), 2)
    qmg25_mkt = round(min(1.60, max(1.32, 93.0 / max(mg_2_5, 58.0))), 2)
    fonte_quota = "💎 REALE" if q_match else "📊 STIMA"

    underdog_giocata, underdog_prob, underdog_quota, underdog_edge = "", 0.0, 0.0, -99.0
    if q1_mkt >= 2.75 and (p1 / 100.0 * q1_mkt - 1.0) * 100 >= 2.0:
        underdog_giocata = f"1X o 1 Sorpresa ({casa})"
        underdog_prob = round(p1x, 1)
        underdog_quota = round(max(1.58, q1x_mkt), 2)
        underdog_edge = round((p1 / 100.0 * q1_mkt - 1.0) * 100, 1)
    elif q2_mkt >= 2.85 and (p2 / 100.0 * q2_mkt - 1.0) * 100 >= 2.0:
        underdog_giocata = f"X2 o 2 Sorpresa ({ospite})"
        underdog_prob = round(px2, 1)
        underdog_quota = round(max(1.62, qx2_mkt), 2)
        underdog_edge = round((p2 / 100.0 * q2_mkt - 1.0) * 100, 1)

    candidati = [
        (f"1 ({casa})", p1, q1_mkt),
        (f"2 ({ospite})", p2, q2_mkt),
        (f"Combo 1 + Over 1.5 ({casa})", p_1_o15, round(q1_mkt * 1.25, 2)),
        (f"Combo 2 + Over 1.5 ({ospite})", p_2_o15, round(q2_mkt * 1.28, 2)),
        (f"Doppia Chance 1X ({casa})", p1x, q1x_mkt),
        (f"Doppia Chance X2 ({ospite})", px2, qx2_mkt),
        ("Gol (GG)", gg, qgg_mkt),
        ("Over 2.5 Gol", o25, qo25_mkt),
        ("Combo Gol + Over 2.5", p_gg_o25, round(max(1.85, qo25_mkt * 1.18), 2)),
        ("Multigol Partita 2-4", mg_2_4, qmg24_mkt),
        ("Multigol Partita 2-5", mg_2_5, qmg25_mkt),
        (f"Multigol Casa 1-3 ({casa})", mg_c_13, round(min(1.65, max(1.34, 93.0 / max(mg_c_13, 55.0))), 2)),
        (f"Multigol Ospite 1-3 ({ospite})", mg_o_13, round(min(1.72, max(1.38, 93.0 / max(mg_o_13, 52.0))), 2)),
    ]

    scelte_valide = []
    for giocata, prob, q_mkt in candidati:
        if prob < 46.0 or q_mkt < max(quota_minima, 1.38):
            continue
        q_equa = round(100.0 / prob, 2)
        q_min_winnerodds = round(q_equa * 1.02, 2)
        edge = round((prob / 100.0 * q_mkt - 1.0) * 100, 1)
        if edge < -3.0:
            continue

        bonus_pro = 0.0
        if (elo_c - elo_o) >= 75 and xgc >= 1.65 and ("1 (" in giocata or "Combo 1" in giocata):
            bonus_pro += 10.0
        elif (elo_o - elo_c) >= 75 and xgt >= 1.50 and ("2 (" in giocata or "Combo 2" in giocata):
            bonus_pro += 10.0
        elif (xgc + xgt) >= 2.75 and (sot_c + sot_o) >= 8.0 and ("Over 2.5" in giocata or "Combo Gol" in giocata):
            bonus_pro += 9.0
        elif gg >= 59.0 and giocata == "Gol (GG)":
            bonus_pro += 8.0
        elif "Multigol Partita 2-4" in giocata and 2.15 <= (xgc + xgt) <= 2.70:
            bonus_pro += 6.0

        kelly_full = ((prob / 100.0) * q_mkt - 1.0) / max(q_mkt - 1.0, 0.1)
        stake_kelly = round(max(1.0, min(10.0, 100.0 * kelly_full * 0.25)), 2)
        score = (prob * 0.85) + (edge * 1.85) + bonus_pro
        scelte_valide.append((score, giocata, round(prob, 1), q_equa, q_min_winnerodds, round(float(q_mkt), 2), edge, stake_kelly))

    if not scelte_valide:
        return []

    scelte_valide.sort(key=lambda x: x[0], reverse=True)
    _, g1, p1_sc, qe1, qwo1, qm1, ed1, st1 = scelte_valide[0]
    if len(scelte_valide) > 1:
        _, g2, p2_sc, qe2, qwo2, qm2, ed2, st2 = scelte_valide[1]
    else:
        g2, p2_sc, qe2, qwo2, qm2, ed2, st2 = "", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0

    commento_analista = _costruisci_commento_analista(
        casa, ospite, g1, p1, px, p2, o25, gg, prob_ht05,
        cluster_risultati_str, xgc, xgt, pts5_c, pts5_o, elo_c, elo_o, sc, so
    )

    miglior_scelta = {
        "Sport": ev["Campionato"],
        "Data": f"{ev['Giorno']} {ev['DataGiorno']} 🕒 {ev['Ora']}",
        "Ora": ev["Ora"],
        "Partita": ev["Partita"],
        "Giocata IA Consigliata": g1,
        "Probabilità IA %": p1_sc,
        "Quota Equa IA": qe1,
        "QuotaMinWinnerOdds": qwo1,
        "StakeKelly": st1,
        "Quota Bookmaker": qm1,
        "GiocataAlt": g2,
        "ProbAlt": p2_sc,
        "QuotaEquaAlt": qe2,
        "QuotaAlt": qm2,
        "EdgeAlt": ed2,
        "ProbOver25": o25,
        "QuotaOver25": round(float(qo25_mkt), 2),
        "ProbMG24": mg_2_4,
        "Prob1": p1,
        "ProbX": px,
        "Prob2": p2,
        "Quota1": round(float(q1_mkt), 2),
        "QuotaX": round(float(qx_mkt), 2),
        "Quota2": round(float(q2_mkt), 2),
        "ClusterRisultati": cluster_risultati_str,
        "ProbClusterRis": prob_cluster_ris,
        "QuotaClusterRis": quota_cluster_ris,
        "ProbHT05": prob_ht05,
        "QuotaHT05": quota_ht05,
        "UnderdogGiocata": underdog_giocata,
        "UnderdogProb": underdog_prob,
        "UnderdogQuota": underdog_quota,
        "UnderdogEdge": underdog_edge,
        "TotXG": round(xgc + xgt, 2),
        "Casa": casa,
        "Ospite": ospite,
        "Stato Valore": f"{fonte_quota} ({ed1:+.1f}%)",
        "Edge %": ed1,
        "Motivazione Tecnica IA": commento_analista,
    }

    return [miglior_scelta]

def _fetch_espn_calcio_singolo(args):
    nome_lega, cfg, g_param, oggi_str, domani_str = args
    trovati = []
    try:
        url = ESPN_H1 + ESPN_H2 + ESPN_PATH + cfg["espn"] + "/scoreboard?dates=" + g_param
        resp = requests.get(url, headers=HEADERS_HTTP, timeout=6.0)
        if resp.status_code != 200:
            return []
        r = resp.json()
        for ev in r.get("events", []):
            comp = ev.get("competitions", [{}])[0]
            comps = comp.get("competitors", [])
            if len(comps) < 2:
                continue
            home_c = next((c for c in comps if c.get("homeAway") == "home"), comps[0])
            away_c = next((c for c in comps if c.get("homeAway") == "away"), comps[1])
            casa = home_c.get("team", {}).get("displayName", "")
            ospite = away_c.get("team", {}).get("displayName", "")
            rec_h = home_c.get("records", [{}])[0].get("summary", "") if home_c.get("records") else ""
            rec_a = away_c.get("records", [{}])[0].get("summary", "") if away_c.get("records") else ""
            score_c = home_c.get("score", "")
            score_o = away_c.get("score", "")
            stato_obj = comp.get("status", {}).get("type", {})
            stato_cod = stato_obj.get("state", "pre")
            stato_det = stato_obj.get("shortDetail", "")

            raw_date = ev.get("date", "")
            ora_ita_str = ""
            data_giorno_str = ""
            etichetta_giorno = "Oggi"
            ts_sort = 9999999999
            try:
                dt_utc = datetime.strptime(raw_date[:16], "%Y-%m-%dT%H:%M")
                dt_loc = dt_utc + timedelta(hours=1)
                ora_ita_str = dt_loc.strftime("%H:%M")
                data_giorno_str = dt_loc.strftime("%d/%m")
                ts_sort = int(dt_loc.timestamp())
                g_loc_iso = dt_loc.strftime("%Y-%m-%d")
                if g_loc_iso == oggi_str:
                    etichetta_giorno = "Oggi"
                elif g_loc_iso == domani_str:
                    etichetta_giorno = "Domani"
                else:
                    continue
            except Exception:
                continue

            risultato_txt = f"{score_c} - {score_o}" if stato_cod in ["in", "post"] else "vs"
            trovati.append({
                "Sport": "⚽ Calcio", "Campionato": nome_lega, "CodiceFD": cfg["fd"],
                "Giorno": etichetta_giorno, "DataGiorno": data_giorno_str, "Ora": ora_ita_str,
                "Timestamp": ts_sort, "Casa": casa, "Ospite": ospite,
                "RecCasa": rec_h, "RecOspite": rec_a, "Partita": f"{casa} vs {ospite}",
                "Stato": stato_cod, "DettaglioStato": stato_det, "Risultato": risultato_txt
            })
    except Exception:
        pass
    return trovati

def _fallback_palinsesto_odds(oggi_str, domani_str):
    chiave = carica_chiave_odds()
    if not chiave:
        return []
    extra = []
    leghe_principali = [
        "🇮🇹 Serie A", "🇮🇹 Serie B", "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League", "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Championship",
        "🇪🇸 La Liga", "🇩🇪 Bundesliga", "🇫🇷 Ligue 1", "🇳🇱 Eredivisie", "🇵🇹 Liga Portugal", "🇧🇪 Pro League"
    ]
    for nome_lega in leghe_principali:
        sk = ODDS_SPORT_MAP.get(nome_lega, "")
        if not sk:
            continue
        try:
            url = ODDS_H1 + ODDS_H2 + ODDS_PATH + sk + "/events"
            r = requests.get(url, params={"apiKey": chiave}, timeout=5)
            if r.status_code != 200:
                continue
            for ev in r.json():
                raw_d = ev.get("commence_time", "")
                dt_utc = datetime.strptime(raw_d[:16], "%Y-%m-%dT%H:%M")
                dt_loc = dt_utc + timedelta(hours=1)
                g_iso = dt_loc.strftime("%Y-%m-%d")
                if g_iso == oggi_str:
                    g_lbl = "Oggi"
                elif g_iso == domani_str:
                    g_lbl = "Domani"
                else:
                    continue
                casa = ev.get("home_team", "")
                ospite = ev.get("away_team", "")
                extra.append({
                    "Sport": "⚽ Calcio", "Campionato": nome_lega, "CodiceFD": CAMPIONATI_CONFIG[nome_lega]["fd"],
                    "Giorno": g_lbl, "DataGiorno": dt_loc.strftime("%d/%m"), "Ora": dt_loc.strftime("%H:%M"),
                    "Timestamp": int(dt_loc.timestamp()), "Casa": casa, "Ospite": ospite,
                    "RecCasa": "", "RecOspite": "", "Partita": f"{casa} vs {ospite}",
                    "Stato": "pre", "DettaglioStato": dt_loc.strftime("%H:%M"), "Risultato": "vs"
                })
        except Exception:
            pass
    return extra

@st.cache_data(ttl=300)
def scarica_palinsesto_espn_calcio():
    oggi_ita = datetime.utcnow() + timedelta(hours=1)
    oggi_str = oggi_ita.strftime("%Y-%m-%d")
    domani_str = (oggi_ita + timedelta(days=1)).strftime("%Y-%m-%d")

    tasks = []
    for offset in [-1, 0, 1]:
        g_dt = oggi_ita + timedelta(days=offset)
        g_param = g_dt.strftime("%Y%m%d")
        for nome_lega, cfg in CAMPIONATI_CONFIG.items():
            tasks.append((nome_lega, cfg, g_param, oggi_str, domani_str))

    eventi = []
    visti = set()
    with ThreadPoolExecutor(max_workers=20) as ex:
        for res in ex.map(_fetch_espn_calcio_singolo, tasks):
            for ev in res:
                chiave_ev = f"{ev['Campionato']}|{ev['Partita']}|{ev['DataGiorno']}"
                if chiave_ev not in visti:
                    visti.add(chiave_ev)
                    eventi.append(ev)

    if len(eventi) < 5:
        for ev in _fallback_palinsesto_odds(oggi_str, domani_str):
            chiave_ev = f"{ev['Campionato']}|{ev['Partita']}|{ev['DataGiorno']}"
            if chiave_ev not in visti:
                visti.add(chiave_ev)
                eventi.append(ev)

    return sorted(eventi, key=lambda x: (x["Timestamp"], x["Campionato"]))

@st.cache_data(ttl=300)
def genera_pronostici_calcio_potenziato(quota_minima=1.38):
    pal = scarica_palinsesto_espn_calcio()
    da_giocare = [e for e in pal if e["Stato"] == "pre"][:65]
    chiave_odds = carica_chiave_odds()

    leghe_attive = list({e["Campionato"] for e in da_giocare})
    codici_attivi = list({e["CodiceFD"] for e in da_giocare if e["CodiceFD"]})

    quote_reali_cache = {}
    cache_fd = {}
    cache_gb = {}

    with ThreadPoolExecutor(max_workers=14) as ex:
        fut_fd = {cod: ex.submit(scarica_storico_fd, cod) for cod in codici_attivi}
        fut_odds = {}
        if chiave_odds:
            for lg in leghe_attive:
                sk = ODDS_SPORT_MAP.get(lg, "")
                if sk:
                    fut_odds[lg] = ex.submit(scarica_quote_reali_sport, chiave_odds, sk)

        for cod, f in fut_fd.items():
            df_s = f.result()
            cache_fd[cod] = df_s
            cache_gb[cod] = _addestra_modelli_gb_lega(df_s)
        for lg, f in fut_odds.items():
            quote_reali_cache[lg] = f.result()

    risultati = []
    for ev in da_giocare:
        cod = ev["CodiceFD"]
        q_dict = quote_reali_cache.get(ev["Campionato"], {})
        q_match = None
        c_low, o_low = ev["Casa"].lower(), ev["Ospite"].lower()
        for k_m, val_q in q_dict.items():
            h_k, a_k = k_m.split("|")
            if (c_low[:5] in h_k or h_k[:5] in c_low) and (o_low[:5] in a_k or a_k[:5] in o_low):
                q_match = val_q
                break

        risultati.extend(_analizza_singolo_match_calcio(ev, cache_fd.get(cod, pd.DataFrame()), quota_minima, q_match, cache_gb.get(cod)))

    return sorted(risultati, key=lambda x: x["Probabilità IA %"], reverse=True)

@st.cache_data(ttl=1800)
def esegui_backtest_storico(n_partite=40):
    leghe_test = ["I1", "E0", "SP1", "D1", "F1", "N1"]
    storico_test = []
    for cod in leghe_test:
        df_l = scarica_storico_fd(cod)
        if df_l.empty or len(df_l) < 60:
            continue
        df_l = df_l.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"]).reset_index(drop=True)
        train_df = df_l.iloc[:-8]
        test_df = df_l.iloc[-8:]
        gb_mod = _addestra_modelli_gb_lega(train_df)

        for _, row in test_df.iterrows():
            ev_sim = {
                "Campionato": cod, "Giorno": "Test", "DataGiorno": "", "Ora": "",
                "Casa": row["HomeTeam"], "Ospite": row["AwayTeam"],
                "RecCasa": "", "RecOspite": "", "Partita": f"{row['HomeTeam']} vs {row['AwayTeam']}"
            }
            res = _analizza_singolo_match_calcio(ev_sim, train_df, 1.40, None, gb_mod)
            if not res:
                continue
            pick = res[0]
            hg, ag = int(row["FTHG"]), int(row["FTAG"])
            tot = hg + ag
            g = pick["Giocata IA Consigliata"]
            presa = False
            if g.startswith("1 ("):
                presa = hg > ag
            elif g.startswith("2 ("):
                presa = ag > hg
            elif "Combo 1 + Over 1.5" in g:
                presa = (hg > ag and tot >= 2)
            elif "Combo 2 + Over 1.5" in g:
                presa = (ag > hg and tot >= 2)
            elif "Doppia Chance 1X" in g:
                presa = hg >= ag
            elif "Doppia Chance X2" in g:
                presa = ag >= hg
            elif "Combo Gol + Over 2.5" in g:
                presa = (hg >= 1 and ag >= 1 and tot >= 3)
            elif "Gol (GG)" in g:
                presa = (hg >= 1 and ag >= 1)
            elif "Over 2.5" in g:
                presa = tot >= 3
            elif "Multigol Partita 2-4" in g:
                presa = (2 <= tot <= 4)
            elif "Multigol Partita 2-5" in g:
                presa = (2 <= tot <= 5)
            elif "Multigol Casa 1-3" in g:
                presa = (1 <= hg <= 3)
            elif "Multigol Ospite 1-3" in g:
                presa = (1 <= ag <= 3)

            storico_test.append({
                "Partita": pick["Partita"],
                "Pronostico": g,
                "Quota": pick["Quota Bookmaker"],
                "Risultato": f"{hg}-{ag}",
                "Esito": "✅ Presa" if presa else "❌ Persa",
                "Profitto_5€": round(5.0 * (pick["Quota Bookmaker"] - 1.0), 2) if presa else -5.0,
            })
            if len(storico_test) >= n_partite:
                break
        if len(storico_test) >= n_partite:
            break
    return pd.DataFrame(storico_test)


def esegui_scansione_globale(quota_minima=1.38):
    c = genera_pronostici_calcio_potenziato(quota_minima)
    st.session_state["ultimi_pronostici"] = c
    st.session_state["diagnostica_v2"] = len(c)
    st.session_state["ultima_scansione_ts"] = datetime.now().strftime("%H:%M:%S")
    return c


def badge_affidabilita(prob):
    p = float(prob)
    if p >= 66.0:
        return f"🟢 😄 Alta Affidabilità ({p:.1f}%)"
    elif p >= 60.0:
        return f"🟡 😐 Media Affidabilità ({p:.1f}%)"
    else:
        return f"🔴 😬 Rischiosa ({p:.1f}%)"
