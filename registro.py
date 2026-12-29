import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime
from dati_motore import scarica_palinsesto_espn_calcio

FILE_REGISTRO = "registro_giocate.json"
FILE_VECCHIO_CSV = "registro_scommesse.csv"

def _importa_da_csv_storico():
    if not os.path.exists(FILE_VECCHIO_CSV):
        return []
    try:
        df_old = pd.read_csv(FILE_VECCHIO_CSV)
        importati = []
        colonne = list(df_old.columns)

        for idx, r in df_old.iterrows():
            esito_raw = str(r.get("Esito", "In Corso"))
            if "Vint" in esito_raw or "✅" in esito_raw:
                esito_clean = "✅ Vinta"
            elif "Pers" in esito_raw or "❌" in esito_raw:
                esito_clean = "❌ Persa"
            else:
                esito_clean = "⏳ In Corso"

            quota_v = float(r.get("Quota", 2.0)) if pd.notna(r.get("Quota")) else 2.0
            punt_v = float(r.get("Puntata", 5.0)) if pd.notna(r.get("Puntata")) else 5.0
            prof_v = float(r.get("Profitto", 0.0)) if pd.notna(r.get("Profitto")) else 0.0

            partite_val = ""
            giocate_val = ""
            for col in colonne:
                cl = col.lower()
                val_str = str(r[col]) if pd.notna(r[col]) else ""
                if any(k in cl for k in ["partit", "match", "event"]):
                    partite_val = val_str
                elif any(k in cl for k in ["giocat", "pronostic", "dettagl", "scelt", "mercato", "scommess"]):
                    giocate_val = val_str

            if not giocate_val:
                extra_cols = [str(r[c]) for c in colonne if c.lower() not in {"data", "ora", "tipo", "categoria", "quota", "puntata", "esito", "profitto"} and str(r[c]) != partite_val and pd.notna(r[c])]
                giocate_val = " | ".join(extra_cols)

            importati.append({
                "ID": f"csv_{idx}_{int(datetime.now().timestamp())}",
                "Data": str(r.get("Data", datetime.now().strftime("%d/%m/%Y"))),
                "Ora": str(r.get("Ora", "")),
                "Tipo": str(r.get("Tipo", r.get("Categoria", "🎟️ Schedina IA"))),
                "Partite": partite_val,
                "Giocate": giocate_val,
                "Quota": round(quota_v, 2),
                "Puntata": round(punt_v, 2),
                "Esito": esito_clean,
                "Profitto": round(prof_v, 2),
            })
        return importati
    except Exception:
        return []

def _carica_dati_registro():
    if "registro_mem" in st.session_state and st.session_state["registro_mem"]:
        return st.session_state["registro_mem"]
    if os.path.exists(FILE_REGISTRO):
        try:
            with open(FILE_REGISTRO, "r", encoding="utf-8") as f:
                dati = json.load(f)
                st.session_state["registro_mem"] = dati
                return dati
        except Exception:
            pass
    dati_csv = _importa_da_csv_storico()
    if dati_csv:
        _salva_dati_registro(dati_csv)
        return dati_csv
    return []

