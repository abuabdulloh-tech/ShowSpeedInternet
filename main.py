import sys
import os

# 1. PyInstaller --noconsole xatolarini (fileno va __builtin__) tuzatish
if getattr(sys, 'frozen', False):
    import builtins
    sys.modules['__builtin__'] = builtins
    f = open(os.devnull, 'w')
    sys.stdout = f
    sys.stderr = f
    sys.stdin = open(os.devnull, 'r')

import socket
import requests
import speedtest
import winreg
import gc
import ctypes
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon

class SpeedWorker(QThread):
    finished = pyqtSignal(dict)

    def run(self):
        st = None
        try:
            g_ip = requests.get('https://api.ipify.org', timeout=5).text
            st = speedtest.Speedtest(secure=True)
            st.get_best_server()
            download = st.download() / 1_000_000
            upload = st.upload() / 1_000_000
            ping = st.results.ping
            
            self.finished.emit({
                "g_ip": g_ip, "down": f"{download:.1f}",
                "up": f"{upload:.1f}", "ping": f"{ping:.0f}"
            })
        except Exception:
            self.finished.emit({"error": "OFFLINE"})
        finally:
            if st: del st
            gc.collect()

class GhostNetWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.add_to_startup()
        self.initUI()
        self.worker = SpeedWorker()
        self.worker.finished.connect(self.update_labels)
        self.start_update()

    def initUI(self):
        # 2. TASKBARDAN YASHIRISH VA DOIM USTIDA TURISH
        # Qt.WindowType.Tool - Taskbarda ko'rsatmaydi
        # Qt.WindowType.WindowTransparentForInput - Sichqoncha o'tib ketadi
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | 
            Qt.WindowType.WindowStaysOnTopHint | 
            Qt.WindowType.Tool | 
            Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # O'ng pastki burchak (Soat tepasi)
        width, height = 190, 150
        screen = QApplication.primaryScreen().availableGeometry()
        self.setGeometry(screen.width() - width - 10, screen.height() - height - 10, width, height)

        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(4)

        self.labels = {}
        info_types = [
            ("L-IP", "#00d2ff"), ("G-IP", "#00d2ff"), 
            ("DWN", "#00ff88"), ("UP", "#ff007f"), ("PNG", "#e1ff00")
        ]

        for name, color in info_types:
            lbl = QLabel(f"{name}: ...")
            lbl.setStyleSheet(f"""
                color: {color}; font-family: 'Consolas', monospace; 
                font-size: 11pt; font-weight: bold; 
                background: rgba(0, 0, 0, 85); 
                padding: 4px 10px; border-left: 4px solid {color};
                border-radius: 5px;
            """)
            layout.addWidget(lbl)
            self.labels[name] = lbl
        self.setLayout(layout)

    def start_update(self):
        if not self.worker.isRunning(): self.worker.start()

    def update_labels(self, data):
        if "error" not in data:
            self.labels["L-IP"].setText(f"L-IP: {self.get_local_ip()}")
            self.labels["G-IP"].setText(f"G-IP: {data['g_ip']}")
            self.labels["DWN"].setText(f"DWN: {data['down']} Mb/s")
            self.labels["UP"].setText(f"UP: {data['up']} Mb/s")
            self.labels["PNG"].setText(f"PNG: {data['ping']} ms")
        QTimer.singleShot(300000, self.start_update)

    def get_local_ip(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except: return "127.0.0.1"

    def add_to_startup(self):
        try:
            app_path = os.path.realpath(sys.executable)
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_ALL_ACCESS)
            winreg.SetValueEx(key, "NetMonitorGhost", 0, winreg.REG_SZ, f'"{app_path}"')
            winreg.CloseKey(key)
        except: pass

if __name__ == '__main__':
    app = QApplication(sys.argv)
    # Icon fayli bo'lsa yuklaydi, bo'lmasa xato bermaydi
    icon_path = os.path.join(os.path.dirname(os.path.realpath(sys.executable if getattr(sys, 'frozen', False) else __file__)), "icon.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    
    widget = GhostNetWidget()
    widget.show()
    sys.exit(app.exec())