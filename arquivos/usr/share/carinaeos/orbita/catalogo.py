#!/usr/bin/python3
"""CarinaeOS — Órbita: junta num só catálogo os aplicativos do Flathub, dos repositórios .deb (Debian)
e do AppImageHub. Um aplicativo que existe em várias origens fica num só cartão, com as origens
por ordem de segurança (Flathub verificado > Flathub > Debian > AppImage).

  catalogo.py [--forcar]      escreve ~/.cache/carinaeos/orbita/catalogo.json (+ descricoes.json)

Só lê ficheiros locais (o appstream que o flatpak e o apt já descarregam) e, no máximo uma vez
por dia, o índice público do AppImageHub. Não fica nada a correr depois.
"""
import glob, gzip, json, os, re, sys, time, unicodedata, urllib.request
import xml.etree.ElementTree as ET

CASA = os.path.expanduser('~')
CACHE = os.path.join(CASA, '.cache/carinaeos/orbita')
SAIDA = os.path.join(CACHE, 'catalogo.json')
DESCR = os.path.join(CACHE, 'descricoes.json')
FEED = os.path.join(CACHE, 'appimagehub.json')
FEED_URL = 'https://appimage.github.io/feed.json'
AI_MEDIA = 'https://appimage.github.io/database/'
LINGUAS = ['pt_BR', 'pt-BR', 'pt', 'pt_PT', 'C', 'en', 'en_US', 'en_GB']

FLATHUB_DIRS = [os.path.join(CASA, '.local/share/flatpak/appstream/flathub/x86_64/active'),
                '/var/lib/flatpak/appstream/flathub/x86_64/active']
DEP11 = '/var/lib/apt/lists/*_dep11_Components-amd64.yml.gz'
DEP11_ICONES = ['/var/lib/swcatalog/icons', '/var/lib/app-info/icons']

# as categorias do freedesktop -> as secções da Órbita
SECOES = [('Game', 'jogos'), ('AudioVideo', 'midia'), ('Audio', 'midia'), ('Video', 'midia'),
          ('Graphics', 'criacao'), ('Development', 'dev'), ('Office', 'escritorio'),
          ('Network', 'internet'), ('Education', 'educacao'), ('Science', 'ciencia'),
          ('System', 'sistema'), ('Settings', 'sistema'), ('Utility', 'utilitarios')]


def secoes(cats):
    out = []
    for c, s in SECOES:
        if c in cats and s not in out:
            out.append(s)
    return out or ['utilitarios']


def chave_nome(n):
    n = unicodedata.normalize('NFKD', n or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '', n)


def limpar_html(t):
    t = re.sub(r'\s+', ' ', t or '')
    t = re.sub(r'<li>\s*', '• ', t)
    t = re.sub(r'\s*</(p|li|ul|ol)>\s*', '\n', t)
    t = re.sub(r'<[^>]+>', '', t)
    t = re.sub(r'[ \t]+', ' ', t)
    t = re.sub(r'\n\s*\n+', '\n\n', t).strip()
    return t[:1500]


def escolher(d):
    for l in LINGUAS:
        if d.get(l):
            return d[l]
    return next(iter(d.values()), '') if d else ''


