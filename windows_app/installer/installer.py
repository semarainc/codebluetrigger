"""
Code Blue Announcer - Windows Installer
PyQt5-based interactive installer wizard
"""

import sys
import os
import shutil
import zipfile
import tempfile

from PyQt5.QtWidgets import (
    QApplication, QWizard, QWizardPage, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QFileDialog, QProgressBar,
    QCheckBox, QTextEdit, QMessageBox, QGroupBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QPixmap, QIcon

# Import utilities
from registry_utils import register_uninstaller, is_admin, run_as_admin
from shortcut_utils import create_desktop_shortcut, create_startmenu_shortcut

# Application info
APP_NAME = "Code Blue Announcer"
APP_VERSION = "1.0.0"
APP_PUBLISHER = "Puskesmas Kubu I"
APP_DESCRIPTION = "Sistem Notifikasi Code Blue untuk Puskesmas"
APP_DESCRIPTION = "Sistem Notifikasi Code Blue untuk Puskesmas"
DEFAULT_INSTALL_PATH = "C:/Program Files/CodeBlue"

# Stylesheets
DARK_THEME = """
    /* Main Window */
    QWizard { background-color: #1a1a2e; }
    QWizardPage { background-color: #1a1a2e; color: #e8e8e8; }
    QLabel { color: #e8e8e8; font-family: 'Segoe UI', Arial, sans-serif; font-size: 12px; }
    QWizard > QWidget > QLabel { color: #4ecca3; }
    QPushButton { background-color: #4ecca3; color: #1a1a2e; border: none; border-radius: 6px; padding: 10px 24px; font-weight: bold; font-size: 13px; min-width: 100px; }
    QPushButton:hover { background-color: #6ee6b8; }
    QPushButton:pressed { background-color: #3db892; }
    QPushButton:disabled { background-color: #393e56; color: #666; }
    QPushButton#browseBtn { padding: 8px 16px; min-width: 80px; }
    QPushButton#themeBtn { background-color: transparent; border: 1px solid #393e56; color: #e8e8e8; padding: 4px 10px; min-width: 30px; }
    QPushButton#themeBtn:hover { background-color: #393e56; }
    QLineEdit { background-color: #16213e; border: 2px solid #393e56; border-radius: 6px; padding: 10px 14px; color: #e8e8e8; font-size: 13px; }
    QLineEdit:focus { border-color: #4ecca3; }
    QProgressBar { background-color: #16213e; border: none; border-radius: 8px; height: 20px; text-align: center; color: #e8e8e8; }
    QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4ecca3, stop:1 #45b7d1); border-radius: 8px; }
    QCheckBox { color: #e8e8e8; font-size: 13px; spacing: 10px; }
    QCheckBox::indicator { width: 20px; height: 20px; border-radius: 4px; border: 2px solid #393e56; background-color: #16213e; }
    QCheckBox::indicator:checked { background-color: #4ecca3; border-color: #4ecca3; }
    QGroupBox { font-weight: bold; color: #4ecca3; border: 2px solid #393e56; border-radius: 8px; margin-top: 16px; padding-top: 16px; }
    QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; left: 16px; padding: 0 8px; background-color: #1a1a2e; }
    QTextEdit { background-color: #0f0f1a; border: 2px solid #393e56; border-radius: 6px; color: #a0a0a0; font-family: 'Consolas', 'Courier New', monospace; font-size: 11px; padding: 8px; }
    QScrollBar:vertical { background-color: #16213e; width: 10px; border-radius: 5px; }
    QScrollBar::handle:vertical { background-color: #393e56; border-radius: 5px; min-height: 30px; }
    QScrollBar::handle:vertical:hover { background-color: #4ecca3; }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
"""

LIGHT_THEME = """
    /* Main Window */
    QWizard { background-color: #f5f6fa; }
    QWizardPage { background-color: #f5f6fa; color: #2d3436; }
    QLabel { color: #2d3436; font-family: 'Segoe UI', Arial, sans-serif; font-size: 12px; }
    QWizard > QWidget > QLabel { color: #00b894; }
    QPushButton { background-color: #00b894; color: white; border: none; border-radius: 6px; padding: 10px 24px; font-weight: bold; font-size: 13px; min-width: 100px; }
    QPushButton:hover { background-color: #00a884; }
    QPushButton:pressed { background-color: #009874; }
    QPushButton:disabled { background-color: #dfe6e9; color: #b2bec3; }
    QPushButton#browseBtn { padding: 8px 16px; min-width: 80px; }
    QPushButton#themeBtn { background-color: transparent; border: 1px solid #b2bec3; color: #2d3436; padding: 4px 10px; min-width: 30px; }
    QPushButton#themeBtn:hover { background-color: #dfe6e9; }
    QLineEdit { background-color: white; border: 2px solid #dfe6e9; border-radius: 6px; padding: 10px 14px; color: #2d3436; font-size: 13px; }
    QLineEdit:focus { border-color: #00b894; }
    QProgressBar { background-color: #dfe6e9; border: none; border-radius: 8px; height: 20px; text-align: center; color: #2d3436; }
    QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00b894, stop:1 #0984e3); border-radius: 8px; }
    QCheckBox { color: #2d3436; font-size: 13px; spacing: 10px; }
    QCheckBox::indicator { width: 20px; height: 20px; border-radius: 4px; border: 2px solid #b2bec3; background-color: white; }
    QCheckBox::indicator:checked { background-color: #00b894; border-color: #00b894; }
    QGroupBox { font-weight: bold; color: #00b894; border: 2px solid #dfe6e9; border-radius: 8px; margin-top: 16px; padding-top: 16px; }
    QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; left: 16px; padding: 0 8px; background-color: #f5f6fa; }
    QTextEdit { background-color: white; border: 2px solid #dfe6e9; border-radius: 6px; color: #636e72; font-family: 'Consolas', 'Courier New', monospace; font-size: 11px; padding: 8px; }
    QScrollBar:vertical { background-color: #dfe6e9; width: 10px; border-radius: 5px; }
    QScrollBar::handle:vertical { background-color: #b2bec3; border-radius: 5px; min-height: 30px; }
    QScrollBar::handle:vertical:hover { background-color: #00b894; }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
"""

# Embedded files (will be bundled by PyInstaller)
# In development, use relative paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


class InstallThread(QThread):
    """Background thread for installation process"""
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(bool, str)
    
    def __init__(self, install_path, create_desktop, create_startmenu, auto_start):
        super().__init__()
        self.install_path = install_path
        self.create_desktop = create_desktop
        self.create_startmenu = create_startmenu
        self.auto_start = auto_start
    
    def run(self):
        try:
            # Step 1: Create install directory
            self.progress.emit(10, "Creating installation directory...")
            os.makedirs(self.install_path, exist_ok=True)
            
            # Step 2: Extract/copy application files
            self.progress.emit(30, "Extracting application files...")
            self._extract_files()
            
            # Step 3: Copy uninstaller
            self.progress.emit(50, "Installing uninstaller...")
            self._install_uninstaller()
            
            # Step 4: Create shortcuts
            self.progress.emit(70, "Creating shortcuts...")
            self._create_shortcuts()
            
            # Step 5: Register in Add/Remove Programs
            self.progress.emit(85, "Registering application...")
            self._register_app()
            
            # Step 6: Configure auto-start if requested
            if self.auto_start:
                self.progress.emit(95, "Configuring auto-start...")
                self._configure_autostart()
            
            self.progress.emit(100, "Installation complete!")
            self.finished.emit(True, "Installation completed successfully!")
            
        except Exception as e:
            self.finished.emit(False, f"Installation failed: {str(e)}")
    
    def _extract_files(self):
        """Extract application files to install directory"""
        # Look for embedded app.zip or copy from source
        app_zip = self._find_resource("app.cfz")
        
        if app_zip and os.path.exists(app_zip):
            # Extract from zip
            with zipfile.ZipFile(app_zip, 'r') as zf:
                zf.extractall(self.install_path)
        else:
            # Development mode: copy from parent directory
            parent_dir = os.path.dirname(SCRIPT_DIR)
            files_to_copy = [
                "main.py",
                "mqtt_client.py",
                "audio_manager.py",
                "event_logger.py",
                "settings_manager.py",
                "codeblue_config.json",
            ]
            dirs_to_copy = ["assets", "ui", "logs"]
            
            for f in files_to_copy:
                src = os.path.join(parent_dir, f)
                if os.path.exists(src):
                    shutil.copy2(src, self.install_path)
            
            for d in dirs_to_copy:
                src = os.path.join(parent_dir, d)
                dst = os.path.join(self.install_path, d)
                if os.path.exists(src):
                    if os.path.exists(dst):
                        shutil.rmtree(dst)
                    shutil.copytree(src, dst)
            
            # Copy shared module
            shared_src = os.path.join(os.path.dirname(parent_dir), "shared")
            shared_dst = os.path.join(self.install_path, "shared")
            if os.path.exists(shared_src):
                if os.path.exists(shared_dst):
                    shutil.rmtree(shared_dst)
                shutil.copytree(shared_src, shared_dst)
    
    def _install_uninstaller(self):
        """Copy uninstaller to install directory"""
        uninstaller_src = self._find_resource("uninstaller.exe")
        if uninstaller_src and os.path.exists(uninstaller_src):
            dst = os.path.join(self.install_path, "uninstaller.exe")
            shutil.copy2(uninstaller_src, dst)
        else:
            # Development mode: copy uninstaller.py
            src = os.path.join(SCRIPT_DIR, "uninstaller.py")
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(self.install_path, "uninstaller.py"))
    
    def _create_shortcuts(self):
        """Create Desktop and Start Menu shortcuts"""
        # Find the main executable
        exe_path = os.path.join(self.install_path, "CodeBlueAnnouncer.exe")
        if not os.path.exists(exe_path):
            exe_path = os.path.join(self.install_path, "main.py")
        
        icon_path = os.path.join(self.install_path, "assets", "icon.ico")
        if not os.path.exists(icon_path):
            icon_path = None
        
        if self.create_desktop:
            create_desktop_shortcut(
                exe_path, 
                APP_NAME,
                icon_path=icon_path,
                description=APP_DESCRIPTION
            )
        
        if self.create_startmenu:
            create_startmenu_shortcut(
                exe_path,
                APP_NAME,
                folder="Code Blue",
                icon_path=icon_path,
                description=APP_DESCRIPTION,
                all_users=True
            )
    
    def _register_app(self):
        """Register in Windows Add/Remove Programs"""
        uninstaller_path = os.path.join(self.install_path, "uninstaller.exe")
        if not os.path.exists(uninstaller_path):
            uninstaller_path = os.path.join(self.install_path, "uninstaller.py")
        
        icon_path = os.path.join(self.install_path, "assets", "icon.ico")
        
        register_uninstaller(
            APP_NAME,
            self.install_path,
            uninstaller_path,
            version=APP_VERSION,
            publisher=APP_PUBLISHER,
            display_icon=icon_path if os.path.exists(icon_path) else None
        )
    
    def _configure_autostart(self):
        """Add to Windows startup"""
        import winreg
        
        exe_path = os.path.join(self.install_path, "CodeBlueAnnouncer.exe")
        if not os.path.exists(exe_path):
            return
        
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_SET_VALUE
            )
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, f'"{exe_path}"')
            winreg.CloseKey(key)
        except Exception as e:
            print(f"Warning: Could not configure auto-start: {e}")
    
    def _find_resource(self, filename):
        """Find a resource file (handles PyInstaller bundled resources)"""
        # Check if running from PyInstaller bundle
        if getattr(sys, 'frozen', False):
            base_path = sys._MEIPASS
        else:
            base_path = SCRIPT_DIR
        
        resource_path = os.path.join(base_path, filename)
        if os.path.exists(resource_path):
            return resource_path
        
        # Check in assets folder
        resource_path = os.path.join(base_path, "assets", filename)
        if os.path.exists(resource_path):
            return resource_path
        
        return None


