import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from nba_api.stats.endpoints import leaguedashteamstats, leaguedashplayerstats, scoreboardv2
from scipy.stats import norm

@st.cache_data(ttl=3600)
def dati_nba_sq():
    s1 = leaguedashteamstats.LeagueDashTeamStats(measure_type_detailed_defense='Advanced', season='2026-27').get_data_frames()[0]
    s2 = leaguedashteamstats.LeagueDashTeamStats(measure_type_detailed_defense='Advanced', season='2026-27', last_n_games=10).get_data_frames()[0]
    return pd.merge(s1, s2[['TEAM_ID', 'OFF_RATING', 'DEF_RATING', 'PACE']], on='TEAM_ID', suffixes=('', '_L10'))

@st.cache_data(ttl=3600)
def dati_nba_pl():
    p1 = leaguedashplayerstats.LeagueDashPlayerStats(per_mode_detailed='PerGame', season='2026-27').get_data_frames()[0]
    p2 = leaguedashplayerstats.LeagueDashPlayerStats(per_mode_detailed='PerGame', season='2026-27', last_n_games=10).get_data_frames()[0]
    df = pd.merge(p1[['PLAYER_ID', 'PLAYER_NAME', 'TEAM_ID', 'TEAM_ABBREVIATION', 'MIN', 'PTS', 'REB', 'AST']],
                  p2[['PLAYER_ID', 'PTS', 'REB', 'AST']], on='PLAYER_ID', suffixes=('', '_L10'), how='left').fillna(0)
    return df[df['MIN'] >= 12.0]

@st.cache_data(ttl=1800)
def calendario_nba_oggi(id_to_name):
    partite = []
    for delta in range(2):
        data_str = (datetime.now() + timedelta(days=delta)).strftime('%Y-%m-%d')
        try:
            sb = scoreboardv2.ScoreboardV2(game_date=data_str).get_data_frames()[0]
            for _, r in sb.iterrows():
                c_name = id_to_name.get(r['HOME_TEAM_ID'])
                t_name = id_to_name.get(r['VISITOR_TEAM_ID'])
                if c_name and t_name:
                    etichetta = f"📅 {data_str} | 🏠 {c_name} vs ✈️ {t_name}"
                    if etichetta not in [p[0] for p in partite]:
                        partite.append((etichetta, c_name, t_name))
        except:
            pass
    return partite

