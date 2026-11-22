#!/usr/bin/env bash
# Protocolo de medición desde el extremo (Capítulo II, Sección 2.6, Tabla 10 y Figura 9).
#
# Modos:
#   sesion.sh sesion      PUNTO FRANJA DESTINO [--piloto] [--sin-captura] [--sin-bitacora]
#   sesion.sh verificar   [INTERFAZ]          indicadores disponibles con el adaptador (Tabla 7)
#   sesion.sh estabilidad PUNTO [INTERFAZ]    RSSI en reposo: clase del punto y umbral de CV-2
#   sesion.sh ocupacion   PUNTO [MINUTOS]     ocupación del canal en un bloque (franjas)
#
#   PUNTO: P1 | P2 | P3 | CABLE     FRANJA: baja | alta | piloto     DESTINO: interno | publico
#
# Las salidas originales se guardan en locales/ (no se versiona). Para obtener el
# conjunto de datos y las copias seudonimizadas, ejecute después scripts/procesar.py.
set -uo pipefail

DIR_SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAIZ="$(dirname "$DIR_SCRIPTS")"
CONFIG="${CONFIG:-$RAIZ/config.sh}"
LOCALES="${LOCALES:-$RAIZ/locales}"

msg()   { printf '\033[1;34m»\033[0m %s\n' "$*"; }
aviso() { printf '\033[1;33m!\033[0m %s\n' "$*" >&2; }
error() { printf '\033[1;31m✗\033[0m %s\n' "$*" >&2; exit 1; }

[ -f "$CONFIG" ] || error "Falta $CONFIG. Copie config.ejemplo.sh como config.sh y complételo."
# shellcheck source=/dev/null
source "$CONFIG"
: "${FPING_SONDAS:=1000}" "${FPING_PERIODO_MS:=60}" "${TCP_REPETICIONES:=3}" "${TCP_DURACION:=10}"
: "${TCP_OMITIR:=2}" "${TCP_PAUSA:=5}" "${UDP_TASA:=5M}" "${UDP_LONGITUD:=1200}" "${UDP_DURACION:=60}"
: "${CURL_REPETICIONES:=5}" "${MTR_CICLOS:=30}" "${CAPTURA_SNAPLEN:=512}" "${PUERTO_IPERF:=5201}"
: "${DUR_VERIFICAR:=120}" "${DUR_ESTABILIDAD:=120}" "${RESOLUTOR:=}"

requiere() { for c in "$@"; do command -v "$c" >/dev/null 2>&1 || error "Falta la herramienta «$c». Vea README.md (instalación)."; done; }

interfaz_de() { [ "$1" = "CABLE" ] && echo "$IF_CABLE" || echo "$IF_WIFI"; }
ip_propia()   { ip -4 -o addr show dev "$1" 2>/dev/null | awk '{print $4}' | cut -d/ -f1 | head -1; }
es_wifi()     { [ -d "/sys/class/net/$1/wireless" ] || iw dev "$1" info >/dev/null 2>&1; }

resolutor_de() {
  if [ -n "$RESOLUTOR" ]; then echo "$RESOLUTOR"; return; fi
  local r
  r=$(resolvectl dns "$1" 2>/dev/null | sed 's/^[^:]*://' | tr ' ' '\n' | grep -E '^[0-9]+(\.[0-9]+){3}$' | head -1)
  [ -z "$r" ] && r=$(nmcli -g IP4.DNS device show "$1" 2>/dev/null | head -1 | cut -d'|' -f1)
  echo "$r"
}

