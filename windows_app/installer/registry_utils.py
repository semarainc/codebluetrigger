"""
Windows Registry Utilities for Installer/Uninstaller
Handles Add/Remove Programs registration
"""

import sys
import os

# Check if running on Windows
IS_WINDOWS = sys.platform == 'win32'

if IS_WINDOWS:
    import winreg


UNINSTALL_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"


def is_admin() -> bool:
    """Check if running with administrator privileges"""
    if not IS_WINDOWS:
        return False
    try:
        import ctypes
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except:
        return False


def run_as_admin(script_path: str = None) -> bool:
    """Re-run current script as administrator"""
    if not IS_WINDOWS:
        return False
    
    import ctypes
    
    if script_path is None:
        script_path = sys.executable
        args = ' '.join(sys.argv)
    else:
        args = script_path
    
    try:
        # ShellExecute with 'runas' verb to request elevation
        result = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", script_path, args, None, 1
        )
        return result > 32
    except:
        return False


def register_uninstaller(
    app_name: str,
    install_path: str,
    uninstaller_path: str,
    version: str = "1.0.0",
    publisher: str = "Puskesmas Kubu I",
    display_icon: str = None
) -> bool:
    """
    Register application in Add/Remove Programs
    
    Args:
        app_name: Display name in Control Panel
        install_path: Installation directory
        uninstaller_path: Full path to uninstaller.exe
        version: Application version
        publisher: Publisher name
        display_icon: Path to icon file (optional)
    
    Returns:
        True if successful, False otherwise
    """
    if not IS_WINDOWS:
        print("Registry operations only available on Windows")
        return False
    
    try:
        key_path = f"{UNINSTALL_KEY}\\{app_name}"
        
        # Create or open the uninstall key
        key = winreg.CreateKeyEx(
            winreg.HKEY_LOCAL_MACHINE,
            key_path,
            0,
            winreg.KEY_WRITE
        )
        
        # Set required values
        winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, app_name)
        winreg.SetValueEx(key, "UninstallString", 0, winreg.REG_SZ, f'"{uninstaller_path}"')
        winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, install_path)
        winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, version)
        winreg.SetValueEx(key, "Publisher", 0, winreg.REG_SZ, publisher)
        winreg.SetValueEx(key, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "NoRepair", 0, winreg.REG_DWORD, 1)
        
        if display_icon:
            winreg.SetValueEx(key, "DisplayIcon", 0, winreg.REG_SZ, display_icon)
        
        winreg.CloseKey(key)
        return True
        
    except PermissionError:
        print("Error: Administrator privileges required to register uninstaller")
        return False
    except Exception as e:
        print(f"Error registering uninstaller: {e}")
        return False


def unregister_uninstaller(app_name: str) -> bool:
    """
    Remove application from Add/Remove Programs
    
    Args:
        app_name: Display name used during registration
    
    Returns:
        True if successful, False otherwise
    """
    if not IS_WINDOWS:
        return False
    
    try:
        key_path = f"{UNINSTALL_KEY}\\{app_name}"
        winreg.DeleteKey(winreg.HKEY_LOCAL_MACHINE, key_path)
        return True
    except FileNotFoundError:
        # Key doesn't exist, already unregistered
        return True
    except PermissionError:
        print("Error: Administrator privileges required")
        return False
    except Exception as e:
        print(f"Error unregistering: {e}")
        return False


def get_install_path(app_name: str) -> str:
    """
    Get installation path from registry
    
    Args:
        app_name: Display name of application
    
    Returns:
        Install path or None if not found
    """
    if not IS_WINDOWS:
        return None
    
    try:
        key_path = f"{UNINSTALL_KEY}\\{app_name}"
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path, 0, winreg.KEY_READ)
        value, _ = winreg.QueryValueEx(key, "InstallLocation")
        winreg.CloseKey(key)
        return value
    except:
        return None
