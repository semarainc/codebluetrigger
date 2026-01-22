"""
Main Window UI for Windows Code Blue Announcer
PyQt5 GUI with status indicators and event log
"""

import sys
import os

from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QCheckBox,
    QTextEdit,
    QPushButton,
    QGroupBox,
    QMessageBox,
    QSystemTrayIcon,
    QMenu,
    QAction,
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject
from PyQt5.QtGui import QIcon, QColor, QPalette, QFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from shared.constants import COLOR_ONLINE, COLOR_OFFLINE
from shared.message import CodeBlueEvent
from ui.settings_dialog import SettingsDialog



DARK_STYLESHEET = """
            QMainWindow {
                background-color: #1e1e1e;
            }
            QLabel {
                color: #ffffff;
            }
            QGroupBox {
                color: #ffffff;
                border: 1px solid #3d3d3d;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QTextEdit {
                background-color: #2d2d2d;
                color: #ffffff;
                border: 1px solid #3d3d3d;
                border-radius: 5px;
                font-family: Consolas, monospace;
            }
            QCheckBox {
                color: #ffffff;
            }
            QPushButton {
                background-color: #3d3d3d;
                color: #ffffff;
                border: none;
                border-radius: 5px;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #4d4d4d;
            }
            QMessageBox {
                background-color: #1e1e1e;
                color: #ffffff;
            }
            QMessageBox QLabel {
                color: #ffffff;
            }
"""

