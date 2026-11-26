#!/usr/bin/python3
"""Focus Timer: public Qt6 APIs, system palette, compositor-native dragging."""
import math
import sys
import time
from PySide6.QtCore import Qt, QTimer, QSettings, QEvent, QRectF, QSize
from PySide6.QtGui import QPainter, QPen, QPalette, QIcon, QFont
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QSpinBox, QComboBox, QCheckBox, QSystemTrayIcon, QMenu, QToolButton, QStyle, QButtonGroup)


def clock():
    # Includes suspend on Linux and ignores wall-clock/NTP changes.
    return time.clock_gettime(time.CLOCK_BOOTTIME) if hasattr(time, 'CLOCK_BOOTTIME') else time.monotonic()


class Countdown:
    def __init__(self, seconds=1500, now=clock):
        self.now = now
        self.duration = seconds
        self.left = float(seconds)
        self.deadline = None
    def remaining(self):
        return max(0.0, self.deadline - self.now()) if self.deadline is not None else self.left
    def start(self):
        if self.deadline is None:
            if self.left <= 0: self.left = float(self.duration)
            self.deadline = self.now() + self.left
    def pause(self):
        self.left = self.remaining()
        self.deadline = None
    def reset(self, seconds=None):
        if seconds is not None: self.duration = seconds
        self.left = float(self.duration)
        self.deadline = None
    def tick(self):
        if self.deadline is not None and self.remaining() <= 0:
            self.left = 0
            self.deadline = None
            return True
        return False
    def text(self):
        total = math.ceil(self.remaining())
        h, rem = divmod(total, 3600)
        m, s = divmod(rem, 60)
        return f'{h:02}:{m:02}:{s:02}' if h else f'{m:02}:{s:02}'


class Stopwatch:
    """Elapsed time; independent from the countdown and immune to clock changes."""
    def __init__(self, now=clock):
        self.now = now
        self.accumulated = 0.0
        self.started_at = None
    @property
    def running(self):
        return self.started_at is not None
    def elapsed(self):
        return self.accumulated + (self.now() - self.started_at if self.running else 0)
    def start(self):
        if not self.running:
            self.started_at = self.now()
    def pause(self):
        self.accumulated = self.elapsed()
        self.started_at = None
    def reset(self):
        self.accumulated = 0.0
        self.started_at = None
    def text(self):
        h, rest = divmod(int(self.elapsed()), 3600)
        m, sec = divmod(rest, 60)
        return f'{h:02}:{m:02}:{sec:02}' if h else f'{m:02}:{sec:02}'


class Dial(QWidget):
    def __init__(self, model, center=True, draggable=False):
        super().__init__()
        self.model, self.center, self.draggable = model, center, draggable
        self.setMinimumSize(80, 80)
        self.setAccessibleName('Remaining time and progress')
    def mousePressEvent(self, event):
        if self.draggable and event.button() == Qt.LeftButton:
            self.window().windowHandle().startSystemMove()
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        side = min(self.width(), self.height()) - 24
        rect = QRectF((self.width()-side)/2, (self.height()-side)/2, side, side)
        width = max(6, side / 22)
        p.setPen(QPen(self.palette().color(QPalette.Mid), width))
        p.drawEllipse(rect)
        pen = QPen(self.palette().color(QPalette.Highlight), width)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        fraction = ((self.model.elapsed() % 60) / 60 if isinstance(self.model, Stopwatch)
                    else self.model.remaining() / max(1, self.model.duration))
        p.drawArc(rect, 90*16, -round(360*16*min(1, fraction)))
        if self.center:
            font = QFont(self.font())
            font.setPointSizeF(max(14, side / (9 if len(self.model.text()) > 5 else 7)))
            p.setFont(font)
            p.setPen(self.palette().color(QPalette.WindowText))
            p.drawText(rect, Qt.AlignCenter, self.model.text())


class DragLabel(QLabel):
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.window().windowHandle().startSystemMove()


