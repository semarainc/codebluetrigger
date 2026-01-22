"""
Windows Shortcut Utilities for Installer/Uninstaller
Handles Desktop and Start Menu shortcut creation/removal
"""

import sys
import os

IS_WINDOWS = sys.platform == 'win32'

if IS_WINDOWS:
    try:
        from win32com.client import Dispatch
        HAS_WIN32COM = True
    except ImportError:
        HAS_WIN32COM = False
        print("Warning: pywin32 not installed, shortcut creation may fail")


def get_desktop_path() -> str:
    """Get user's Desktop folder path"""
    if IS_WINDOWS:
        import winreg
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders"
            )
            desktop, _ = winreg.QueryValueEx(key, "Desktop")
            winreg.CloseKey(key)
            return desktop
        except:
            pass
    
    # Fallback
    return os.path.join(os.path.expanduser("~"), "Desktop")


def get_startmenu_path() -> str:
    """Get user's Start Menu Programs folder path"""
    if IS_WINDOWS:
        import winreg
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders"
            )
            programs, _ = winreg.QueryValueEx(key, "Programs")
            winreg.CloseKey(key)
            return programs
        except:
            pass
    
    # Fallback
    return os.path.join(os.path.expanduser("~"), "AppData", "Roaming", 
                        "Microsoft", "Windows", "Start Menu", "Programs")


def get_common_startmenu_path() -> str:
    """Get All Users Start Menu Programs folder path"""
    if IS_WINDOWS:
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders"
            )
            programs, _ = winreg.QueryValueEx(key, "Common Programs")
            winreg.CloseKey(key)
            return programs
        except:
            pass
    
    # Fallback
    return r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs"


def create_shortcut(
    target_path: str,
    shortcut_path: str,
    working_dir: str = None,
    icon_path: str = None,
    description: str = None,
    arguments: str = None
) -> bool:
    """
    Create a Windows shortcut (.lnk file)
    
    Args:
        target_path: Path to the executable
        shortcut_path: Full path for the .lnk file (include .lnk extension)
        working_dir: Working directory for the shortcut
        icon_path: Path to icon file (optional)
        description: Shortcut description/tooltip
        arguments: Command line arguments (optional)
    
    Returns:
        True if successful, False otherwise
    """
    if not IS_WINDOWS:
        print("Shortcut creation only available on Windows")
        return False
    
    if not HAS_WIN32COM:
        print("Error: pywin32 package required for shortcut creation")
        print("Install with: pip install pywin32")
        return False
    
    try:
        shell = Dispatch('WScript.Shell')
        shortcut = shell.CreateShortCut(shortcut_path)
        shortcut.Targetpath = target_path
        
        if working_dir:
            shortcut.WorkingDirectory = working_dir
        else:
            shortcut.WorkingDirectory = os.path.dirname(target_path)
        
        if icon_path:
            shortcut.IconLocation = icon_path
        else:
            shortcut.IconLocation = target_path
        
        if description:
            shortcut.Description = description
        
        if arguments:
            shortcut.Arguments = arguments
        
        shortcut.save()
        return True
        
    except Exception as e:
        print(f"Error creating shortcut: {e}")
        return False


def create_desktop_shortcut(
    target_path: str,
    name: str,
    icon_path: str = None,
    description: str = None
) -> bool:
    """
    Create shortcut on user's Desktop
    
    Args:
        target_path: Path to the executable
        name: Shortcut name (without .lnk extension)
        icon_path: Path to icon file (optional)
        description: Shortcut description
    
    Returns:
        True if successful
    """
    desktop = get_desktop_path()
    shortcut_path = os.path.join(desktop, f"{name}.lnk")
    return create_shortcut(target_path, shortcut_path, icon_path=icon_path, description=description)


def create_startmenu_shortcut(
    target_path: str,
    name: str,
    folder: str = None,
    icon_path: str = None,
    description: str = None,
    all_users: bool = False
) -> bool:
    """
    Create shortcut in Start Menu
    
    Args:
        target_path: Path to the executable
        name: Shortcut name (without .lnk extension)
        folder: Subfolder in Start Menu (optional, will be created)
        icon_path: Path to icon file (optional)
        description: Shortcut description
        all_users: If True, create in All Users Start Menu
    
    Returns:
        True if successful
    """
    if all_users:
        base_path = get_common_startmenu_path()
    else:
        base_path = get_startmenu_path()
    
    if folder:
        menu_folder = os.path.join(base_path, folder)
        os.makedirs(menu_folder, exist_ok=True)
    else:
        menu_folder = base_path
    
    shortcut_path = os.path.join(menu_folder, f"{name}.lnk")
    return create_shortcut(target_path, shortcut_path, icon_path=icon_path, description=description)


def remove_desktop_shortcut(name: str) -> bool:
    """Remove shortcut from Desktop"""
    desktop = get_desktop_path()
    shortcut_path = os.path.join(desktop, f"{name}.lnk")
    
    try:
        if os.path.exists(shortcut_path):
            os.remove(shortcut_path)
        return True
    except Exception as e:
        print(f"Error removing desktop shortcut: {e}")
        return False


def remove_startmenu_shortcut(name: str, folder: str = None, all_users: bool = False) -> bool:
    """Remove shortcut from Start Menu"""
    if all_users:
        base_path = get_common_startmenu_path()
    else:
        base_path = get_startmenu_path()
    
    if folder:
        menu_folder = os.path.join(base_path, folder)
    else:
        menu_folder = base_path
    
    shortcut_path = os.path.join(menu_folder, f"{name}.lnk")
    
    try:
        if os.path.exists(shortcut_path):
            os.remove(shortcut_path)
        
        # Remove folder if empty
        if folder and os.path.exists(menu_folder):
            if not os.listdir(menu_folder):
                os.rmdir(menu_folder)
        
        return True
    except Exception as e:
        print(f"Error removing start menu shortcut: {e}")
        return False


def remove_all_shortcuts(name: str, folder: str = None):
    """Remove both desktop and start menu shortcuts"""
    remove_desktop_shortcut(name)
    remove_startmenu_shortcut(name, folder, all_users=False)
    remove_startmenu_shortcut(name, folder, all_users=True)
