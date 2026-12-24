
import streamlit as st
import pandas as pd
import numpy as np
from scipy.stats import poisson

DOMINIO = "https://football-data.co.uk"
PERCORSO = "/mmz4281/2627/"
BASE = DOMINIO + PERCORSO
URL_FIXTURES = DOMINIO + "/fixtures.csv"

CODICI_LEGA = {
    "🇮🇹 Serie A": "I1",
    "🇮🇹 Serie B": "I2",
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League": "E0",
    "🏴󠁧󠁢󠁥󠁮󠁧󠁿 Championship": "E1",
    "🇪🇸 La Liga": "SP1",
    "🇩🇪 Bundesliga": "D1",
    "🇫🇷 Ligue 1": "F1",
    "🇳🇱 Eredivisie (Olanda)": "N1",
    "🇵🇹 Liga Portugal": "P1",
    "🇧🇪 Pro League (Belgio)": "B1",
    "🇹🇷 Super Lig (Turchia)": "T1",
    "🏴󠁧󠁢󠁳󠁣󠁴󠁿 Premiership (Scozia)": "SC0"
}

@st.cache_data(ttl=3600)
def carica_campionato(codice):
    df = pd.read_csv(BASE + codice + ".csv")
    col_base = ['Date', 'HomeTeam', 'AwayTeam', 'FTHG', 'FTAG', 'FTR']
    col_extra = [c for c in ['HC', 'AC', 'HY', 'AY'] if c in df.columns]
    return df[col_base + col_extra].dropna(subset=col_base)

@st.cache_data(ttl=1800)
def carica_tutti_calendari():
    try:
        return pd.read_csv(URL_FIXTURES)
    except:
        return pd.DataFrame()

def calcola_forza(df):
    mc, mt = df['FTHG'].mean(), df['FTAG'].mean()
    ha_cor = 'HC' in df.columns and 'AC' in df.columns
    ha_car = 'HY' in df.columns and 'AY' in df.columns
    m_hc = df['HC'].mean() if ha_cor else 5.0
    m_ac = df['AC'].mean() if ha_cor else 4.5
    m_hy = df['HY'].mean() if ha_car else 2.0
    m_ay = df['AY'].mean() if ha_car else 2.2

    squadre = sorted(list(set(df['HomeTeam'].unique()) | set(df['AwayTeam'].unique())))
    stats = {}
    for sq in squadre:
        c_df = df[df['HomeTeam'] == sq]
        t_df = df[df['AwayTeam'] == sq]
        rec = df[(df['HomeTeam'] == sq) | (df['AwayTeam'] == sq)].tail(5)
        gf_r, gs_r = 0, 0
        for _, r in rec.iterrows():
            if r['HomeTeam'] == sq:
                gf_r += r['FTHG']; gs_r += r['FTAG']
            else:
                gf_r += r['FTAG']; gs_r += r['FTHG']
        n_r = max(len(rec), 1)
        f_att = (gf_r / n_r) / ((mc + mt) / 2)
        f_dif = (gs_r / n_r) / ((mc + mt) / 2)
        ac = (c_df['FTHG'].mean() / mc) if len(c_df) > 0 else 1.0
        dc = (c_df['FTAG'].mean() / mt) if len(c_df) > 0 else 1.0
        at = (t_df['FTAG'].mean() / mt) if len(t_df) > 0 else 1.0
        dt = (t_df['FTHG'].mean() / mc) if len(t_df) > 0 else 1.0
        tot_g = max(len(c_df) + len(t_df), 1)

        c_fatti = ((c_df['HC'].mean() if len(c_df) > 0 else m_hc) + (t_df['AC'].mean() if len(t_df) > 0 else m_ac)) / 2 if ha_cor else 0
        c_subiti = ((c_df['AC'].mean() if len(c_df) > 0 else m_ac) + (t_df['HC'].mean() if len(t_df) > 0 else m_hc)) / 2 if ha_cor else 0
        y_fatti = ((c_df['HY'].mean() if len(c_df) > 0 else m_hy) + (t_df['AY'].mean() if len(t_df) > 0 else m_ay)) / 2 if ha_car else 0

        stats[sq] = {
            'att_c': ac * 0.7 + f_att * 0.3, 'dif_c': dc * 0.7 + f_dif * 0.3,
            'att_t': at * 0.7 + f_att * 0.3, 'dif_t': dt * 0.7 + f_dif * 0.3,
            'gf_pg': round((c_df['FTHG'].sum() + t_df['FTAG'].sum()) / tot_g, 2),
            'gs_pg': round((c_df['FTAG'].sum() + t_df['FTHG'].sum()) / tot_g, 2),
            'forma': f"{int(gf_r)} GF / {int(gs_r)} GS",
            'corner_pg': round(c_fatti + c_subiti, 1) if ha_cor else 0,
            'cart_pg': round(y_fatti, 2) if ha_car else 0
        }
    return stats, mc, mt, ha_cor, ha_car