cargador() {
  local f
  for f in /sys/class/power_supply/*/online; do
    [ -f "$f" ] || continue
    [ "$(cat "$f")" = "1" ] && { echo "si"; return; }
  done
  ls /sys/class/power_supply/BAT* >/dev/null 2>&1 && echo "no" || echo "desconocido"
}

psm_de()   { iw dev "$1" get power_save 2>/dev/null | awk -F': ' '{print $2}'; }
bssid_de() { iw dev "$1" link 2>/dev/null | awk '/^Connected to/ {print $3}'; }
ntp()      { timedatectl show -p NTPSynchronized --value 2>/dev/null || echo "desconocido"; }

versiones() {
  {
    echo "so=$(. /etc/os-release 2>/dev/null; echo "${PRETTY_NAME:-desconocido}")"
    echo "nucleo=$(uname -r)"
    echo "iperf3=$(iperf3 --version 2>/dev/null | head -1)"
    echo "fping=$(fping -v 2>&1 | head -1)"
    echo "ping=$(ping -V 2>&1 | head -1)"
    echo "mtr=$(mtr -v 2>&1 | head -1)"
    echo "dig=$(dig -v 2>&1 | head -1)"
    echo "curl=$(curl -V 2>/dev/null | head -1 | cut -d' ' -f1-2)"
    echo "tcpdump=$(tcpdump --version 2>&1 | head -1)"
    echo "iw=$(iw --version 2>/dev/null)"
    echo "tshark=$(tshark -v 2>/dev/null | head -1)"
    echo "tcp_rmem=$(sysctl -n net.ipv4.tcp_rmem 2>/dev/null | tr '\t' ' ')"
    echo "congestion=$(sysctl -n net.ipv4.tcp_congestion_control 2>/dev/null)"
  }
}

# Lanza el muestreo de iw en segundo plano; deja su PID en MUESTREO_PID.
iniciar_muestreo() { "$DIR_SCRIPTS/muestreo_iw.sh" "$1" "$2" & MUESTREO_PID=$!; }
detener_muestreo() { [ -n "${MUESTREO_PID:-}" ] && kill "$MUESTREO_PID" 2>/dev/null; wait "${MUESTREO_PID:-}" 2>/dev/null; MUESTREO_PID=""; }

# Pregunta con respuesta en una sola línea (para la bitácora).
preguntar() { local r=""; if [ "$SIN_BITACORA" = 0 ] && [ -t 0 ]; then read -r -p "  $1: " r; fi; echo "${r//$'\n'/ }"; }

# ------------------------------------------------------------------ modos del piloto
modo_verificar() {
  local IF="${1:-$IF_WIFI}" DIR
  requiere iw python3
  es_wifi "$IF" || error "$IF no es una interfaz inalámbrica."
  DIR="$LOCALES/piloto/verificacion_$(date +%Y-%m-%d_%H%M%S)"; mkdir -p "$DIR"
  versiones > "$DIR/versiones.txt"
  { echo "interfaz=$IF"; echo "controlador=$(basename "$(readlink -f "/sys/class/net/$IF/device/driver" 2>/dev/null)")"
    echo "adaptador=$(lspci -s "$(basename "$(readlink -f "/sys/class/net/$IF/device")")" 2>/dev/null | cut -d' ' -f2-)"; } >> "$DIR/versiones.txt"
  msg "Muestreando los indicadores de $IF durante $DUR_VERIFICAR s (el equipo debe estar asociado a la red institucional)…"
  iniciar_muestreo "$IF" "$DIR/iw.log"; sleep "$DUR_VERIFICAR"; detener_muestreo
  python3 "$DIR_SCRIPTS/procesar.py" verificar "$DIR"
  msg "Herramientas instaladas:"; grep -E '^(iperf3|fping|mtr|dig|curl|tcpdump|tshark|iw)=' "$DIR/versiones.txt" | sed 's/^/   /'
  msg "Resultados en $DIR"
}

modo_estabilidad() {
  local PUNTO="${1:?indique el punto (P1, P2, P3)}" IF="${2:-$IF_WIFI}" DIR
  requiere iw python3
  DIR="$LOCALES/piloto/estabilidad_$(date +%Y-%m-%d_%H%M%S)_$PUNTO"; mkdir -p "$DIR"
  { echo "punto=$PUNTO"; echo "lugar=$(SIN_BITACORA=0 preguntar 'Espacio candidato y posición marcada')"; } > "$DIR/sesion.env"
  msg "No mueva el equipo: registrando la señal durante $DUR_ESTABILIDAD s…"
  iniciar_muestreo "$IF" "$DIR/iw.log"; sleep "$DUR_ESTABILIDAD"; detener_muestreo
  python3 "$DIR_SCRIPTS/procesar.py" estabilidad "$DIR"
}

modo_ocupacion() {
  local PUNTO="${1:?indique el punto}" MIN="${2:-10}" IF="${3:-$IF_WIFI}" DIR
  requiere iw python3
  DIR="$LOCALES/piloto/ocupacion_$(date +%Y-%m-%d_%H%M%S)_$PUNTO"; mkdir -p "$DIR"
  echo "punto=$PUNTO" > "$DIR/sesion.env"
  msg "Midiendo la ocupación del canal en $PUNTO durante $MIN min…"
  iniciar_muestreo "$IF" "$DIR/iw.log"; sleep $((MIN * 60)); detener_muestreo
  python3 "$DIR_SCRIPTS/procesar.py" ocupacion "$DIR"
}

# ------------------------------------------------------------------ sesión completa
modo_sesion() {
  local PUNTO="${1:-}" FRANJA="${2:-}" DESTINO="${3:-}"; shift 3 2>/dev/null || true
  local ORIGEN="campaña" CAPTURA=1 a
  SIN_BITACORA=0
  for a in "$@"; do
    case "$a" in
      --piloto) ORIGEN="piloto" ;;
      --sin-captura) CAPTURA=0 ;;
      --sin-bitacora) SIN_BITACORA=1 ;;
      *) error "Opción desconocida: $a" ;;
    esac
  done
  [[ "$PUNTO" =~ ^(P1|P2|P3|CABLE)$ ]] || error "PUNTO debe ser P1, P2, P3 o CABLE."
  [[ "$FRANJA" =~ ^(baja|alta|piloto)$ ]] || error "FRANJA debe ser baja, alta o piloto."
  [[ "$DESTINO" =~ ^(interno|publico)$ ]] || error "DESTINO debe ser interno o publico."
  [ "$FRANJA" = "piloto" ] && ORIGEN="piloto"

  local IF MEDIO DEST IPP RES FECHA DIA N ID DIR
  IF=$(interfaz_de "$PUNTO")
  if [ "$PUNTO" = "CABLE" ]; then MEDIO="cable"; else MEDIO="wifi"; fi
  [ "$DESTINO" = "interno" ] && DEST="$DEST_INTERNO" || DEST="$DEST_PUBLICO"
  requiere ping tracepath fping iperf3 dig curl mtr sha256sum python3
  [ "$MEDIO" = "wifi" ] && requiere iw
  [ "$CAPTURA" = 1 ] && requiere tcpdump

  # Lista de comprobación previa (Sección 2.6.3)
  msg "Condiciones previas"
  IPP=$(ip_propia "$IF"); [ -n "$IPP" ] || error "La interfaz $IF no tiene dirección IPv4."
  RES=$(resolutor_de "$IF"); [ -n "$RES" ] || aviso "No se identificó el resolutor DHCP; configure RESOLUTOR en config.sh."
  [ "$RES" = "127.0.0.53" ] && aviso "El resolutor es la caché local (127.0.0.53); configure RESOLUTOR con el que entrega DHCP."
  local NTP0 CARG PSM0="" BSSID0=""
  NTP0=$(ntp); CARG=$(cargador)
  [ "$NTP0" = "yes" ] || aviso "El reloj no está sincronizado por NTP (criterio CV-5)."
  [ "$CARG" = "no" ] && aviso "El cargador no está conectado: el sistema puede reactivar el ahorro de energía."
  if [ "$MEDIO" = "wifi" ]; then
    BSSID0=$(bssid_de "$IF"); [ -n "$BSSID0" ] || error "$IF no está asociada a ninguna red."
    PSM0=$(psm_de "$IF")
    if [ "$PSM0" = "on" ]; then
      msg "Desactivando el ahorro de energía de $IF (requiere sudo)…"
      sudo iw dev "$IF" set power_save off && PSM0=$(psm_de "$IF")
      [ "$PSM0" = "on" ] && error "El ahorro de energía sigue activo (criterio CV-1)."
    fi
  fi
  ping -c 2 -W 2 "$DEST" >/dev/null 2>&1 || error "El destino $DESTINO no responde a ping."
  [ "$CAPTURA" = 1 ] && { msg "La captura requiere sudo:"; sudo -v || error "Sin permisos para capturar."; }
  if [ "$SIN_BITACORA" = 0 ] && [ -t 0 ]; then
    echo "  Compruebe: punto y posición marcados, cargador conectado y ninguna otra aplicación generando tráfico."
    read -r -p "  Pulse Intro para comenzar (Ctrl+C para cancelar)… " _
  fi

  FECHA=$(date +%Y-%m-%d); DIA="$LOCALES/$FECHA"; mkdir -p "$DIA"
  N=$(find "$DIA" -maxdepth 1 -type d -name "${FECHA}_S*" | wc -l); N=$((N + 1))
  ID=$(printf '%s_S%03d_%s_%s_%s' "$FECHA" "$N" "$PUNTO" "$FRANJA" "$DESTINO")
  DIR="$DIA/$ID"; mkdir -p "$DIR"
  local REG="$DIR/registro.tsv"
  printf 'paso\tinicio\tfin\tcodigo\n' > "$REG"
  paso() { local nombre="$1"; shift; local t0 t1 rc; t0=$(date +%s.%N); "$@"; rc=$?; t1=$(date +%s.%N); printf '%s\t%s\t%s\t%s\n' "$nombre" "$t0" "$t1" "$rc" >> "$REG"; return $rc; }

  {
    echo "id_sesion=$ID"; echo "fecha=$FECHA"; echo "hora_inicio=$(date --iso-8601=seconds)"
    echo "punto=$PUNTO"; echo "franja=$FRANJA"; echo "destino=$DESTINO"; echo "medio=$MEDIO"; echo "origen=$ORIGEN"
    echo "interfaz=$IF"; echo "ip_propia=$IPP"; echo "ip_destino=$DEST"; echo "resolutor=$RES"
    echo "ntp_inicio=$NTP0"; echo "cargador=$CARG"; echo "psm_inicio=$PSM0"; echo "bssid_inicio=$BSSID0"
    echo "captura=$CAPTURA"; echo "fping_sondas=$FPING_SONDAS"; echo "tcp_repeticiones=$TCP_REPETICIONES"
    echo "tcp_duracion=$TCP_DURACION"; echo "udp_duracion=$UDP_DURACION"
    versiones
  } > "$DIR/sesion.env"
  msg "Bitácora (una línea por respuesta; Intro para dejar en blanco)"
  { echo "lugar=$(preguntar 'Lugar exacto (código del espacio y posición marcada)')"
    echo "ocupacion_aparente=$(preguntar 'Ocupación aparente del espacio (baja, media, alta)')"
    echo "observaciones=$(preguntar 'Observaciones al inicio')"; } >> "$DIR/sesion.env"

  # Registros paralelos: indicadores inalámbricos y captura propia
  MUESTREO_PID=""; local TCPDUMP_PIDF="$DIR/.tcpdump.pid"
  limpiar() {
    detener_muestreo
    if [ -f "$TCPDUMP_PIDF" ]; then sudo kill -INT "$(cat "$TCPDUMP_PIDF")" 2>/dev/null; sleep 1; rm -f "$TCPDUMP_PIDF"; fi
  }
  trap 'limpiar; aviso "Sesión interrumpida: quedará marcada como incompleta (CV-4)."; echo "interrumpida=si" >> "$DIR/sesion.env"; exit 130' INT TERM
  [ "$MEDIO" = "wifi" ] && iniciar_muestreo "$IF" "$DIR/iw.log"
  if [ "$CAPTURA" = 1 ]; then
    sudo sh -c "echo \$\$ > '$TCPDUMP_PIDF'; exec tcpdump -i '$IF' -p -s $CAPTURA_SNAPLEN -Z '$USER' -w '$DIR/captura.pcap' host $IPP 2> '$DIR/tcpdump.err'" &
    sleep 2
  fi

  local T0; T0=$(date +%s)
  msg "Paso 1 · MTU de la ruta (tracepath y ping con no fragmentación)"
  paso tracepath tracepath -n "$DEST" > "$DIR/tracepath.txt" 2>&1
  local s rc
  : > "$DIR/ping_df.txt"
  for s in 1472 1464 1452 1432 1400 1372 1272; do
    ping -M do -s "$s" -c 3 -W 2 "$DEST" >> "$DIR/ping_df.txt" 2>&1; rc=$?
    echo "### tamano=$s codigo=$rc" >> "$DIR/ping_df.txt"
    [ "$rc" = 0 ] && break
  done

  msg "Paso 2 · fping: $FPING_SONDAS sondas, una cada $FPING_PERIODO_MS ms"
  paso fping fping -D -c "$FPING_SONDAS" -p "$FPING_PERIODO_MS" "$DEST" > "$DIR/fping.txt" 2> "$DIR/fping_resumen.txt"

  msg "Paso 3 · iperf3 TCP: $TCP_REPETICIONES × ($TCP_OMITIR + $TCP_DURACION) s, descarga, con ping de carga"
  local r PPID_CARGA
  for r in $(seq 1 "$TCP_REPETICIONES"); do
    ping -D -i 0.2 "$DEST" > "$DIR/ping_carga_$r.txt" 2>&1 & PPID_CARGA=$!
    paso "iperf3_tcp_$r" iperf3 -c "$DEST" -p "$PUERTO_IPERF" -R -t "$TCP_DURACION" -O "$TCP_OMITIR" -J > "$DIR/iperf_tcp_$r.json" 2> "$DIR/iperf_tcp_$r.err"
    kill -INT "$PPID_CARGA" 2>/dev/null; wait "$PPID_CARGA" 2>/dev/null
    [ "$r" -lt "$TCP_REPETICIONES" ] && sleep "$TCP_PAUSA"
  done

  msg "Paso 4 · iperf3 UDP: $UDP_TASA durante $UDP_DURACION s"
  paso iperf3_udp iperf3 -c "$DEST" -p "$PUERTO_IPERF" -u -b "$UDP_TASA" -l "$UDP_LONGITUD" -t "$UDP_DURACION" -R -J > "$DIR/iperf_udp.json" 2> "$DIR/iperf_udp.err"

  msg "Paso 5 · dig y curl: ${#SERVICIOS[@]} servicios × $CURL_REPETICIONES"
  local url host i
  : > "$DIR/dig.txt"; : > "$DIR/curl.txt"
  local t5; t5=$(date +%s.%N)
  for url in "${SERVICIOS[@]}"; do
    host=$(echo "$url" | sed -E 's#^[a-z]+://##; s#[/:].*$##')
    for i in $(seq 1 "$CURL_REPETICIONES"); do
      echo "### servicio=$url rep=$i" >> "$DIR/dig.txt"
      if [ -n "$RES" ]; then dig +stats +tries=1 +time=3 @"$RES" "$host" >> "$DIR/dig.txt" 2>&1
      else dig +stats +tries=1 +time=3 "$host" >> "$DIR/dig.txt" 2>&1; fi
      curl --http2 -o /dev/null -s --max-time 30 -w "servicio=$url rep=$i namelookup=%{time_namelookup} connect=%{time_connect} appconnect=%{time_appconnect} pretransfer=%{time_pretransfer} starttransfer=%{time_starttransfer} total=%{time_total} tamano=%{size_download} codigo=%{http_code} http=%{http_version}\n" "$url" >> "$DIR/curl.txt" 2>&1
    done
  done
  printf 'dig_curl\t%s\t%s\t0\n' "$t5" "$(date +%s.%N)" >> "$REG"

  msg "Paso 6 · mtr: $MTR_CICLOS ciclos"
  paso mtr mtr -n -r -c "$MTR_CICLOS" "$DEST" > "$DIR/mtr.txt" 2>&1

  limpiar; trap - INT TERM
  {
    echo "hora_fin=$(date --iso-8601=seconds)"; echo "duracion_s=$(( $(date +%s) - T0 ))"
    echo "ntp_fin=$(ntp)"; echo "ip_fin=$(ip_propia "$IF")"
    if [ "$MEDIO" = "wifi" ]; then echo "psm_fin=$(psm_de "$IF")"; echo "bssid_fin=$(bssid_de "$IF")"; fi
    echo "incidentes=$(preguntar 'Incidentes durante la sesión (vacío si ninguno)')"
  } >> "$DIR/sesion.env"
  ( cd "$DIR" && find . -maxdepth 1 -type f ! -name SHA256SUMS ! -name '.*' -printf '%f\n' | sort | xargs sha256sum > SHA256SUMS )
  msg "Sesión $ID terminada en $(( $(date +%s) - T0 )) s. Salidas en $DIR"
  msg "Procese con: python3 scripts/procesar.py sesiones"
}

case "${1:-}" in
  sesion)      shift; modo_sesion "$@" ;;
  verificar)   shift; modo_verificar "$@" ;;
  estabilidad) shift; modo_estabilidad "$@" ;;
  ocupacion)   shift; modo_ocupacion "$@" ;;
  *) sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
