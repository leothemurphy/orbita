#!/bin/bash
# Órbita — instalar em qualquer distribuição (Debian, Ubuntu, Fedora, Arch, openSUSE…).
#   bash instalar.sh          (pede a senha de administrador para copiar para o sistema)
# Para tirar: bash desinstalar.sh
set -e
D=$(cd "$(dirname "$0")" && pwd)
S=""; [ "$(id -u)" -eq 0 ] || S=sudo

instalar_pacotes() {      # instala um a um: um nome que a distribuição não tenha não estraga os outros
  for p in "$@"; do
    case $GESTOR in
      apt)    $S env DEBIAN_FRONTEND=noninteractive apt-get install -y -q --no-install-recommends "$p" >/dev/null 2>&1 ;;
      dnf)    $S dnf install -y -q "$p" >/dev/null 2>&1 ;;
      pacman) $S pacman -S --needed --noconfirm "$p" >/dev/null 2>&1 ;;
      zypper) $S zypper -n -q install --no-recommends "$p" >/dev/null 2>&1 ;;
    esac || echo "  (sem o pacote $p nesta distribuição)"
  done
}

if command -v apt-get >/dev/null; then GESTOR=apt; $S apt-get update -q >/dev/null
elif command -v dnf >/dev/null; then GESTOR=dnf
elif command -v pacman >/dev/null; then GESTOR=pacman; $S pacman -Sy --noconfirm >/dev/null
elif command -v zypper >/dev/null; then GESTOR=zypper; $S zypper -n -q refresh >/dev/null
else echo "Não conheço o gestor de pacotes desta distribuição: instale à mão o Python 3 e o PySide6."; GESTOR=""; fi

echo "A instalar o que o Órbita precisa…"
case $GESTOR in
  apt)    instalar_pacotes python3 python3-pyside6.qtcore python3-pyside6.qtgui python3-pyside6.qtqml python3-pyside6.qtquick python3-pyside6.qtquickcontrols2 python3-pyside6.qtnetwork qml6-module-qtquick qml6-module-qtquick-controls qml6-module-qtquick-layouts qml6-module-qtquick-window qml6-module-qtquick-templates qml6-module-qtquick-dialogs qml6-module-qtqml-workerscript qml6-module-qtquick-effects qml6-module-qtcore qt6-svg-plugins fonts-inter xdg-utils libgl1 libegl1 libxkbcommon0 libxkbcommon-x11-0 libfontconfig1 libdbus-1-3 libnss3 libxcomposite1 libxdamage1 libxrandr2 libxtst6 libxshmfence1 libasound2t64 libasound2 libxcb-cursor0 libxkbfile1 libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 libxcb-xkb1 libxcb-render-util0 libxcb-image0 flatpak zenity file unzip ;;
  dnf)    instalar_pacotes python3 python3-pyside6 qt6-qtdeclarative qt6-qtsvg rsms-inter-fonts xdg-utils flatpak zenity file unzip ;;
  pacman) instalar_pacotes python pyside6 qt6-declarative qt6-svg inter-font xdg-utils flatpak zenity file unzip ;;
  zypper) instalar_pacotes python3 python3-pyside6 qt6-declarative-imports qt6-svg google-inter-fonts xdg-utils flatpak zenity file unzip ;;
esac

# se a distribuição não tiver o PySide6 (ou faltar uma parte), vem do PyPI
if ! python3 -c 'import PySide6.QtQuick, PySide6.QtQuickControls2' 2>/dev/null; then
  echo "A instalar o PySide6 pelo pip (a distribuição não o tem completo)…"
  command -v pip3 >/dev/null || instalar_pacotes python3-pip python-pip
  $S python3 -m pip install -q --break-system-packages PySide6 dbus-python 2>/dev/null \
    || $S python3 -m pip install -q PySide6 dbus-python
fi

echo "A copiar os ficheiros…"
$S cp -a "$D/arquivos/." /
# o tema partilhado dos apps do CarinaeOS (alguns procuram-no em /usr/share/carinaeos/comum)
if [ ! -e /usr/share/carinaeos/comum ]; then
  $S mkdir -p /usr/share/carinaeos
  $S ln -s /usr/local/share/carinaeos/comum /usr/share/carinaeos/comum
fi
$S gtk-update-icon-cache -qtf /usr/local/share/icons/hicolor 2>/dev/null || true
$S update-desktop-database -q /usr/local/share/applications /usr/share/applications 2>/dev/null || true

if python3 -c 'import PySide6.QtQuick, PySide6.QtQuickControls2' 2>/dev/null; then
  echo "Pronto: o Órbita está no menu de aplicativos."
else
  echo "AVISO: o Órbita foi copiado, mas falta uma parte do PySide6:"; python3 -c 'import PySide6.QtQuick, PySide6.QtQuickControls2' || true; exit 1
fi
