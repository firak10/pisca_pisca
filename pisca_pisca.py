import sys
import math
import random
from PyQt6.QtCore import Qt, QTimer, QPointF
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QRadialGradient, QPainterPath, QScreen
from PyQt6.QtWidgets import QApplication, QWidget, QSystemTrayIcon, QMenu

IS_WINDOWS = sys.platform.startswith("win")

if IS_WINDOWS:
    import ctypes

    GWL_EXSTYLE = -20
    WS_EX_LAYERED = 0x00080000
    WS_EX_TRANSPARENT = 0x00000020


class LuzNatalOverlay(QWidget):
    def __init__(self, screen: QScreen, fase_inicial: float = 0.0):
        super().__init__()
        self.screen_ref = screen
        self.fase_inicial = fase_inicial

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.setGeometry(screen.geometry())

        self.cores = [
            QColor(255, 45, 45),    # Vermelho
            QColor(40, 230, 90),    # Verde
            QColor(255, 210, 30),   # Amarelo/Dourado
            QColor(45, 160, 255),   # Azul
            QColor(255, 70, 200),   # Magenta
        ]

        self.tempo = 0.0
        self.modo = 0
        self.luzes = self._gerar_luzes()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.atualizar_animacao)
        self.timer.start(33)

    def showEvent(self, event):
        super().showEvent(event)
        if IS_WINDOWS:
            hwnd = int(self.winId())
            styles = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            ctypes.windll.user32.SetWindowLongW(
                hwnd, GWL_EXSTYLE, styles | WS_EX_LAYERED | WS_EX_TRANSPARENT
            )

    def definir_modo(self, novo_modo: int):
        self.modo = novo_modo % 3
        self.update()

    def _gerar_luzes(self):
        w, h = self.width(), self.height()
        espacamento = 48
        margem = 14
        pontos = []

        for x in range(margem, max(margem + 1, w - margem), espacamento):
            pontos.append((x, margem, 0))

        for y in range(margem + espacamento, max(margem + 1, h - margem), espacamento):
            pontos.append((w - margem, y, 90))

        for x in range(w - margem - espacamento, margem, -espacamento):
            pontos.append((x, h - margem, 180))

        for y in range(h - margem - espacamento, margem, -espacamento):
            pontos.append((margem, y, 270))

        luzes = []
        for idx, (x, y, angulo) in enumerate(pontos):
            luzes.append({
                "x": x,
                "y": y,
                "angulo": angulo,
                "cor": self.cores[idx % len(self.cores)],
                "fase": self.fase_inicial + idx * 0.45,
                "offset_aleatorio": random.uniform(0, 6.28),
            })
        return luzes

    def atualizar_animacao(self):
        self.tempo += 0.08
        self.update()

    def _calcular_brilho(self, idx, luz):
        if self.modo == 0:
            val = (math.sin(self.tempo * 2.2 - luz["fase"]) + 1) / 2
            return 0.2 + 0.8 * (val ** 1.6)
        elif self.modo == 1:
            par = (idx % 2 == 0)
            ciclo = math.sin(self.tempo * 3.0) > 0
            return 1.0 if (par == ciclo) else 0.15
        else:
            val = (math.sin(self.tempo * 3.5 + luz["offset_aleatorio"]) + 1) / 2
            return 0.15 + 0.85 * (val ** 3)

    def paintEvent(self, event):
        if not self.luzes:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        pen_fio = QPen(QColor(25, 35, 25, 210), 2.5)
        painter.setPen(pen_fio)
        path = QPainterPath()
        path.moveTo(self.luzes[0]["x"], self.luzes[0]["y"])

        for i in range(1, len(self.luzes)):
            p1 = self.luzes[i - 1]
            p2 = self.luzes[i]
            mx = (p1["x"] + p2["x"]) / 2
            my = (p1["y"] + p2["y"]) / 2
            if p1["angulo"] == 0:
                my += 5
            elif p1["angulo"] == 180:
                my -= 5
            elif p1["angulo"] == 90:
                mx -= 5
            elif p1["angulo"] == 270:
                mx += 5
            path.quadTo(QPointF(mx, my), QPointF(p2["x"], p2["y"]))

        path.lineTo(self.luzes[0]["x"], self.luzes[0]["y"])
        painter.drawPath(path)

        for idx, luz in enumerate(self.luzes):
            brilho = self._calcular_brilho(idx, luz)
            cor = luz["cor"]

            painter.save()
            painter.translate(luz["x"], luz["y"])
            balanco = math.sin(self.tempo * 1.5 + idx) * 3.0
            painter.rotate(luz["angulo"] + balanco)

            if brilho > 0.25:
                raio_glow = 26 * brilho
                grad = QRadialGradient(0, 12, raio_glow)
                c_centro = QColor(cor.red(), cor.green(), cor.blue(), int(150 * brilho))
                c_borda = QColor(cor.red(), cor.green(), cor.blue(), 0)
                grad.setColorAt(0.0, c_centro)
                grad.setColorAt(1.0, c_borda)
                painter.setBrush(QBrush(grad))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(QPointF(0, 12), raio_glow, raio_glow)

            painter.setBrush(QColor(35, 45, 35, 240))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(-4, -2, 8, 6, 2, 2)

            cor_bulbo = QColor(
                min(255, int(cor.red() * (0.35 + 0.65 * brilho) + 60 * brilho)),
                min(255, int(cor.green() * (0.35 + 0.65 * brilho) + 60 * brilho)),
                min(255, int(cor.blue() * (0.35 + 0.65 * brilho) + 60 * brilho)),
                245,
            )
            painter.setBrush(cor_bulbo)
            painter.drawEllipse(QPointF(0, 11), 5.2, 8.0)

            painter.restore()


