#!/bin/bash
# Órbita — tirar do sistema (as suas definições em ~/.config/carinaeos ficam).
set -e
D=$(cd "$(dirname "$0")" && pwd)
S=""; [ "$(id -u)" -eq 0 ] || S=sudo
while read -r f; do
  [ -n "$f" ] && $S rm -rf "/$f"
done < "$D/ficheiros.txt"
$S update-desktop-database -q /usr/local/share/applications /usr/share/applications 2>/dev/null || true
echo "O Órbita foi tirado. (O tema partilhado em /usr/local/share/carinaeos/comum fica, para os outros apps Carinae.)"
