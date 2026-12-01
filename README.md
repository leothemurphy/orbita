# Órbita

A loja de aplicativos do CarinaeOS: junta o Flathub, os repositórios do sistema (.deb, no Debian/Ubuntu) e o AppImageHub num só catálogo. Instalar → fica no menu → abre.

Faz parte do **CarinaeOS** (https://carinae-os.pt), mas funciona em qualquer distribuição Linux com o Python 3 e o PySide6 (Qt 6).

## Instalar

```bash
git clone https://github.com/leothemurphy/orbita
cd orbita
bash instalar.sh
```

O `instalar.sh` usa o gestor de pacotes da sua distribuição (apt, dnf, pacman ou zypper) para o que faltar e, se a distribuição não tiver o PySide6, instala-o pelo pip.

Para tirar: `bash desinstalar.sh` (as suas definições ficam).

## Usar

- **Órbita** aparece no menu de aplicativos. No terminal: `carinaeos-orbita`.
- Os aplicativos do Flathub instalam-se só para o seu utilizador (não pedem senha).
- No Debian/Ubuntu também mostra os pacotes .deb dos repositórios do sistema (pedem a senha).

## Testado

A cada mudança, o GitHub instala-o em Debian 13, Ubuntu 24.04, Fedora, Arch e openSUSE Tumbleweed (separador *Actions*).
