pragma Singleton
// CarinaeOS — o modo claro / escuro dos nossos apps.
// O modo vem de ~/.config/carinaeos/aparencia.conf (tema=claro|escuro), escrito pelo carinae-tema.
// As cores dos apps foram desenhadas no escuro: no modo claro, Tema.c() e Tema.rgba() trocam a luminosidade
// (fundos escuros -> claros, textos claros -> escuros) e mantêm a tonalidade; as cores de destaque ficam.
import QtQuick
import QtCore

QtObject {
    id: t
    property bool escuro: true
    readonly property bool claro: !escuro

    property Settings _conf: Settings {
        location: StandardPaths.writableLocation(StandardPaths.ConfigLocation) + "/carinaeos/aparencia.conf"
    }
    function _ler() {
        _conf.sync();
        const v = String(_conf.value("tema", "escuro"));
        if (escuro !== (v !== "claro")) escuro = (v !== "claro");
    }
    property Timer _vigia: Timer { interval: 1500; running: true; repeat: true; onTriggered: t._ler() }
    Component.onCompleted: _ler()

    function _hsl(r, g, b) {
        const mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2;
        let h = 0, s = 0;
        if (mx !== mn) {
            const d = mx - mn;
            s = l > 0.5 ? d / (2 - mx - mn) : d / (mx + mn);
            if (mx === r) h = (g - b) / d + (g < b ? 6 : 0);
            else if (mx === g) h = (b - r) / d + 2;
            else h = (r - g) / d + 4;
            h /= 6;
        }
        return [h, s, l];
    }
    function _rgb(h, s, l) {
        if (s === 0) return [l, l, l];
        const f = (p, q, x) => { if (x < 0) x += 1; if (x > 1) x -= 1;
            return x < 1/6 ? p + (q - p) * 6 * x : x < 1/2 ? q : x < 2/3 ? p + (q - p) * (2/3 - x) * 6 : p; };
        const q = l < 0.5 ? l * (1 + s) : l + s - l * s, p = 2 * l - q;
        return [f(p, q, h + 1/3), f(p, q, h), f(p, q, h - 1/3)];
    }
    // a mesma cor no modo claro (r, g, b em 0..1)
    function _claro(r, g, b) {
        let [h, s, l] = _hsl(r, g, b);
        if (l < 0.36) {                       // fundos e superfícies escuras -> claras
            l = 0.985 - Math.max(0, l - 0.06) * 0.55;
            s = s * 0.55;
        } else if (l > 0.72 && s < 0.45) {    // textos e ícones claros -> escuros
            l = Math.max(0.10, 1.0 - l * 0.86);
        } else if (s >= 0.35) {               // cores de destaque: ficam, um pouco mais escuras se forem pálidas
            l = Math.min(l, 0.58);
        } else {                              // cinzentos médios (textos secundários)
            l = Math.min(0.62, Math.max(0.30, 1.05 - l));
        }
        return _rgb(h, s, l);
    }
    function _hex(v) { const x = Math.round(Math.max(0, Math.min(1, v)) * 255).toString(16); return x.length < 2 ? "0" + x : x; }

    // uma cor "#rgb", "#rrggbb" ou "#aarrggbb" (como no QML) no modo atual; devolve texto "#..."
    function c(x) {
        if (t.escuro || typeof x !== "string" || x[0] !== "#") return x;
        let s = x.substring(1), a = "";
        if (s.length === 3) s = s[0] + s[0] + s[1] + s[1] + s[2] + s[2];
        else if (s.length === 8) { a = s.substring(0, 2); s = s.substring(2); }
        else if (s.length !== 6) return x;
        const n = parseInt(s, 16);
        const k = _claro(((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255);
        return "#" + a + _hex(k[0]) + _hex(k[1]) + _hex(k[2]);
    }
    // o mesmo que Qt.rgba, no modo atual: o branco transparente (realces) passa a lilás-escuro transparente
    function rgba(r, g, b, a) {
        if (t.escuro) return Qt.rgba(r, g, b, a);
        if (r > 0.88 && g > 0.88 && b > 0.88) return Qt.rgba(0.17, 0.13, 0.32, a * 0.85);
        if (r < 0.08 && g < 0.08 && b < 0.08) return Qt.rgba(0, 0, 0, a * 0.45);
        const k = _claro(r, g, b);
        return Qt.rgba(k[0], k[1], k[2], a);
    }
}