def poisson_calcio(xg_c, xg_t):
    m = np.zeros((7, 7))
    for i in range(7):
        for j in range(7):
            m[i, j] = poisson.pmf(i, xg_c) * poisson.pmf(j, xg_t)
    p1 = np.sum(np.tril(m, -1)) * 100
    px = np.sum(np.diag(m)) * 100
    p2 = np.sum(np.triu(m, 1)) * 100
    gg = np.sum(m[1:, 1:]) * 100
    u15 = sum(m[i, j] for i in range(7) for j in range(7) if i + j <= 1) * 100
    u25 = sum(m[i, j] for i in range(7) for j in range(7) if i + j <= 2) * 100
    u35 = sum(m[i, j] for i in range(7) for j in range(7) if i + j <= 3) * 100
    ris = sorted([(f"{i}-{j}", m[i, j] * 100) for i in range(7) for j in range(7)], key=lambda x: x[1], reverse=True)
    return {'1': p1, 'X': px, '2': p2, '1X': p1+px, 'X2': px+p2, '12': p1+p2, 'GG': gg, 'NG': 100-gg,
            'O15': 100-u15, 'U15': u15, 'O25': 100-u25, 'U25': u25, 'O35': 100-u35, 'U35': u35, 'top': ris[:4]}
def mostra_modulo_calcio():
    st.subheader("⚽ Modulo Calcio — Scanner Globale Europa, Corner & Cartellini")
    fix_all = carica_tutti_calendari()

    with st.expander("🌍 SCANNER GLOBALE: Analizza TUTTI i Top Campionati Europei in un clic", expanded=False):
        if st.button("🚀 Scansiona TUTTA Europa Adesso", type="primary"):
            if fix_all.empty:
                st.warning("Nessuna partita in calendario trovata al momento.")
            else:
                righe_europa = []
                barra = st.progress(0)
                leghe_lista = list(CODICI_LEGA.items())
                for idx, (nome_lega, cod) in enumerate(leghe_lista):
                    barra.progress((idx + 1) / len(leghe_lista))
                    fix_l = fix_all[fix_all['Div'] == cod]
                    if not fix_l.empty:
                        try:
                            df_l = carica_campionato(cod)
                            st_l, mc, mt, _, _ = calcola_forza(df_l)
                            for _, row in fix_l.iterrows():
                                cn, tn = row['HomeTeam'], row['AwayTeam']
                                if cn in st_l and tn in st_l:
                                    xgc = st_l[cn]['att_c'] * st_l[tn]['dif_t'] * mc
                                    xgt = st_l[tn]['att_t'] * st_l[cn]['dif_c'] * mt
                                    rs = poisson_calcio(xgc, xgt)
                                    opzioni = [
                                        ("1 (" + cn + ")", rs['1']),
                                        ("2 (" + tn + ")", rs['2']),
                                        ("Over 2.5", rs['O25']),
                                        ("Under 2.5", rs['U25']),
                                        ("Gol (GG)", rs['GG']),
                                        ("NoGol (NG)", rs['NG']),
                                        ("1X", rs['1X']),
                                        ("X2", rs['X2'])
                                    ]
                                    migliore = max(opzioni, key=lambda x: x[1])
                                    righe_europa.append({
                                        "Campionato": nome_lega,
                                        "Data": row['Date'],
                                        "Partita": f"{cn} vs {tn}",
                                        "1 / X / 2": f"{rs['1']:.0f}% / {rs['X']:.0f}% / {rs['2']:.0f}%",
                                        "Giocata Top IA": migliore[0],
                                        "Probabilità %": round(migliore[1], 1)
                                    })
                        except:
                            pass
                barra.empty()
                if righe_europa:
                    df_eu = pd.DataFrame(righe_europa).sort_values(by="Probabilità %", ascending=False)
                    st.success(f"✅ Analizzate **{len(df_eu)} partite** nei campionati europei!")
                    st.dataframe(df_eu, use_container_width=True, hide_index=True)
                else:
                    st.info("Nessun match imminente in calendario nei campionati selezionati.")

    st.markdown("---")
    mod = st.radio("Analisi Singola Partita:", ["🏆 Campionato Nazionale", "🇪🇺 Coppe Europee (Champions / Europa / Conference)"], horizontal=True)
    try:
        if "Campionato" in mod:
            lega = st.selectbox("Seleziona Campionato:", list(CODICI_LEGA.keys()))
            cod = CODICI_LEGA[lega]
            df = carica_campionato(cod)
            stats, mc, mt, ha_cor, ha_car = calcola_forza(df)
            sq_list = sorted(list(stats.keys()))

            cal_partite = []
            if not fix_all.empty:
                for _, r in fix_all[fix_all['Div'] == cod].iterrows():
                    cal_partite.append((f"📅 {r['Date']} | 🏠 {r['HomeTeam']} vs ✈️ {r['AwayTeam']}", r['HomeTeam'], r['AwayTeam']))

            if cal_partite:
                scelta_p = st.selectbox("Scegli partita in calendario:", ["--- Selezione Manuale ---"] + [p[0] for p in cal_partite])
            else:
                scelta_p = "--- Selezione Manuale ---"

            if scelta_p != "--- Selezione Manuale ---":
                m_sel = [p for p in cal_partite if p[0] == scelta_p][0]
                sq_c, sq_t = m_sel[1], m_sel[2]
            else:
                c1, c2 = st.columns(2)
                sq_c = c1.selectbox("🏠 Squadra di Casa", sq_list, index=0)
                sq_t = c2.selectbox("✈️ Squadra in Trasferta", sq_list, index=1)
            st_c, st_t = stats[sq_c], stats[sq_t]
        else:
            c1, c2 = st.columns(2)
            l_c = c1.selectbox("Campionato Casa:", list(CODICI_LEGA.keys()), index=0)
            s1, _, _, hc1, hy1 = calcola_forza(carica_campionato(CODICI_LEGA[l_c]))
            sq_c = c1.selectbox("🏠 Squadra di Casa:", sorted(list(s1.keys())), index=0)
            l_t = c2.selectbox("Campionato Trasferta:", list(CODICI_LEGA.keys()), index=2)
            s2, _, _, hc2, hy2 = calcola_forza(carica_campionato(CODICI_LEGA[l_t]))
            sq_t = c2.selectbox("✈️ Squadra in Trasferta:", sorted(list(s2.keys())), index=0)
            st_c, st_t, mc, mt = s1[sq_c], s2[sq_t], 1.52, 1.22
            ha_cor, ha_car = (hc1 and hc2), (hy1 and hy2)

        if sq_c == sq_t:
            st.warning("⚠️ Seleziona due squadre diverse!"); return

        st.markdown("##### ⚙️ Quote **Betpassion** (per calcolo Value Bet):")
        q1, qx, q2, qo25, qgg = st.columns(5)
        b_1 = q1.number_input("Quota 1", 1.01, 30.0, 2.00, 0.05)
        b_x = qx.number_input("Quota X", 1.01, 30.0, 3.40, 0.05)
        b_2 = q2.number_input("Quota 2", 1.01, 30.0, 3.60, 0.05)
        b_o25 = qo25.number_input("Quota Over 2.5", 1.01, 15.0, 1.85, 0.05)
        b_gg = qgg.number_input("Quota Gol (GG)", 1.01, 15.0, 1.75, 0.05)

        if st.button("🚀 Analizza Partita Singola", type="primary"):
            xg_c = st_c['att_c'] * st_t['dif_t'] * mc
            xg_t = st_t['att_t'] * st_c['dif_c'] * mt
            r = poisson_calcio(xg_c, xg_t)
            m1, m2, m3 = st.columns(3)
            m1.metric(f"Gol Attesi {sq_c}", f"{xg_c:.2f}", f"Media: {st_c['gf_pg']}")
            m2.metric(f"Gol Attesi {sq_t}", f"{xg_t:.2f}", f"Media: {st_t['gf_pg']}")
            m3.metric("Gol Totali Stimati", f"{xg_c + xg_t:.2f}", f"5G: {st_c['forma']} vs {st_t['forma']}")

            cm1, cm2, cm3 = st.columns(3)
            cm1.dataframe(pd.DataFrame({"Segno": ["1", "X", "2", "1X", "X2", "12"],
                "Prob%": [f"{r[k]:.1f}%" for k in ["1", "X", "2", "1X", "X2", "12"]],
                "Quota Equa": [round(100/r[k], 2) for k in ["1", "X", "2", "1X", "X2", "12"]]}), hide_index=True, use_container_width=True)
            cm2.dataframe(pd.DataFrame({"Mercato": ["Over 1.5", "Under 1.5", "Over 2.5", "Under 2.5", "Over 3.5", "Gol", "NoGol"],
                "Prob%": [f"{r[k]:.1f}%" for k in ["O15", "U15", "O25", "U25", "O35", "GG", "NG"]],
                "Quota Equa": [round(100/r[k], 2) for k in ["O15", "U15", "O25", "U25", "O35", "GG", "NG"]]}), hide_index=True, use_container_width=True)
            cm3.dataframe(pd.DataFrame({"Risultato": [x[0] for x in r['top']],
                "Prob%": [f"{x[1]:.1f}%" for x in r['top']], "Quota Equa": [round(100/x[1], 2) for x in r['top']]}), hide_index=True, use_container_width=True)

            if ha_cor or ha_car:
                st.markdown("### 🚩 Corner & Cartellini")
                cc1, cc2 = st.columns(2)
                if ha_cor and st_c['corner_pg'] > 0 and st_t['corner_pg'] > 0:
                    cor_att = (st_c['corner_pg'] + st_t['corner_pg']) / 2
                    po95 = (1 - poisson.cdf(9, cor_att)) * 100
                    po85 = (1 - poisson.cdf(8, cor_att)) * 100
                    cc1.info(f"**Corner Stimati: {cor_att:.1f}** | Over 8.5: **{po85:.1f}%** | Over 9.5: **{po95:.1f}%**")
                if ha_car and st_c['cart_pg'] > 0 and st_t['cart_pg'] > 0:
                    car_att = st_c['cart_pg'] + st_t['cart_pg']
                    po35 = (1 - poisson.cdf(3, car_att)) * 100
                    po45 = (1 - poisson.cdf(4, car_att)) * 100
                    cc2.info(f"**Cartellini Stimati: {car_att:.1f}** | Over 3.5: **{po35:.1f}%** | Over 4.5: **{po45:.1f}%**")

            st.markdown("### 💡 Giocate Consigliate per Betpassion")
            cons = []
            if (100/r['1']) < b_1 and r['1'] >= 50: cons.append(f"🔥 **VALUE BET 1 ({sq_c})**: Prob {r['1']:.1f}% (Equa {100/r['1']:.2f} vs Betpassion {b_1:.2f})")
            elif (100/r['2']) < b_2 and r['2'] >= 45: cons.append(f"🔥 **VALUE BET 2 ({sq_t})**: Prob {r['2']:.1f}% (Equa {100/r['2']:.2f} vs Betpassion {b_2:.2f})")
            elif r['1'] >= 62: cons.append(f"✅ **Segno 1 ({sq_c})** — Probabilità IA {r['1']:.1f}%")
            elif r['2'] >= 60: cons.append(f"✅ **Segno 2 ({sq_t})** — Probabilità IA {r['2']:.1f}%")
            elif r['1X'] >= 76: cons.append(f"🛡️ **Doppia Chance 1X** — Probabilità IA {r['1X']:.1f}%")
            elif r['X2'] >= 74: cons.append(f"🛡️ **Doppia Chance X2** — Probabilità IA {r['X2']:.1f}%")
            if r['O25'] >= 60 or ((100/r['O25']) < b_o25 and r['O25'] >= 53): cons.append(f"⚽ **OVER 2.5** — Probabilità IA {r['O25']:.1f}%")
            elif r['U25'] >= 62: cons.append(f"🔒 **UNDER 2.5** — Probabilità IA {r['U25']:.1f}%")
            if r['GG'] >= 60 or ((100/r['GG']) < b_gg and r['GG'] >= 54): cons.append(f"🥅 **GOL (GG)** — Probabilità IA {r['GG']:.1f}%")
            elif r['NG'] >= 62: cons.append(f"🧤 **NOGOL (NG)** — Probabilità IA {r['NG']:.1f}%")
            for c in cons: st.success(c)
            if not cons: st.info(f"⚖️ Partita equilibrata: valuta **Over 1.5** ({r['O15']:.1f}%).")
    except Exception as e:
        st.error(f"Errore caricamento dati calcio: {e}")
