"""
Code Blue Announcer - Windows Application
Main entry point with single instance support
"""

import sys
import os
import socket
import threading
import atexit

# Add parent directory to path for shared module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import QTimer, pyqtSignal, QObject

from ui.main_window import MainWindow
from mqtt_client import MQTTSubscriber
from audio_manager import AudioManager
from event_logger import EventLogger
from settings_manager import settings_manager
from shared.message import validate_payload

# Single instance port (use high port to avoid conflicts)
SINGLE_INSTANCE_PORT = 47891


class SingleInstanceSignal(QObject):
    """Signal bridge for single instance activation"""
    show_window = pyqtSignal()


class SingleInstanceManager:
    """Manages single instance using Windows mutex (primary) + local socket (IPC)"""
    
    def __init__(self, port: int):
        self.port = port
        self.server_socket = None
        self.is_primary = False
        self.signal = SingleInstanceSignal()
        self._running = False
        self._mutex = None  # Windows mutex handle
        self._mutex_name = "Global\\CodeBlueAnnouncerMutex"
    
    def try_acquire(self) -> bool:
        """Try to become the primary instance using mutex + socket."""
        
        # On Windows, use mutex as primary lock (more reliable than socket)
        if sys.platform == 'win32':
            try:
                import ctypes
                from ctypes import wintypes
                
                # Try to create/open mutex
                kernel32 = ctypes.windll.kernel32
                
                # CreateMutexW returns handle or NULL
                self._mutex = kernel32.CreateMutexW(None, True, self._mutex_name)
                last_error = kernel32.GetLastError()
                
                ERROR_ALREADY_EXISTS = 183
                if last_error == ERROR_ALREADY_EXISTS:
                    # Another instance owns the mutex
                    if self._mutex:
                        kernel32.CloseHandle(self._mutex)
                        self._mutex = None
                    return False
                    
                if not self._mutex:
                    # Failed to create mutex, fall back to socket-only
                    print("Warning: Could not create mutex, using socket fallback")
                    
            except Exception as e:
                print(f"Mutex creation failed: {e}, using socket fallback")
        
        # Also set up socket for IPC (receiving SHOW commands)
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            # DO NOT use SO_REUSEADDR - it allows rebinding on Windows which breaks single instance
            self.server_socket.bind(('127.0.0.1', self.port))
            self.server_socket.listen(1)
            self.is_primary = True
            
            # Start listening for activation requests
            self._running = True
            self._listener_thread = threading.Thread(target=self._listen, daemon=True)
            self._listener_thread.start()
            
            return True
        except socket.error as e:
            # If we got the mutex but socket failed, we're still primary
            # (another instance might have just released the socket)
            if self._mutex:
                print(f"Socket bind failed but mutex acquired: {e}")
                return True
            return False
    
    def notify_existing_instance(self) -> bool:
        """Notify existing instance to show its window"""
        try:
            client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client.settimeout(2.0)  # 2 second timeout
            client.connect(('127.0.0.1', self.port))
            client.send(b'SHOW')
            client.close()
            return True
        except socket.error as e:
            print(f"Failed to notify existing instance: {e}")
            return False
    
    def _listen(self):
        """Listen for activation requests from other instances"""
        while self._running:
            try:
                self.server_socket.settimeout(1.0)
                conn, addr = self.server_socket.accept()
                data = conn.recv(1024)
                if data == b'SHOW':
                    print("Received SHOW command from second instance")
                    self.signal.show_window.emit()
                conn.close()
            except socket.timeout:
                continue
            except Exception as e:
                if self._running:
                    print(f"Listener error: {e}")
                break
    
    def release(self):
        """Release the instance lock forcefully"""
        self._running = False
        
        # Close socket
        if self.server_socket:
            try:
                self.server_socket.shutdown(socket.SHUT_RDWR)
            except:
                pass
            try:
                self.server_socket.close()
            except:
                pass
            self.server_socket = None
        
        # Release Windows mutex
        if self._mutex and sys.platform == 'win32':
            try:
                import ctypes
                ctypes.windll.kernel32.ReleaseMutex(self._mutex)
                ctypes.windll.kernel32.CloseHandle(self._mutex)
            except:
                pass
            self._mutex = None


