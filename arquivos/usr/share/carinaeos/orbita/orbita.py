#!/usr/bin/python3
# CarinaeOS — Órbita: a loja de aplicativos. Junta o Flathub, os repositórios .deb do Debian e o
# AppImageHub num só catálogo (catalogo.py). Instalar -> fica no lançador -> abre.
# Segurança: Flathub instala só para o utilizador (isolado); .deb vem dos repositórios do sistema e
# pede a senha; AppImage é de terceiros, sem verificação, e pede confirmação antes.
import json
import os
import re
import shlex
import subprocess
import sys
import time
import unicodedata

sys.path.insert(0, '/usr/share/carinaeos/comum')
from base import correr, iniciar  # noqa: E402

from PySide6.QtCore import (Property, QAbstractListModel, QByteArray, QModelIndex, QObject, QProcess,  # noqa: E402
                            QProcessEnvironment, Qt, QTimer, Signal, Slot)

AQUI = os.path.dirname(os.path.abspath(__file__))
CASA = os.path.expanduser('~')
CACHE = os.path.join(CASA, '.cache/carinaeos/orbita')
CATALOGO = os.path.join(CACHE, 'catalogo.json')
DESCR = os.path.join(CACHE, 'descricoes.json')
REGISTO = os.path.join(CASA, '.local/share/carinaeos/orbita-instalados.json')
FLATHUB = 'https://dl.flathub.org/repo/flathub.flatpakrepo'
INSTALAR = '/usr/local/bin/carinae-instalar'

SECOES = [('descobrir', 'Descobrir', 'starred-symbolic'), ('sites', 'Sites como aplicativos', 'applications-internet'),
          ('internet', 'Internet', 'internet-web-browser'),
          ('escritorio', 'Escritório', 'x-office-document'), ('midia', 'Música e vídeo', 'applications-multimedia'),
          ('jogos', 'Jogos', 'applications-games'), ('criacao', 'Criação', 'applications-graphics'),
          ('dev', 'Programação', 'applications-development'), ('educacao', 'Educação', 'applications-education'),
          ('ciencia', 'Ciência', 'applications-science'), ('sistema', 'Sistema', 'applications-system'),
          ('utilitarios', 'Utilitários', 'applications-utilities'), ('instalados', 'Instalados', 'emblem-checked')]

# a vitrine (Descobrir): o que mais se procura, pela ordem
VITRINE = ['com.google.Chrome', 'site.whatsapp', 'site.instagram', 'site.tiktok', 'site.facebook', 'site.youtube',
           'site.netflix', 'org.mozilla.firefox', 'com.brave.Browser', 'org.libreoffice.LibreOffice',
           'org.onlyoffice.desktopeditors', 'com.spotify.Client', 'org.videolan.VLC', 'com.discordapp.Discord',
           'org.telegram.desktop', 'com.valvesoftware.Steam', 'com.heroicgameslauncher.hgl', 'net.lutris.Lutris',
           'org.gimp.GIMP', 'org.kde.krita', 'org.inkscape.Inkscape', 'org.blender.Blender', 'com.obsproject.Studio',
           'org.kde.kdenlive', 'org.audacityteam.Audacity', 'com.visualstudio.code', 'md.obsidian.Obsidian',
           'org.mozilla.Thunderbird', 'com.anydesk.Anydesk', 'com.rustdesk.RustDesk', 'org.qbittorrent.qBittorrent',
           'com.bitwarden.desktop', 'org.signal.Signal', 'us.zoom.Zoom', 'org.prismlauncher.PrismLauncher',
           'com.github.tchx84.Flatseal']


def normal(t):
    return unicodedata.normalize('NFKD', t or '').encode('ascii', 'ignore').decode().lower()


def url_icone(ic):
    if not ic:
        return 'image://icone/application-x-executable'
    if ic.startswith(('http://', 'https://')):
        return ic
    if ic.startswith('/'):
        return 'file://' + ic
    return 'image://icone/' + ic


