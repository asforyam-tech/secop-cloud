
import os, sqlite3, json, requests
from datetime import datetime, timedelta, timezone
import argparse

TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_TOKEN", "")
CHAT = os.getenv("CHAT_ID") or os.getenv("TELEGRAM_CHATID", "")
DATASET_ID = "p6dx-8zbt"
BASE = f"https://www.datos.gov.co/resource/{DATASET_ID}.json"
APP_TOKEN = os.getenv("SOCRATA_APP_TOKEN", "")

DEPARTAMENTOS = [s.strip() for s in os.getenv(
    "DEPARTAMENTOS", "Quindío,Caldas,Antioquia,Valle del Cauca"
).split(",") if s.strip()]

KEYWORDS = [s.strip() for s in os.getenv("KEYWORDS", """
Tala de,Poda de,Tala de árbol,Poda de árbol,erradicación de,silvicultural,
silvicultura,árbol urbano,plan forestal,aprovechamiento forestal,manejo de fauna,
epífitas,vasculares,no vasculares,flora,caracterización,inventario forestal,
plan de manejo de fauna,estudio de impacto ambiental,diagnóstico ambiental,
ahuyentamiento,trinchos,reforestación,revegetalización,hidrosiembra,
obras geotécnicas,plantación forestal,restauración,ecológica,compensación,
plan de manejo,ortofotomosaico,cartografía,sistemas de información geográfica,
dron,plan de vuelo
""").split(",") if s.strip()]

LOOKBACK_MIN = int(os.getenv("LOOKBACK_MIN", "1440"))
LIMIT = int(os.getenv("LIMIT", "200"))
DB = os.getenv("DB_PATH", "seen.sqlite")

def send_telegram(text: str):
    if not (TOKEN and CHAT):
        print("Telegram desactivado: faltan BOT_TOKEN/CHAT_ID")
        return
    try:
        r = requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                          json={"chat_id": CHAT, "text": text, "parse_mode":"Markdown"}, timeout=30)
        print("Telegram:", r.status_code, r.text[:160])
    except Exception as e:
        print("Error enviando a Telegram:", e)

def db_conn():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS seen (row_id TEXT PRIMARY KEY)")
    conn.commit()
    return conn

def where_clause():
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=LOOKBACK_MIN)).isoformat()
    clauses = [f":updated_at >= '{cutoff}'"]
    if DEPARTAMENTOS:
        lista = ",".join(f"upper('{d}')" for d in DEPARTAMENTOS)
        clauses.append(f"upper(departamento_entidad) IN ({lista})")
    return " AND ".join(clauses)

def fetch_for_keyword(kw):
    headers = {"Accept": "application/json"}
    if APP_TOKEN: headers["X-App-Token"] = APP_TOKEN
    params = {"$limit": LIMIT, "$order": ":updated_at DESC", "$where": where_clause(), "$q": kw}
    r = requests.get(BASE, headers=headers, params=params, timeout=60)
    r.raise_for_status()
    return r.json()

def to_msg(row):
    objeto = row.get("objeto_del_contrato") or row.get("objeto_a_contratar") or row.get("descripcion_del_proceso") or "(sin objeto)"
    entidad = row.get("nombre_entidad") or row.get("entidad") or "(sin entidad)"
    depto = row.get("departamento_entidad") or row.get("departamento") or ""
    estado = row.get("estado_proceso") or row.get("estado") or ""
    valor = row.get("cuantia") or row.get("valor_total") or ""
    url = row.get("urlproceso") or row.get("url_proceso") or row.get("urlprocesos") or ""
    nro = row.get("numero_de_proceso") or row.get("numero_proceso") or row.get("proceso") or "(s/n)"
    updated = row.get(":updated_at", "")
    lines = [f"🟢 *{objeto}*", f"Entidad: {entidad} — {depto}", f"Estado: {estado} — Proceso: {nro}"]
    if valor: lines.append(f"Cuantía (refer.): {valor}")
    if updated: lines.append(f"Actualizado: {updated}")
    if url: lines.append(f"🔗 {url}")
    return "\n".join(lines)

def heartbeat():
    send_telegram("🤖 Bot SECOP en la nube activo y cazando procesos.")

def scan():
    conn = db_conn()
    seen_session = set()
    aggregated = []

    for kw in KEYWORDS:
        if not kw: continue
        try:
            rows = fetch_for_keyword(kw)
        except Exception as e:
            print("Error fetch:", e)
            continue
        for r in rows:
            row_id = r.get(":id") or r.get("id") or json.dumps([r.get("numero_de_proceso"), r.get("urlproceso")])
            if not row_id: continue
            if row_id in seen_session: continue
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM seen WHERE row_id=?", (row_id,))
            if cur.fetchone(): continue
            cur.execute("INSERT OR IGNORE INTO seen(row_id) VALUES(?)", (row_id,))
            conn.commit()
            seen_session.add(row_id)
            aggregated.append(to_msg(r))

    if aggregated:
        send_telegram("\n\n".join(aggregated))
    else:
        print("Sin novedades.")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--heartbeat", action="store_true")
    ap.add_argument("--scan", action="store_true")
    args = ap.parse_args()
    if args.heartbeat: heartbeat()
    if args.scan or (not args.heartbeat): scan()
