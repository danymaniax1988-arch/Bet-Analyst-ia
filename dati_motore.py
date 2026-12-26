import streamlit as st
import pandas as pd
import numpy as np
import requests
from io import StringIO
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from scipy.stats import poisson, norm
from nba_api.stats.endpoints import leaguedashteamstats, leaguedashplayerstats, scoreboardv2
from ia_analista import (
    carica_chiave_odds,
    scarica_quote_reali_sport,
    carica_chiave_gemini,
    selezione_intelligente_gemini_batch,
)

DOMINIO_FD = "https://" + "www.football-data.co.uk"
BASE_FD = DOMINIO_FD + "/mmz4281/2627/"
HOST_ESPN = "https://" + "site.api." + "espn.com"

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
        r = requests.get(BASE_FD + codice_fd + ".csv", timeout=8)
        if r.status_code != 200:
            r = requests.get(BASE_FD.replace("2627", "2526") + codice_fd + ".csv", timeout=8)
        if r.status_code == 200:
            return pd.read_csv(StringIO(r.text))
    except Exception:
        pass
    return pd.DataFrame()

def _analizza_singolo_match_calcio(ev, df_fd, quota_minima, q_match=None):
    casa, ospite = ev["Casa"], ev["Ospite"]
    xgc, xgt, cf_att, cards_att = 1.42, 1.15, 9.5, 4.1
    pts5_c, pts5_o = 7, 7
    dettaglio_dati = f"Record stagionale ESPN: {casa} ({ev['RecCasa'] or 'N/D'}) vs {ospite} ({ev['RecOspite'] or 'N/D'})."

    if not df_fd.empty and "HomeTeam" in df_fd.columns:
        squadre_fd = list(set(df_fd["HomeTeam"].dropna()).union(set(df_fd["AwayTeam"].dropna())))
        c_fd = normalizza_nome_fd(casa, squadre_fd)
        o_fd = normalizza_nome_fd(ospite, squadre_fd)
        sc = _stats_avanzate_fd(df_fd, c_fd)
        so = _stats_avanzate_fd(df_fd, o_fd)
        if sc and so:
            pts5_c, pts5_o = sc["pts5"], so["pts5"]
            # Peso 65% forma recente ultime 5 partite + 35% media stagionale
            att_c = (sc["rgf5"] * 0.65) + (sc["gf_m"] * 0.35)
            dif_c = (sc["rgs5"] * 0.65) + (sc["gs_m"] * 0.35)
            att_o = (so["rgf5"] * 0.65) + (so["gf_m"] * 0.35)
            dif_o = (so["rgs5"] * 0.65) + (so["gs_m"] * 0.35)

            bonus_forma_c = 1.0 + ((pts5_c - pts5_o) * 0.015)
            bonus_forma_o = 1.0 + ((pts5_o - pts5_c) * 0.015)

            xgc = round(max(0.45, ((att_c + dif_o) / 2.0) * 1.10 * bonus_forma_c), 2)
            xgt = round(max(0.40, ((att_o + dif_c) / 2.0) * 0.92 * bonus_forma_o), 2)
            cf_att = round((sc["cf_m"] + so["cs_m"] + so["cf_m"] + sc["cs_m"]) / 2.0, 1)
            cards_att = round((sc["cards_m"] + so["cards_m"]) / 2.0, 1)
            dettaglio_dati = (
                f"{casa} (Forma L5: {pts5_c}/15 pt | Media: {sc['rgf5']} GF / {sc['rgs5']} GS | Corner: {sc['cf_m']}/gara) vs "
                f"{ospite} (Forma L5: {pts5_o}/15 pt | Media: {so['rgf5']} GF / {so['rgs5']} GS | Corner: {so['cf_m']}/gara)"
            )
    else:
        try:
            w_c = int(str(ev["RecCasa"]).split("-")[0]) if "-" in str(ev["RecCasa"]) else 4
            w_o = int(str(ev["RecOspite"]).split("-")[0]) if "-" in str(ev["RecOspite"]) else 4
            diff = max(-0.45, min(0.45, (w_c - w_o) * 0.08))
            xgc = round(1.48 + diff, 2)
            xgt = round(1.22 - diff * 0.6, 2)
        except Exception:
            pass

    pmf_c = poisson.pmf(range(7), xgc)
    pmf_t = poisson.pmf(range(7), xgt)
    mat = np.outer(pmf_c, pmf_t)

    p1 = float(np.sum(np.tril(mat, -1)) * 100)
    px = float(np.sum(np.diag(mat)) * 100)
    p2 = float(np.sum(np.triu(mat, 1)) * 100)
    p1x, px2 = p1 + px, p2 + px
    gg = float(np.sum(mat[1:, 1:]) * 100)
    o25 = float((1 - sum(mat[i, j] for i in range(7) for j in range(7) if (i + j) <= 2)) * 100)
    mg_2_4 = float(sum(mat[i, j] for i in range(7) for j in range(7) if 2 <= (i + j) <= 4) * 100)
    mg_c_13 = float(sum(pmf_c[1:4]) * 100)
    mg_o_13 = float(sum(pmf_t[1:4]) * 100)
    p_corner_85 = float((1 - poisson.cdf(8, cf_att)) * 100)
    p_cards_35 = float((1 - poisson.cdf(3, cards_att)) * 100)

    # Quote reali da The Odds API (media bookmaker EU) oppure quote realistiche di mercato
    q1_mkt = q_match["1"] if (q_match and q_match.get("1")) else round(min(3.60, max(1.42, 94.0 / max(p1, 25.0))), 2)
    q2_mkt = q_match["2"] if (q_match and q_match.get("2")) else round(min(4.20, max(1.50, 94.0 / max(p2, 22.0))), 2)
    qx_mkt = q_match["X"] if (q_match and q_match.get("X")) else round(min(4.00, max(2.90, 94.0 / max(px, 22.0))), 2)
    q1x_mkt = round(1.0 / (1.0 / q1_mkt + 1.0 / qx_mkt) * 0.96, 2)
    qx2_mkt = round(1.0 / (1.0 / q2_mkt + 1.0 / qx_mkt) * 0.96, 2)
    qo25_mkt = q_match["O25"] if (q_match and q_match.get("O25")) else round(min(2.35, max(1.55, 94.0 / max(o25, 38.0))), 2)
    qgg_mkt = q_match["GG"] if (q_match and q_match.get("GG")) else round(min(2.25, max(1.55, 94.0 / max(gg, 38.0))), 2)
    fonte_quota = "💎 REALE" if q_match else "📊 STIMA"

    candidati = []
    # Coerenza con forma recente: non consigliamo 1 o 2 fisso se la squadra ha fatto <= 4 punti nelle ultime 5
    if pts5_c >= 6:
        candidati.append((f"1 ({casa})", p1, q1_mkt))
    if pts5_o >= 6:
        candidati.append((f"2 ({ospite})", p2, q2_mkt))
    if pts5_c >= 5:
        candidati.append((f"Doppia Chance 1X ({casa})", p1x, max(1.32, q1x_mkt)))
    if pts5_o >= 5:
        candidati.append((f"Doppia Chance X2 ({ospite})", px2, max(1.35, qx2_mkt)))

    candidati.extend([
        ("Gol (GG)", gg, qgg_mkt),
        ("Over 2.5 Gol", o25, qo25_mkt),
        ("Multigol Partita 2-4", mg_2_4, 1.55),
        (f"Multigol Squadra Casa 1-3 ({casa})", mg_c_13, 1.40),
        (f"Multigol Squadra Ospite 1-3 ({ospite})", mg_o_13, 1.48),
        ("Over 8.5 Calci d'Angolo", p_corner_85, 1.72),
        ("Over 3.5 Cartellini", p_cards_35, 1.75),
    ])

    spiegazione_pro = (
        f"🔍 **STUDIO PARTITA ({casa} vs {ospite}):**\n"
        f"• **Forma & xG Pesati (65% L5 / 35% Stagione):** {dettaglio_dati} -> Stima **{xgc:.2f} xG** vs **{xgt:.2f} xG**.\n"
        f"• **Probabilità Mercati:** 1 ({p1:.1f}% @ {q1_mkt}) | X ({px:.1f}% @ {qx_mkt}) | 2 ({p2:.1f}% @ {q2_mkt}) | Gol ({gg:.1f}% @ {qgg_mkt}) | Over 2.5 ({o25:.1f}% @ {qo25_mkt}) | Corner O8.5 ({p_corner_85:.1f}%)."
    )

    miglior_scelta = None
    miglior_punteggio = -999.0
    for giocata, prob, q_mkt in candidati:
        if prob < 55.0 or q_mkt < max(quota_minima, 1.35):
            continue
        q_equa = round(100.0 / prob, 2)
        edge = round((prob / 100.0 * q_mkt - 1.0) * 100, 1)
        if edge < -2.0:
            continue
        # Punteggio combinato: premia alta probabilità + valore positivo rispetto alla quota
        score = prob + (edge * 1.4)
        if score > miglior_punteggio:
            miglior_punteggio = score
            miglior_scelta = {
                "Sport": ev["Campionato"],
                "Data": f"{ev['Giorno']} {ev['DataGiorno']} 🕒 {ev['Ora']}",
                "Partita": ev["Partita"],
                "Giocata IA Consigliata": giocata,
                "Probabilità IA %": round(prob, 1),
                "Quota Equa IA": q_equa,
                "Quota Bookmaker": round(float(q_mkt), 2),
                "Stato Valore": f"{fonte_quota} ({edge:+.1f}%)",
                "Edge %": edge,
                "Motivazione Tecnica IA": spiegazione_pro
            }

    return [miglior_scelta] if miglior_scelta else []