def is_dark_mode():
    """Check if Windows is in Dark Mode"""
    try:
        import winreg
        registry = winreg.ConnectRegistry(None, winreg.HKEY_CURRENT_USER)
        key = winreg.OpenKey(registry, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        return value == 0
    except:
        return False


class SignalBridge(QObject):
    """Bridge for thread-safe signal emission"""
    connection_changed = pyqtSignal(bool)
    cluster_status_changed = pyqtSignal(int, bool)  # (cluster_index, connected)
    event_received = pyqtSignal(str)  # formatted event string
    status_updated = pyqtSignal(str)


class MainWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        
        self.signal_bridge = SignalBridge()
        self.signal_bridge.connection_changed.connect(self._update_connection_status)
        self.signal_bridge.cluster_status_changed.connect(self._update_cluster_status)
        self.signal_bridge.event_received.connect(self._add_event_to_log)
        self.signal_bridge.status_updated.connect(self._update_status)
        
        # Track per-cluster status labels dynamically
        self.cluster_status_labels = {}
        
        self._setup_ui()
        self._setup_system_tray()
    
    def _setup_ui(self):
        """Setup the main UI"""
        self.setWindowTitle("Code Blue Announcer")
        self.setMinimumSize(500, 400)
        if is_dark_mode():
            self.setStyleSheet(DARK_STYLESHEET)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Header with title and status
        header = self._create_header()
        layout.addWidget(header)
        
        # Status group
        status_group = self._create_status_group()
        layout.addWidget(status_group)
        
        # Event log
        log_group = self._create_log_group()
        layout.addWidget(log_group, stretch=1)
        
        # Settings and About
        settings_layout = self._create_settings_layout()
        layout.addLayout(settings_layout)
    
    def _create_header(self) -> QWidget:
        """Create header with title"""
        header = QWidget()
        layout = QHBoxLayout(header)
        layout.setContentsMargins(0, 0, 0, 0)
        
        title = QLabel("🏥 Code Blue Announcer")
        title.setFont(QFont("Segoe UI", 18, QFont.Bold))
        title.setStyleSheet("color: #2196F3;")
        layout.addWidget(title)
        
        layout.addStretch()
        
        return header
    
    def _create_status_group(self) -> QGroupBox:
        """Create status indicators group with dynamic cluster status"""
        group = QGroupBox("Connection Status")
        main_layout = QVBoxLayout(group)
        
        # Overall MQTT Status
        overall_layout = QHBoxLayout()
        mqtt_label = QLabel("Overall:")
        overall_layout.addWidget(mqtt_label)
        
        self.mqtt_status = QLabel("● Connecting...")
        self.mqtt_status.setStyleSheet("color: #FFC107; font-weight: bold;")
        overall_layout.addWidget(self.mqtt_status)
        
        overall_layout.addSpacing(30)
        
        # Queue Status
        queue_label = QLabel("Queue:")
        overall_layout.addWidget(queue_label)
        
        self.queue_status = QLabel("0 events")
        overall_layout.addWidget(self.queue_status)
        
        overall_layout.addSpacing(30)
        
        # Current Status
        self.current_status = QLabel("Idle")
        self.current_status.setStyleSheet("color: #888888;")
        overall_layout.addWidget(self.current_status)
        
        overall_layout.addStretch()
        main_layout.addLayout(overall_layout)
        
        # Per-cluster status row (dynamic)
        self.cluster_status_layout = QHBoxLayout()
        cluster_label = QLabel("Clusters:")
        cluster_label.setStyleSheet("color: #888888;")
        self.cluster_status_layout.addWidget(cluster_label)
        
        # Placeholder - will be populated when clusters connect
        self.cluster_status_container = QWidget()
        self.cluster_status_container_layout = QHBoxLayout(self.cluster_status_container)
        self.cluster_status_container_layout.setContentsMargins(0, 0, 0, 0)
        self.cluster_status_container_layout.setSpacing(10)
        self.cluster_status_layout.addWidget(self.cluster_status_container)
        self.cluster_status_layout.addStretch()
        
        main_layout.addLayout(self.cluster_status_layout)
        
        return group
    
    def _create_log_group(self) -> QGroupBox:
        """Create event log group"""
        group = QGroupBox("Event Log")
        layout = QVBoxLayout(group)
        
        self.event_log = QTextEdit()
        self.event_log.setReadOnly(True)
        self.event_log.setMinimumHeight(150)
        layout.addWidget(self.event_log)
        
        # Clear button
        clear_btn = QPushButton("Clear Log")
        clear_btn.clicked.connect(self._clear_log)
        clear_btn.setMaximumWidth(100)
        layout.addWidget(clear_btn, alignment=Qt.AlignRight)
        
        return group
    
    def _create_settings_layout(self) -> QHBoxLayout:
        """Create settings and about button"""
        layout = QHBoxLayout()
        
        # Auto-start checkbox
        self.auto_start_cb = QCheckBox("Auto start on boot")
        self.auto_start_cb.stateChanged.connect(self._toggle_auto_start)
        layout.addWidget(self.auto_start_cb)
        
        layout.addStretch()
        
        # Settings button
        settings_btn = QPushButton("⚙️ Settings")
        settings_btn.clicked.connect(self._show_settings)
        layout.addWidget(settings_btn)
        
        # About button
        about_btn = QPushButton("About")
        about_btn.clicked.connect(self._show_about)
        layout.addWidget(about_btn)
        
        return layout
    
    def _show_settings(self):
        """Show MQTT settings dialog"""
        dialog = SettingsDialog(self)
        dialog.exec_()
    
    def _setup_system_tray(self):
        """Setup system tray icon (cross-platform)"""
        self.tray_icon = QSystemTrayIcon(self)
        
        # Set icon - use app icon or fallback
        icon_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'assets', 'icon.png')
        if os.path.exists(icon_path):
            self.tray_icon.setIcon(QIcon(icon_path))
        else:
            # Fallback: create a simple colored icon
            from PyQt5.QtGui import QPixmap, QPainter
            pixmap = QPixmap(32, 32)
            pixmap.fill(QColor('#2196F3'))
            self.tray_icon.setIcon(QIcon(pixmap))
        
        self.tray_icon.setToolTip('Code Blue Announcer')
        
        # Create menu
        tray_menu = QMenu()
        
        show_action = QAction("Show", self)
        show_action.triggered.connect(self._show_window)
        tray_menu.addAction(show_action)
        
        tray_menu.addSeparator()
        
        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self._quit_app)
        tray_menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self._tray_activated)
        
        # Check if system tray is available
        self.tray_available = QSystemTrayIcon.isSystemTrayAvailable()
        if not self.tray_available:
            print("System tray not available on this platform")
    
    def _show_window(self):
        """Show and activate the main window"""
        self.show()
        self.raise_()
        self.activateWindow()
    
    def _update_connection_status(self, connected: bool):
        """Update overall MQTT connection status display"""
        if connected:
            self.mqtt_status.setText("● Online")
            self.mqtt_status.setStyleSheet(f"color: {COLOR_ONLINE}; font-weight: bold;")
        else:
            self.mqtt_status.setText("● Offline")
            self.mqtt_status.setStyleSheet(f"color: {COLOR_OFFLINE}; font-weight: bold;")
    
    def _update_cluster_status(self, cluster_index: int, connected: bool):
        """Update per-cluster status indicator dynamically"""
        # Create label if it doesn't exist
        if cluster_index not in self.cluster_status_labels:
            label = QLabel(f"C{cluster_index + 1}: ●")
            label.setStyleSheet("color: #FFC107;")  # Yellow initially
            self.cluster_status_labels[cluster_index] = label
            self.cluster_status_container_layout.addWidget(label)
        
        # Update label color
        label = self.cluster_status_labels[cluster_index]
        if connected:
            label.setText(f"C{cluster_index + 1}: ●")
            label.setStyleSheet(f"color: {COLOR_ONLINE}; font-weight: bold;")
        else:
            label.setText(f"C{cluster_index + 1}: ●")
            label.setStyleSheet(f"color: {COLOR_OFFLINE};")
    
    def _add_event_to_log(self, event_str: str):
        """Add event to log display"""
        self.event_log.append(event_str)
        # Auto-scroll to bottom
        scrollbar = self.event_log.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def _update_status(self, status: str):
        """Update current status display"""
        self.current_status.setText(status)
    
    def update_queue_count(self, count: int):
        """Update queue count display"""
        self.queue_status.setText(f"{count} events")
    
    def _clear_log(self):
        """Clear the event log"""
        self.event_log.clear()
    
    def _toggle_auto_start(self, state: int):
        """Toggle auto-start on boot"""
        enabled = state == Qt.Checked
        self._set_auto_start(enabled)
    
    def _set_auto_start(self, enabled: bool):
        """Configure auto-start (cross-platform)"""
        import platform
        system = platform.system()
        
        try:
            if system == 'Windows':
                import winreg
                key = winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Run",
                    0, winreg.KEY_SET_VALUE
                )
                
                app_name = "CodeBlueAnnouncer"
                
                if enabled:
                    exe_path = sys.executable
                    if exe_path.endswith("python.exe"):
                        script_path = os.path.abspath(__file__)
                        value = f'"{exe_path}" "{script_path}"'
                    else:
                        value = f'"{exe_path}"'
                    winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, value)
                else:
                    try:
                        winreg.DeleteValue(key, app_name)
                    except FileNotFoundError:
                        pass
                
                winreg.CloseKey(key)
                
            elif system == 'Darwin':  # macOS
                # For macOS, we'd need to create a LaunchAgent plist
                # For now, just log that it's not supported
                print("Auto-start on macOS requires manual LaunchAgent setup")
                
            elif system == 'Linux':
                # For Linux, create .desktop file in ~/.config/autostart
                autostart_dir = os.path.expanduser('~/.config/autostart')
                desktop_file = os.path.join(autostart_dir, 'codeblue-announcer.desktop')
                
                if enabled:
                    os.makedirs(autostart_dir, exist_ok=True)
                    script_path = os.path.abspath(__file__)
                    content = f"""[Desktop Entry]
Type=Application
Name=Code Blue Announcer
Exec=python3 {script_path}
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
"""
                    with open(desktop_file, 'w') as f:
                        f.write(content)
                else:
                    if os.path.exists(desktop_file):
                        os.remove(desktop_file)
                        
        except Exception as e:
            print(f"Failed to set auto-start: {e}")
    
    def _show_about(self):
        """Show about dialog"""
        QMessageBox.about(
            self,
            "About Code Blue Announcer",
            "<h3>Code Blue Announcer</h3>"
            "<p>Version 1.0.0</p>"
            "<p><b>Puskesmas Kubu I</b></p>"
            "<p>Sistem notifikasi darurat Code Blue.</p>"
            "<hr>"
            "<p><b>@semarainc</b> - Semara Incorporated</p>"
            "<p><a href='https://github.com/semarainc'>github.com/semarainc</a></p>"
            "<p>© 2026 - Untuk penggunaan internal</p>"
        )
    
    def _tray_activated(self, reason):
        """Handle tray icon activation"""
        if reason == QSystemTrayIcon.DoubleClick:
            self._show_window()
    
    def _quit_app(self):
        """Quit the application - close window and exit"""
        self.tray_icon.hide()
        self.close()
        
        # Get QApplication and trigger quit which should call aboutToQuit -> _cleanup -> os._exit
        from PyQt5.QtWidgets import QApplication
        app = QApplication.instance()
        if app:
            # Manually emit aboutToQuit to ensure cleanup runs
            app.aboutToQuit.emit()
            # If we're still here, cleanup didn't call os._exit, so force it
            os._exit(0)
    
    def closeEvent(self, event):
        """Handle window close - minimize to tray if available, otherwise quit"""
        if hasattr(self, 'tray_available') and self.tray_available and self.tray_icon.isVisible():
            self.hide()
            
            # Show toast notification
            self.tray_icon.showMessage(
                "Code Blue Announcer",
                "Aplikasi berjalan di latar belakang (Background/System Tray).",
                QSystemTrayIcon.Information,
                2000
            )
            
            event.ignore()
        else:
            # No tray available or tray not visible - actually quit
            self._quit_app()
            event.accept()
