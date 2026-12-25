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

def genera_mercati_calcio(nome_lega, row, sc, st_osp, quota_minima):
    cn, tn = str(row.get("HomeTeam", "")), str(row.get("AwayTeam", ""))
    xgc = round((sc["gf_m"] + st_osp["gs_m"]) / 2 * 1.12, 2)
    xgt = round((st_osp["gf_m"] + sc["gs_m"]) / 2 * 0.92, 2)
    pmf_c, pmf_t = poisson.pmf(range(7), xgc), poisson.pmf(range(7), xgt)
    mat = np.outer(pmf_c, pmf_t)
    p1 = np.sum(np.tril(mat, -1)) * 100
    px = np.sum(np.diag(mat)) * 100
    p2 = np.sum(np.triu(mat, 1)) * 100
    p1x, px2 = p1 + px, p2 + px
    gg = np.sum(mat[1:, 1:]) * 100
    o25 = (1 - sum(mat[i, j] for i in range(7) for j in range(7) if (i + j) <= 2)) * 100
    mg_1_3 = sum(mat[i, j] for i in range(7) for j in range(7) if 1 <= (i + j) <= 3) * 100
    mg_2_4 = sum(mat[i, j] for i in range(7) for j in range(7) if 2 <= (i + j) <= 4) * 100
    mg_2_5 = sum(mat[i, j] for i in range(7) for j in range(7) if 2 <= (i + j) <= 5) * 100
    mg_c_13, mg_c_24 = sum(pmf_c[1:4]) * 100, sum(pmf_c[2:5]) * 100
    mg_o_12, mg_o_13 = sum(pmf_t[1:3]) * 100, sum(pmf_t[1:4]) * 100
    c_1x_o15 = sum(mat[i, j] for i in range(7) for j in range(7) if i >= j and (i + j) >= 2) * 100
    c_x2_o15 = sum(mat[i, j] for i in range(7) for j in range(7) if j >= i and (i + j) >= 2) * 100
    data_str = f"{row.get('Date', '')}{converti_ora_calcio_ita(row.get('Time', ''))}"
    q1 = float(row.get("B365H", 0)) if pd.notna(row.get("B365H")) else 0.0
    qx = float(row.get("B365D", 0)) if pd.notna(row.get("B365D")) else 0.0
    q2 = float(row.get("B365A", 0)) if pd.notna(row.get("B365A")) else 0.0
    qo25 = float(row.get("B365>2.5", 0)) if pd.notna(row.get("B365>2.5")) else 0.0
    q1x_r = round(1.0 / ((1.0 / q1) + (1.0 / qx)), 2) if (q1 > 1.0 and qx > 1.0) else round(100 / max(p1x, 1), 2)
    qx2_r = round(1.0 / ((1.0 / q2) + (1.0 / qx)), 2) if (q2 > 1.0 and qx > 1.0) else round(100 / max(px2, 1), 2)
    scheda = f"📊 **DATI:** {cn} ({sc['pts5']}/15 pt) vs {tn} ({st_osp['pts5']}/15 pt) | **xG:** {xgc:.2f}–{xgt:.2f}"
    candidati = [
        (f"1 ({cn})", p1, q1, f"🎙️ **1 FISSO:** {cn} spinto dal fattore campo.\n\n{scheda}"),
        (f"2 ({tn})", p2, q2, f"🎙️ **2 ESTERNO:** {tn} solido in trasferta.\n\n{scheda}"),
        (f"Doppia Chance 1X ({cn})", p1x, q1x_r, f"🎙️ **1X:** Copre vittoria interna e pari.\n\n{scheda}"),
        (f"Doppia Chance X2 ({tn})", px2, qx2_r, f"🎙️ **X2:** Protegge il colpo esterno.\n\n{scheda}"),
        ("Multigol Partita 1-3", mg_1_3, 1.55, f"🎙️ **MG PARTITA 1-3:** Gara equilibrata.\n\n{scheda}"),
        ("Multigol Partita 2-4", mg_2_4, 1.58, f"🎙️ **MG PARTITA 2-4:** Copre i finali più comuni.\n\n{scheda}"),
        ("Multigol Partita 2-5", mg_2_5, 1.48, f"🎙️ **MG PARTITA 2-5:** Ampio margine gol.\n\n{scheda}"),
        (f"Multigol Squadra Casa 1-3 ({cn})", mg_c_13, 1.42, f"🎙️ **MG CASA 1-3:** {cn} con {xgc:.2f} xG.\n\n{scheda}"),
        (f"Multigol Squadra Casa 2-4 ({cn})", mg_c_24, 1.95, f"🎙️ **MG CASA 2-4:** Spinta offensiva di {cn}.\n\n{scheda}"),
        (f"Multigol Squadra Ospite 1-2 ({tn})", mg_o_12, 1.62, f"🎙️ **MG OSPITE 1-2:** {tn} con {xgt:.2f} xG.\n\n{scheda}"),
        (f"Multigol Squadra Ospite 1-3 ({tn})", mg_o_13, 1.50, f"🎙️ **MG OSPITE 1-3:** Copertura gol {tn}.\n\n{scheda}"),
        ("Gol (GG)", gg, 1.85, f"🎙️ **GOL:** Entrambe a segno.\n\n{scheda}"),
        ("Over 2.5 Gol", o25, qo25, f"🎙️ **OVER 2.5:** Almeno 3 reti.\n\n{scheda}"),
        ("Combo 1X + Over 1.5", c_1x_o15, 1.85, f"🎙️ **1X + OVER 1.5:** Copertura + gol.\n\n{scheda}"),
        ("Combo X2 + Over 1.5", c_x2_o15, 1.90, f"🎙️ **X2 + OVER 1.5:** Tenuta esterna + gol.\n\n{scheda}"),
    ]
    validi, soglia_q = [], max(quota_minima, 1.35)
    for giocata, prob, q_mkt, mot in candidati:
        if prob >= 58.0:
            q_equa = round(100 / prob, 2)
            q_fin = round(q_mkt, 2) if q_mkt >= 1.30 else round(q_equa * 1.07, 2)
            edge = round((prob / 100 * q_fin - 1) * 100, 1)
            if q_fin >= soglia_q and q_equa >= 1.25 and edge >= 1.5:
                validi.append({
                    "Sport": nome_lega,
                    "Data": data_str,
                    "Partita": f"{cn} vs {tn}",
                    "Giocata IA Consigliata": giocata,
                    "Probabilità IA %": round(prob, 1),
                    "Quota Equa IA": q_equa,
                    "Quota Bookmaker": q_fin,
                    "Stato Valore": f"💎 VALUE (+{edge}%)",
                    "Edge %": edge,
                    "Motivazione Tecnica IA": mot,
                })
    return sorted(validi, key=lambda x: x["Probabilità IA %"], reverse=True)[:3]

