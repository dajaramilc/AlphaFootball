#!/usr/bin/env bash
# Añade Alpha Football al menú de aplicaciones (solo para tu usuario; no copia el juego).
# Uso:  instalar_linux.sh            instala el .desktop y el icono
#       instalar_linux.sh --quitar   los borra (las partidas no se tocan)
# Si mueves la carpeta del juego, vuelve a ejecutarlo.
set -euo pipefail

AQUI="$(dirname "$(readlink -f "$0")")"
DATOS="${XDG_DATA_HOME:-}"
case "$DATOS" in /*) ;; *) DATOS="$HOME/.local/share" ;; esac
ACCESO="$DATOS/applications/AlphaFootball.desktop"
ICONO="$DATOS/icons/hicolor/256x256/apps/AlphaFootball.png"

refrescar() {
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$DATOS/applications" >/dev/null 2>&1 || true
    fi
}

if [ "${1:-}" = "--quitar" ]; then
    rm -f -- "$ACCESO" "$ICONO"
    refrescar
    echo "Alpha Football quitado del menú."
    exit 0
elif [ -n "${1:-}" ]; then
    echo "Uso: $0 [--quitar]" >&2
    exit 2
fi

# Desde el ZIP el script está junto al juego; desde el código, el juego está en dist/
JUEGO="$AQUI"
[ -f "$JUEGO/AlphaFootball" ] || JUEGO="$(dirname "$AQUI")/dist/AlphaFootball"
if [ ! -f "$JUEGO/AlphaFootball" ]; then
    echo "No encuentro el juego. Constrúyelo primero con empaquetado/construir.sh" >&2
    exit 1
fi
chmod +x "$JUEGO/AlphaFootball"

# Exec entre comillas, con los caracteres especiales escapados como pide la especificación .desktop
ruta="$JUEGO/AlphaFootball"
ruta="${ruta//\\/\\\\\\\\}"
ruta="${ruta//\"/\\\\\"}"
ruta="${ruta//\`/\\\\\`}"
ruta="${ruta//\$/\\\\\$}"
ruta="${ruta//%/%%}"

mkdir -p "$(dirname "$ACCESO")" "$(dirname "$ICONO")"
cp -- "$JUEGO/_internal/empaquetado/icono.png" "$ICONO"
while IFS= read -r linea; do
    case "$linea" in
        Exec=*) printf 'Exec="%s"\n' "$ruta" ;;
        # Ruta completa: con el nombre solo, una caché de iconos vieja lo deja sin icono
        Icon=*) printf 'Icon=%s\n' "${ICONO//\\/\\\\}" ;;
        *) printf '%s\n' "$linea" ;;
    esac
done < "$AQUI/AlphaFootball.desktop" > "$ACCESO"
refrescar
echo "Listo: busca «Alpha Football» en el menú de aplicaciones."
echo "En Steam: Juegos > Añadir un juego que no es de Steam."