class GerenciadorPiscaPisca:
    def __init__(self, app: QApplication):
        self.app = app
        self.modo_atual = 0
        self.overlays: list[LuzNatalOverlay] = []

        self._criar_overlays()

        self.app.screenAdded.connect(self._recriar_overlays)
        self.app.screenRemoved.connect(self._recriar_overlays)
        for s in self.app.screens():
            s.geometryChanged.connect(self._recriar_overlays)

        self.timer_modo = QTimer()
        self.timer_modo.timeout.connect(self.proximo_modo)
        self.timer_modo.start(12000)

        self._configurar_tray()

    def _criar_overlays(self):
        self._limpar_overlays()
        for idx, screen in enumerate(self.app.screens()):
            overlay = LuzNatalOverlay(screen, fase_inicial=idx * 1.2)
            overlay.definir_modo(self.modo_atual)
            overlay.show()
            self.overlays.append(overlay)

    def _limpar_overlays(self):
        for overlay in self.overlays:
            overlay.timer.stop()
            overlay.close()
            overlay.deleteLater()
        self.overlays.clear()

    def _recriar_overlays(self, *_):
        self._criar_overlays()
        for s in self.app.screens():
            try:
                s.geometryChanged.disconnect(self._recriar_overlays)
            except TypeError:
                pass
            s.geometryChanged.connect(self._recriar_overlays)

    def proximo_modo(self):
        self.modo_atual = (self.modo_atual + 1) % 3
        for overlay in self.overlays:
            overlay.definir_modo(self.modo_atual)

    def _configurar_tray(self):
        self.tray = QSystemTrayIcon(
            self.app.style().standardIcon(self.app.style().StandardPixmap.SP_DialogApplyButton),
            self.app,
        )
        menu = QMenu()

        acao_modo = menu.addAction("Trocar efeito agora (todas as telas)")
        acao_modo.triggered.connect(self.proximo_modo)

        acao_sair = menu.addAction("Desligar pisca-pisca")
        acao_sair.triggered.connect(self.app.quit)

        self.tray.setContextMenu(menu)
        self.tray.setToolTip("Pisca-Pisca de Natal (Windows & macOS)")
        self.tray.show()


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    _gerenciador = GerenciadorPiscaPisca(app)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()