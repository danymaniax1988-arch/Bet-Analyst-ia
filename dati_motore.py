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
        r = requests.get(url, timeout=5).json()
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
    with ThreadPoolExecutor(max_workers=10) as ex:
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