@st.cache_data(ttl=1800)
def genera_pronostici_calcio_potenziato(quota_minima=1.38):
    pal = scarica_palinsesto_espn_calcio()
    da_giocare = [e for e in pal if e["Stato"] == "pre"]
    chiave_odds = carica_chiave_odds()
    quote_reali_cache = {}
    if chiave_odds:
        leghe_attive = {e["Campionato"] for e in da_giocare[:45]}
        for lg in leghe_attive:
            sk = ODDS_SPORT_MAP.get(lg, "")
            if sk:
                quote_reali_cache[lg] = scarica_quote_reali_sport(chiave_odds, sk)

    risultati = []
    cache_fd = {}
    for ev in da_giocare[:45]:
        cod = ev["CodiceFD"]
        if cod not in cache_fd:
            cache_fd[cod] = scarica_storico_fd(cod)

        q_dict = quote_reali_cache.get(ev["Campionato"], {})
        q_match = None
        c_low, o_low = ev["Casa"].lower(), ev["Ospite"].lower()
        for k_m, val_q in q_dict.items():
            h_k, a_k = k_m.split("|")
            if (c_low[:5] in h_k or h_k[:5] in c_low) and (o_low[:5] in a_k or a_k[:5] in o_low):
                q_match = val_q
                break

        risultati.extend(_analizza_singolo_match_calcio(ev, cache_fd[cod], quota_minima, q_match))

    return sorted(risultati, key=lambda x: x["Probabilità IA %"], reverse=True)