def _salva_dati_registro(lista):
    st.session_state["registro_mem"] = lista
    try:
        with open(FILE_REGISTRO, "w", encoding="utf-8") as f:
            json.dump(lista, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def aggiungi_da_autopilot(tipo_schedina, partite_str, giocate_str, quota_tot, puntata):
    dati = _carica_dati_registro()
    oggi_lbl = datetime.now().strftime("%d/%m/%Y")
    for item in dati:
        if (
            item.get("Data") == oggi_lbl
            and item.get("Tipo") == tipo_schedina
            and item.get("Partite") == partite_str
        ):
            return False

    nuovo = {
        "ID": f"{int(datetime.now().timestamp())}_{len(dati)}",
        "Data": oggi_lbl,
        "Ora": datetime.now().strftime("%H:%M"),
        "Tipo": tipo_schedina,
        "Partite": partite_str,
        "Giocate": giocate_str,
        "Quota": round(float(quota_tot), 2),
        "Puntata": round(float(puntata), 2),
        "Esito": "⏳ In Corso",
        "Profitto": 0.0,
    }
    dati.insert(0, nuovo)
    _salva_dati_registro(dati)
    return True

def _valuta_esito_singolo(giocata_txt, casa_ref, hg, ag):
    tot = hg + ag
    g = giocata_txt.strip()
    c_low = casa_ref.strip().lower()

    if g.startswith("1 (") or g == "1":
        return hg > ag
    if g.startswith("2 (") or g == "2":
        return ag > hg
    if "Pareggio" in g or g == "X":
        return hg == ag
    if "Combo 1 + Over 1.5" in g:
        return hg > ag and tot >= 2
    if "Combo 2 + Over 1.5" in g:
        return ag > hg and tot >= 2
    if "Doppia Chance 1X" in g or "1X" in g:
        return hg >= ag
    if "Doppia Chance X2" in g or "X2" in g:
        return ag >= hg
    if "Combo Gol + Over 2.5" in g:
        return hg >= 1 and ag >= 1 and tot >= 3
    if "Gol (GG)" in g or g == "GG":
        return hg >= 1 and ag >= 1
    if "Over 2.5" in g:
        return tot >= 3
    if "Under 2.5" in g:
        return tot <= 2
    if "Multigol Partita 2-4" in g or "2-4" in g:
        return 2 <= tot <= 4
    if "Multigol Partita 2-5" in g or "2-5" in g:
        return 2 <= tot <= 5
    if c_low and c_low in g.lower() and "O2.5" in g:
        return tot >= 3
    return None

def _aggiorna_esiti_automatici():
    dati = _carica_dati_registro()
    if not dati:
        return 0

    scarica_palinsesto_espn_calcio.clear()
    pal = scarica_palinsesto_espn_calcio()
    finiti = [e for e in pal if e.get("Stato") == "post" and "-" in str(e.get("Risultato", ""))]
    if not finiti:
        return 0

    aggiornati = 0
    for item in dati:
        if item.get("Esito") != "⏳ In Corso":
            continue

        lista_p = [p.strip() for p in item.get("Partite", "").split("+") if p.strip()]
        lista_g = [g.strip() for g in item.get("Giocate", "").split("|") if g.strip()]
        if not lista_p:
            continue

        esiti_legs = []
        for idx_p, p_nome in enumerate(lista_p):
            g_corrente = lista_g[idx_p] if idx_p < len(lista_g) else (lista_g[0] if lista_g else "")
            if ":" in g_corrente:
                g_corrente = g_corrente.split(":", 1)[1].strip()

            trovato_ev = None
            p_low = p_nome.lower()
            for ev in finiti:
                c_ev = ev["Casa"].lower()
                o_ev = ev["Ospite"].lower()
                if (c_ev[:5] in p_low and o_ev[:5] in p_low) or ev["Partita"].lower() == p_low:
                    trovato_ev = ev
                    break

            if not trovato_ev:
                esiti_legs.append(None)
                continue

            try:
                parti_ris = trovato_ev["Risultato"].split("-")
                hg = int(parti_ris[0].strip())
                ag = int(parti_ris[1].strip())
                val = _valuta_esito_singolo(g_corrente, trovato_ev["Casa"], hg, ag)
                esiti_legs.append(val)
            except Exception:
                esiti_legs.append(None)

        if any(x is False for x in esiti_legs):
            item["Esito"] = "❌ Persa"
            item["Profitto"] = round(-float(item["Puntata"]), 2)
            aggiornati += 1
        elif len(esiti_legs) == len(lista_p) and all(x is True for x in esiti_legs):
            item["Esito"] = "✅ Vinta"
            item["Profitto"] = round(float(item["Puntata"]) * (float(item["Quota"]) - 1.0), 2)
            aggiornati += 1

    if aggiornati > 0:
        _salva_dati_registro(dati)
    return aggiornati

def mostra_registro():
    st.subheader("📊 REGISTRO GIOCATE & MONITORAGGIO RENDIMENTO")
    st.caption("Traccia le schedine salvate dal generatore, referta automaticamente gli esiti di ieri/oggi e salva il backup sul tuo dispositivo.")

    dati = _carica_dati_registro()

    c_top1, c_top2 = st.columns([2, 1])
    if c_top1.button("🔄 Controlla & Referta Esiti (Ieri + Oggi)", type="primary", use_container_width=True):
        with st.spinner("Controllo risultati ufficiali di ieri e oggi su ESPN..."):
            n_agg = _aggiorna_esiti_automatici()
        if n_agg > 0:
            st.success(f"✅ Refertate automaticamente **{n_agg}** schedine!")
            st.rerun()
        else:
            st.info("Nessuna nuova partita conclusa trovata per chiudere le bollette ancora in corso.")

    if dati:
        json_backup = json.dumps(dati, ensure_ascii=False, indent=2)
        c_top2.download_button(
            label="📥 Scarica Backup Registro",
            data=json_backup,
            file_name=f"backup_registro_{datetime.now().strftime('%Y%m%d')}.json",
            mime="application/json",
            use_container_width=True
        )

    with st.expander("📤 Ripristina Registro da file di Backup (.json)"):
        file_up = st.file_uploader("Carica il tuo file backup_registro.json:", type=["json"], key="up_reg_json")
        if file_up is not None:
            try:
                dati_rip = json.load(file_up)
                if isinstance(dati_rip, list):
                    _salva_dati_registro(dati_rip)
                    st.success(f"✅ Ripristinate **{len(dati_rip)}** schedine nel Registro!")
                    st.rerun()
            except Exception as e:
                st.error(f"File non valido: {e}")

    if not dati:
        st.info("Il Registro è vuoto. Vai su **🎟️ Schedine Mirate IA**, clicca su **💾 Salva nel Registro** sotto le 4 schedine di oggi e poi usa **📥 Scarica Backup** per tenerlo sempre al sicuro!")
        return

    df = pd.DataFrame(dati)
    tot_g = len(df)
    vinte = len(df[df["Esito"] == "✅ Vinta"])
    perse = len(df[df["Esito"] == "❌ Persa"])
    in_corso = len(df[df["Esito"] == "⏳ In Corso"])
    chiuse = vinte + perse
    win_rate = (vinte / chiuse * 100.0) if chiuse > 0 else 0.0
    profitto_tot = float(df["Profitto"].sum())

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Schedine Totali", f"{tot_g}")
    k2.metric("✅ Vinte", f"{vinte}")
    k3.metric("❌ Perse", f"{perse}")
    k4.metric("🎯 Win Rate", f"{win_rate:.1f}%", f"{in_corso} in corso")
    k5.metric("💰 Bilancio Netto", f"{profitto_tot:+.2f} €")

    st.markdown("---")
    st.markdown("### 📋 Storico Bollette Salvate")

    for idx, item in enumerate(dati):
        with st.container(border=True):
            col_a, col_b, col_c = st.columns([3, 1.3, 1.2])
            with col_a:
                st.markdown(f"### {item['Tipo']} — *{item['Data']} ({item.get('Ora', '')})*")
                st.markdown(f"⚽ **Match:** {item['Partite']}")
                st.markdown(f"🎯 **Pronostici:** <span style='color:#FDE047; font-weight:bold;'>{item['Giocate']}</span>", unsafe_allow_html=True)
            with col_b:
                st.markdown(f"Quota: **~{item['Quota']:.2f}**\n\nPuntata: **{item['Puntata']:.2f} €**")
            with col_c:
                esito_att = item["Esito"]
                prof_att = float(item["Profitto"])
                st.markdown(f"**{esito_att}**\n\nEsito €: **{prof_att:+.2f} €**")

                b1, b2, b3 = st.columns(3)
                if b1.button("✅", key=f"win_{item['ID']}_{idx}", help="Segna come Vinta"):
                    dati[idx]["Esito"] = "✅ Vinta"
                    dati[idx]["Profitto"] = round(float(item["Puntata"]) * (float(item["Quota"]) - 1.0), 2)
                    _salva_dati_registro(dati)
                    st.rerun()
                if b2.button("❌", key=f"loss_{item['ID']}_{idx}", help="Segna come Persa"):
                    dati[idx]["Esito"] = "❌ Persa"
                    dati[idx]["Profitto"] = round(-float(item["Puntata"]), 2)
                    _salva_dati_registro(dati)
                    st.rerun()
                if b3.button("🗑️", key=f"del_{item['ID']}_{idx}", help="Elimina dal Registro"):
                    dati.pop(idx)
                    _salva_dati_registro(dati)
                    st.rerun()