class WelcomePage(QWizardPage):
    """Welcome page with app info"""
    
    def __init__(self):
        super().__init__()
        self.setTitle("Welcome")
        self.setSubTitle(f"Welcome to {APP_NAME} Setup")
        
        layout = QVBoxLayout()
        
        # Theme toggle
        self.theme_btn = QPushButton("🌙/☀️")
        self.theme_btn.setObjectName("themeBtn")
        self.theme_btn.setFixedSize(60, 30)
        self.theme_btn.setCursor(Qt.PointingHandCursor)
        self.theme_btn.clicked.connect(self.toggle_theme)
        
        # Add to top right
        top_layout = QHBoxLayout()
        top_layout.addStretch()
        top_layout.addWidget(self.theme_btn)
        layout.addLayout(top_layout)
        
        # App icon/logo placeholder
        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignCenter)
        logo_label.setText("🏥")
        logo_label.setFont(QFont("Segoe UI Emoji", 48))
        layout.addWidget(logo_label)
        
        # Description
        desc = QLabel(f"""
            <h2>{APP_NAME}</h2>
            <p>Version {APP_VERSION}</p>
            <p>{APP_DESCRIPTION}</p>
            <br>
            <p>This wizard will guide you through the installation process.</p>
            <p>Click <b>Next</b> to continue.</p>
        """)
        desc.setWordWrap(True)
        desc.setAlignment(Qt.AlignCenter)
        layout.addWidget(desc)
        
        layout.addStretch()
        self.setLayout(layout)
    
    def toggle_theme(self):
        """Toggle between light and dark theme"""
        app = QApplication.instance()
        current_sheet = app.styleSheet()
        
        if "background-color: #1a1a2e" in current_sheet:
            # Switch to Light
            app.setStyleSheet(LIGHT_THEME)
        else:
            # Switch to Dark
            app.setStyleSheet(DARK_THEME)


