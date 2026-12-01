# CarinaeOS - pecas comuns aos aplicativos Supernova e Orbita (PySide6 + QML)
import os
import shlex
import subprocess
import sys

from PySide6.QtCore import QObject, QProcess, QSize, Qt, Signal, Slot
from PySide6.QtGui import QColor, QGuiApplication, QIcon, QPalette, QPixmap
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtQuickControls2 import QQuickStyle


class Icones(QQuickImageProvider):
    """image://icone/<nome> -> icone do tema (Breeze/CarinaeOS) ou ficheiro."""

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Pixmap)

    def requestPixmap(self, ident, size, pedido):
        lado = max(pedido.width(), pedido.height(), 64)
        if ident.startswith('/') and os.path.exists(ident):
            pm = QPixmap(ident)
            if not pm.isNull():
                return pm.scaled(lado, lado, Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
        icone = QIcon.fromTheme(ident)
        if icone.isNull():
            icone = QIcon.fromTheme('application-x-executable')
        return icone.pixmap(QSize(lado, lado))


def correr(cmd, espera=True):
    """Corre um comando; devolve (codigo, saida). Nunca levanta excecao."""
    try:
        if isinstance(cmd, str):
            cmd = shlex.split(cmd)
        if not espera:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
            return 0, ''
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout.strip()
    except Exception as e:
        return 1, str(e)


def paleta_carinae():
    """As apps Carinae são desenhadas em escuro: os menus, as listas e as caixas dos controlos (que vêm
    da paleta do sistema) ficam escuros também no modo claro, senão o texto claro delas ficava em branco
    sobre branco (o menu do botão direito parecia todo desativado)."""
    p = QPalette()
    cores = {
        QPalette.ColorRole.Window: '#1d1a29', QPalette.ColorRole.WindowText: '#f2f0f6',
        QPalette.ColorRole.Base: '#16131f', QPalette.ColorRole.AlternateBase: '#221e30',
        QPalette.ColorRole.Text: '#f2f0f6', QPalette.ColorRole.PlaceholderText: '#8f87a3',
        QPalette.ColorRole.Button: '#2a2438', QPalette.ColorRole.ButtonText: '#f2f0f6',
        QPalette.ColorRole.BrightText: '#ffffff', QPalette.ColorRole.ToolTipBase: '#2a2438',
        QPalette.ColorRole.ToolTipText: '#f2f0f6', QPalette.ColorRole.Highlight: '#4a3d63',
        QPalette.ColorRole.HighlightedText: '#ffffff', QPalette.ColorRole.Link: '#ffb46e',
        QPalette.ColorRole.Light: '#3a3350', QPalette.ColorRole.Midlight: '#302a42',
        QPalette.ColorRole.Mid: '#26213a', QPalette.ColorRole.Dark: '#100e18',
        QPalette.ColorRole.Shadow: '#000000',
    }
    for papel, cor in cores.items():
        p.setColor(papel, QColor(cor))
    for papel in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        p.setColor(QPalette.ColorGroup.Disabled, papel, QColor('#77737f'))
    return p


def iniciar(nome_app, titulo, icone, qml, contexto):
    QQuickStyle.setStyle('Basic')
    app = QGuiApplication(sys.argv)
    app.setPalette(paleta_carinae())
    app.setApplicationName(nome_app)
    app.setApplicationDisplayName(titulo)
    app.setDesktopFileName(nome_app)
    app.setWindowIcon(QIcon.fromTheme(icone))
    motor = QQmlApplicationEngine()
    motor.addImageProvider('icone', Icones())
    for k, v in contexto.items():
        # pode vir a classe (ou uma função) em vez do objeto: é criada aqui, já com a aplicação Qt a existir
        # (relógios QTimer criados antes da aplicação nunca disparam)
        if callable(v) and not isinstance(v, QObject):
            v = v()
        contexto[k] = v
        motor.rootContext().setContextProperty(k, v)
    motor.load(qml)
    if not motor.rootObjects():
        sys.exit(1)
    # nenhuma janela nasce maior do que o ecrã nem por baixo da Dock (barra de cima ~24 px, Dock ~110 px, com folga para centrar)
    try:
        j = motor.rootObjects()[0]
        g = (j.screen() or app.primaryScreen()).geometry()
        if j.height() > g.height() - 200:
            j.setHeight(max(j.minimumHeight(), g.height() - 200))
        if j.width() > g.width() - 80:
            j.setWidth(max(j.minimumWidth(), g.width() - 80))
    except Exception:
        pass
    return app.exec()