def mostra_modulo_nba():
    st.subheader("🏀 Modulo NBA — Scanner Automatico & Player Props")
    try:
        df_t = dati_nba_sq()
        df_p = dati_nba_pl()
        id_to_name = dict(zip(df_t['TEAM_ID'], df_t['TEAM_NAME']))
        sq = sorted(df_t['TEAM_NAME'].unique())
        partite_live = calendario_nba_oggi(id_to_name)

        # SCANNER AUTOMATICO DEL GIORNO
        if partite_live:
            with st.expander(f"🔍 SCANNER AUTOMATICO: Analizza tutte le {len(partite_live)} partite NBA in calendario", expanded=False):
                if st.button("⚡ Avvia Scansione Rapida Turno NBA"):
                    risultati_scan = []
                    ml = df_t['OFF_RATING'].mean()
                    for etich, c_n, t_n in partite_live:
                        tc = df_t[df_t['TEAM_NAME'] == c_n].iloc[0]
                        tt = df_t[df_t['TEAM_NAME'] == t_n].iloc[0]
                        oc = tc['OFF_RATING']*0.6 + tc['OFF_RATING_L10']*0.4
                        dc = tc['DEF_RATING']*0.6 + tc['DEF_RATING_L10']*0.4
                        ot = tt['OFF_RATING']*0.6 + tt['OFF_RATING_L10']*0.4
                        dt = tt['DEF_RATING']*0.6 + tt['DEF_RATING_L10']*0.4
                        pm = ((tc['PACE']*0.6 + tc['PACE_L10']*0.4) + (tt['PACE']*0.6 + tt['PACE_L10']*0.4)) / 2
                        pts_c = ((oc * dt) / ml) * (pm / 100) + 2.5
                        pts_t = ((ot * dc) / ml) * (pm / 100)
                        p1 = norm.cdf((pts_c - pts_t) / 12.0) * 100
                        fav = f"1 ({c_n}) {p1:.1f}%" if p1 >= 50 else f"2 ({t_n}) {100-p1:.1f}%"
                        risultati_scan.append({
                            "Partita": f"{c_n} vs {t_n}",
                            "Punti Stimati": f"{pts_c:.0f} - {pts_t:.0f}",
                            "Totale IA": round(pts_c + pts_t, 1),
                            "Favorita IA": fav
                        })
                    st.dataframe(pd.DataFrame(risultati_scan), use_container_width=True, hide_index=True)

        if partite_live:
            scelta_cal = st.selectbox("Seleziona partita dal Calendario NBA:", ["--- Selezione Manuale ---"] + [p[0] for p in partite_live])
        else:
            scelta_cal = "--- Selezione Manuale ---"

        if scelta_cal != "--- Selezione Manuale ---":
            match_scelto = [p for p in partite_live if p[0] == scelta_cal][0]
            casa, trasf = match_scelto[1], match_scelto[2]
        else:
            c1, c2 = st.columns(2)
            casa = c1.selectbox("🏠 Squadra di Casa", sq, index=0)
            trasf = c2.selectbox("✈️ Squadra in Trasferta", sq, index=1)

        if casa == trasf:
            st.warning("⚠️ Seleziona due squadre diverse!"); return

        tc = df_t[df_t['TEAM_NAME'] == casa].iloc[0]
        tt = df_t[df_t['TEAM_NAME'] == trasf].iloc[0]
        t1, t2 = st.tabs(["🏆 Analisi Partita & Quote Betpassion", "⛹️ Mercato Giocatori (Player Props)"])

        with t1:
            q1, q2, qh, qou = st.columns(4)
            b1 = q1.number_input("Quota Betpassion 1 (Casa)", 1.01, 20.0, 1.85, 0.05)
            b2 = q2.number_input("Quota Betpassion 2 (Trasf)", 1.01, 20.0, 1.95, 0.05)
            hand = qh.number_input("Linea Handicap Casa", -30.0, 30.0, -2.5, 0.5)
            ou = qou.number_input("Linea Under/Over Punti", 180.0, 260.0, 224.5, 0.5)

            if st.button("🚀 Analizza Match con IA", type="primary"):
                oc = tc['OFF_RATING']*0.6 + tc['OFF_RATING_L10']*0.4
                dc = tc['DEF_RATING']*0.6 + tc['DEF_RATING_L10']*0.4
                pc = tc['PACE']*0.6 + tc['PACE_L10']*0.4
                ot = tt['OFF_RATING']*0.6 + tt['OFF_RATING_L10']*0.4
                dt = tt['DEF_RATING']*0.6 + tt['DEF_RATING_L10']*0.4
                pt = tt['PACE']*0.6 + tt['PACE_L10']*0.4
                pm = (pc + pt) / 2
                ml = df_t['OFF_RATING'].mean()
                pts_c = ((oc * dt) / ml) * (pm / 100) + 2.5
                pts_t = ((ot * dc) / ml) * (pm / 100)
                tot, scarto = pts_c + pts_t, pts_c - pts_t
                p1 = norm.cdf(scarto / 12.0) * 100
                ph = norm.cdf((scarto + hand) / 12.0) * 100
                pov = (1 - norm.cdf((ou - tot) / 16.0)) * 100

                m1, m2, m3, m4 = st.columns(4)
                m1.metric(f"Punti {casa}", f"{pts_c:.1f}")
                m2.metric(f"Punti {trasf}", f"{pts_t:.1f}")
                m3.metric("Totale Punti IA", f"{tot:.1f}", f"{tot - ou:+.1f} vs Linea")
                m4.metric("Margine Stimato", f"{casa[:3].upper()} {scarto:+.1f}")

                st.markdown("### 💡 Giocate Consigliate per Betpassion")
                cons = []
                if (100/p1) < b1 and p1 >= 55: cons.append(f"🔥 **VALUE BET Casa (1)**: Prob {p1:.1f}% (Quota Reale IA {100/p1:.2f} vs Betpassion {b1:.2f})")
                elif (100/(100-p1)) < b2 and (100-p1) >= 55: cons.append(f"🔥 **VALUE BET Trasferta (2)**: Prob {100-p1:.1f}% (Quota Reale IA {100/(100-p1):.2f} vs Betpassion {b2:.2f})")
                elif p1 >= 65: cons.append(f"✅ **Vincente: {casa}** — Probabilità IA {p1:.1f}%")
                elif (100-p1) >= 65: cons.append(f"✅ **Vincente: {trasf}** — Probabilità IA {100-p1:.1f}%")
                if ph >= 60: cons.append(f"🎯 **Handicap {casa} ({hand:+.1f})** — Probabilità IA {ph:.1f}%")
                elif (100-ph) >= 60: cons.append(f"🎯 **Handicap {trasf} ({-hand:+.1f})** — Probabilità IA {100-ph:.1f}%")
                if pov >= 60: cons.append(f"📈 **OVER {ou}** — Probabilità IA {pov:.1f}%")
                elif (100-pov) >= 60: cons.append(f"📉 **UNDER {ou}** — Probabilità IA {100-pov:.1f}%")
                for c in cons: st.success(c)
                if not cons: st.info("⚖️ Partita equilibrata rispetto alle linee inserite.")

        with t2:
            gm = df_p[df_p['TEAM_ID'].isin([tc['TEAM_ID'], tt['TEAM_ID']])].sort_values(by='PTS', ascending=False)
            nomi = [f"{r['PLAYER_NAME']} ({r['TEAM_ABBREVIATION']})" for _, r in gm.iterrows()]
            scelta = st.selectbox("Seleziona giocatore:", nomi)
            gr = gm[gm['PLAYER_NAME'] == scelta.split(" (")[0]].iloc[0]
            avv = tt if gr['TEAM_ID'] == tc['TEAM_ID'] else tc
            sq_g = tc if gr['TEAM_ID'] == tc['TEAM_ID'] else tt
            pm = (sq_g['PACE'] + avv['PACE']) / 2
            molt = (avv['DEF_RATING'] / df_t['DEF_RATING'].mean()) * (pm / df_t['PACE'].mean())
            pts_p = (gr['PTS']*0.55 + gr['PTS_L10']*0.45) * molt
            reb_p = (gr['REB']*0.55 + gr['REB_L10']*0.45) * (pm / df_t['PACE'].mean())
            ast_p = (gr['AST']*0.55 + gr['AST_L10']*0.45) * molt
            pra_p = pts_p + reb_p + ast_p

            p1, p2, p3, p4 = st.columns(4)
            p1.metric("Punti Stimati", f"{pts_p:.1f}", f"L10: {gr['PTS_L10']:.1f}")
            p2.metric("Rimbalzi Stimati", f"{reb_p:.1f}", f"L10: {gr['REB_L10']:.1f}")
            p3.metric("Assist Stimati", f"{ast_p:.1f}", f"L10: {gr['AST_L10']:.1f}")
            p4.metric("Punti+Rimb+Ass", f"{pra_p:.1f}")

            cm1, cm2 = st.columns(2)
            merc = cm1.selectbox("Mercato Giocatore", ["Punti", "Rimbalzi", "Assist", "Punti + Rimbalzi + Assist"])
            linea = cm2.number_input("Linea Betpassion", 0.5, 80.0, round(pts_p - 0.5, 1) if pts_p > 1 else 5.5, 0.5)
            val, sd = (pts_p, 6.5) if merc == "Punti" else ((reb_p, 3.0) if merc == "Rimbalzi" else ((ast_p, 2.5) if merc == "Assist" else (pra_p, 8.5)))
            pov_g = (1 - norm.cdf((linea - val) / sd)) * 100
            r1, r2 = st.columns(2)
            r1.info(f"**OVER {linea} {merc}**: **{pov_g:.1f}%** (Quota Equa: {100/pov_g:.2f})")
            r2.info(f"**UNDER {linea} {merc}**: **{100-pov_g:.1f}%** (Quota Equa: {100/(100-pov_g):.2f})")
    except Exception as e:
        st.error(f"Errore server NBA: {e}")