def button(text, callback, tooltip=''):
    b = QPushButton(text)
    b.clicked.connect(callback)
    b.setToolTip(tooltip or text)
    return b


class Mini(QWidget):
    """Both layouts share the same controls and the owner's Countdown model."""
    def __init__(self, owner):
        super().__init__(None, Qt.Window | Qt.FramelessWindowHint)
        self.owner = owner
        self.setWindowTitle('Focus Timer — compact')  # Stable KWin rule target.
        self.setObjectName('CompactTimer')
        self.setStyleSheet('#CompactTimer { border: 1px solid palette(mid); border-radius: 14px; }')
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 8, 12, 8)
        root.setSpacing(0)
        self.header = QWidget()
        header = QHBoxLayout(self.header)
        header.setContentsMargins(0, 0, 0, 0)
        header.addStretch()
        header.setSpacing(10)
        self.layout_button = self.icon_button('view-refresh', QStyle.SP_BrowserReload, 'Switch layout', self.switch)
        header.addWidget(self.layout_button)
        header.addWidget(self.icon_button('view-restore', QStyle.SP_TitleBarNormalButton, 'Open main window', owner.restore))
        header.addStretch()
        root.addWidget(self.header)
        self.dial = Dial(owner.model, draggable=True)
        self.label = DragLabel()
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setAccessibleName('Remaining time')
        root.addWidget(self.dial, 1, Qt.AlignCenter)
        root.addWidget(self.label, 1)
        self.controls = QWidget()
        row = QHBoxLayout(self.controls)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        row.addStretch()
        self.play = self.icon_button('media-playback-start', QStyle.SP_MediaPlay, 'Start', owner.toggle)
        self.reset_button = self.icon_button('edit-undo', QStyle.SP_BrowserReload, 'Reset', owner.reset)
        row.addWidget(self.play)
        row.addWidget(self.reset_button)
        row.addStretch()
        root.addWidget(self.controls)
        for widget in (self.header, self.controls):
            widget.setFixedHeight(34)
        self.apply_layout()
    def icon_button(self, name, fallback, label, callback):
        b = QToolButton()
        b.setIcon(QIcon.fromTheme(name, self.style().standardIcon(fallback)))
        b.setIconSize(QSize(22, 22))
        b.setFixedSize(32, 32)
        b.setAutoRaise(True)
        b.setToolTip(label)
        b.setAccessibleName(label)
        b.clicked.connect(callback)
        return b
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.windowHandle().startSystemMove()
    def sync_controls(self, running, label):
        self.play.setIcon(QIcon.fromTheme(
            'media-playback-pause' if running else 'media-playback-start',
            self.style().standardIcon(QStyle.SP_MediaPause if running else QStyle.SP_MediaPlay)))
        self.play.setToolTip(label)
        self.play.setAccessibleName(label)
        self.reset_button.setVisible(not running)
    def switch(self):
        self.owner.layout_picker.setCurrentIndex(1-self.owner.layout_picker.currentIndex())
    def apply_layout(self):
        bar = self.owner.layout_picker.currentIndex() == 1
        self.dial.setVisible(not bar)
        self.label.setVisible(bar)
        self.dial.setFixedSize(170, 170)
        font = QFont(self.font())
        font.setPointSize(28)
        self.label.setFont(font)
        self.setFixedSize(210, 140) if bar else self.setFixedSize(194, 254)
        self.update()
    def closeEvent(self, event):
        event.ignore()
        self.owner.restore()