class CodeBlueApp:
    """Main application controller"""
    
    def __init__(self):
        # Setup directories
        self.app_dir = os.path.dirname(os.path.abspath(__file__))
        self.audio_dir = os.path.join(self.app_dir, "assets", "audio")
        self.log_dir = os.path.join(self.app_dir, "logs")
        
        # Ensure directories exist
        os.makedirs(self.audio_dir, exist_ok=True)
        os.makedirs(self.log_dir, exist_ok=True)
        
        # Initialize components
        self.logger = EventLogger(self.log_dir)
        self.audio_manager = AudioManager(self.audio_dir)
        
        # Initialize Qt application
        self.qt_app = QApplication(sys.argv)
        self.qt_app.setApplicationName("Code Blue Announcer")
        self.qt_app.setQuitOnLastWindowClosed(False)  # Keep running in tray
        
        # Set application icon
        icon_path = os.path.join(self.app_dir, "assets", "icon.png")
        if os.path.exists(icon_path):
            from PyQt5.QtGui import QIcon
            app_icon = QIcon(icon_path)
            self.qt_app.setWindowIcon(app_icon)
        
        # Create main window
        self.main_window = MainWindow()
        
        # Initialize MQTT client with per-cluster status callback
        self.mqtt_client = MQTTSubscriber(
            on_message_callback=self._on_message,
            on_connect_callback=self._on_connection_change,
            on_cluster_status_callback=self._on_cluster_status_change
        )
        
        self.logger.log_system("Application started")
        
        # Check if MQTT is configured
        if not settings_manager.settings.has_configured_clusters():
            self.main_window.signal_bridge.event_received.emit(
                "[SYSTEM] ⚠️ MQTT belum dikonfigurasi. Klik Settings untuk mengatur koneksi cluster."
            )
    
    def _on_connection_change(self, connected: bool):
        """Handle overall MQTT connection state change"""
        self.main_window.signal_bridge.connection_changed.emit(connected)
        
        status = "Connected to MQTT broker" if connected else "Disconnected from MQTT broker"
        self.logger.log_system(status)
    
    def _on_cluster_status_change(self, cluster_index: int, connected: bool):
        """Handle per-cluster MQTT connection change"""
        self.main_window.signal_bridge.cluster_status_changed.emit(cluster_index, connected)
        
        status = "connected" if connected else "disconnected"
        self.main_window.signal_bridge.event_received.emit(
            f"[SYSTEM] Cluster {cluster_index + 1} {status}"
        )
    
    def _on_message(self, payload: str, cluster_index: int):
        """Handle incoming MQTT message"""
        is_valid, event, error = validate_payload(payload)
        
        if not is_valid:
            self.logger.log_system(f"Invalid message: {error}", level="warning")
            return
        
        # Log the event with cluster source
        log_entry = self.logger.log_event(event)
        display_text = self.logger.format_event_for_display(event)
        display_text_with_cluster = f"[Cluster {cluster_index + 1}] {display_text}"
        
        # Add to audio queue
        if self.audio_manager.add_event(event):
            self.main_window.signal_bridge.event_received.emit(display_text_with_cluster)
            self.main_window.signal_bridge.status_updated.emit(f"Playing: {event.zone}")
        
        # Update queue count
        self.main_window.update_queue_count(self.audio_manager.queue_size)
    
    def run(self):
        """Run the application"""
        import signal
        from PyQt5.QtCore import QTimer
        
        # Start background services
        self.audio_manager.start()
        self.mqtt_client.start()
        
        # Connect aboutToQuit for proper cleanup
        self.qt_app.aboutToQuit.connect(self._cleanup)
        
        # Setup Ctrl+C handler
        signal.signal(signal.SIGINT, lambda *args: self.qt_app.quit())
        
        # Timer to let Python process signals (Ctrl+C)
        timer = QTimer()
        timer.timeout.connect(lambda: None)
        timer.start(100)
        
        # Show main window
        self.main_window.show()
        
        # Show tray icon
        self.main_window.tray_icon.show()
        
        # Run Qt event loop
        exit_code = self.qt_app.exec_()
        
        return exit_code
    
    def _cleanup(self):
        """Cleanup when app is about to quit"""
        print("Cleaning up...")
        
        # Release single instance lock FIRST
        if hasattr(self, 'instance_manager'):
            self.instance_manager.release()
        
        # Signal threads to stop (non-blocking)
        try:
            for conn in self.mqtt_client._connections:
                conn._running = False
        except:
            pass
        
        try:
            self.audio_manager.stop()
        except:
            pass
        
        self.logger.log_system("Application stopped")
        print("Cleanup complete. Exiting...")
        
        # Force exit IMMEDIATELY - daemon threads will die with process
        os._exit(0)
    
    def _show_and_activate_window(self):
        """Show and activate window (called when second instance tries to start)"""
        from PyQt5.QtCore import Qt
        
        # Restore window if minimized
        if self.main_window.isMinimized():
            self.main_window.showNormal()
        
        # Make sure window is visible
        self.main_window.show()
        
        # Raise window to top
        self.main_window.raise_()
        
        # Remove any window flags that might prevent activation
        self.main_window.setWindowState(
            self.main_window.windowState() & ~Qt.WindowMinimized | Qt.WindowActive
        )
        
        # Activate window (request focus)
        self.main_window.activateWindow()
        
        # On Windows, we may need to use native API to force focus
        if sys.platform == 'win32':
            try:
                import ctypes
                hwnd = int(self.main_window.winId())
                # Bring window to foreground
                ctypes.windll.user32.SetForegroundWindow(hwnd)
                # Flash taskbar to get user attention if focus stealing fails
                ctypes.windll.user32.FlashWindow(hwnd, True)
            except Exception as e:
                print(f"Windows activation fallback failed: {e}")


def main():
    """Application entry point with single instance check"""
    # Check for existing instance
    instance_manager = SingleInstanceManager(SINGLE_INSTANCE_PORT)
    
    if not instance_manager.try_acquire():
        # Another instance is running, notify it and exit
        print("Another instance is already running. Activating existing window...")
        instance_manager.notify_existing_instance()
        sys.exit(0)
    
    # We are the primary instance
    app = CodeBlueApp()
    app.instance_manager = instance_manager
    
    # Connect single instance signal to show window
    instance_manager.signal.show_window.connect(app._show_and_activate_window)
    
    # Register cleanup on exit
    atexit.register(instance_manager.release)
    
    sys.exit(app.run())


if __name__ == "__main__":
    main()