# ------------------------------------------------------------------ Flathub (appstream XML)
def ler_flathub():
    for base in FLATHUB_DIRS:
        f = os.path.join(base, 'appstream.xml.gz')
        g = os.path.join(base, 'appstream.xml')
        if os.path.isfile(f) or os.path.isfile(g):
            break
    else:
        return [], {}
    abrir = (lambda: gzip.open(f, 'rb')) if os.path.isfile(f) else (lambda: open(g, 'rb'))
    XL = '{http://www.w3.org/XML/1998/namespace}lang'
    apps, descr = [], {}
    with abrir() as fh:
        for ev, el in ET.iterparse(fh, events=('end',)):
            if el.tag != 'component':
                continue
            if el.get('type') not in ('desktop-application', 'desktop'):
                el.clear(); continue
            ident = re.sub(r'\.desktop$', '', (el.findtext('id') or '').strip())
            if not ident:
                el.clear(); continue
            nomes, resumos, descs = {}, {}, {}
            for n in el.findall('name'):
                nomes[n.get(XL, 'C')] = (n.text or '').strip()
            for n in el.findall('summary'):
                resumos[n.get(XL, 'C')] = (n.text or '').strip()
            for n in el.findall('description'):
                descs[n.get(XL, 'C')] = ET.tostring(n, encoding='unicode')
            cats = [c.text for c in el.findall('categories/category') if c.text]
            icone = ''
            for ic in el.findall('icon'):
                if ic.get('type') == 'cached' and ic.get('height') == '128' and not ic.get('scale'):
                    icone = os.path.join(base, 'icons/128x128', (ic.text or '').strip())
            if not icone or not os.path.isfile(icone):
                rem = [ic.text for ic in el.findall('icon') if ic.get('type') == 'remote']
                icone = rem[0] if rem else ''
            verif = False
            for v in el.findall('custom/value'):
                if v.get('key') == 'flathub::verification::verified' and (v.text or '') == 'true':
                    verif = True
            ref = (el.findtext('bundle') or '').split('/')[1] if (el.findtext('bundle') or '').count('/') >= 2 else ident
            devs = {n.get(XL, 'C'): (n.text or '').strip() for n in el.findall('developer/name') + el.findall('developer_name')}
            dev = escolher(devs)
            apps.append(dict(id=ident, nome=escolher(nomes) or ident, resumo=escolher(resumos), cats=cats,
                             icone=icone, dev=dev, licenca=(el.findtext('project_license') or '').strip(),
                             origem=dict(tipo='flathub', ref=ref, verificado=verif)))
            d = escolher(descs)
            if d:
                descr['flathub:' + ref] = limpar_html(re.sub(r'^<description[^>]*>|</description>$', '', d))
            el.clear()
    return apps, descr