class Modelo(QAbstractListModel):
    PAPEIS = ['ident', 'nome', 'resumo', 'icone', 'tipos', 'verificado', 'instalado', 'fila', 'progresso']

    def __init__(self, loja):
        super().__init__()
        self.loja = loja
        self.lista = []

    def roleNames(self):
        return {Qt.UserRole + i: QByteArray(n.encode()) for i, n in enumerate(self.PAPEIS)}

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.lista)

    def data(self, idx, papel):
        if not idx.isValid() or idx.row() >= len(self.lista):
            return None
        a = self.lista[idx.row()]
        n = self.PAPEIS[papel - Qt.UserRole] if papel >= Qt.UserRole else ''
        if n == 'ident': return a['id']
        if n == 'nome': return a['nome']
        if n == 'resumo': return a['resumo']
        if n == 'icone': return a['_icone']
        if n == 'tipos': return ','.join(o['tipo'] for o in a['origens'])
        if n == 'verificado': return any(o.get('verificado') for o in a['origens'])
        if n == 'instalado': return self.loja.tipo_instalado(a)
        if n == 'fila': return self.loja._fila.get(a['id'], '')
        if n == 'progresso': return self.loja._progresso.get(a['id'], 0)
        return None

    def trocar(self, lista):
        self.beginResetModel(); self.lista = lista; self.endResetModel()

    def mudou_app(self, ident):
        for i, a in enumerate(self.lista):
            if a['id'] == ident:
                ix = self.index(i); self.dataChanged.emit(ix, ix)

    def mudou_tudo(self):
        if self.lista:
            self.dataChanged.emit(self.index(0), self.index(len(self.lista) - 1))