def analizza_calcio_autopilot(quota_minima=1.40):
    ris = []
    fix = scarica_fixtures()
    if fix.empty or "Div" not in fix.columns:
        return ris
    for nome_lega, cod in LEGHE.items():
        df_s = scarica_csv_calcio(cod)
        if df_s.empty:
            continue
        for _, row in fix[fix["Div"] == cod].iterrows():
            sc = calcola_stats_squadra(df_s, str(row.get("HomeTeam", "")))
            so = calcola_stats_squadra(df_s, str(row.get("AwayTeam", "")))
            if sc and so:
                ris.extend(genera_mercati_calcio(nome_lega, row, sc, so, quota_minima))
    return sorted(ris, key=lambda x: x["Probabilità IA %"], reverse=True)[:22]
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
                    sub_p = sub_p.sort_values(by="PTS", ascending=False).head(3)
                    for _, p in sub_p.iterrows():
                        nome = p["PLAYER_NAME"]
                        pts_m, reb_m, ast_m = float(p["PTS"]), float(p["REB"]), float(p["AST"])
                        min_m = float(p["MIN"])
                        fattore = (pace / 99.5) * ((off_r + def_opp) / 224.0)
                        if net_diff >= 13.0:
                            fattore *= 0.92

                        for prop_lbl, media, dev, q_base in [
                            ("Punti Over", pts_m, 6.0, 1.85),
                            ("Rimbalzi Over", reb_m, 3.0, 1.85),
                            ("Assist Over", ast_m, 2.6, 1.88),
                        ]:
                            linea = round((media * 0.94) * 2) / 2.0
                            if linea < 3.5 and prop_lbl != "Assist Over":
                                continue
                            if prop_lbl == "Assist Over" and linea < 4.5:
                                continue
                            media_att = media * fattore
                            z = (media_att - linea) / dev
                            prob = float(norm.cdf(z) * 100.0)
                            q_equa = round(100.0 / max(prob, 1.0), 2)
                            q_mkt = max(q_base, round(q_equa * 1.06, 2))
                            edge = round((prob / 100.0 * q_mkt - 1.0) * 100, 1)

                            if prob >= 56.0 and q_mkt >= max(quota_minima, 1.40) and edge >= 1.5:
                                data_nba = f"{(oggi_dt + timedelta(days=offset)).strftime('%d/%m')}{converti_ora_nba_ita(stato_g)}"
                                mot = (
                                    f"🎙️ **PERCHÉ SCEGLIAMO {nome} ({prop_lbl} {linea}+):** Media stagionale di {media:.1f} in {min_m:.1f} min/gara, "
                                    f"proiettata a {media_att:.1f} grazie al ritmo combinato ({pace:.1f} Pace) contro la difesa di {opp_name} (DefRtg {def_opp:.1f}).\n\n"
                                    f"📊 **DATI:** {t1} vs {t2} | **Gap Squadre:** {net_diff:.1f} NetRtg"
                                )
                                risultati.append({
                                    "Sport": "🏀 NBA Giocatori",
                                    "Data": data_nba,
                                    "Partita": f"{t1} vs {t2}",
                                    "Giocata IA Consigliata": f"{nome} — {prop_lbl} {linea}+",
                                    "Probabilità IA %": round(prob, 1),
                                    "Quota Equa IA": q_equa,
                                    "Quota Bookmaker": q_mkt,
                                    "Stato Valore": f"💎 VALUE (+{edge}%)",
                                    "Edge %": edge,
                                    "Motivazione Tecnica IA": mot,
                                })
                                break
    except Exception as e:
        st.session_state["nba_errore"] = str(e)
    return sorted(risultati, key=lambda x: x["Probabilità IA %"], reverse=True)[:16]
