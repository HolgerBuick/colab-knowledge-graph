#!/usr/bin/env bash
# Richtet den Online-Speicher der Lern-App auf dem Server ein (einmalig; nochmal ausfuehren = aktualisieren).
#   curl -fsSL https://holgerbuick.github.io/colab-knowledge-graph/learning-app/server/install.sh | sudo bash
# Wieder entfernen (die gespeicherten Lernstaende bleiben in /opt/lernapp/data):
#   sudo bash /opt/lernapp/install.sh weg
#
# Eigenstaendig: eigener Ordner, eigener Container, eigene Daten; Projekt und Spielstaende des Inselspiels bleiben unberuehrt.
# Einzige Beruehrung: Auf dem Server gibt es nur einen Eingang fuer https (Caddy, gehoert zum Inselspiel). Er bekommt eine
# zusaetzliche Weiche "/api/lernstand -> Lern-App". Das steht in einer eigenen Datei (docker-compose.override.yml).
set -euo pipefail
main() {
  local LA="${LA_DIR:-/opt/lernapp}" GAME="${GAME_DIR:-/opt/MPgame}" SRC="${SRC:-https://holgerbuick.github.io/colab-knowledge-graph/learning-app/server}"
  local URL="${URL:-https://insel.tsoo.de/api/lernstand}" OV="$GAME/docker-compose.override.yml" MARK="# lernapp"
  stop() { echo; echo "ABGEBROCHEN: $*"; exit 1; }
  [ "$(id -u)" = 0 ] || stop "Bitte mit sudo ausfuehren."
  docker compose version >/dev/null 2>&1 || stop "Docker fehlt auf diesem Server."
  [ -f "$GAME/docker-compose.yml" ] || stop "Der Ordner $GAME wurde nicht gefunden."
  if [ -f "$OV" ] && ! head -1 "$OV" | grep -qx "$MARK"; then stop "$OV gibt es schon und stammt nicht von hier. Es wurde nichts geaendert."; fi
  # nicht gleichzeitig mit der automatischen Aktualisierung des Spiels
  exec 9>/tmp/mpgame-update.lock; flock -w 600 9 || stop "Das Inselspiel wird gerade aktualisiert. Bitte spaeter noch einmal."
  door() { (cd "$GAME" && docker compose up -d --no-deps caddy); }

  if [ "${1:-}" = weg ]; then
    if [ -f "$OV" ]; then rm "$OV"; door; fi
    if [ -f "$LA/docker-compose.yml" ]; then (cd "$LA" && docker compose down); fi
    echo "Entfernt. Die Lernstaende liegen noch in $LA/data."; return
  fi

  echo "1/3 Speicherdienst einrichten"
  mkdir -p "$LA/data"; chown 1000:1000 "$LA/data"; chmod 700 "$LA/data"
  local f; for f in lernstand.mjs install.sh; do curl -fsSL "$SRC/$f" -o "$LA/$f.neu" || stop "$f konnte nicht geladen werden."; done
  grep -q "export function lernstand" "$LA/lernstand.mjs.neu" || stop "Die geladene Datei ist nicht die richtige."
  mv "$LA/lernstand.mjs.neu" "$LA/lernstand.mjs"; mv "$LA/install.sh.neu" "$LA/install.sh"; chmod 644 "$LA/lernstand.mjs"
  docker network inspect lernapp >/dev/null 2>&1 || docker network create lernapp >/dev/null
  cat > "$LA/docker-compose.yml" <<'Y'
name: lernapp
services:
  lernapp:
    image: node:22-slim
    command: ["node", "/app/lernstand.mjs"]
    container_name: lernapp
    restart: unless-stopped
    user: "1000:1000"
    read_only: true
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    mem_limit: 256m
    environment: { PORT: "3100", HOST: "0.0.0.0", PROXY: "1", DIR: "/data" }
    volumes:
      - ./lernstand.mjs:/app/lernstand.mjs:ro
      - ./data:/data
    networks: [lernapp]
networks:
  lernapp: { external: true }
Y
  (cd "$LA" && docker compose up -d --force-recreate)
  local i ok=""
  for i in $(seq 20); do
    if docker exec lernapp node -e "fetch('http://127.0.0.1:3100/api/lernstand').then(r=>r.text()).then(t=>process.exit(t==='ok'?0:1),()=>process.exit(1))"; then ok=1; break; fi; sleep 1
  done
  [ -n "$ok" ] || { docker logs --tail 20 lernapp || true; stop "Der Speicherdienst startet nicht. Am Inselspiel wurde nichts geaendert."; }

  echo "2/3 Eingang des Servers erweitern (das Inselspiel ist dabei einmal kurz weg)"
  local want; want=$(printf '{$DOMAIN} {\n\treverse_proxy game:3000\n}')
  [ "$(cat "$GAME/Caddyfile")" = "$want" ] || stop "Der Eingang des Servers sieht anders aus als erwartet. Am Inselspiel wurde nichts geaendert."
  printf '{$DOMAIN} {\n\thandle /api/lernstand* {\n\t\treverse_proxy lernapp:3100\n\t}\n\thandle {\n\t\treverse_proxy game:3000\n\t}\n}\n' > "$LA/Caddyfile"
  docker run --rm -e DOMAIN=example.org -v "$LA/Caddyfile:/etc/caddy/Caddyfile:ro" caddy:2 caddy validate --config /etc/caddy/Caddyfile >/dev/null 2>&1 || stop "Die neue Weiche ist fehlerhaft. Am Inselspiel wurde nichts geaendert."
  cat > "$OV" <<Y
$MARK
# Weiche zum Online-Speicher der Lern-App, angelegt von $LA/install.sh (entfernen: sudo bash $LA/install.sh weg)
services:
  caddy:
    networks: [default, lernapp]
    volumes:
      - $LA/Caddyfile:/etc/caddy/Caddyfile:ro
networks:
  lernapp: { external: true }
Y
  back() { rm -f "$OV"; door || true; stop "$1 Der Eingang ist wieder wie vorher."; }
  door || back "Der Eingang liess sich nicht neu starten."

  echo "3/3 Pruefen"
  ok=""
  for i in $(seq 30); do
    if [ "$(curl -fsS ${CURL_OPT:-} --max-time 5 "$URL" 2>/dev/null || true)" = ok ] && curl -fsS ${CURL_OPT:-} --max-time 5 -o /dev/null "${URL%/api/*}/" 2>/dev/null; then ok=1; break; fi; sleep 2
  done
  [ -n "$ok" ] || back "Der Speicher oder das Inselspiel antwortet nicht von aussen."
  echo; echo "FERTIG. Der Online-Speicher laeuft, das Inselspiel auch."
}
main "$@"; exit