class LocationPage(QWizardPage):
    """Installation location selection page"""
    
    def __init__(self):
        super().__init__()
        self.setTitle("Installation Location")
        self.setSubTitle("Choose where to install the application")
        
        layout = QVBoxLayout()
        
        # Path selection
        path_layout = QHBoxLayout()
        
        self.path_edit = QLineEdit(DEFAULT_INSTALL_PATH)
        self.path_edit.setMinimumWidth(300)
        path_layout.addWidget(self.path_edit)
        
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse)
        path_layout.addWidget(browse_btn)
        
        layout.addLayout(path_layout)
        
        # Space info
        self.space_label = QLabel("Required space: ~50 MB")
        layout.addWidget(self.space_label)
        
        layout.addStretch()
        self.setLayout(layout)
        
        # Register field for access in other pages
        self.registerField("installPath", self.path_edit)
        self.path_edit.textChanged.connect(self.completeChanged)
    
    def _browse(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select Installation Directory",
            self.path_edit.text()
        )
        if folder:
            # Convert to forward slashes
            folder = folder.replace('\\', '/')
            self.path_edit.setText(folder)
    
    def isComplete(self):
        return bool(self.path_edit.text().strip())

    def validatePage(self):
        """Allow next even if directory doesn't exist (it will be created)"""
        path = self.path_edit.text()
        if not path:
            return False
            
        # Ensure forward slashes
        normalized_path = path.replace('\\', '/')
        if path != normalized_path:
            self.path_edit.setText(normalized_path)
            
        return True