# ------------------------------------------------------------------ Debian / Ubuntu (DEP-11 YAML)
def _valor(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in '\'"':
        v = v[1:-1].replace("''", "'")
    return v


def ler_dep11():
    apps, descr = [], {}
    for f in sorted(glob.glob(DEP11)):
        origem, media = '', ''
        with gzip.open(f, 'rt', encoding='utf-8', errors='replace') as fh:
            doc = []
            for linha in fh:
                if linha.startswith('---'):
                    if doc:
                        r = _doc_dep11(doc, origem, media)
                        if isinstance(r, tuple) and r[0] == 'cab':
                            origem, media = r[1], r[2]
                        elif r:
                            apps.append(r[0])
                            if r[1]:
                                descr['deb:' + r[0]['origem']['ref']] = r[1]
                    doc = []
                else:
                    doc.append(linha.rstrip('\n'))
            if doc:
                r = _doc_dep11(doc, origem, media)
                if r and not (isinstance(r, tuple) and r[0] == 'cab'):
                    apps.append(r[0])
    return apps, descr


def _doc_dep11(linhas, origem, media):
    topo = {}; chave = None; sub = {}
    for l in linhas:
        if not l.strip():
            continue
        if l[0] not in ' -':
            k, _, v = l.partition(':')
            chave = k.strip(); sub = {}
            topo[chave] = _valor(v) if v.strip() and v.strip() not in ('>-', '|', '>', '|-') else sub
        elif chave is not None and isinstance(topo.get(chave), dict):
            sub.setdefault('_linhas', []).append(l)
    if topo.get('File') == 'DEP-11':
        return ('cab', topo.get('Origin', ''), topo.get('MediaBaseUrl', ''))
    if topo.get('Type') != 'desktop-application' or not topo.get('Package'):
        return None
    def mapa(k):
        m = {}
        for l in (topo.get(k) or {}).get('_linhas', []) if isinstance(topo.get(k), dict) else []:
            if l.startswith('  ') and not l.startswith('    ') and ':' in l:
                a, _, b = l.strip().partition(':')
                m[a] = _valor(b)
        return m
    def lista(k):
        return [_valor(l.strip()[2:]) for l in (topo.get(k) or {}).get('_linhas', []) if l.strip().startswith('- ')] \
            if isinstance(topo.get(k), dict) else []
    nomes, resumos = mapa('Name'), mapa('Summary')
    cats = lista('Categories')
    icone = ''
    ic = topo.get('Icon')
    if isinstance(ic, dict):
        ls = ic.get('_linhas', [])
        cache_nome, larg, remoto = None, 0, ''
        modo = None
        for l in ls:
            s = l.strip()
            if s in ('cached:', 'remote:', 'stock:'):
                modo = s[:-1]; continue
            if s.startswith('stock:'):
                modo = 'stock'; continue
            if modo == 'cached' and s.startswith('- name:'):
                cache_nome = _valor(s[7:])
            elif modo == 'cached' and s.startswith('width:'):
                try: larg = int(s[6:])
                except ValueError: pass
                if cache_nome and larg in (128, 64):
                    for base in DEP11_ICONES:
                        p = os.path.join(base, origem, '%dx%d' % (larg, larg), cache_nome)
                        if os.path.isfile(p) and (not icone or larg == 128):
                            icone = p
            elif modo == 'remote' and s.startswith('- url:') and not remoto:
                remoto = _valor(s[6:])
        if not icone and remoto:
            icone = remoto if remoto.startswith('http') else media.rstrip('/') + '/' + remoto
    ident = re.sub(r'\.desktop$', '', topo.get('ID', ''))
    desc = ''
    if isinstance(topo.get('Description'), dict):
        blocos, atual, lang = {}, [], None
        for l in topo['Description'].get('_linhas', []):
            if l.startswith('  ') and not l.startswith('    ') and l.strip().endswith(('>-', '|', '>')):
                if lang: blocos[lang] = ' '.join(atual)
                lang = l.strip().split(':')[0]; atual = []
            else:
                atual.append(l.strip())
        if lang: blocos[lang] = ' '.join(atual)
        desc = limpar_html(escolher(blocos))
    return (dict(id=ident, nome=escolher(nomes) or ident, resumo=escolher(resumos), cats=cats, icone=icone,
                 dev='', licenca=topo.get('ProjectLicense', '') if isinstance(topo.get('ProjectLicense'), str) else '',
                 origem=dict(tipo='deb', ref=topo['Package'], repo=origem)), desc)


# ------------------------------------------------------------------ AppImageHub (feed.json)
def ler_appimage(rede=True):
    try:
        velho = time.time() - os.path.getmtime(FEED) > 86400
    except OSError:
        velho = True
    if velho and rede:
        try:
            req = urllib.request.Request(FEED_URL, headers={'User-Agent': 'CarinaeOS-Orbita'})
            dados = urllib.request.urlopen(req, timeout=30).read()
            json.loads(dados)
            os.makedirs(CACHE, exist_ok=True)
            with open(FEED + '.tmp', 'wb') as f:
                f.write(dados)
            os.replace(FEED + '.tmp', FEED)
        except Exception as e:
            print('AppImageHub: sem rede (%s)' % e, file=sys.stderr)
    try:
        itens = json.load(open(FEED, encoding='utf-8')).get('items', [])
    except Exception:
        return [], {}
    apps, descr = [], {}
    for it in itens:
        nome = str(it.get('name') or '').strip()
        if not nome:
            continue
        gh = next((l.get('url') for l in it.get('links') or [] if l.get('type') == 'GitHub'), '')
        pag = next((l.get('url') for l in it.get('links') or [] if l.get('type') == 'Download'), '')
        if not gh and not pag:
            continue
        ics = it.get('icons') or []
        apps.append(dict(id='appimage.' + chave_nome(nome), nome=nome.replace('_', ' '), resumo=str(it.get('description') or '')[:140],
                         cats=it.get('categories') or [], icone=(AI_MEDIA + ics[0]) if ics else '',
                         dev=', '.join(str(a.get('name') or '') for a in (it.get('authors') or [])[:2] if isinstance(a, dict)),
                         licenca=str(it.get('license') or ''),
                         origem=dict(tipo='appimage', ref=gh, pagina=pag or ('https://github.com/' + gh + '/releases'))))
        if it.get('description'):
            descr['appimage:' + (gh or pag)] = str(it['description'])[:1500]
    return apps, descr


# ------------------------------------------------------------------ sites como aplicativos
# (id, nome, endereço oficial, resumo, secções). O ícone é o do próprio site.
SITES = [
    ('facebook', 'Facebook', 'https://www.facebook.com/', 'A rede social da Meta, numa janela própria.', ['internet']),
    ('instagram', 'Instagram', 'https://www.instagram.com/', 'Fotos, reels e mensagens, numa janela própria.', ['internet']),
    ('tiktok', 'TikTok', 'https://www.tiktok.com/', 'Vídeos curtos, numa janela própria.', ['internet', 'midia']),
    ('whatsapp', 'WhatsApp', 'https://web.whatsapp.com/', 'O WhatsApp Web oficial, numa janela própria.', ['internet']),
    ('messenger', 'Messenger', 'https://www.messenger.com/', 'As mensagens do Facebook, numa janela própria.', ['internet']),
    ('x', 'X (Twitter)', 'https://x.com/', 'A rede X, numa janela própria.', ['internet']),
    ('threads', 'Threads', 'https://www.threads.net/', 'A rede Threads, numa janela própria.', ['internet']),
    ('linkedin', 'LinkedIn', 'https://www.linkedin.com/', 'A rede profissional, numa janela própria.', ['internet']),
    ('pinterest', 'Pinterest', 'https://www.pinterest.com/', 'Ideias e inspiração, numa janela própria.', ['internet']),
    ('reddit', 'Reddit', 'https://www.reddit.com/', 'Comunidades e discussões, numa janela própria.', ['internet']),
    ('youtube', 'YouTube', 'https://www.youtube.com/', 'Vídeos, numa janela própria.', ['midia']),
    ('netflix', 'Netflix', 'https://www.netflix.com/', 'Filmes e séries, numa janela própria.', ['midia']),
    ('primevideo', 'Prime Video', 'https://www.primevideo.com/', 'Filmes e séries da Amazon, numa janela própria.', ['midia']),
    ('disneyplus', 'Disney+', 'https://www.disneyplus.com/', 'Filmes e séries da Disney, numa janela própria.', ['midia']),
    ('hbomax', 'HBO Max', 'https://www.hbomax.com/', 'Filmes e séries da HBO, numa janela própria.', ['midia']),
    ('twitch', 'Twitch', 'https://www.twitch.tv/', 'Transmissões ao vivo, numa janela própria.', ['midia', 'jogos']),
    ('chatgpt', 'ChatGPT', 'https://chatgpt.com/', 'O assistente da OpenAI, numa janela própria.', ['escritorio']),
    ('gemini', 'Gemini', 'https://gemini.google.com/', 'O assistente da Google, numa janela própria.', ['escritorio']),
    ('claude', 'Claude', 'https://claude.ai/', 'O assistente da Anthropic, numa janela própria.', ['escritorio']),
    ('gmail', 'Gmail', 'https://mail.google.com/', 'O e-mail da Google, numa janela própria.', ['internet', 'escritorio']),
    ('outlook', 'Outlook', 'https://outlook.live.com/', 'O e-mail da Microsoft, numa janela própria.', ['internet', 'escritorio']),
    ('googledrive', 'Google Drive', 'https://drive.google.com/', 'Os seus ficheiros na nuvem, numa janela própria.', ['escritorio']),
    ('microsoft365', 'Microsoft 365', 'https://www.microsoft365.com/', 'Word, Excel e PowerPoint online, numa janela própria.', ['escritorio']),
    ('teams', 'Microsoft Teams', 'https://teams.microsoft.com/', 'Reuniões e conversas de equipa, numa janela própria.', ['internet', 'escritorio']),
    ('meet', 'Google Meet', 'https://meet.google.com/', 'Videochamadas, numa janela própria.', ['internet']),
    ('canva', 'Canva', 'https://www.canva.com/', 'Design fácil, numa janela própria.', ['criacao']),
    ('figma', 'Figma', 'https://www.figma.com/', 'Design de interfaces, numa janela própria.', ['criacao']),
    ('notion', 'Notion', 'https://www.notion.so/', 'Notas e projetos, numa janela própria.', ['escritorio']),
]


def ler_sites():
    from urllib.parse import urlparse
    apps = []
    for ident, nome, url, resumo, sec in SITES:
        host = urlparse(url).hostname
        apps.append(dict(id='site.' + ident, nome=nome, resumo=resumo, cats=[], secoes=['sites'] + sec,
                         icone='https://www.google.com/s2/favicons?domain=%s&sz=128' % host, dev=host, licenca='',
                         origem=dict(tipo='site', ref=url, host=host)))
    return apps


# nomes por que as pessoas procuram, além do nome oficial
APELIDOS = {'etcher': 'balena balenaetcher gravar iso pen usb', 'xtwitter': 'twitter',
            'libreoffice': 'office word excel', 'onlyofficedesktopeditors': 'office word excel',
            'gnuimagemanipulationprogram': 'gimp photoshop', 'programademanipulacaodeimagemdognu': 'gimp photoshop',
            'krita': 'photoshop pintura', 'kdenlive': 'premiere editor de video', 'obsstudio': 'obs gravar ecra',
            'vlc': 'player video', 'googlechrome': 'navegador browser', 'firefox': 'navegador browser'}


# ------------------------------------------------------------------ juntar
ORDEM = {'site': 0, 'flathub': 1, 'deb': 2, 'appimage': 3}


def juntar(fl, deb, ai):
    out, por_id, por_nome = [], {}, {}
    def novo(a):
        e = dict(id=a['id'], nome=a['nome'], resumo=a['resumo'], icone=a['icone'], dev=a['dev'],
                 licenca=a['licenca'], secoes=a.get('secoes') or secoes(a['cats']), origens=[a['origem']],
                 apelidos=APELIDOS.get(chave_nome(a['nome']), ''))
        out.append(e)
        por_id.setdefault(a['id'].lower(), e)
        por_nome.setdefault(chave_nome(a['nome']), []).append(e)
        return e
    def acrescentar(e, a):
        if any(o['tipo'] == a['origem']['tipo'] for o in e['origens']):
            return
        e['origens'].append(a['origem'])
        e['origens'].sort(key=lambda o: (ORDEM[o['tipo']], not o.get('verificado')))
        if a['origem']['tipo'] == 'site':
            for x in a.get('secoes', []):
                if x not in e['secoes']:
                    e['secoes'].insert(0, x) if x == 'sites' else e['secoes'].append(x)
        for k in ('resumo', 'icone', 'dev', 'licenca'):
            if not e[k] and a[k]:
                e[k] = a[k]
    for a in ler_sites():
        novo(a)
    for a in fl:
        novo(a)
    for a in deb:
        e = por_id.get(a['id'].lower())
        if not e:
            cand = por_nome.get(chave_nome(a['nome']), [])
            ultima = a['id'].split('.')[-1].lower()
            cand = [c for c in cand if c['id'].split('.')[-1].lower() == ultima
                    or chave_nome(a['origem']['ref']) == chave_nome(c['nome'])]
            e = cand[0] if len(cand) == 1 else None
        if e:
            acrescentar(e, a)
        else:
            novo(a)
    for a in ai:
        k = chave_nome(a['nome'])
        cand = [c for c in por_nome.get(k, []) if c['origens'][0]['tipo'] != 'appimage']
        if len(cand) > 1:
            cand = [c for c in cand if c['nome'].lower() == a['nome'].lower()] or cand
            cand = sorted(cand, key=lambda c: ORDEM[c['origens'][0]['tipo']])[:1]
        if len(k) >= 3 and len(cand) == 1:
            acrescentar(cand[0], a)
        else:
            novo(a)
    out.sort(key=lambda e: chave_nome(e['nome']))
    return out


def construir(rede=True):
    t0 = time.time()
    fl, d1 = ler_flathub()
    deb, d2 = ler_dep11()
    ai, d3 = ler_appimage(rede)
    apps = juntar(fl, deb, ai)
    contas = dict(total=len(apps), flathub=len(fl), deb=len(deb), appimage=len(ai), site=len(SITES))
    os.makedirs(CACHE, exist_ok=True)
    for caminho, dados in ((SAIDA, dict(gerado=int(time.time()), contas=contas, apps=apps)),
                           (DESCR, {**d1, **d2, **d3})):
        with open(caminho + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(dados, f, ensure_ascii=False, separators=(',', ':'))
        os.replace(caminho + '.tmp', caminho)
    print('catálogo: %(total)d aplicativos (Flathub %(flathub)d, .deb %(deb)d, AppImage %(appimage)d)' % contas,
          'em %.1f s' % (time.time() - t0))
    return contas


if __name__ == '__main__':
    if '--forcar' not in sys.argv and os.path.isfile(SAIDA) and time.time() - os.path.getmtime(SAIDA) < 86400:
        print('catálogo recente; use --forcar para refazer'); sys.exit(0)
    construir(rede='--sem-rede' not in sys.argv)
