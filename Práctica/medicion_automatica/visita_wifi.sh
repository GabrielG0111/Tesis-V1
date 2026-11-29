#!/usr/bin/env bash
# Componente B del protocolo (Capítulo II): visitas con un portátil por Wi-Fi.
# Usa los mismos medir.py y monitor.py que el equipo fijo, más el muestreo de iw
# por segundo del kit de campaña (muestreo_iw.sh y procesar.py).
#
# Uso (la guía paso a paso está en GUIA_WIFI.md):
#   visita_wifi.sh preparar             instala los scripts en ~/TFG y dice qué falta
#   visita_wifi.sh verificar            2 min de lecturas de iw: completa la Tabla 7
#   visita_wifi.sh clasificar "LUGAR"   2 min en reposo: RSSI mediana y clase P1, P2 o P3
#   visita_wifi.sh visita P1|P2|P3      visita de 30 min: monitoreo + sesión con iperf3
#   visita_wifi.sh respaldar CARPETA    copia ~/TFG/datos a una memoria USB u otra carpeta
set -uo pipefail

AQUI=$(cd "$(dirname "$0")" && pwd)
TFG=${TFG:-$HOME/TFG}
DATOS="$TFG/datos"
VISITAS="$DATOS/visitas"
MIN_VISITA=${MIN_VISITA:-30}     # duración de la visita (minutos)
ESPERA_S=${ESPERA_S:-300}        # monitoreo en reposo antes de la sesión (segundos)
LECTURA_S=${LECTURA_S:-120}      # duración de verificar y clasificar (segundos)
SUDO=${SUDO-sudo}
HORAS_IPERF_FIJO=(7 10 14 17)    # el equipo fijo hace iperf3 de hh:00 a hh:15