def _fetch_espn_calcio_singolo(args):
    nome_lega, cfg, g_param, g_dt, etichetta_giorno = args
    trovati = []
    try:
        url = f"{HOST_ESPN}/apis/site/v2/sports/soccer/{cfg['espn']}/scoreboard?dates={g_param}"
        r = requests.get(url, timeout=3.5).json()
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
            ts_sort = 9999999999
            try:
                dt_utc = datetime.strptime(raw_date[:16], "%Y-%m-%dT%H:%M")
                dt_loc = dt_utc + timedelta(hours=1)
                ora_ita_str = dt_loc.strftime("%H:%M")
                ts_sort = int(dt_loc.timestamp())
            except Exception:
                pass

            risultato_txt = f"{score_c} - {score_o}" if stato_cod in ["in", "post"] else "vs"
            trovati.append({
                "Sport": "⚽ Calcio",
                "Campionato": nome_lega,
                "CodiceFD": cfg["fd"],
                "Giorno": etichetta_giorno,
                "DataGiorno": g_dt.strftime("%d/%m"),
                "Ora": ora_ita_str,
                "Timestamp": ts_sort,
                "Casa": casa,
                "Ospite": ospite,
                "RecCasa": rec_h,
                "RecOspite": rec_a,
                "Partita": f"{casa} vs {ospite}",
                "Stato": stato_cod,
                "DettaglioStato": stato_det,
                "Risultato": risultato_txt
            })
    except Exception:
        pass
    return trovati

