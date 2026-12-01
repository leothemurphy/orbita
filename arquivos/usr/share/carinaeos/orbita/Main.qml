// CarinaeOS — Órbita: a loja. Flathub + Debian (.deb) + AppImage num só lugar.
import QtQuick
import QtQuick.Controls
import QtQuick.Window
import "file:///usr/local/share/carinaeos/comum/tema"

ApplicationWindow {
    id: janela
    width: 1240
    height: 800
    minimumWidth: 960
    minimumHeight: 620
    visible: true
    title: "Órbita"
    color: Tema.c("#0c0a16")

    readonly property color ambar: Tema.c("#ffb46e")
    readonly property color rosa: Tema.c("#ff6f91")
    readonly property color texto: Tema.c("#f4eee8")
    readonly property color textoSuave: Tema.c("#aea6c4")
    readonly property color cartao: Tema.c("#17142a")
    readonly property color cartaoHover: Tema.c("#211c3a")
    // as cores de cada origem (a mesma em todo o lado: etiquetas, escolha da origem)
    readonly property var corOrigem: ({ site: "#5fd38d", flathub: "#5aa2ff", deb: "#e2456f", appimage: "#ffb46e" })
    readonly property var nomeOrigem: ({ site: "Site", flathub: "Flathub", deb: ".deb", appimage: "AppImage" })

    font.family: "Inter"
    font.pixelSize: 14

    function milhares(n) { return String(Math.round(n || 0)).replace(/\B(?=(\d{3})+(?!\d))/g, "\u2009") }

    // ---- fundo: o céu da Órbita ----------------------------------------------
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: Tema.c("#141233") }
            GradientStop { position: 1.0; color: Tema.c("#090814") }
        }
    }
    Repeater {
        model: Tema.escuro ? 50 : 0
        Rectangle {
            required property int index
            readonly property real r: ((index * 7919) % 97) / 97
            x: ((index * 104729) % 1000) / 1000 * janela.width
            y: ((index * 1299709) % 1000) / 1000 * janela.height
            width: r > 0.85 ? 2.5 : 1.5; height: width; radius: width / 2
            color: "#ffffff"; opacity: 0.10 + r * 0.25
        }
    }

    Connections {
        target: orbita
        function onAviso(msg) { aviso.text = msg; avisoCaixa.visible = true; avisoTempo.restart() }
        function onConfirmar(ident, tipo, txt) { confirma.ident = ident; confirma.tipo = tipo; confirma.texto = txt; confirma.visible = true }
    }

    // ---- peças -------------------------------------------------------------
    component Botao: Rectangle {
        id: b
        property string rotulo
        property bool principal: true
        property bool perigo: false
        signal clicado()
        width: Math.max(104, t.implicitWidth + 34); height: 36; radius: 18
        color: principal ? "transparent" : (perigo ? (r.containsMouse ? Tema.rgba(1, 0.4, 0.45, 0.28) : Tema.rgba(1, 0.4, 0.45, 0.14))
                                                   : (r.containsMouse ? Tema.rgba(1, 1, 1, 0.14) : Tema.rgba(1, 1, 1, 0.08)))
        border.color: principal ? "transparent" : Tema.rgba(1, 1, 1, 0.14)
        Rectangle {
            anchors.fill: parent; radius: parent.radius; visible: b.principal
            opacity: r.containsMouse ? 1 : 0.92
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: janela.rosa }
                GradientStop { position: 1; color: janela.ambar }
            }
        }
        Text { id: t; anchors.centerIn: parent; text: b.rotulo; color: b.principal ? "#1a0f14" : janela.texto; font.weight: Font.Bold; font.pixelSize: 13 }   // tema:fixo
        MouseArea { id: r; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicado() }
        scale: r.pressed ? 0.96 : 1
        Behavior on scale { NumberAnimation { duration: 90 } }
    }

    // etiqueta de origem: um ponto da cor da origem e o nome
    component Etiqueta: Rectangle {
        property string tipo
        property bool verificado: false
        height: 20; radius: 10
        width: et.implicitWidth + 22
        color: Qt.rgba(0, 0, 0, 0)
        border.color: Qt.alpha(janela.corOrigem[tipo] || "#888888", 0.55)
        Rectangle { x: 7; anchors.verticalCenter: parent.verticalCenter; width: 6; height: 6; radius: 3; color: janela.corOrigem[parent.tipo] || "#888888" }
        Text {
            id: et; x: 17; anchors.verticalCenter: parent.verticalCenter
            text: (janela.nomeOrigem[parent.tipo] || parent.tipo) + (parent.verificado ? " ✓" : "")
            color: janela.textoSuave; font.pixelSize: 10; font.weight: Font.DemiBold
        }
    }

    // ---- barra lateral -------------------------------------------------------
    Rectangle {
        id: lateral
        width: 232
        anchors.top: parent.top; anchors.bottom: parent.bottom
        color: Tema.rgba(1, 1, 1, 0.03)
        Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Tema.rgba(1, 1, 1, 0.06) }

        Row {
            id: marca
            x: 20; y: 20
            spacing: 12
            Image { source: "image://icone/carinaeos-orbita"; width: 42; height: 42; sourceSize: Qt.size(84, 84) }
            Column {
                anchors.verticalCenter: parent.verticalCenter
                Text { text: "Órbita"; font.pixelSize: 22; font.weight: Font.Bold; color: janela.texto }
                Text { text: "todos os aplicativos"; font.pixelSize: 11; color: janela.textoSuave }
            }
        }
        Flickable {
            anchors.left: parent.left; anchors.right: parent.right; anchors.leftMargin: 20; anchors.rightMargin: 20
            anchors.top: marca.bottom; anchors.topMargin: 18; anchors.bottom: rodape.top; anchors.bottomMargin: 10
            contentHeight: listaSecoes.height; clip: true
            boundsBehavior: Flickable.StopAtBounds
          Column {
            id: listaSecoes
            width: parent.width; spacing: 3
            Repeater {
                model: orbita.secoes
                delegate: Rectangle {
                    required property var modelData
                    readonly property bool ativo: orbita.secao === modelData.id && orbita.busca === ""
                    width: lateral.width - 40; height: 36; radius: 10
                    color: ativo ? Tema.rgba(1, 0.7, 0.43, 0.16) : (nr.containsMouse ? Tema.rgba(1, 1, 1, 0.05) : "transparent")
                    Row {
                        anchors.verticalCenter: parent.verticalCenter; x: 12; spacing: 12
                        Image { source: "image://icone/" + modelData.icone; width: 18; height: 18; sourceSize: Qt.size(36, 36); anchors.verticalCenter: parent.verticalCenter }
                        Text {
                            text: modelData.nome; anchors.verticalCenter: parent.verticalCenter
                            color: ativo ? janela.ambar : janela.texto
                            font.weight: ativo ? Font.DemiBold : Font.Normal
                        }
                    }
                    MouseArea {
                        id: nr; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: { campo.text = ""; orbita.escolherSecao(modelData.id); grade.positionViewAtBeginning() }
                    }
                }
            }
          }
        }
        Column {
            id: rodape
            anchors.bottom: parent.bottom; anchors.left: parent.left; anchors.right: parent.right; anchors.margins: 20
            spacing: 6
            Text {
                width: parent.width; wrapMode: Text.WordWrap; font.pixelSize: 11
                visible: orbita.estado !== "" || orbita.aoVivo
                text: orbita.estado !== "" ? orbita.estado
                      : "Está a usar o CarinaeOS sem instalar: o que instalar desaparece ao desligar."
                color: janela.ambar
            }
            Text {
                width: parent.width; wrapMode: Text.WordWrap; font.pixelSize: 11; color: janela.textoSuave
                visible: orbita.contas.total > 0
                text: milhares(orbita.contas.total) + " aplicativos\n" +
                      milhares(orbita.contas.flathub) + " Flathub · " + milhares(orbita.contas.deb) + " .deb · " + milhares(orbita.contas.appimage) + " AppImage · " + milhares(orbita.contas.site) + " sites"
            }
            Text {
                text: "Atualizar o catálogo"; font.pixelSize: 11; color: atRato.containsMouse ? janela.ambar : janela.textoSuave
                font.underline: atRato.containsMouse
                MouseArea { id: atRato; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: orbita.atualizarCatalogo() }
            }
        }
    }

    // ---- topo: pesquisa e origem ----------------------------------------------
    Item {
        id: topo
        anchors.left: lateral.right; anchors.right: parent.right; anchors.top: parent.top
        height: 84
        Rectangle {
            id: caixaBusca
            x: 32; anchors.verticalCenter: parent.verticalCenter
            width: Math.min(520, parent.width - filtros.width - 96); height: 42; radius: 21
            color: Tema.rgba(1, 1, 1, campo.activeFocus ? 0.12 : 0.07)
            border.color: campo.activeFocus ? Qt.alpha(janela.ambar, 0.6) : Tema.rgba(1, 1, 1, 0.14)
            Image { id: lupa; x: 15; anchors.verticalCenter: parent.verticalCenter; width: 18; height: 18; source: "image://icone/search"; sourceSize: Qt.size(36, 36); opacity: 0.8 }
            TextField {
                id: campo
                anchors.left: lupa.right; anchors.leftMargin: 8; anchors.right: parent.right; anchors.rightMargin: 14
                anchors.verticalCenter: parent.verticalCenter
                placeholderText: "Pesquisar entre " + milhares(orbita.contas.total) + " aplicativos…"
                placeholderTextColor: janela.textoSuave
                color: janela.texto
                background: Item {}
                onTextChanged: atraso.restart()
                Component.onCompleted: if (orbita.pesquisaInicial) text = orbita.pesquisaInicial
                Timer { id: atraso; interval: 220; onTriggered: { orbita.pesquisar(campo.text); grade.positionViewAtBeginning() } }
            }
        }
        Row {
            id: filtros
            anchors.right: parent.right; anchors.rightMargin: 32; anchors.verticalCenter: parent.verticalCenter
            spacing: 6
            Repeater {
                model: [{ id: "todas", nome: "Todas" }, { id: "site", nome: "Sites" }, { id: "flathub", nome: "Flathub" }, { id: "deb", nome: ".deb" }, { id: "appimage", nome: "AppImage" }]
                delegate: Rectangle {
                    required property var modelData
                    readonly property bool ativo: orbita.origem === modelData.id
                    height: 32; radius: 16; width: ft.implicitWidth + (modelData.id === "todas" ? 26 : 38)
                    color: ativo ? Tema.rgba(1, 1, 1, 0.14) : (fr.containsMouse ? Tema.rgba(1, 1, 1, 0.07) : "transparent")
                    border.color: ativo ? Tema.rgba(1, 1, 1, 0.22) : Tema.rgba(1, 1, 1, 0.10)
                    Rectangle {
                        visible: modelData.id !== "todas"; x: 13; anchors.verticalCenter: parent.verticalCenter
                        width: 7; height: 7; radius: 3.5; color: janela.corOrigem[modelData.id] || "transparent"
                    }
                    Text {
                        id: ft; anchors.verticalCenter: parent.verticalCenter
                        x: modelData.id === "todas" ? 13 : 25
                        text: modelData.nome; color: ativo ? janela.texto : janela.textoSuave
                        font.pixelSize: 12; font.weight: ativo ? Font.DemiBold : Font.Normal
                    }
                    MouseArea { id: fr; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: orbita.escolherOrigem(modelData.id) }
                }
            }
        }
    }

    // ---- a grelha ----------------------------------------------------------------
    GridView {
        id: grade
        anchors.left: lateral.right; anchors.leftMargin: 32
        anchors.right: painel.visible ? painel.left : parent.right; anchors.rightMargin: 16
        anchors.top: topo.bottom; anchors.bottom: parent.bottom
        clip: true
        model: orbita.apps
        readonly property int colunas: Math.max(1, Math.floor((width - 16) / 330))
        cellWidth: Math.floor((width - 16) / colunas)
        cellHeight: 124
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        cacheBuffer: 600

        header: Column {
            width: grade.width - 16
            spacing: 14
            bottomPadding: 16
            Rectangle {
                visible: orbita.secao === "descobrir" && orbita.busca === ""
                width: parent.width; height: 160; radius: 22
                gradient: Gradient {      // tema:fixo — o cartão de boas-vindas é sempre o céu da Órbita
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0.0; color: "#3b2470" }
                    GradientStop { position: 0.6; color: "#7a2f6b" }
                    GradientStop { position: 1.0; color: "#c25a4a" }
                }
                Image { visible: parent.width > 620; anchors.right: parent.right; anchors.rightMargin: 30; anchors.verticalCenter: parent.verticalCenter; width: 128; height: 128; source: "image://icone/carinaeos-orbita"; sourceSize: Qt.size(256, 256); opacity: 0.9 }
                Column {
                    id: bannerTexto
                    x: 32; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                    width: parent.width - (parent.width > 620 ? 220 : 64)
                    Text { text: milhares(orbita.contas.total) + " aplicativos num só lugar"; color: "#ffffff"; font.pixelSize: parent.width > 520 ? 28 : 21; font.weight: Font.Bold; width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight }   // tema:fixo
                    Text {
                        width: parent.width; wrapMode: Text.WordWrap
                        text: "Flathub, Debian, AppImage e os sites de sempre. Instala, aparece no lançador e abre."
                        color: Qt.rgba(1, 1, 1, 0.85); font.pixelSize: parent.width > 520 ? 15 : 13; maximumLineCount: 3; elide: Text.ElideRight   // tema:fixo
                    }
                }
            }
            Row {
                spacing: 12
                Text {
                    text: orbita.busca !== "" ? "Resultados para “" + orbita.busca + "”"
                        : orbita.secao === "descobrir" ? "Em destaque"
                        : (orbita.secoes.find(s => s.id === orbita.secao) || { nome: "" }).nome
                    color: janela.texto; font.pixelSize: 26; font.weight: Font.Bold
                }
                Text {
                    anchors.baseline: parent.children[0].baseline
                    text: milhares(orbita.quantos); color: janela.textoSuave; font.pixelSize: 14
                    visible: orbita.secao !== "descobrir" || orbita.busca !== ""
                }
            }
            Text {
                visible: orbita.quantos === 0 && orbita.estado === ""
                text: orbita.secao === "instalados" && orbita.busca === "" ? "Ainda não instalou nada pela Órbita." : "Nada encontrado. Tente outro nome."
                color: janela.textoSuave
            }
        }

        delegate: Item {
            id: cel
            required property string ident
            required property string nome
            required property string resumo
            required property string icone
            required property string tipos
            required property bool verificado
            required property string instalado
            required property string fila
            required property int progresso
            width: grade.cellWidth; height: grade.cellHeight
            Rectangle {
                anchors.fill: parent; anchors.rightMargin: 16; anchors.bottomMargin: 14
                radius: 18; clip: true
                color: cr.containsMouse || orbita.detalhe.id === cel.ident ? janela.cartaoHover : janela.cartao
                border.color: orbita.detalhe.id === cel.ident ? Qt.alpha(janela.ambar, 0.55) : Tema.rgba(1, 1, 1, 0.07)
                Behavior on color { ColorAnimation { duration: 110 } }
                MouseArea { id: cr; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: orbita.selecionar(cel.ident) }
                Image {
                    id: ic
                    x: 16; y: 16; width: 56; height: 56
                    source: cel.icone; sourceSize: Qt.size(112, 112)
                    asynchronous: true; fillMode: Image.PreserveAspectFit
                    onStatusChanged: if (status === Image.Error) source = "image://icone/application-x-executable"
                }
                Column {
                    anchors.left: ic.right; anchors.leftMargin: 14; anchors.right: parent.right; anchors.rightMargin: 14
                    y: 14; spacing: 3
                    Text { width: parent.width; text: cel.nome; color: janela.texto; font.pixelSize: 15; font.weight: Font.DemiBold; elide: Text.ElideRight }
                    Text { width: parent.width; text: cel.resumo; color: janela.textoSuave; font.pixelSize: 12; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight; height: 32 }
                }
                Row {
                    x: 86; anchors.bottom: parent.bottom; anchors.bottomMargin: 12; spacing: 5
                    Repeater {
                        model: cel.tipos.split(",")
                        delegate: Etiqueta { required property string modelData; tipo: modelData; verificado: modelData === "flathub" && cel.verificado }
                    }
                }
                // estado: instalado / a instalar
                Rectangle {
                    visible: cel.instalado !== "" && cel.fila === ""
                    anchors.right: parent.right; anchors.rightMargin: 12; anchors.bottom: parent.bottom; anchors.bottomMargin: 12
                    width: 22; height: 22; radius: 11; color: Qt.alpha("#5fd38d", 0.2)
                    Text { anchors.centerIn: parent; text: "✓"; color: "#5fd38d"; font.pixelSize: 12; font.weight: Font.Bold }
                }
                Rectangle {
                    visible: cel.fila !== ""
                    anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
                    anchors.margins: 1; height: 3; radius: 2; color: "transparent"
                    Rectangle {
                        height: parent.height; radius: 2
                        width: parent.width * Math.max(0.04, cel.progresso / 100)
                        gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: janela.rosa } GradientStop { position: 1; color: janela.ambar } }
                        Behavior on width { NumberAnimation { duration: 250 } }
                    }
                }
            }
        }
    }

    // ---- detalhe: o painel da direita ---------------------------------------------
    Rectangle {
        id: painel
        readonly property var d: orbita.detalhe
        property string escolha: ""
        visible: d.id !== undefined
        anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom
        width: Math.min(440, parent.width * 0.42)
        color: Tema.c("#120f22")
        border.color: Tema.rgba(1, 1, 1, 0.08)
        onDChanged: {
            // a origem escolhida: a instalada; senão a primeira (a mais segura)
            if (!d.origens) return
            const inst = d.origens.find(o => o.instalada)
            if (inst) escolha = inst.tipo
            else if (!d.origens.find(o => o.tipo === escolha)) escolha = d.origens[0].tipo
        }
        MouseArea { anchors.fill: parent }      // não deixa passar cliques para a grelha

        Rectangle {
            anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 14
            width: 32; height: 32; radius: 16; z: 2
            color: fx.containsMouse ? Tema.rgba(1, 1, 1, 0.14) : Tema.rgba(1, 1, 1, 0.06)
            Text { anchors.centerIn: parent; text: "✕"; color: janela.texto; font.pixelSize: 13 }
            MouseArea { id: fx; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: orbita.selecionar("") }
        }

        Flickable {
            anchors.fill: parent; anchors.margins: 26
            contentHeight: col.height; clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar {}
            Column {
                id: col
                width: parent.width
                spacing: 16
                Image {
                    width: 88; height: 88; source: painel.d.icone || ""; sourceSize: Qt.size(176, 176)
                    asynchronous: true; fillMode: Image.PreserveAspectFit
                    onStatusChanged: if (status === Image.Error) source = "image://icone/application-x-executable"
                }
                Column {
                    width: parent.width; spacing: 4
                    Text { width: parent.width - 40; text: painel.d.nome || ""; color: janela.texto; font.pixelSize: 24; font.weight: Font.Bold; wrapMode: Text.WordWrap }
                    Text { width: parent.width; visible: text !== ""; text: [painel.d.dev, painel.d.licenca].filter(x => x).join(" · "); color: janela.textoSuave; font.pixelSize: 12; wrapMode: Text.WordWrap }
                }

                // ação principal
                Item {
                    width: parent.width; height: 36
                    Rectangle {
                        visible: painel.d.fila !== ""
                        anchors.fill: parent; radius: 18; color: Tema.rgba(1, 1, 1, 0.08)
                        Rectangle {
                            height: parent.height; radius: 18
                            width: Math.max(height, parent.width * ((painel.d.progresso || 0) / 100))
                            gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: janela.rosa } GradientStop { position: 1; color: janela.ambar } }
                            opacity: 0.85
                            Behavior on width { NumberAnimation { duration: 300 } }
                        }
                        Text {
                            anchors.centerIn: parent
                            text: painel.d.fila === "removendo" ? "A remover…" : (painel.d.progresso > 0 ? "A instalar… " + painel.d.progresso + "%" : "A instalar…")
                            color: "#ffffff"; font.pixelSize: 12; font.weight: Font.DemiBold   // tema:fixo
                        }
                    }
                    Row {
                        visible: painel.d.fila === ""
                        spacing: 8
                        Botao { visible: painel.d.instalado !== ""; rotulo: "Abrir"; onClicado: orbita.abrir(painel.d.id) }
                        Botao { visible: painel.d.instalado !== ""; rotulo: "Remover"; principal: false; perigo: true; onClicado: orbita.remover(painel.d.id) }
                        Botao {
                            visible: painel.d.instalado === ""
                            readonly property var o: (painel.d.origens || []).find(x => x.tipo === painel.escolha)
                            rotulo: o && o.tipo === "appimage" && !o.auto ? "Abrir a página" : "Instalar" + (o ? " (" + janela.nomeOrigem[o.tipo] + ")" : "")
                            onClicado: orbita.instalar(painel.d.id, painel.escolha)
                        }
                    }
                }

                // de onde instalar
                Column {
                    width: parent.width; spacing: 8
                    Text { text: (painel.d.origens || []).length > 1 ? "De onde instalar" : "Origem"; color: janela.textoSuave; font.pixelSize: 12; font.weight: Font.DemiBold }
                    Repeater {
                        model: painel.d.origens || []
                        delegate: Rectangle {
                            required property var modelData
                            readonly property bool sel: painel.escolha === modelData.tipo
                            width: col.width; height: oc.implicitHeight + 20; radius: 12
                            color: sel ? Tema.rgba(1, 1, 1, 0.08) : (or_.containsMouse ? Tema.rgba(1, 1, 1, 0.04) : "transparent")
                            border.color: sel ? Qt.alpha(janela.corOrigem[modelData.tipo], 0.7) : Tema.rgba(1, 1, 1, 0.08)
                            Rectangle {
                                x: 12; y: 13; width: 14; height: 14; radius: 7
                                color: "transparent"; border.width: 2; border.color: janela.corOrigem[modelData.tipo]
                                Rectangle { anchors.centerIn: parent; width: 6; height: 6; radius: 3; visible: parent.parent.sel; color: janela.corOrigem[modelData.tipo] }
                            }
                            Column {
                                id: oc; x: 36; y: 10; width: parent.width - 48; spacing: 2
                                Text {
                                    text: modelData.rotulo + (modelData.instalada ? "  · instalado" : "")
                                    color: janela.texto; font.pixelSize: 13; font.weight: Font.DemiBold
                                }
                                Text {
                                    width: parent.width; wrapMode: Text.WordWrap; font.pixelSize: 11
                                    text: modelData.nota
                                    color: modelData.tipo === "appimage" ? janela.ambar : janela.textoSuave
                                }
                            }
                            MouseArea {
                                id: or_; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                enabled: painel.d.instalado === ""
                                onClicked: painel.escolha = modelData.tipo
                            }
                        }
                    }
                }

                Text {
                    width: parent.width; wrapMode: Text.WordWrap
                    text: painel.d.descricao || painel.d.resumo || ""
                    color: janela.texto; font.pixelSize: 13; lineHeight: 1.25
                }
            }
        }
    }

    // ---- confirmação (AppImage não verificado) -----------------------------------
    Rectangle {
        id: confirma
        property string ident
        property string tipo
        property string texto
        visible: false
        anchors.fill: parent
        color: Qt.rgba(0, 0, 0, 0.55)
        MouseArea { anchors.fill: parent; onClicked: confirma.visible = false }
        Rectangle {
            anchors.centerIn: parent
            width: 460; height: cc.implicitHeight + 48; radius: 20
            color: Tema.c("#1b1730"); border.color: Qt.alpha(janela.ambar, 0.6)
            MouseArea { anchors.fill: parent }
            Column {
                id: cc; anchors.centerIn: parent; width: parent.width - 48; spacing: 14
                Text { text: "Instalar um AppImage não verificado?"; color: janela.texto; font.pixelSize: 18; font.weight: Font.Bold; width: parent.width; wrapMode: Text.WordWrap }
                Text { text: confirma.texto; color: janela.textoSuave; width: parent.width; wrapMode: Text.WordWrap; font.pixelSize: 13 }
                Row {
                    anchors.right: parent.right; spacing: 8
                    Botao { rotulo: "Cancelar"; principal: false; onClicado: confirma.visible = false }
                    Botao { rotulo: "Instalar mesmo assim"; onClicado: { confirma.visible = false; orbita.confirmado(confirma.ident, confirma.tipo) } }
                }
            }
        }
    }

    // ---- aviso de erro -----------------------------------------------------------
    Rectangle {
        id: avisoCaixa
        visible: false
        anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 24
        width: Math.min(parent.width - 80, aviso.implicitWidth + 40); height: 44; radius: 22
        color: Tema.c("#3a1724"); border.color: janela.rosa
        Text { id: aviso; anchors.centerIn: parent; color: janela.texto; width: parent.width - 30; elide: Text.ElideRight; horizontalAlignment: Text.AlignHCenter }
        Timer { id: avisoTempo; interval: 7000; onTriggered: avisoCaixa.visible = false }
    }
}