msg()   { printf '\033[1;34m%s\033[0m\n' "$*"; }
aviso() { printf '\033[1;33mAVISO: %s\033[0m\n' "$*"; }
error() { printf '\033[1;31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }

buscar() {  # buscar ARCHIVO: primero en ~/TFG, luego junto a este script o en el kit de campaña
  local f
  for f in "$TFG/$1" "$AQUI/$1" "$AQUI/../campana/scripts/$1"; do
    [ -f "$f" ] && { echo "$f"; return 0; }
  done
  return 1
}

interfaces_wifi() {  # todas las interfaces Wi-Fi del equipo, una por línea
  local d
  for d in /sys/class/net/*/wireless; do
    [ -e "$d" ] && basename "$(dirname "$d")"
  done
  return 0
}

interfaz_wifi() {  # la elegida con IF=..., si no la que está conectada, si no la primera
  if [ -n "${IF:-}" ]; then echo "$IF"; return; fi
  local n primera=""
  for n in $(interfaces_wifi); do
    [ -n "$primera" ] || primera=$n
    if iw dev "$n" link 2>/dev/null | grep -q "Connected to"; then echo "$n"; return; fi
  done
  [ -z "$primera" ] || echo "$primera"
}

muestreo() {  # muestreo DIR SEGUNDOS: lecturas de iw cada segundo en DIR/iw.log
  local dir=$1 seg=$2 m
  m=$(buscar muestreo_iw.sh) || error "No encuentro muestreo_iw.sh. Ejecute primero: visita_wifi.sh preparar"
  bash "$m" "$IFW" "$dir/iw.log" & local pid=$!
  local i
  for ((i = seg; i > 0; i -= 10)); do
    printf '\r  quedan %3d s ' "$i"; sleep $((i < 10 ? i : 10))
  done
  printf '\r                \r'
  kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null
}

ejecutar_medir() {  # dumpcap necesita el grupo wireshark; si la sesión aún no lo tiene, se usa sg
  if id -nG | grep -qw wireshark || ! getent group wireshark | grep -qw "$USER"; then
    python3 "$TFG/medir.py" "$@"
  else
    local args; printf -v args '%q ' "$@"
    sg wireshark -c "python3 $(printf '%q' "$TFG/medir.py") $args"
  fi
}

# ---------------------------------------------------------------- preparar
preparar() {
  msg "Instalando los scripts en $TFG"
  mkdir -p "$TFG" "$VISITAS"
  local f origen
  for f in medir.py monitor.py LEEME.txt visita_wifi.sh muestreo_iw.sh procesar.py; do
    origen=""
    for o in "$AQUI/$f" "$AQUI/../campana/scripts/$f"; do [ -f "$o" ] && { origen=$o; break; }; done
    if [ -n "$origen" ] && [ "$(readlink -f "$origen")" != "$(readlink -f "$TFG/$f")" ]; then
      cp "$origen" "$TFG/$f"
    fi
  done
  if [ ! -f "$TFG/configuracion.toml" ] && [ -f "$AQUI/configuracion.toml" ]; then
    cp "$AQUI/configuracion.toml" "$TFG/configuracion.toml"
  fi
  chmod +x "$TFG"/*.sh "$TFG"/*.py 2>/dev/null
  echo "  listo: $(ls "$TFG" | grep -v datos | tr '\n' ' ')"

  local falta=() paquetes=() t
  declare -A PAQ=([iperf3]=iperf3 [fping]=fping [mtr]=mtr-tiny [tracepath]=iputils-tracepath
                  [dig]=bind9-dnsutils [curl]=curl [dumpcap]=wireshark-common [tshark]=tshark [iw]=iw)
  for t in iperf3 fping mtr tracepath dig curl dumpcap tshark iw; do
    command -v "$t" >/dev/null || { falta+=("$t"); paquetes+=("${PAQ[$t]}"); }
  done
  local ok=1
  echo
  if [ ${#falta[@]} -gt 0 ]; then
    ok=0; aviso "faltan herramientas: ${falta[*]}. Instálelas con:"
    echo "    sudo apt update && sudo apt install -y ${paquetes[*]}"
    echo "  (si pregunta si los usuarios sin privilegios pueden capturar paquetes, responda «Sí»)"
  else
    echo "  herramientas: todas instaladas"
  fi
  if ! python3 -c 'import sys, tomllib' 2>/dev/null; then
    ok=0; aviso "Python es anterior a 3.11. Use Ubuntu 24.04 o posterior."
  fi
  if ! getent group wireshark | grep -qw "$USER"; then
    ok=0; aviso "su usuario no puede capturar todavía. Ejecute:"
    echo "    sudo usermod -aG wireshark $USER"
  fi
  if [ ! -f "$TFG/configuracion.toml" ]; then
    ok=0; aviso "falta $TFG/configuracion.toml (los destinos reales). Cópielo desde la carpeta"
    echo "  TFG-mediciones de Google Drive, o desde ~/TFG del equipo fijo, a $TFG/"
  fi
  IFW=$(interfaz_wifi)
  if [ -z "$IFW" ]; then
    ok=0; aviso "no encuentro una interfaz Wi-Fi en este equipo."
  else
    echo "  interfaz Wi-Fi: $IFW"
    if [ "$(interfaces_wifi | wc -l)" -gt 1 ]; then
      aviso "este equipo tiene varias interfaces Wi-Fi: $(interfaces_wifi | tr '\n' ' ')"
      echo "  Se usará $IFW, la que está conectada. Para medir con el adaptador USB, conéctelo"
      echo "  a la red y desconecte las demás:"
      for n in $(interfaces_wifi); do [ "$n" = "$IFW" ] || echo "    nmcli device disconnect $n"; done
    fi
  fi
  [ "$(timedatectl show -p NTPSynchronized --value 2>/dev/null)" = "yes" ] || aviso "el reloj no está sincronizado por NTP."
  echo
  [ $ok = 1 ] && msg "Todo listo. Siguiente paso: visita_wifi.sh verificar" || msg "Resuelva los avisos y vuelva a ejecutar: visita_wifi.sh preparar"
}

# ---------------------------------------------------------------- comprobaciones comunes
comprobar_wifi() {
  IFW=$(interfaz_wifi)
  [ -n "$IFW" ] || error "No encuentro una interfaz Wi-Fi."
  iw dev "$IFW" link | grep -q "Connected to" || error "La interfaz $IFW no está conectada a la red Wi-Fi institucional."
  local sale
  sale=$(ip -o route get 1.1.1.1 2>/dev/null | sed -n 's/.* dev \([^ ]*\).*/\1/p')
  [ "$sale" = "$IFW" ] || error "El tráfico sale por ${sale:-ninguna interfaz}, no por $IFW. Desconecte el cable de red y las demás interfaces Wi-Fi."
  SSID=$(iw dev "$IFW" link | sed -n 's/^\s*SSID: //p')
  BSSID=$(iw dev "$IFW" link | sed -n 's/^Connected to \([0-9a-fA-F:]*\).*/\1/p')
}

desactivar_ahorro() {
  if iw dev "$IFW" get power_save 2>/dev/null | grep -q "on"; then
    msg "Desactivando el ahorro de energía de $IFW (pide la contraseña)"
    $SUDO iw dev "$IFW" set power_save off
  fi
  iw dev "$IFW" get power_save 2>/dev/null | grep -q "off" || error "El ahorro de energía sigue activo (criterio CV-1). No se puede medir así."
}

cargador() {
  local f
  for f in /sys/class/power_supply/*/online; do
    [ -f "$f" ] || continue
    grep -qi mains "$(dirname "$f")/type" 2>/dev/null && { [ "$(cat "$f")" = 1 ] && echo si || echo no; return; }
  done
  echo desconocido
}

choca_con_iperf_fijo() {  # ¿la parte iperf3 de la sesión cae en hh:00-hh:15 de las horas del equipo fijo?
  local ini=$1 a b h desde hasta
  a=$((ini + 120)); b=$((ini + 660))     # iperf3 ocurre entre el minuto 2 y el 11 de la sesión
  for h in "${HORAS_IPERF_FIJO[@]}"; do
    desde=$(date -d "today $h:00" +%s); hasta=$((desde + 900))
    if [ "$a" -lt "$hasta" ] && [ "$b" -gt "$desde" ]; then echo "$h"; return 0; fi
  done
  return 1
}

# ---------------------------------------------------------------- verificar y clasificar
verificar() {
  comprobar_wifi
  local dir="$VISITAS/verificacion_$(date +%Y%m%d-%H%M)"
  mkdir -p "$dir"
  {
    echo "interfaz=$IFW"
    echo "controlador=$(basename "$(readlink -f "/sys/class/net/$IFW/device/driver")" 2>/dev/null)"
    echo "kernel=$(uname -r)"
    echo "sistema=$(. /etc/os-release 2>/dev/null; echo "${PRETTY_NAME:-}")"
    echo "equipo=$(cat /sys/class/dmi/id/sys_vendor /sys/class/dmi/id/product_name 2>/dev/null | tr '\n' ' ')"
  } > "$dir/adaptador.txt"
  cat "$dir/adaptador.txt"
  msg "Leyendo los indicadores de iw durante $LECTURA_S s (no mueva el equipo)"
  muestreo "$dir" "$LECTURA_S"
  python3 "$(buscar procesar.py)" verificar "$dir"
  msg "Resultado guardado en $dir (verificacion.csv y adaptador.txt): con él se completa la Tabla 7."
}

clasificar() {
  local lugar=${1:-}
  [ -n "$lugar" ] || error 'Indique el lugar entre comillas, por ejemplo: visita_wifi.sh clasificar "Biblioteca, mesa 3"'
  comprobar_wifi
  desactivar_ahorro
  local dir="$VISITAS/clasificacion_$(date +%Y%m%d-%H%M)"
  mkdir -p "$dir"
  printf 'punto=por clasificar\nlugar=%s\nssid=%s\nbssid=%s\n' "$lugar" "$SSID" "$BSSID" > "$dir/sesion.env"
  msg "Midiendo la señal en reposo durante $LECTURA_S s en «$lugar» (no mueva el equipo)"
  muestreo "$dir" "$LECTURA_S"
  python3 "$(buscar procesar.py)" estabilidad "$dir"
  msg "Guardado en $dir/estabilidad.csv. Marque la posición exacta del portátil para repetirla en cada visita."
}

# ---------------------------------------------------------------- visita
visita() {
  local punto=${1:-}
  [[ "$punto" =~ ^P[123]$ ]] || error "Indique el punto: P1, P2 o P3 (por ejemplo: visita_wifi.sh visita P2)"
  [ -f "$TFG/configuracion.toml" ] || error "Falta $TFG/configuracion.toml. Ejecute: visita_wifi.sh preparar"
  comprobar_wifi

  local ahora inicio_sesion h
  ahora=$(date +%s); inicio_sesion=$((ahora + ESPERA_S))
  h=$(date +%H | sed 's/^0//')
  if ! { [ "$h" -ge 7 ] && [ "$h" -lt 12 ]; } && ! { [ "$h" -ge 14 ] && [ "$h" -lt 19 ]; }; then
    aviso "son las $(date +%H:%M): fuera de las franjas del diseño (07-12 h y 14-19 h)."
  fi
  if h=$(choca_con_iperf_fijo "$inicio_sesion"); then
    error "La prueba iperf3 de esta visita coincidiría con la del equipo fijo ($h:00-$h:15). Empiece la visita después de las $h:15."
  fi
  [ "$(timedatectl show -p NTPSynchronized --value 2>/dev/null)" = "yes" ] || aviso "el reloj no está sincronizado por NTP (criterio CV-5)."
  [ "$(cargador)" = "no" ] && aviso "el cargador no está conectado: conéctelo para que el sistema no reactive el ahorro de energía."
  desactivar_ahorro

  local id dir
  id="$(date +%Y%m%d-%H%M)_$punto"; dir="$VISITAS/$id"
  mkdir -p "$dir"
  {
    echo "visita=$id"; echo "punto=$punto"; echo "lugar=${LUGAR:-}"; echo "interfaz=$IFW"
    echo "ssid=$SSID"; echo "bssid_inicio=$BSSID"; echo "inicio=$(date -Iseconds)"
    echo "cargador=$(cargador)"; echo "ntp=$(timedatectl show -p NTPSynchronized --value 2>/dev/null)"
  } > "$dir/sesion.env"

  echo
  echo "Antes de seguir, compruebe:"
  echo "  - el portátil está en la posición marcada del punto $punto;"
  echo "  - no hay otras aplicaciones usando internet (navegador, descargas, actualizaciones);"
  echo "  - no se mueve el equipo durante los $MIN_VISITA minutos."
  read -r -p "Incidentes u observaciones (Enter si no hay): " obs || true
  echo "observaciones=$obs" >> "$dir/sesion.env"

  local m
  m=$(buscar muestreo_iw.sh) || error "No encuentro muestreo_iw.sh. Ejecute: visita_wifi.sh preparar"
  bash "$m" "$IFW" "$dir/iw.log" & local pid_iw=$!
  python3 "$TFG/monitor.py" --duracion-min "$MIN_VISITA" > "$dir/monitor.log" 2>&1 & local pid_mon=$!
  trap 'echo; aviso "visita interrumpida"; echo "interrumpida=si" >> "$dir/sesion.env"; kill -INT '"$pid_mon"' 2>/dev/null; kill '"$pid_iw"' 2>/dev/null; wait; exit 130' INT TERM

  msg "Visita $id iniciada: monitoreo continuo durante $MIN_VISITA min. La sesión con iperf3 empieza en $((ESPERA_S / 60)) min."
  sleep "$ESPERA_S"
  msg "Sesión de medición (unos 10 min)"
  ejecutar_medir --punto "$punto" --nota visita --con-iperf3 2>&1 | tee "$dir/medir.log"
  msg "Sesión terminada. El monitoreo sigue hasta completar $MIN_VISITA min; no mueva el equipo."
  wait "$pid_mon"
  kill "$pid_iw" 2>/dev/null; wait "$pid_iw" 2>/dev/null
  trap - INT TERM
  echo "fin=$(date -Iseconds)" >> "$dir/sesion.env"
  echo "bssid_fin=$(iw dev "$IFW" link | sed -n 's/^Connected to \([0-9a-fA-F:]*\).*/\1/p')" >> "$dir/sesion.env"

  python3 - "$(dirname "$(buscar procesar.py)")" "$dir" <<'EOF'
import sys, csv
sys.path.insert(0, sys.argv[1])
from pathlib import Path
import procesar
d = Path(sys.argv[2])
ind = procesar.indicadores(procesar.leer_iw(d / "iw.log"))
if not ind:
    sys.exit("No hay lecturas de iw en la visita.")
avisos = []
if ind.get("psm") == "on":
    avisos.append("CV-1: el ahorro de energía estuvo activo. Repita la visita.")
if len(ind.get("bssids") or []) > 1:
    avisos.append("CV-3: cambió el punto de acceso durante la visita. Repita la visita.")
fila = {k: ("|".join(v) if isinstance(v, list) else v) for k, v in ind.items()}
with open(d / "resumen_wifi.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(fila)); w.writeheader(); w.writerow(fila)
r = lambda x, n=1: "—" if x is None else round(x, n)
print(f"\nRSSI mediana {r(ind.get('rssi'))} dBm · SNR {r(ind.get('snr'))} dB · canal {ind.get('canal')} · "
      f"{ind.get('ancho')} MHz · MCS {ind.get('mcs')} · tasa {r(ind.get('tasa_nominal'))} Mbit/s")
print(f"Reintentos {r(ind.get('reintentos'), 2)} % · ocupación del canal {r(ind.get('ocupacion'))} % · ahorro de energía: {ind.get('psm')}")
for a in avisos:
    print("\033[1;31m" + a + "\033[0m")
if not avisos:
    print("Visita válida según CV-1 y CV-3. Compare la RSSI con la mediana del punto (CV-2: ±6 dB).")
EOF
  echo
  msg "Datos de la visita en $dir y en las tablas de $DATOS."
  echo "Antes de apagar el equipo, copie los datos: visita_wifi.sh respaldar /media/$USER/NOMBRE_DE_LA_MEMORIA"
}

# ---------------------------------------------------------------- respaldar
respaldar() {
  local destino=${1:-}
  [ -n "$destino" ] && [ -d "$destino" ] || error "Indique una carpeta que exista, por ejemplo la memoria USB: /media/$USER/NOMBRE"
  mkdir -p "$destino/TFG-wifi"
  cp -a --update "$DATOS/." "$destino/TFG-wifi/datos/" || error "No se pudo copiar."
  sync
  msg "Copiado a $destino/TFG-wifi/datos ($(du -sh "$destino/TFG-wifi/datos" | cut -f1)). Ya puede retirar la memoria."
}

if [ -n "${1:-}" ] && systemctl --user is-enabled --quiet tfg-medicion.timer 2>/dev/null; then
  # En el equipo fijo, preparar sobrescribiría ~/TFG (el kit que mide por cable) y
  # visita chocaría con su monitoreo. Allí se usa wifi_fijo.sh (GUIA_WIFI_FIJO.md).
  error "Este es el equipo fijo (tiene los temporizadores del cable). Aquí se usa wifi_fijo.sh: vea GUIA_WIFI_FIJO.md."
fi

case "${1:-}" in
  preparar)   preparar ;;
  verificar)  verificar ;;
  clasificar) shift; clasificar "${1:-}" ;;
  visita)     shift; visita "${1:-}" ;;
  respaldar)  shift; respaldar "${1:-}" ;;
  *) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