@st.cache_data(ttl=600)
def scarica_palinsesto_espn_calcio():
    oggi_ita = datetime.utcnow() + timedelta(hours=1)
    tasks = []
    for offset in range(2):
        g_dt = oggi_ita + timedelta(days=offset)
        g_param = g_dt.strftime("%Y%m%d")
        etichetta_giorno = "Oggi" if offset == 0 else "Domani"
        for nome_lega, cfg in CAMPIONATI_CONFIG.items():
            tasks.append((nome_lega, cfg, g_param, g_dt, etichetta_giorno))

    eventi = []
    with ThreadPoolExecutor(max_workers=20) as ex:
        for res in ex.map(_fetch_espn_calcio_singolo, tasks):
            eventi.extend(res)
    return sorted(eventi, key=lambda x: (x["Timestamp"], x["Campionato"]))

@st.cache_data(ttl=600)
def scarica_palinsesto_nba_diretta():
    eventi = []
    oggi_ita = datetime.utcnow() + timedelta(hours=1)
    for offset in range(2):
        g_dt = oggi_ita + timedelta(days=offset)
        g_param = g_dt.strftime("%Y%m%d")
        etichetta_giorno = "Oggi" if offset == 0 else "Domani"
        try:
            url = f"{HOST_ESPN}/apis/site/v2/sports/basketball/nba/scoreboard?dates={g_param}"
            r = requests.get(url, timeout=6).json()
            for ev in r.get("events", []):
                comp = ev.get("competitions", [{}])[0]
                comps = comp.get("competitors", [])
                if len(comps) < 2:
                    continue
                home_c = next((c for c in comps if c.get("homeAway") == "home"), comps[0])
                away_c = next((c for c in comps if c.get("homeAway") == "away"), comps[1])
                casa = home_c.get("team", {}).get("displayName", "")
                ospite = away_c.get("team", {}).get("displayName", "")
                score_c = home_c.get("score", "")
                score_o = away_c.get("score", "")
                stato_obj = comp.get("status", {}).get("type", {})
                stato_cod = stato_obj.get("state", "pre")
                stato_det = stato_obj.get("shortDetail", "")

                raw_date = ev.get("date", "")
                ora_ita_str = ""
                ts_sort = 9999999999
                try:
                    dt_utc = datetime.strptime(raw_date[:16], "%Y-%m-%dT%H:%M")
                    dt_loc = dt_utc + timedelta(hours=1)
                    ora_ita_str = dt_loc.strftime("%H:%M")
                    ts_sort = int(dt_loc.timestamp())
                except Exception:
                    pass

                risultato_txt = f"{score_c} - {score_o}" if stato_cod in ["in", "post"] else "vs"
                eventi.append({
                    "Sport": "🏀 NBA",
                    "Campionato": "🏀 NBA Regular Season",
                    "CodiceFD": "NBA",
                    "Giorno": etichetta_giorno,
                    "DataGiorno": g_dt.strftime("%d/%m"),
                    "Ora": ora_ita_str,
                    "Timestamp": ts_sort,
                    "Casa": casa,
                    "Ospite": ospite,
                    "Partita": f"{casa} vs {ospite}",
                    "Stato": stato_cod,
                    "DettaglioStato": stato_det,
                    "Risultato": risultato_txt
                })
        except Exception:
            pass
    return sorted(eventi, key=lambda x: x["Timestamp"])
def _stats_avanzate_fd(df, squadra):
    sub = df[(df["HomeTeam"] == squadra) | (df["AwayTeam"] == squadra)].tail(10)
    if len(sub) < 3:
        return None
    gf, gs, pts, corner_fatti, corner_subiti, gialli = [], [], [], [], [], []
    for _, r in sub.iterrows():
        if pd.isna(r.get("FTHG")) or pd.isna(r.get("FTAG")):
            continue
        h, a = float(r["FTHG"]), float(r["FTAG"])
        hc = float(r["HC"]) if pd.notna(r.get("HC")) else 5.0
        ac = float(r["AC"]) if pd.notna(r.get("AC")) else 4.5
        hy = float(r["HY"]) if pd.notna(r.get("HY")) else 2.0
        ay = float(r["AY"]) if pd.notna(r.get("AY")) else 2.2
        if r["HomeTeam"] == squadra:
            gf.append(h); gs.append(a)
            pts.append(3 if h > a else (1 if h == a else 0))
            corner_fatti.append(hc); corner_subiti.append(ac); gialli.append(hy + ay)
        else:
            gf.append(a); gs.append(h)
            pts.append(3 if a > h else (1 if a == h else 0))
            corner_fatti.append(ac); corner_subiti.append(hc); gialli.append(hy + ay)
    if len(gf) < 3:
        return None
    return {
        "gf_m": float(np.mean(gf)), "gs_m": float(np.mean(gs)),
        "pts5": int(sum(pts[-5:])), "rgf5": round(float(np.mean(gf[-5:])), 2),
        "rgs5": round(float(np.mean(gs[-5:])), 2),
        "cf_m": round(float(np.mean(corner_fatti)), 1),
        "cs_m": round(float(np.mean(corner_subiti)), 1),
        "cards_m": round(float(np.mean(gialli)), 1)
    }