class OptionsPage(QWizardPage):
    """Installation options page"""
    
    def __init__(self):
        super().__init__()
        self.setTitle("Installation Options")
        self.setSubTitle("Select additional options")
        
        layout = QVBoxLayout()
        
        # Shortcuts group
        shortcuts_group = QGroupBox("Shortcuts")
        shortcuts_layout = QVBoxLayout()
        
        self.desktop_checkbox = QCheckBox("Create Desktop shortcut")
        self.desktop_checkbox.setChecked(True)
        shortcuts_layout.addWidget(self.desktop_checkbox)
        
        self.startmenu_checkbox = QCheckBox("Create Start Menu shortcut")
        self.startmenu_checkbox.setChecked(True)
        shortcuts_layout.addWidget(self.startmenu_checkbox)
        
        shortcuts_group.setLayout(shortcuts_layout)
        layout.addWidget(shortcuts_group)
        
        # Startup group
        startup_group = QGroupBox("Startup")
        startup_layout = QVBoxLayout()
        
        self.autostart_checkbox = QCheckBox("Start automatically when Windows starts")
        self.autostart_checkbox.setChecked(False)
        startup_layout.addWidget(self.autostart_checkbox)
        
        startup_group.setLayout(startup_layout)
        layout.addWidget(startup_group)
        
        layout.addStretch()
        self.setLayout(layout)
        
        # Register fields
        self.registerField("createDesktop", self.desktop_checkbox)
        self.registerField("createStartMenu", self.startmenu_checkbox)
        self.registerField("autoStart", self.autostart_checkbox)


