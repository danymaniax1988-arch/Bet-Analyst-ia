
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

    lettura_forma_c = "in grande spolvero" if sc["pts5"] >= 10 else ("in buon momento" if sc["pts5"] >= 7 else "in fase altalenante")
    lettura_forma_t = "in grande spolvero" if st_osp["pts5"] >= 10 else ("in buon momento" if st_osp["pts5"] >= 7 else "in fase difficile")
    ritmo_gara = "molto aperta e ricca di occasioni" if (xgc + xgt) >= 2.75 else ("equilibrata ma con buoni spunti offensivi" if (xgc + xgt) >= 2.25 else "tattica e bloccata")

    scheda_dati = (
        f"📊 **NUMERI CHIAVE:** Forma ultime 5 gare: **{cn}** {sc['pts5']}/15 pt (media **{sc['rgf5']}** gol fatti / **{sc['rgs5']}** subiti) "
        f"vs **{tn}** {st_osp['pts5']}/15 pt (media **{st_osp['rgf5']}** gol fatti / **{st_osp['rgs5']}** subiti) | "
        f"**Expected Goals (xG):** {cn} **{xgc:.2f}** – {tn} **{xgt:.2f}** (Totale atteso: **{xgc+xgt:.2f} gol**)."
    )

    def testo_tipster(titolo_scelta, analisi_tattica):
        return f"🎙️ **ANALISI DEL TIPSTER — {titolo_scelta}:**\n{analisi_tattica}\n\n{scheda_dati}"

    candidati = [
        (f"Principali -> 1 ({cn})", p1, q1, testo_tipster(
            f"Segno 1 Fisso ({cn})",
            f"Il {cn} arriva a questo appuntamento {lettura_forma_c} e davanti al proprio pubblico riesce quasi sempre a imporre il proprio ritmo. "
            f"Di fronte trova un {tn} {lettura_forma_t} che concede troppo fuori casa (media di {st_osp['rgs5']} reti incassate nelle ultime 5). "
            f"Con un differenziale di gol attesi nettamente favorevole ({xgc:.2f} contro {xgt:.2f}), i padroni di casa hanno tutte le carte in regola per prendersi i tre punti."
        )),
        (f"Principali -> 2 ({tn})", p2, q2, testo_tipster(
            f"Colpo Esterno 2 ({tn})",
            f"Nonostante il fattore campo avverso, il {tn} sta dimostrando una maturità e una pericolosità offensiva superiori ({st_osp['rgf5']} gol/partita nel periodo recente). "
            f"I padroni di casa faticano a reggere l'urto difensivo e lasciano spesso spazi invitanti nelle ripartenze. "
            f"I nostri modelli assegnano agli ospiti una proiezione di {xgt:.2f} xG, rendendo la vittoria esterna una giocata di grande valore."
        )),
        (f"Doppia Chance -> 1X ({cn})", p1x, round(100/max(p1x,1)*1.06, 2), testo_tipster(
            f"Doppia Chance 1X ({cn})",
            f"Partita in cui il {cn} parte con il favore del pronostico grazie a una solidità interna superiore e a uno stato di forma {lettura_forma_c}. "
            f"Trattandosi però di una sfida equilibrata, la Doppia Chance 1X offre una quota di valore mettendoci al riparo da un eventuale pareggio tattico."
        )),
        (f"Doppia Chance -> X2 ({tn})", px2, round(100/max(px2,1)*1.06, 2), testo_tipster(
            f"Doppia Chance X2 ({tn})",
            f"Il {tn} ha trovato un ottimo equilibrio tra i reparti e nelle ultime cinque uscite ha dimostrato di saper gestire bene anche le trasferte delicate. "
            f"La copertura X2 ci permette di incassare sia in caso di pareggio sia se gli ospiti dovessero piazzare il colpo esterno."
        )),
        ("Gol/NoGol -> GG (Gol)", gg, 1.85, testo_tipster(
            "Entrambe le Squadre Segnano (Gol)",
            f"Ci aspettiamo una gara {ritmo_gara}, dove entrambe le formazioni hanno abitudini spiccatamente offensive ma raramente mantengono la porta inviolata. "
            f"Il {cn} segna con regolarità in casa ({sc['rgf5']} gol/partita), mentre il {tn} ha tutte le armi per colpire in contropiede."
        )),
        ("Under/Over -> Over 2.5 Gol", o25, qo25, testo_tipster(
            "Over 2.5 Gol Totali",
            f"Quando si incrociano due squadre con questo baricentro così alto, lo spettacolo e le reti sono quasi sempre garantiti. "
            f"La somma dei gol attesi tocca quota {xgc+xgt:.2f} xG, un dato ben superiore alla media che lascia presagire almeno tre marcature complessive."
        )),
        ("Multigol -> Multigol 2-4 Partita", mg_2_4, 1.85, testo_tipster(
            "Multigol 2-4 Partita",
            f"Analizzando i ritmi delle due squadre, è improbabile assistere a uno 0-0 bloccato o a un 1-0 striminzito, ma senza squilibri da goleada estrema. "
            f"La fascia tra 2 e 4 gol totali abbraccia tutti i risultati più logici del match (1-1, 2-0, 2-1, 3-1) in una gara {ritmo_gara}."
        )),
        ("Multigol -> Multigol 2-5 Partita", mg_2_5, 1.80, testo_tipster(
            "Multigol 2-5 Partita",
            f"Una giocata costruita per offrire grande tranquillità in una sfida dove ci aspettiamo almeno due reti ma senza eccessi fuori controllo. "
            f"Con {xgc+xgt:.2f} gol attesi, questo intervallo protegge sia dal pareggio con gol sia da una vittoria vivace fino a 5 reti totali."
        )),
        (f"Multigol Casa -> {cn} 1-3 Gol", mg_casa_1_3, 1.85, testo_tipster(
            f"Multigol Casa 1-3 ({cn})",
            f"Il {cn} crea costantemente un buon volume di palle gol davanti ai propri tifosi (media recente {sc['rgf5']} gol/partita), ma contro questa difesa difficilmente dilagherà oltre le tre reti."
        )),
        (f"Multigol Ospite -> {tn} 1-3 Gol", mg_osp_1_3, 1.88, testo_tipster(
            f"Multigol Ospite 1-3 ({tn})",
