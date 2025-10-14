
SECOP Cloud Watcher (Render / PythonAnywhere)
--------------------------------------------

Variables de entorno requeridas:
  - BOT_TOKEN  (token del bot de Telegram)
  - CHAT_ID    (tu chat id)
  - DEPARTAMENTOS   (opcional; por defecto: Quindío,Caldas,Antioquia,Valle del Cauca)
  - KEYWORDS        (opcional; lista separada por comas)
  - LOOKBACK_MIN    (opcional; por defecto 1440)
  - LIMIT           (opcional; por defecto 200)
  - SOCRATA_APP_TOKEN (opcional)

Opción A: Render (Cron Jobs)
  1) Sube estos archivos a un repo (GitHub/GitLab).
  2) En Render -> New -> Cron Job:
     - Runtime: Python 3.x
     - Command (heartbeat AM): python main.py --heartbeat
     - Schedule: 15 8 * * 1-6
     - Env Vars: BOT_TOKEN, CHAT_ID, etc.
  3) Crea otro Cron Job para cacería:
     - Command: python main.py --scan
     - Schedule: 0 7-19 * * 1-6  (cada hora laboral)
  4) (Opcional) Otro cron 16:30 para heartbeat PM.

Opción B: PythonAnywhere (Scheduled tasks)
  1) Sube el ZIP y extrae en /home/tu_usuario/secop-cloud
  2) Crea venv e instala deps:
     python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt
  3) En 'Tasks' crea:
     08:15  venv/bin/python /home/tu_usuario/secop-cloud/main.py --heartbeat
     16:30  venv/bin/python /home/tu_usuario/secop-cloud/main.py --heartbeat
     07-19 cada hora: venv/bin/python /home/tu_usuario/secop-cloud/main.py --scan
  4) Define variables en 'Account > Environment variables'.

El script usa seen.sqlite para evitar duplicados.