class InstallPage(QWizardPage):
    """Installation progress page"""
    
    def __init__(self):
        super().__init__()
        self.setTitle("Installing")
        self.setSubTitle("Please wait while the application is being installed")
        
        layout = QVBoxLayout()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("Preparing installation...")
        layout.addWidget(self.status_label)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        layout.addWidget(self.log_text)
        
        layout.addStretch()
        self.setLayout(layout)
        
        self.install_thread = None
        self.is_complete = False
    
    def initializePage(self):
        """Start installation when page is shown"""
        install_path = self.field("installPath")
        create_desktop = self.field("createDesktop")
        create_startmenu = self.field("createStartMenu")
        auto_start = self.field("autoStart")
        
        self.log_text.append(f"Installing to: {install_path}")
        
        self.install_thread = InstallThread(
            install_path, create_desktop, create_startmenu, auto_start
        )
        self.install_thread.progress.connect(self._on_progress)
        self.install_thread.finished.connect(self._on_finished)
        self.install_thread.start()
    
    def _on_progress(self, value, message):
        self.progress_bar.setValue(value)
        self.status_label.setText(message)
        self.log_text.append(message)
    
    def _on_finished(self, success, message):
        self.is_complete = True
        if success:
            self.log_text.append("✓ " + message)
        else:
            self.log_text.append("✗ " + message)
        self.completeChanged.emit()
    
    def isComplete(self):
        return self.is_complete


class CompletePage(QWizardPage):
    """Installation complete page"""
    
    def __init__(self):
        super().__init__()
        self.setTitle("Installation Complete")
        self.setSubTitle(f"{APP_NAME} has been installed successfully")
        
        layout = QVBoxLayout()
        
        # Success message
        success_label = QLabel("""
            <h2>✓ Installation Successful!</h2>
            <p>The application has been installed on your computer.</p>
            <p>You can launch it from the Desktop or Start Menu.</p>
        """)
        success_label.setWordWrap(True)
        layout.addWidget(success_label)
        
        # Launch checkbox
        self.launch_checkbox = QCheckBox(f"Launch {APP_NAME} now")
        self.launch_checkbox.setChecked(True)
        layout.addWidget(self.launch_checkbox)
        
        layout.addStretch()
        self.setLayout(layout)
        
        self.registerField("launchApp", self.launch_checkbox)


class InstallerWizard(QWizard):
    """Main installer wizard"""
    
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle(f"{APP_NAME} Setup")
        self.setWizardStyle(QWizard.ModernStyle)
        self.setMinimumSize(550, 400)
        
        # Add pages
        self.addPage(WelcomePage())
        self.addPage(LocationPage())
        self.addPage(OptionsPage())
        self.addPage(InstallPage())
        self.addPage(CompletePage())
        
        # Connect finished signal
        self.finished.connect(self._on_finished)
    
    def _on_finished(self, result):
        if result == QWizard.Accepted:
            # Launch app if checkbox is checked
            if self.field("launchApp"):
                install_path = self.field("installPath")
                exe_path = os.path.join(install_path, "CodeBlueAnnouncer.exe")
                if os.path.exists(exe_path):
                    os.startfile(exe_path)


def check_admin():
    """Check for admin privileges and elevate if needed"""
    if sys.platform != 'win32':
        return True
    
    if not is_admin():
        response = QMessageBox.question(
            None,
            "Administrator Required",
            "This installer requires administrator privileges.\n\n"
            "Do you want to restart as administrator?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if response == QMessageBox.Yes:
            if run_as_admin():
                sys.exit(0)
            else:
                QMessageBox.critical(
                    None,
                    "Error",
                    "Failed to elevate privileges. Please run as administrator."
                )
                sys.exit(1)
        else:
            sys.exit(0)
    
    return True


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(f"{APP_NAME} Installer")
    
    # Modern dark theme stylesheet
    # Default to dark theme
    app.setStyleSheet(DARK_THEME)
    
    # Check for admin rights
    check_admin()
    
    # Show installer wizard
    wizard = InstallerWizard()
    wizard.show()
    
    # Close splash screen if running as frozen bundle
    try:
        import pyi_splash
        pyi_splash.close()
    except ImportError:
        pass
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
