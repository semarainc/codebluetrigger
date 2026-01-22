"""
Code Blue Announcer - Windows Uninstaller
PyQt5-based uninstaller dialog
"""

import sys
import os
import shutil

from PyQt5.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QProgressBar, QTextEdit, QMessageBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

# Import utilities
from registry_utils import unregister_uninstaller, get_install_path, is_admin, run_as_admin
from shortcut_utils import remove_all_shortcuts

# Application info (must match installer)
APP_NAME = "Code Blue Announcer"


class UninstallThread(QThread):
    """Background thread for uninstallation process"""
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(bool, str)
    
    def __init__(self, install_path):
        super().__init__()
        self.install_path = install_path
    
    def run(self):
        try:
            # Step 1: Stop running application
            self.progress.emit(10, "Stopping application if running...")
            self._stop_application()
            
            # Step 2: Remove shortcuts
            self.progress.emit(30, "Removing shortcuts...")
            self._remove_shortcuts()
            
            # Step 3: Remove from auto-start
            self.progress.emit(50, "Removing auto-start entry...")
            self._remove_autostart()
            
            # Step 4: Unregister from Add/Remove Programs
            self.progress.emit(70, "Unregistering application...")
            unregister_uninstaller(APP_NAME)
            
            # Step 5: Remove application files
            self.progress.emit(90, "Removing application files...")
            self._remove_files()
            
            self.progress.emit(100, "Uninstallation complete!")
            self.finished.emit(True, "Application has been successfully uninstalled.")
            
        except Exception as e:
            self.finished.emit(False, f"Uninstallation failed: {str(e)}")
    
    def _stop_application(self):
        """Attempt to stop the application if running"""
        if sys.platform == 'win32':
            try:
                import subprocess
                subprocess.run(
                    ['taskkill', '/F', '/IM', 'CodeBlueAnnouncer.exe'],
                    capture_output=True
                )
            except:
                pass
    
    def _remove_shortcuts(self):
        """Remove all shortcuts"""
        remove_all_shortcuts(APP_NAME, folder="Code Blue")
    
    def _remove_autostart(self):
        """Remove from Windows startup"""
        if sys.platform != 'win32':
            return
        
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_SET_VALUE
            )
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass  # Not in startup
            winreg.CloseKey(key)
        except:
            pass
    
    def _remove_files(self):
        """Remove application files from install directory"""
        if not self.install_path or not os.path.exists(self.install_path):
            return
        
        # Get the uninstaller path (current executable)
        if getattr(sys, 'frozen', False):
            uninstaller_path = sys.executable
        else:
            uninstaller_path = os.path.abspath(__file__)
        
        # Remove all files except uninstaller (it will self-delete)
        for item in os.listdir(self.install_path):
            item_path = os.path.join(self.install_path, item)
            
            # Skip the uninstaller itself
            if os.path.normpath(item_path) == os.path.normpath(uninstaller_path):
                continue
            
            try:
                if os.path.isfile(item_path):
                    os.remove(item_path)
                elif os.path.isdir(item_path):
                    shutil.rmtree(item_path)
            except Exception as e:
                print(f"Warning: Could not remove {item_path}: {e}")
        
        # Schedule self-deletion using cmd
        self._schedule_self_delete()
    
    def _schedule_self_delete(self):
        """Schedule deletion of uninstaller and install folder after exit"""
        if sys.platform != 'win32':
            return
        
        if getattr(sys, 'frozen', False):
            uninstaller_path = sys.executable
        else:
            return  # Don't delete in development
        
        # Create a batch file to delete after process exits
        import tempfile
        batch_content = f'''@echo off
ping 127.0.0.1 -n 3 > nul
del /F /Q "{uninstaller_path}"
rmdir /S /Q "{self.install_path}"
del /F /Q "%~f0"
'''
        batch_path = os.path.join(tempfile.gettempdir(), "codeblue_cleanup.bat")
        
        try:
            with open(batch_path, 'w') as f:
                f.write(batch_content)
            
            import subprocess
            subprocess.Popen(
                ['cmd', '/c', batch_path],
                shell=False,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
        except Exception as e:
            print(f"Warning: Could not schedule self-delete: {e}")


class UninstallerDialog(QDialog):
    """Main uninstaller dialog"""
    
    def __init__(self, install_path=None):
        super().__init__()
        
        self.install_path = install_path or self._detect_install_path()
        self.uninstall_thread = None
        
        self.setWindowTitle(f"Uninstall {APP_NAME}")
        self.setMinimumSize(450, 300)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        
        self._setup_ui()
    
    def _detect_install_path(self):
        """Try to detect installation path"""
        # First try registry
        path = get_install_path(APP_NAME)
        if path:
            return path
        
        # Fall back to current directory's parent
        if getattr(sys, 'frozen', False):
            return os.path.dirname(sys.executable)
        else:
            return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    def _setup_ui(self):
        layout = QVBoxLayout()
        
        # Header
        header = QLabel(f"""
            <h2>🗑️ Uninstall {APP_NAME}</h2>
            <p>This will remove {APP_NAME} from your computer.</p>
        """)
        header.setWordWrap(True)
        layout.addWidget(header)
        
        # Install path info
        path_label = QLabel(f"<b>Installation path:</b> {self.install_path}")
        path_label.setWordWrap(True)
        layout.addWidget(path_label)
        
        # Progress bar (hidden initially)
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.hide()
        layout.addWidget(self.progress_bar)
        
        # Status label
        self.status_label = QLabel("")
        self.status_label.hide()
        layout.addWidget(self.status_label)
        
        # Log (hidden initially)
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(100)
        self.log_text.hide()
        layout.addWidget(self.log_text)
        
        layout.addStretch()
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        self.uninstall_btn = QPushButton("Uninstall")
        self.uninstall_btn.clicked.connect(self._start_uninstall)
        btn_layout.addWidget(self.uninstall_btn)
        
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(btn_layout)
        self.setLayout(layout)
    
    def _start_uninstall(self):
        """Start the uninstallation process"""
        # Confirm
        response = QMessageBox.warning(
            self,
            "Confirm Uninstall",
            f"Are you sure you want to uninstall {APP_NAME}?\n\n"
            "All application files will be removed.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if response != QMessageBox.Yes:
            return
        
        # Show progress UI
        self.progress_bar.show()
        self.status_label.show()
        self.log_text.show()
        self.uninstall_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        
        # Start uninstall thread
        self.uninstall_thread = UninstallThread(self.install_path)
        self.uninstall_thread.progress.connect(self._on_progress)
        self.uninstall_thread.finished.connect(self._on_finished)
        self.uninstall_thread.start()
    
    def _on_progress(self, value, message):
        self.progress_bar.setValue(value)
        self.status_label.setText(message)
        self.log_text.append(message)
    
    def _on_finished(self, success, message):
        if success:
            self.log_text.append("✓ " + message)
            QMessageBox.information(
                self,
                "Uninstall Complete",
                f"{APP_NAME} has been successfully uninstalled."
            )
            self.accept()
        else:
            self.log_text.append("✗ " + message)
            QMessageBox.critical(self, "Uninstall Failed", message)
            self.uninstall_btn.setEnabled(True)
            self.cancel_btn.setEnabled(True)


def check_admin():
    """Check for admin privileges and elevate if needed"""
    if sys.platform != 'win32':
        return True
    
    if not is_admin():
        # Try to elevate
        if run_as_admin():
            sys.exit(0)
        else:
            QMessageBox.critical(
                None,
                "Error",
                "Administrator privileges required for uninstallation.\n"
                "Please run as administrator."
            )
            sys.exit(1)
    
    return True


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(f"{APP_NAME} Uninstaller")
    
    # Modern dark theme stylesheet (matching installer)
    app.setStyleSheet("""
        /* Dialog */
        QDialog {
            background-color: #1a1a2e;
        }
        
        /* Labels */
        QLabel {
            color: #e8e8e8;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 12px;
        }
        
        /* Buttons */
        QPushButton {
            background-color: #4ecca3;
            color: #1a1a2e;
            border: none;
            border-radius: 6px;
            padding: 10px 24px;
            font-weight: bold;
            font-size: 13px;
            min-width: 100px;
        }
        
        QPushButton:hover {
            background-color: #6ee6b8;
        }
        
        QPushButton:pressed {
            background-color: #3db892;
        }
        
        QPushButton:disabled {
            background-color: #393e56;
            color: #666;
        }
        
        /* Uninstall button - red theme */
        QPushButton#uninstallBtn {
            background-color: #e74c3c;
        }
        
        QPushButton#uninstallBtn:hover {
            background-color: #ff6b5a;
        }
        
        /* Progress Bar */
        QProgressBar {
            background-color: #16213e;
            border: none;
            border-radius: 8px;
            height: 20px;
            text-align: center;
            color: #e8e8e8;
        }
        
        QProgressBar::chunk {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #e74c3c, stop:1 #f39c12);
            border-radius: 8px;
        }
        
        /* Text Edit (log area) */
        QTextEdit {
            background-color: #0f0f1a;
            border: 2px solid #393e56;
            border-radius: 6px;
            color: #a0a0a0;
            font-family: 'Consolas', 'Courier New', monospace;
            font-size: 11px;
            padding: 8px;
        }
        
        /* Message Box */
        QMessageBox {
            background-color: #1a1a2e;
        }
        
        QMessageBox QLabel {
            color: #e8e8e8;
        }
        
        /* Scrollbar */
        QScrollBar:vertical {
            background-color: #16213e;
            width: 10px;
            border-radius: 5px;
        }
        
        QScrollBar::handle:vertical {
            background-color: #393e56;
            border-radius: 5px;
            min-height: 30px;
        }
        
        QScrollBar::handle:vertical:hover {
            background-color: #e74c3c;
        }
        
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
            height: 0px;
        }
    """)
    
    # Check for admin rights
    check_admin()
    
    # Show uninstaller dialog
    dialog = UninstallerDialog()
    dialog.exec_()


if __name__ == "__main__":
    main()
