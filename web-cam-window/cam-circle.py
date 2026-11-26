#!/usr/bin/env python3
import math
import sys
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QPainter, QPainterPath, QColor, QPen
from PyQt6.QtMultimedia import (
    QCamera,
    QMediaCaptureSession,
    QMediaDevices,
    QVideoSink,
)
from PyQt6.QtWidgets import QApplication, QMenu, QWidget

MIN_SIZE = 100
MAX_SIZE = 600
PRESETS = [110, 160, 240, 360]
SHAPES = ["circle", "squircle", "rounded"]


def make_squircle(rect, n=3.2, steps=120):
    path = QPainterPath()
    cx, cy = rect.center().x(), rect.center().y()
    rx, ry = rect.width() / 2.0, rect.height() / 2.0
    for i in range(steps + 1):
        t = 2.0 * math.pi * i / steps
        cos_t, sin_t = math.cos(t), math.sin(t)
        x = cx + rx * math.copysign(abs(cos_t) ** (2.0 / n), cos_t)
        y = cy + ry * math.copysign(abs(sin_t) ** (2.0 / n), sin_t)
        if i == 0:
            path.moveTo(x, y)
        else:
            path.lineTo(x, y)
    path.closeSubpath()
    return path


class CircleCam(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CamCircle")
        self.size_px = 240
        self.shape_idx = 0
        self.setFixedSize(self.size_px, self.size_px)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.frame_img = None

        self.cam = QCamera()
        self.sink = QVideoSink()
        self.sink.videoFrameChanged.connect(self.on_frame)

        self.session = QMediaCaptureSession()
        self.session.setCamera(self.cam)
        self.session.setVideoSink(self.sink)
        self.cam.start()

    def switch_camera(self, device):
        self.cam.stop()
        self.cam.setCameraDevice(device)
        self.frame_img = None
        self.update()
        self.cam.start()

    def cycle_camera(self):
        devices = QMediaDevices.videoInputs()
        if len(devices) < 2:
            return
        cur_id = self.cam.cameraDevice().id()
        ids = [d.id() for d in devices]
        idx = (ids.index(cur_id) + 1) % len(devices) if cur_id in ids else 0
        self.switch_camera(devices[idx])

    def open_menu(self, global_pos):
        menu = QMenu(self)
        devices = QMediaDevices.videoInputs()
        cur_id = self.cam.cameraDevice().id()
        for dev in devices:
            act = menu.addAction(dev.description() or "Camera")
            act.setCheckable(True)
            act.setChecked(dev.id() == cur_id)
            act.triggered.connect(
                lambda _checked=False, d=dev: self.switch_camera(d)
            )
        if devices:
            menu.addSeparator()
        menu.addAction("Switch Shape (S)", self.cycle_shape)
        menu.addAction("Close (Esc)", self.close)
        menu.exec(global_pos)

    def set_diameter(self, new_size):
        self.size_px = max(MIN_SIZE, min(MAX_SIZE, new_size))
        self.setFixedSize(self.size_px, self.size_px)
        self.update()

    def cycle_shape(self):
        self.shape_idx = (self.shape_idx + 1) % len(SHAPES)
        self.update()

    def get_shape_path(self, rect):
        shape = SHAPES[self.shape_idx]
        if shape == "squircle":
            return make_squircle(rect)
        path = QPainterPath()
        if shape == "rounded":
            radius = rect.width() * 0.22
            path.addRoundedRect(rect, radius, radius)
        else:
            path.addEllipse(rect)
        return path

    def on_frame(self, frame):
        img = frame.toImage()
        if not img.isNull():
            img = img.mirrored(True, False)
            side = min(img.width(), img.height())
            x = (img.width() - side) // 2
            y = (img.height() - side) // 2
            self.frame_img = img.copy(x, y, side, side)
            self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(2, 2, self.size_px - 4, self.size_px - 4)

        path = self.get_shape_path(rect)
        painter.setClipPath(path)

        if self.frame_img:
            painter.drawImage(rect, self.frame_img)
        else:
            painter.fillRect(rect, QColor(24, 24, 28))

        painter.setClipping(False)
        painter.setPen(QPen(QColor(255, 255, 255, 210), 1))
        painter.drawPath(path)

    def wheelEvent(self, event):
        delta = 15 if event.angleDelta().y() > 0 else -15
        self.set_diameter(self.size_px + delta)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            next_sizes = [s for s in PRESETS if s > self.size_px]
            self.set_diameter(next_sizes[0] if next_sizes else PRESETS[0])

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.windowHandle():
            self.windowHandle().startSystemMove()
        elif event.button() == Qt.MouseButton.MiddleButton:
            self.cycle_shape()
        elif event.button() == Qt.MouseButton.RightButton:
            self.open_menu(event.globalPosition().toPoint())

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
        elif event.key() == Qt.Key.Key_C:
            self.cycle_camera()
        elif event.key() in (Qt.Key.Key_S, Qt.Key.Key_Space):
            self.cycle_shape()
        elif event.key() in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
            self.set_diameter(self.size_px + 20)
        elif event.key() == Qt.Key.Key_Minus:
            self.set_diameter(self.size_px - 20)


app = QApplication(sys.argv)
win = CircleCam()
win.show()
sys.exit(app.exec())