def _analizza_singolo_match_calcio(ev, df_fd, quota_minima, q_match=None):
    casa, ospite = ev["Casa"], ev["Ospite"]
    xgc, xgt, cf_att, cards_att = 1.42, 1.15, 9.5, 4.1
    pts5_c, pts5_o = 7, 7
    dettaglio_dati = f"Record stagionale ESPN: {casa} ({ev['RecCasa'] or 'N/D'}) vs {ospite} ({ev['RecOspite'] or 'N/D'})."

    if not df_fd.empty and "HomeTeam" in df_fd.columns:
        squadre_fd = list(set(df_fd["HomeTeam"].dropna()).union(set(df_fd["AwayTeam"].dropna())))
        c_fd = normalizza_nome_fd(casa, squadre_fd)
        o_fd = normalizza_nome_fd(ospite, squadre_fd)
        sc = _stats_avanzate_fd(df_fd, c_fd)
        so = _stats_avanzate_fd(df_fd, o_fd)
        if sc and so:
            pts5_c, pts5_o = sc["pts5"], so["pts5"]
            att_c = (sc["rgf5"] * 0.65) + (sc["gf_m"] * 0.35)
            dif_c = (sc["rgs5"] * 0.65) + (sc["gs_m"] * 0.35)
            att_o = (so["rgf5"] * 0.65) + (so["gf_m"] * 0.35)
            dif_o = (so["rgs5"] * 0.65) + (so["gs_m"] * 0.35)

            bonus_forma_c = 1.0 + ((pts5_c - pts5_o) * 0.015)
            bonus_forma_o = 1.0 + ((pts5_o - pts5_c) * 0.015)

            xgc = round(max(0.45, ((att_c + dif_o) / 2.0) * 1.10 * bonus_forma_c), 2)
            xgt = round(max(0.40, ((att_o + dif_c) / 2.0) * 0.92 * bonus_forma_o), 2)
            cf_att = round((sc["cf_m"] + so["cs_m"] + so["cf_m"] + sc["cs_m"]) / 2.0, 1)
            cards_att = round((sc["cards_m"] + so["cards_m"]) / 2.0, 1)
            dettaglio_dati = (
                f"{casa} (Forma L5: {pts5_c}/15 pt | Media: {sc['rgf5']} GF / {sc['rgs5']} GS | Corner: {sc['cf_m']}/gara) vs "
                f"{ospite} (Forma L5: {pts5_o}/15 pt | Media: {so['rgf5']} GF / {so['rgs5']} GS | Corner: {so['cf_m']}/gara)"
            )
    else:
        try:
            w_c = int(str(ev["RecCasa"]).split("-")[0]) if "-" in str(ev["RecCasa"]) else 4
            w_o = int(str(ev["RecOspite"]).split("-")[0]) if "-" in str(ev["RecOspite"]) else 4
            diff = max(-0.45, min(0.45, (w_c - w_o) * 0.08))
            xgc = round(1.48 + diff, 2)
            xgt = round(1.22 - diff * 0.6, 2)
        except Exception:
            pass

    pmf_c = poisson.pmf(range(7), xgc)
    pmf_t = poisson.pmf(range(7), xgt)
    mat = np.outer(pmf_c, pmf_t)

    p1 = float(np.sum(np.tril(mat, -1)) * 100)
    px = float(np.sum(np.diag(mat)) * 100)
    p2 = float(np.sum(np.triu(mat, 1)) * 100)
    p1x, px2 = p1 + px, p2 + px
    gg = float(np.sum(mat[1:, 1:]) * 100)
    o25 = float((1 - sum(mat[i, j] for i in range(7) for j in range(7) if (i + j) <= 2)) * 100)
    mg_2_4 = float(sum(mat[i, j] for i in range(7) for j in range(7) if 2 <= (i + j) <= 4) * 100)
    mg_c_13 = float(sum(pmf_c[1:4]) * 100)
    mg_o_13 = float(sum(pmf_t[1:4]) * 100)
    p_corner_85 = float((1 - poisson.cdf(8, cf_att)) * 100)
    p_cards_35 = float((1 - poisson.cdf(3, cards_att)) * 100)

    q1_mkt = q_match["1"] if (q_match and q_match.get("1")) else round(min(3.60, max(1.42, 94.0 / max(p1, 25.0))), 2)
    q2_mkt = q_match["2"] if (q_match and q_match.get("2")) else round(min(4.20, max(1.50, 94.0 / max(p2, 22.0))), 2)
    qx_mkt = q_match["X"] if (q_match and q_match.get("X")) else round(min(4.00, max(2.90, 94.0 / max(px, 22.0))), 2)
    q1x_mkt = round(1.0 / (1.0 / q1_mkt + 1.0 / qx_mkt) * 0.96, 2)
    qx2_mkt = round(1.0 / (1.0 / q2_mkt + 1.0 / qx_mkt) * 0.96, 2)
    qo25_mkt = q_match["O25"] if (q_match and q_match.get("O25")) else round(min(2.35, max(1.55, 94.0 / max(o25, 38.0))), 2)
    qgg_mkt = q_match["GG"] if (q_match and q_match.get("GG")) else round(min(2.25, max(1.55, 94.0 / max(gg, 38.0))), 2)
    fonte_quota = "💎 REALE" if q_match else "📊 STIMA"

    candidati = []
    if pts5_c >= 6:
        candidati.append((f"1 ({casa})", p1, q1_mkt))
    if pts5_o >= 6:
        candidati.append((f"2 ({ospite})", p2, q2_mkt))
    if pts5_c >= 5:
        candidati.append((f"Doppia Chance 1X ({casa})", p1x, max(1.32, q1x_mkt)))
    if pts5_o >= 5:
        candidati.append((f"Doppia Chance X2 ({ospite})", px2, max(1.35, qx2_mkt)))

    candidati.extend([
        ("Gol (GG)", gg, qgg_mkt),
        ("Over 2.5 Gol", o25, qo25_mkt),
        ("Multigol Partita 2-4", mg_2_4, 1.55),
        (f"Multigol Squadra Casa 1-3 ({casa})", mg_c_13, 1.40),
        (f"Multigol Squadra Ospite 1-3 ({ospite})", mg_o_13, 1.48),
        ("Over 8.5 Calci d'Angolo", p_corner_85, 1.72),
        ("Over 3.5 Cartellini", p_cards_35, 1.75),
    ])

    spiegazione_pro = (
        f"🔍 **STUDIO PARTITA ({casa} vs {ospite}):**\n"
        f"• **Forma & xG Pesati (65% L5 / 35% Stagione):** {dettaglio_dati} -> Stima **{xgc:.2f} xG** vs **{xgt:.2f} xG**.\n"
        f"• **Probabilità Mercati:** 1 ({p1:.1f}% @ {q1_mkt}) | X ({px:.1f}% @ {qx_mkt}) | 2 ({p2:.1f}% @ {q2_mkt}) | Gol ({gg:.1f}% @ {qgg_mkt}) | Over 2.5 ({o25:.1f}% @ {qo25_mkt}) | Corner O8.5 ({p_corner_85:.1f}%)."
    )

    miglior_scelta = None
    miglior_punteggio = -999.0
    for giocata, prob, q_mkt in candidati:
        if prob < 55.0 or q_mkt < max(quota_minima, 1.35):
            continue
        q_equa = round(100.0 / prob, 2)
        edge = round((prob / 100.0 * q_mkt - 1.0) * 100, 1)
        if edge < -2.0:
            continue
        score = prob + (edge * 1.4)
        if score > miglior_punteggio:
            miglior_punteggio = score
            miglior_scelta = {
                "Sport": ev["Campionato"],
                "Data": f"{ev['Giorno']} {ev['DataGiorno']} 🕒 {ev['Ora']}",
                "Partita": ev["Partita"],
                "Giocata IA Consigliata": giocata,
                "Probabilità IA %": round(prob, 1),
                "Quota Equa IA": q_equa,
                "Quota Bookmaker": round(float(q_mkt), 2),
                "Stato Valore": f"{fonte_quota} ({edge:+.1f}%)",
                "Edge %": edge,
                "Motivazione Tecnica IA": spiegazione_pro
            }

    return [miglior_scelta] if miglior_scelta else []