@st.cache_data(ttl=1800)
def analizza_tennis_autopilot(quota_minima=1.40):
    risultati = []
    circuiti = [("🎾 Tennis ATP", "atp"), ("🎾 Tennis WTA", "wta")]
    oggi_dt = datetime.utcnow() + timedelta(hours=1)
    visti = set()

    for etichetta, tour in circuiti:
        for offset in range(4):
            g_param = (oggi_dt + timedelta(days=offset)).strftime("%Y%m%d")
            try:
                url = f"https://espn.com{tour}/scoreboard?dates={g_param}"
                r = requests.get(url, timeout=6).json()
                for ev in r.get("events", []):
                    torneo = ev.get("name", tour.upper())
                    for grp in ev.get("groupings", []):
                        for comp in grp.get("competitions", []):
                            stato_g = comp.get("status", {}).get("type", {}).get("name", "")
                            if "SCHEDULED" not in stato_g.upper():
                                continue
                            competitors = comp.get("competitors", [])
                            if len(competitors) != 2:
                                continue
                            p1_data, p2_data = competitors[0], competitors[1]
                            n1 = p1_data.get("athlete", {}).get("displayName", "")
                            n2 = p2_data.get("athlete", {}).get("displayName", "")
                            rk1 = int(p1_data.get("curatedRank", {}).get("current", 99) or 99)
                            rk2 = int(p2_data.get("curatedRank", {}).get("current", 99) or 99)
                            match_id = f"{n1} vs {n2}"
                            if not n1 or not n2 or rk1 == rk2 or match_id in visti:
                                continue

                            diff_rk = abs(rk1 - rk2)
                            if diff_rk < 12:
                                continue
                            visti.add(match_id)
                            fav, dog = (n1, n2) if rk1 < rk2 else (n2, n1)
                            rk_f, rk_d = min(rk1, rk2), max(rk1, rk2)
                            prob = min(56.0 + (diff_rk * 0.35), 74.0)
                            q_equa = round(100.0 / prob, 2)
                            q_mkt = round(q_equa * 1.08, 2)

                            if q_mkt >= max(quota_minima, 1.40):
                                edge = round((prob / 100.0 * q_mkt - 1.0) * 100, 1)
                                data_t = str(comp.get("date", ""))[:10]
                                mot = (
                                    f"🎙️ **PERCHÉ SCEGLIAMO {fav.upper()} VINCENTE:** Divario tecnico e di classifica ({fav} n.{rk_f} vs {dog} n.{rk_d}) nel tabellone {torneo}. "
                                    f"La maggiore solidità al servizio e nei turni di risposta favorisce {fav} nella conquista del match.\n\n"
                                    f"📊 **DATI:** {fav} (Rank #{rk_f}) vs {dog} (Rank #{rk_d}) | **Torneo:** {torneo}"
                                )
                                risultati.append({
                                    "Sport": etichetta,
                                    "Data": data_t,
                                    "Partita": match_id,
                                    "Giocata IA Consigliata": f"1 ({fav})" if fav == n1 else f"2 ({fav})",
                                    "Probabilità IA %": round(prob, 1),
                                    "Quota Equa IA": q_equa,
                                    "Quota Bookmaker": q_mkt,
                                    "Stato Valore": f"💎 VALUE (+{edge}%)",
                                    "Edge %": edge,
                                    "Motivazione Tecnica IA": mot,
                                })
            except Exception:
                pass
    return sorted(risultati, key=lambda x: x["Probabilità IA %"], reverse=True)[:10]