class Orbita(QObject):
    mudou = Signal()
    detalheMudou = Signal()
    aviso = Signal(str)
    confirmar = Signal(str, str, str)     # id, tipo, texto (AppImage não verificado)

    def __init__(self):
        super().__init__()
        self._apps, self._por_id, self._por_ref = [], {}, {}
        self._contas = {}
        self._estado = 'A preparar o catálogo…'
        self._secao, self._origem, self._busca = 'descobrir', 'todas', ''
        self._fila, self._progresso, self._proc, self._saida = {}, {}, {}, {}
        self._flatpak, self._deb, self._registo = set(), set(), {}
        self._sel = ''
        self._descricoes = None
        self._ao_vivo = 'boot=live' in open('/proc/cmdline').read()
        self.modelo = Modelo(self)
        QTimer.singleShot(0, self._arrancar)

    # ---------------------------------------------------------------- catálogo
    def _arrancar(self):
        self._ler_instalados()
        if os.path.isfile(CATALOGO):
            self._carregar()
            if time.time() - os.path.getmtime(CATALOGO) > 86400:
                self._refazer(silencioso=True)
        else:
            self._refazer(silencioso=False)

    def _refazer(self, silencioso):
        if not silencioso:
            self._estado = 'A juntar o Flathub, o Debian e o AppImageHub… (só da primeira vez)'
            self.mudou.emit()
        p = QProcess(self)
        cmd = ('flatpak remote-add --user --if-not-exists flathub %s; flatpak update --user --appstream flathub; '
               'python3 %s --forcar') % (FLATHUB, shlex.quote(os.path.join(AQUI, 'catalogo.py')))
        p.finished.connect(lambda *a: self._refeito(p))
        p.start('sh', ['-c', cmd])
        self._proc_cat = p

    def _refeito(self, p):
        if os.path.isfile(CATALOGO):
            self._carregar()
        else:
            self._estado = 'Não consegui montar o catálogo. Verifique a ligação à internet.'
            self.mudou.emit()

    def _carregar(self):
        try:
            d = json.load(open(CATALOGO, encoding='utf-8'))
        except Exception:
            self._estado = 'O catálogo está danificado: a refazer…'
            self.mudou.emit(); self._refazer(True); return
        self._apps = d.get('apps', [])
        self._contas = d.get('contas', {})
        self._por_id, self._por_ref = {}, {}
        for a in self._apps:
            a['_icone'] = url_icone(a.get('icone'))
            a['_busca'] = normal(' '.join([a['nome'], a['resumo'], a['id'], a.get('dev', ''), a.get('apelidos', '')] +
                                          [str(o.get('ref', '')) for o in a['origens']]))
            a['_nome'] = normal(a['nome'])
            self._por_id[a['id']] = a
            for o in a['origens']:
                self._por_ref[(o['tipo'], o.get('ref'))] = a
        self._descricoes = None
        self._estado = ''
        self._filtrar()

    def _filtrar(self):
        s, o, b = self._secao, self._origem, normal(self._busca).strip()
        def ok_origem(a):
            return o == 'todas' or any(x['tipo'] == o for x in a['origens'])
        if b:
            palavras = b.split()
            r = [a for a in self._apps if ok_origem(a) and all(p in a['_busca'] for p in palavras)]
            r.sort(key=lambda a: (0 if a['_nome'] == b else 1 if a['_nome'].startswith(b) else 2 if b in a['_nome'] else 3,
                                  len(a['origens']) * -1, a['_nome']))
        elif s == 'descobrir':
            r = [self._por_ref.get(('flathub', i)) or self._por_id.get(i) for i in VITRINE]
            r = [a for a in r if a]
            r = [a for a in r if ok_origem(a)]
        elif s == 'instalados':
            r = [a for a in self._apps if self.tipo_instalado(a) and ok_origem(a)]
        elif s == 'sites':
            r = sorted((a for a in self._apps if 'sites' in a['secoes'] and ok_origem(a)), key=lambda a: a['_nome'])
        else:
            r = [a for a in self._apps if s in a['secoes'] and ok_origem(a)]
            r.sort(key=lambda a: (not any(x.get('verificado') for x in a['origens']), -len(a['origens']), a['_nome']))
        self.modelo.trocar(r)
        self.mudou.emit()

    # ---------------------------------------------------------------- o que está instalado
    def _ler_instalados(self):
        c, s = correr(['flatpak', 'list', '--app', '--columns=application'])
        self._flatpak = set(s.split()) if c == 0 else set()
        c, s = correr(['dpkg-query', '-W', '-f=${binary:Package} ${db:Status-Abbrev}\n'])
        self._deb = {l.split()[0].split(':')[0] for l in s.splitlines() if l.split()[1:2] == ['ii']} if c == 0 else set()
        try:
            self._registo = json.load(open(REGISTO, encoding='utf-8'))
        except Exception:
            self._registo = {}
        # um AppImage apagado à mão deixa de contar
        self._registo = {k: v for k, v in self._registo.items() if os.path.isfile(v.get('desktop', ''))}

    def _gravar_registo(self):
        os.makedirs(os.path.dirname(REGISTO), exist_ok=True)
        with open(REGISTO + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(self._registo, f, ensure_ascii=False, indent=1)
        os.replace(REGISTO + '.tmp', REGISTO)

    def tipo_instalado(self, a):
        for o in a['origens']:
            if o['tipo'] == 'flathub' and o['ref'] in self._flatpak:
                return 'flathub'
            if o['tipo'] == 'deb' and o['ref'] in self._deb:
                return 'deb'
            if o['tipo'] in ('appimage', 'site') and self._registo.get(a['id'], {}).get('tipo') == o['tipo']:
                return o['tipo']
        return ''

    # ---------------------------------------------------------------- propriedades
    estado = Property(str, lambda s: s._estado, notify=mudou)
    secao = Property(str, lambda s: s._secao, notify=mudou)
    origem = Property(str, lambda s: s._origem, notify=mudou)
    busca = Property(str, lambda s: s._busca, notify=mudou)
    aoVivo = Property(bool, lambda s: s._ao_vivo, constant=True)
    secoes = Property('QVariantList', lambda s: [dict(id=i, nome=n, icone=ic) for i, n, ic in SECOES], constant=True)
    quantos = Property(int, lambda s: len(s.modelo.lista), notify=mudou)
    contas = Property('QVariantMap', lambda s: s._contas, notify=mudou)
    pesquisaInicial = Property(str, lambda s: sys.argv[sys.argv.index('--procurar') + 1]
                               if '--procurar' in sys.argv[:-1] else '', constant=True)

    @Property(QObject, constant=True)
    def apps(self):
        return self.modelo

    @Slot(str)
    def escolherSecao(self, s):
        self._secao, self._busca = s, ''
        self._filtrar()

    @Slot(str)
    def escolherOrigem(self, o):
        self._origem = o
        self._filtrar()

    @Slot(str)
    def pesquisar(self, t):
        self._busca = t.strip()
        self._filtrar()

    # ---------------------------------------------------------------- detalhe
    def _descricao(self, a):
        if self._descricoes is None:
            try:
                self._descricoes = json.load(open(DESCR, encoding='utf-8'))
            except Exception:
                self._descricoes = {}
        for o in a['origens']:
            k = '%s:%s' % (o['tipo'], o.get('ref') or o.get('pagina', ''))
            if self._descricoes.get(k):
                return self._descricoes[k]
        return a.get('resumo', '')

    def _detalhe(self):
        a = self._por_id.get(self._sel)
        if not a:
            return {}
        inst = self.tipo_instalado(a)
        origens = []
        for o in a['origens']:
            t = o['tipo']
            if t == 'site':
                txt, nota = 'Site oficial', 'Abre %s numa janela própria, com o seu navegador · nada fica instalado no sistema' % o.get('host', '')
            elif t == 'flathub':
                txt, nota = 'Flathub', ('Verificado pelo autor · ' if o.get('verificado') else '') + 'isolado do sistema — o mais seguro, sem senha'
            elif t == 'deb':
                txt, nota = 'Debian (.deb)', 'Dos repositórios deste sistema · pede a senha de administrador'
            else:
                txt = 'AppImage'
                nota = ('De terceiros, NÃO verificado · %s' % o['ref']) if o.get('ref') else 'Sem descarga automática: abre a página do projeto'
            origens.append(dict(tipo=t, rotulo=txt, nota=nota, verificado=bool(o.get('verificado')),
                                pagina=o.get('pagina', ''), auto=bool(o.get('ref')), instalada=(t == inst)))
        return dict(id=a['id'], nome=a['nome'], resumo=a['resumo'], icone=a['_icone'], dev=a.get('dev', ''),
                    licenca=a.get('licenca', ''), descricao=self._descricao(a), origens=origens, instalado=inst,
                    fila=self._fila.get(a['id'], ''), progresso=self._progresso.get(a['id'], 0))

    detalhe = Property('QVariantMap', _detalhe, notify=detalheMudou)

    @Slot(str)
    def selecionar(self, ident):
        self._sel = ident
        self.detalheMudou.emit()

    # ---------------------------------------------------------------- instalar / remover / abrir
    def _origem_de(self, a, tipo):
        return next((o for o in a['origens'] if o['tipo'] == tipo), None)

    @Slot(str, str)
    def instalar(self, ident, tipo):
        a = self._por_id.get(ident)
        if not a or ident in self._fila:
            return
        o = self._origem_de(a, tipo)
        if not o:
            return
        if tipo == 'appimage':
            if not o.get('ref'):
                correr(['xdg-open', o['pagina']], espera=False); return
            self.confirmar.emit(ident, tipo, 'Este AppImage vem do projeto %s no GitHub. Ninguém o verifica: '
                                'corre com as suas permissões. Instale só se confia em quem o fez.' % o['ref'])
            return
        self._comecar(a, o)

    @Slot(str, str)
    def confirmado(self, ident, tipo):
        a = self._por_id.get(ident)
        o = a and self._origem_de(a, tipo)
        if o:
            self._comecar(a, o)

    def _comecar(self, a, o):
        if o['tipo'] == 'flathub':
            self._processo(a, o, 'instalando', 'script',
                           ['-qfec', 'flatpak install --user -y --noninteractive flathub ' + shlex.quote(o['ref']), '/dev/null'])
        elif o['tipo'] == 'deb':
            self._processo(a, o, 'instalando', INSTALAR, ['--loja', '--apt', o['ref']])
        elif o['tipo'] == 'site':
            ic = a.get('icone', '') if str(a.get('icone', '')).startswith('https://') else ''
            self._processo(a, o, 'instalando', INSTALAR, ['--loja', '--site', o['ref'], a['nome'], ic, a['id']])
        else:
            self._processo(a, o, 'instalando', INSTALAR, ['--loja', '--appimage-github', o['ref']])

    @Slot(str)
    def remover(self, ident):
        a = self._por_id.get(ident)
        if not a or ident in self._fila:
            return
        t = self.tipo_instalado(a)
        o = self._origem_de(a, t)
        if t == 'flathub':
            c, s = correr(['flatpak', 'list', '--user', '--app', '--columns=application'])
            onde = '--user' if o['ref'] in s.split() else '--system'
            self._processo(a, o, 'removendo', 'script',
                           ['-qfec', 'flatpak uninstall %s -y --noninteractive %s' % (onde, shlex.quote(o['ref'])), '/dev/null'])
        elif t == 'deb':
            self._processo(a, o, 'removendo', INSTALAR, ['--loja', '--remover-deb', o['ref']])
        elif t in ('appimage', 'site'):
            self._processo(a, o, 'removendo', INSTALAR, ['--loja', '--remover-atalho', self._registo[a['id']]['desktop']])

    def _processo(self, a, o, acao, prog, args):
        ident = a['id']
        self._fila[ident] = acao
        self._progresso[ident] = 0
        self._saida[ident] = ''
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        env = QProcessEnvironment.systemEnvironment()
        env.insert('COLUMNS', '200'); env.insert('LC_ALL', 'C.UTF-8')
        p.setProcessEnvironment(env)
        p.readyReadStandardOutput.connect(lambda: self._ler(ident, p))
        p.finished.connect(lambda codigo, *x: self._acabou(a, o, acao, codigo))
        self._proc[ident] = p
        p.start(prog, args)
        self._avisar_mudanca(ident)

    def _ler(self, ident, p):
        txt = bytes(p.readAllStandardOutput()).decode(errors='ignore')
        self._saida[ident] = (self._saida.get(ident, '') + txt)[-6000:]
        m = re.findall(r'PROGRESSO (\d+)', txt) or re.findall(r'(\d{1,3})%', txt)
        if m:
            self._progresso[ident] = min(100, int(m[-1]))
            self._avisar_mudanca(ident)

    def _avisar_mudanca(self, ident):
        self.modelo.mudou_app(ident)
        if ident == self._sel:
            self.detalheMudou.emit()

    def _acabou(self, a, o, acao, codigo):
        ident = a['id']
        self._fila.pop(ident, None)
        self._proc.pop(ident, None)
        saida = self._saida.pop(ident, '')
        res = {}
        for l in saida.splitlines():
            if l.startswith('RESULTADO '):
                try: res = json.loads(l[10:])
                except ValueError: pass
        ok = (codigo == 0) if o['tipo'] == 'flathub' else bool(res.get('ok'))
        if not ok:
            bruto = re.sub(r'\x1b\[[0-9;?]*[A-Za-z]', '', saida).replace('\r', '\n')
            linhas = [l.strip() for l in bruto.splitlines() if l.strip() and not l.startswith(('PROGRESSO', 'RESULTADO'))]
            msg = res.get('mensagem') or (linhas[-1] if linhas else '')
            self.aviso.emit('Não foi possível %s %s. %s' % ('instalar' if acao == 'instalando' else 'remover', a['nome'], msg))
        elif o['tipo'] in ('appimage', 'site'):
            if acao == 'instalando':
                self._registo[ident] = dict(tipo=o['tipo'], desktop=res.get('desktop', ''), ref=o['ref'])
            else:
                self._registo.pop(ident, None)
            self._gravar_registo()
        self._ler_instalados()
        correr(['kbuildsycoca6'])
        if ok and acao == 'instalando':
            self._abrir(a, o, res.get('desktop', ''))
        if self._secao == 'instalados' and not self._busca:
            self._filtrar()
        self.modelo.mudou_tudo()
        self.detalheMudou.emit()

    def _abrir(self, a, o, desktop=''):
        if o['tipo'] == 'flathub':
            correr(['flatpak', 'run', o['ref']], espera=False)
            return
        if not desktop and o['tipo'] == 'deb':
            c, s = correr(['dpkg', '-L', o['ref']])
            ds = [l for l in s.splitlines() if l.startswith('/usr/share/applications/') and l.endswith('.desktop')]
            desktop = ds[0] if ds else ''
        if not desktop and o['tipo'] in ('appimage', 'site'):
            desktop = self._registo.get(a['id'], {}).get('desktop', '')
        if desktop and os.path.isfile(desktop):
            correr(['gio', 'launch', desktop], espera=False)

    @Slot(str)
    def abrir(self, ident):
        a = self._por_id.get(ident)
        t = a and self.tipo_instalado(a)
        if t:
            self._abrir(a, self._origem_de(a, t))

    @Slot(str)
    def abrirPagina(self, url):
        if url.startswith('https://'):
            correr(['xdg-open', url], espera=False)

    @Slot()
    def atualizarCatalogo(self):
        self._refazer(silencioso=False)


if __name__ == '__main__':
    sys.exit(iniciar('carinaeos-orbita', 'Órbita', 'carinaeos-orbita',
                     os.path.join(AQUI, 'Main.qml'), {'orbita': Orbita}))