@st.cache_data(ttl=3600)
def genera_pronostici_calcio_potenziato(quota_minima=1.38):
    pal = scarica_palinsesto_espn_calcio()
    da_giocare = [e for e in pal if e["Stato"] == "pre"][:45]
    chiave_odds = carica_chiave_odds()

    leghe_attive = list({e["Campionato"] for e in da_giocare})
    codici_attivi = list({e["CodiceFD"] for e in da_giocare if e["CodiceFD"]})

    quote_reali_cache = {}
    cache_fd = {}

    with ThreadPoolExecutor(max_workers=12) as ex:
        fut_fd = {cod: ex.submit(scarica_storico_fd, cod) for cod in codici_attivi}
        fut_odds = {}
        if chiave_odds:
            for lg in leghe_attive:
                sk = ODDS_SPORT_MAP.get(lg, "")
                if sk:
                    fut_odds[lg] = ex.submit(scarica_quote_reali_sport, chiave_odds, sk)

        for cod, f in fut_fd.items():
            cache_fd[cod] = f.result()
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

        risultati.extend(_analizza_singolo_match_calcio(ev, cache_fd.get(cod, pd.DataFrame()), quota_minima, q_match))

    return sorted(risultati, key=lambda x: x["Probabilità IA %"], reverse=True)