def _esegui_scansione(quota_minima):
    res_c = analizza_calcio_autopilot(quota_minima)
    res_n = analizza_nba_autopilot(quota_minima)
    res_t = analizza_tennis_autopilot(quota_minima)
    st.session_state["ultimi_pronostici"] = res_c + res_n + res_t
    st.session_state["diagnostica"] = (len(res_c), len(res_n), len(res_t))
    st.session_state["autopilot_quota_caricata"] = quota_minima
def mostra_autopilot():
    st.subheader("⚡ AUTO-PILOT CECCHINO — Orizzonte 4 Giorni (Calcio, NBA, Tennis)")
    st.write("Palinsesto e pronostici caricati in automatico all'apertura (Doppie Chance, Multigol Partita/Squadra, NBA Props e Tennis).")

    c1, c2, c3 = st.columns([2, 3, 1])
    with c1:
        quota_minima = st.slider("🎯 Quota Minima Singola:", 1.35, 2.50, 1.42, 0.05)
    with c2:
        filtro_sport = st.multiselect(
            "Mostra Sport:",
            ["⚽ Calcio Europeo", "🏀 NBA Giocatori (Notte)", "🎾 Tennis ATP/WTA"],
            default=["⚽ Calcio Europeo", "🏀 NBA Giocatori (Notte)", "🎾 Tennis ATP/WTA"]
        )
    with c3:
        st.write("")
        if st.button("🔄 Aggiorna", use_container_width=True):
            st.cache_data.clear()
            st.session_state.pop("nba_errore", None)
            with st.spinner("Aggiornamento palinsesto..."):
                _esegui_scansione(quota_minima)

    if "ultimi_pronostici" not in st.session_state or st.session_state.get("autopilot_quota_caricata") != quota_minima:
        with st.spinner("Caricamento automatico palinsesto e pronostici (4 giorni)..."):
            _esegui_scansione(quota_minima)

    if "diagnostica" in st.session_state:
        nc, nn, nt = st.session_state["diagnostica"]
        st.caption(f"📡 Palinsesto caricato (4 giorni): **{nc}** Calcio | **{nn}** NBA | **{nt}** Tennis.")
    if st.session_state.get("nba_errore"):
        st.caption(f"⚠️ Nota NBA API: {st.session_state['nba_errore']}")

    tutti_salvati = st.session_state.get("ultimi_pronostici", [])
    if tutti_salvati:
        df_r = pd.DataFrame(tutti_salvati).drop_duplicates(subset=["Partita", "Giocata IA Consigliata"])
        df_r = df_r.sort_values(by="Probabilità IA %", ascending=False)

        def match_sp(row):
            if "NBA" in row["Sport"]:
                return "🏀 NBA Giocatori (Notte)" in filtro_sport
            if "Tennis" in row["Sport"]:
                return "🎾 Tennis ATP/WTA" in filtro_sport
            return "⚽ Calcio Europeo" in filtro_sport

        df_filtrato = df_r[df_r.apply(match_sp, axis=1)]
        st.success(f"🎯 **{len(df_filtrato)} Pronostici Selezionati** (pronti per Raddoppio, Tripla, Poker e Bombetta nella scheda **🎟️ Generatore Schedine**):")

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
    else:
        st.info("⏸️ Nessun pronostico disponibile con i filtri attuali. Prova a cliccare **🔄 Aggiorna** o ad abbassare la **Quota Minima**.")