class Main(QWidget):
    def __init__(self):
        super().__init__()
        self.settings = QSettings('AbhiApps', 'FocusTimer')
        duration = max(1, min(359999, int(self.settings.value('duration', 1500))))
        self.timer_model = Countdown(duration)
        self.stopwatch = Stopwatch()
        self.mode = 0
        self.model = self.timer_model
        self.setWindowTitle('Focus Timer')
        self.resize(390, 540)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        title = QLabel('Focus Timer'); f = title.font(); f.setPointSize(20); title.setFont(f)
        root.addWidget(title)
        # A palette-aware segmented switch selects two independent pages.
        segment = QWidget()
        segment.setObjectName('ModeSwitch')
        segment.setStyleSheet('#ModeSwitch { background: palette(alternate-base); border-radius: 12px; }'
            'QPushButton { border: none; border-radius: 9px; padding: 10px 14px; }'
            'QPushButton:checked { background: palette(highlight); color: palette(highlighted-text); }')
        segments = QHBoxLayout(segment)
        segments.setContentsMargins(4, 4, 4, 4)
        segments.setSpacing(4)
        self.mode_group = QButtonGroup(self)
        for index, (name, icon) in enumerate([('Timer', 'hourglass'), ('Stopwatch', 'chronometer')]):
            tab = QPushButton(name)
            tab.setIcon(QIcon.fromTheme(icon))
            tab.setCheckable(True)
            tab.setMinimumHeight(40)
            self.mode_group.addButton(tab, index)
            segments.addWidget(tab)
        self.mode_group.button(0).setChecked(True)
        root.addWidget(segment)
        self.status = QLabel('Ready when you are')
        root.addWidget(self.status)
        self.dial = Dial(self.model); self.dial.setMinimumHeight(230)
        root.addWidget(self.dial, 1)
        row = QHBoxLayout(); self.inputs = []
        for suffix, value, maximum in [(' h', duration//3600, 99), (' m', duration//60%60, 59), (' s', duration%60, 59)]:
            spin = QSpinBox(); spin.setRange(0, maximum); spin.setSuffix(suffix); spin.setValue(value)
            spin.setAccessibleName({' h':'Hours',' m':'Minutes',' s':'Seconds'}[suffix])
            spin.valueChanged.connect(self.duration_changed); row.addWidget(spin); self.inputs.append(spin)
        root.addLayout(row)
        controls = QHBoxLayout()
        self.play = button('Start', self.toggle)
        controls.addWidget(self.play); controls.addWidget(button('Reset', self.reset)); root.addLayout(controls)
        self.layout_picker = QComboBox(); self.layout_picker.addItems(['Square ring', 'Horizontal bar'])
        self.layout_picker.setCurrentIndex(int(self.settings.value('layout', 0)) % 2)
        root.addWidget(QLabel('Floating timer layout')); root.addWidget(self.layout_picker)
        self.pin = QCheckBox('Keep floating timer above other windows'); self.pin.setChecked(self.settings.value('pin', True, type=bool))
        root.addWidget(self.pin)
        self.pin.setToolTip('Requests keep-above. If KDE ignores it, import the supplied KWin rule. A Force rule overrides this checkbox.')
        root.addWidget(button('Show floating window', self.compact))
        self.mini = Mini(self)
        self.layout_picker.currentIndexChanged.connect(self.layout_changed)
        self.pin.toggled.connect(self.pin_changed)
        self.pin_changed(self.pin.isChecked())
        self.tray = QSystemTrayIcon(QIcon.fromTheme('chronometer', self.style().standardIcon(self.style().StandardPixmap.SP_MediaPlay)), self)
        menu = QMenu(self); menu.addAction('Open timer', self.restore); menu.addAction('Floating timer', self.compact)
        menu.addSeparator(); menu.addAction('Quit', self.close)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason: self.restore() if reason == QSystemTrayIcon.Trigger else None)
        if QSystemTrayIcon.isSystemTrayAvailable(): self.tray.show()
        self.pulse = QTimer(self); self.pulse.timeout.connect(self.refresh); self.pulse.start(100)
        self.mode_group.idClicked.connect(self.set_mode)
        self.set_mode(int(self.settings.value('mode', 0)) % 2)
    def set_mode(self, mode):
        self.mode = mode
        self.model = self.stopwatch if mode else self.timer_model
        self.mode_group.button(mode).setChecked(True)
        self.dial.model = self.model
        self.mini.dial.model = self.model
        description = 'Elapsed time; ring completes one revolution per minute' if mode else 'Remaining time and progress'
        self.dial.setAccessibleName(description)
        self.mini.dial.setAccessibleName(description)
        self.mini.label.setAccessibleName('Elapsed time' if mode else 'Remaining time')
        for spin in self.inputs:
            spin.setVisible(not mode)
        self.settings.setValue('mode', mode)
        self.refresh()
    def duration_changed(self):
        if len(self.inputs) != 3: return
        value = self.inputs[0].value()*3600 + self.inputs[1].value()*60 + self.inputs[2].value()
        self.timer_model.reset(value)
        self.settings.setValue('duration', value)
        self.refresh()
    def toggle(self):
        if self.mode:
            self.stopwatch.pause() if self.stopwatch.running else self.stopwatch.start()
        elif self.timer_model.deadline is not None:
            self.timer_model.pause()
        elif self.timer_model.duration > 0:
            self.timer_model.start()
        self.refresh()
    def reset(self):
        self.model.reset(); self.refresh()
    def refresh(self):
        if self.timer_model.tick():
            QApplication.beep()
            self.tray.showMessage('Focus Timer', 'Time is up!', QSystemTrayIcon.Information, 10000)
            QApplication.alert(self, 10000)
        if self.mode:
            running = self.stopwatch.running
            text = 'Pause' if running else 'Resume' if self.stopwatch.elapsed() > 0 else 'Start'
            enabled = True
            status = 'Stopwatch · Counting up' if running else 'Stopwatch · Paused' if text == 'Resume' else 'Stopwatch · Ready'
        else:
            running = self.timer_model.deadline is not None
            text = 'Pause' if running else ('Resume' if 0 < self.timer_model.remaining() < self.timer_model.duration else 'Start')
            enabled = self.timer_model.duration > 0
            status = 'Timer · Time is up!' if self.timer_model.remaining() == 0 and self.timer_model.duration else ('Timer · Counting down' if running else 'Timer · Paused' if text == 'Resume' else 'Set a duration, then start')
        self.play.setText(text)
        self.mini.sync_controls(running, text)
        self.play.setEnabled(enabled)
        self.mini.play.setEnabled(enabled)
        for spin in self.inputs:
            spin.setEnabled(self.timer_model.deadline is None and self.timer_model.remaining() == self.timer_model.duration)
        other_running = self.timer_model.deadline is not None if self.mode else self.stopwatch.running
        if other_running:
            status += ' · ' + ('Timer' if self.mode else 'Stopwatch') + ' also running'
        self.status.setText(status)
        self.dial.update(); self.mini.dial.update(); self.mini.label.setText(self.model.text())
        compact_font = self.mini.label.font()
        compact_font.setPointSize(22 if len(self.model.text()) > 5 else 28)
        self.mini.label.setFont(compact_font)
        self.setWindowTitle(f'{self.model.text()} — ' + ('Stopwatch' if self.mode else 'Focus Timer'))
        self.tray.setToolTip(f'Timer · {self.timer_model.text()} | Stopwatch · {self.stopwatch.text()}')
    def compact(self):
        self.mini.show(); self.mini.raise_(); self.hide()
    def restore(self):
        self.mini.hide(); self.showNormal(); self.raise_(); self.activateWindow()
    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange and self.isMinimized():
            QTimer.singleShot(0, self.compact)
    def layout_changed(self):
        self.mini.apply_layout(); self.settings.setValue('layout', self.layout_picker.currentIndex())
    def pin_changed(self, checked):
        visible = self.mini.isVisible()
        self.mini.setWindowFlag(Qt.WindowStaysOnTopHint, checked)
        if visible: self.mini.show()
        self.settings.setValue('pin', checked)
    def closeEvent(self, event):
        self.settings.sync()
        self.mini.hide(); self.tray.hide(); QApplication.quit()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('Focus Timer')
    app.setDesktopFileName('org.abhi.FocusTimer')
    app.setQuitOnLastWindowClosed(False)
    window = Main(); window.show()
    return app.exec()

if __name__ == '__main__':
    sys.exit(main())