@st.cache_data(ttl=1800)
def genera_pronostici_nba_potenziato(quota_minima=1.38):
    risultati = []
    try:
        df_t = leaguedashteamstats.LeagueDashTeamStats(season="2026-27", timeout=15).get_data_frames()[0]
        df_p = leaguedashplayerstats.LeagueDashPlayerStats(season="2026-27", per_mode_detailed="PerGame", timeout=15).get_data_frames()[0]
        team_map = {int(r["TEAM_ID"]): r for _, r in df_t.iterrows()}
        nome_map = {int(r["TEAM_ID"]): str(r["TEAM_NAME"]) for _, r in df_t.iterrows()}

        oggi_dt = datetime.utcnow() + timedelta(hours=1)
        partite_viste, giocatori_visti = set(), set()

        for offset in range(2):
            g_str = (oggi_dt + timedelta(days=offset)).strftime("%m/%d/%Y")
            etichetta_g = "Oggi" if offset == 0 else "Domani"
            try:
                hdr = scoreboardv2.ScoreboardV2(game_date=g_str, timeout=15).get_data_frames()[0]
            except Exception:
                continue
            if hdr.empty:
                continue

            for _, g in hdr.iterrows():
                gid = g["GAME_ID"]
                if gid in partite_viste or "Final" in str(g.get("GAME_STATUS_TEXT", "")):
                    continue
                partite_viste.add(gid)
                id1, id2 = int(g["HOME_TEAM_ID"]), int(g["VISITOR_TEAM_ID"])
                if id1 not in team_map or id2 not in team_map:
                    continue
                t1, t2 = nome_map[id1], nome_map[id2]
                s1, s2 = team_map[id1], team_map[id2]
                pace = (float(s1.get("PACE", 99)) + float(s2.get("PACE", 99))) / 2.0
                off1, def2 = float(s1.get("OFF_RATING", 112)), float(s2.get("DEF_RATING", 112))
                off2, def1 = float(s2.get("OFF_RATING", 112)), float(s1.get("DEF_RATING", 112))
                net_diff = abs(float(s1.get("NET_RATING", 0)) - float(s2.get("NET_RATING", 0)))

                for tid_curr, off_r, def_opp, opp_name in [(id1, off1, def2, t2), (id2, off2, def1, t1)]:
                    sub_p = df_p[(df_p["TEAM_ID"] == tid_curr) & (df_p["MIN"] >= 25.0) & (df_p["GP"] >= 5)].sort_values(by="PTS", ascending=False).head(4)
                    for _, p in sub_p.iterrows():
                        nome = str(p["PLAYER_NAME"]).strip()
                        if nome in giocatori_visti:
                            continue
                        pts_m, reb_m, ast_m, fg3_m, min_m = float(p.get("PTS", 0)), float(p.get("REB", 0)), float(p.get("AST", 0)), float(p.get("FG3M", 0)), float(p.get("MIN", 0))
                        fattore = (pace / 99.5) * ((off_r + def_opp) / 224.0) * (0.92 if net_diff >= 13.0 else 1.0)

                        miglior_prop = None
                        for prop_lbl, media, dev, q_base, min_l in [
                            ("Punti Over", pts_m, 5.2, 1.85, 12.5),
                            ("Rimbalzi Over", reb_m, 2.5, 1.85, 5.5),
                            ("Assist Over", ast_m, 2.2, 1.88, 4.5),
                            ("Triple Segnate Over", fg3_m, 1.75, 1.90, 1.5),
                        ]:
                            linea = float(int(media * 0.92)) + 0.5
                            if linea < min_l:
                                continue
                            media_att = media * fattore
                            prob = float(norm.cdf((media_att - linea) / dev) * 100.0)
                            q_equa = round(100.0 / max(prob, 1.0), 2)
                            q_mkt = max(q_base, round(q_equa * 1.06, 2))
                            edge = round((prob / 100.0 * q_mkt - 1.0) * 100, 1)
                            if prob >= 56.0 and q_mkt >= max(quota_minima, 1.38) and edge >= 1.5:
                                if not miglior_prop or prob > miglior_prop["Probabilità IA %"]:
                                    mot = (
                                        f"🔍 **ANALISI PLAYER PROP ({nome} — {prop_lbl} {linea}):**\n"
                                        f"• **Proiezione Reale:** Media stagionale di **{media:.1f}** in **{min_m:.1f} min/gara**, proiettata a **{media_att:.1f}** grazie al ritmo gara ({pace:.1f} Pace) contro {opp_name} (DefRtg {def_opp:.1f}).\n"
                                        f"• **Perché questo mercato:** Rispetto agli altri mercati del giocatore (Punti {pts_m:.1f}, Rimbalzi {reb_m:.1f}, Assist {ast_m:.1f}, Triple {fg3_m:.1f}), questa linea offre il margine statistico più solido senza esposizione eccessiva al blowout (Gap NetRtg: {net_diff:.1f})."
                                    )
                                    miglior_prop = {
                                        "Sport": "🏀 NBA Giocatori",
                                        "Data": f"{etichetta_g} {(oggi_dt + timedelta(days=offset)).strftime('%d/%m')}",
                                        "Partita": f"{t1} vs {t2}",
                                        "Giocata IA Consigliata": f"{nome} — {prop_lbl} {linea}",
                                        "Probabilità IA %": round(prob, 1),
                                        "Quota Equa IA": q_equa,
                                        "Quota Bookmaker": q_mkt,
                                        "Stato Valore": f"💎 VALUE (+{edge}%)",
                                        "Edge %": edge,
                                        "Motivazione Tecnica IA": mot,
                                    }
                        if miglior_prop:
                            giocatori_visti.add(nome)
                            risultati.append(miglior_prop)
    except Exception:
        pass
    return sorted(risultati, key=lambda x: x["Probabilità IA %"], reverse=True)

def esegui_scansione_globale(quota_minima=1.38):
    c = genera_pronostici_calcio_potenziato(quota_minima)
    n = genera_pronostici_nba_potenziato(quota_minima)
    tutti = sorted(c + n, key=lambda x: x["Probabilità IA %"], reverse=True)
    st.session_state["ultimi_pronostici"] = tutti
    st.session_state["diagnostica_v2"] = (len(c), len(n))
    st.session_state["ultima_scansione_ts"] = datetime.now().strftime("%H:%M:%S")
    return tutti

def badge_affidabilita(prob):
    p = float(prob)
    if p >= 66.0:
        return f"🟢 😄 Alta Affidabilità ({p:.1f}%)"
    elif p >= 60.0:
        return f"🟡 😐 Media Affidabilità ({p:.1f}%)"
    else:
        return f"🔴 😬 Rischiosa ({p:.1f}%)"
