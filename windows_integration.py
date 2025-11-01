"""
Module for handling Windows Explorer context menu integration.
This module provides functionality to register and unregister context menu entries
for the version control system.
"""

import os
import sys
import ctypes
import winreg
import subprocess
from pathlib import Path
from typing import Optional, List, Tuple

def is_admin() -> bool:
    """
    Check if the current process has administrator privileges.
    
    Returns:
        bool: True if running as administrator, False otherwise
    """
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False

def run_as_admin(script_path: str, arguments: Optional[List[str]] = None) -> None:
    """
    Restart the current script with administrator privileges.
    
    Args:
        script_path: Path to the script to run
        arguments: Optional list of arguments to pass to the script
    """
    if arguments is None:
        arguments = []
    
    # Make sure to convert all arguments to strings
    args = [str(a) for a in arguments]
    
    ctypes.windll.shell32.ShellExecuteW(
        None,
        "runas",  # Run as admin
        sys.executable,
        f'"{script_path}" {" ".join(args)}',
        None,
        1  # SW_SHOWNORMAL
    )

def add_context_menu_entry(
    entry_name: str, 
    command: str, 
    file_types: Optional[List[str]] = None, 
    icon_path: Optional[str] = None
) -> bool:
    """
    Add a context menu entry to Windows Explorer for specified file types.
    
    Args:
        entry_name: The name of the context menu entry to display
        command: The command to execute (include '{file}' where the file path should be inserted)
        file_types: List of file extensions to register for (e.g., ['.txt', '.py'])
                   If None, registers for all files (*)
        icon_path: Optional path to an icon file
    
    Returns:
        bool: True if successful, False otherwise
    """
    if not is_admin():
        print("Administrator privileges required to modify registry")
        return False
    
    # Default to all files if file_types not specified
    if file_types is None:
        file_types = ['*']
    
    try:
        for file_type in file_types:
            # Normalize file extension to include dot
            if file_type != '*' and not file_type.startswith('.'):
                file_type = f'.{file_type}'
            
            # Determine registry key path based on file type
            if file_type == '*':
                reg_key_path = r'*\shell'
            else:
                reg_key_path = f'{file_type}\shell'
            
            # Create main entry
            with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, f'{reg_key_path}\\{entry_name}') as key:
                if icon_path:
                    winreg.SetValueEx(key, 'Icon', 0, winreg.REG_SZ, icon_path)
            
            # Create command key
            with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, f'{reg_key_path}\\{entry_name}\\command') as key:
                # Command should include the file path as a parameter
                # Replace {file} with %1 which Windows will replace with the selected file path
                command_to_register = command.replace('{file}', '"%1"')
                winreg.SetValueEx(key, '', 0, winreg.REG_SZ, command_to_register)
                
        return True
    except Exception as e:
        print(f"Error adding context menu entry: {str(e)}")
        return False

def add_context_menu_cascade(
    cascade_name: str, 
    entries: List[Tuple[str, str]], 
    file_types: Optional[List[str]] = None, 
    icon_path: Optional[str] = None
) -> bool:
    """
    Add a cascading context menu with multiple entries.
    
    Args:
        cascade_name: The name of the cascading menu
        entries: List of (name, command) tuples for menu items
        file_types: List of file extensions to register for
        icon_path: Optional path to an icon file
    
    Returns:
        bool: True if successful, False otherwise
    """
    if not is_admin():
        print("Administrator privileges required to modify registry")
        return False
    
    # Default to all files if file_types not specified
    if file_types is None:
        file_types = ['*']
    
    try:
        for file_type in file_types:
            # Normalize file extension to include dot
            if file_type != '*' and not file_type.startswith('.'):
                file_type = f'.{file_type}'
            
            # Determine registry key path based on file type
            if file_type == '*':
                reg_key_path = r'*\shell'
            else:
                reg_key_path = f'{file_type}\shell'
            
            # Create main cascade entry
            with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, f'{reg_key_path}\\{cascade_name}') as key:
                if icon_path:
                    winreg.SetValueEx(key, 'Icon', 0, winreg.REG_SZ, icon_path)
                # Set MUIVerb to the display name
                winreg.SetValueEx(key, 'MUIVerb', 0, winreg.REG_SZ, cascade_name)
                # Enable cascading menu
                winreg.SetValueEx(key, 'SubCommands', 0, winreg.REG_SZ, '')
            
            # Create each command in the cascade
            for idx, (entry_name, command) in enumerate(entries):
                # Create the command key in the Explorer\CommandStore\shell path
                cmd_store_path = f'Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\CommandStore\\shell\\{cascade_name}.{idx}'
                with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, cmd_store_path) as key:
                    winreg.SetValueEx(key, '', 0, winreg.REG_SZ, entry_name)
                
                # Create the command's command key
                with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, f'{cmd_store_path}\\command') as key:
                    # Replace {file} with %1 which Windows will replace with the selected file path
                    command_to_register = command.replace('{file}', '"%1"')
                    winreg.SetValueEx(key, '', 0, winreg.REG_SZ, command_to_register)
        
        return True
    except Exception as e:
        print(f"Error adding cascading context menu: {str(e)}")
        return False

def remove_context_menu_entry(entry_name: str, file_types: Optional[List[str]] = None) -> bool:
    """
    Remove a context menu entry from Windows Explorer.
    
    Args:
        entry_name: The name of the context menu entry to remove
        file_types: List of file extensions to unregister from
                   If None, unregisters from all files (*)
    
    Returns:
        bool: True if successful, False otherwise
    """
    if not is_admin():
        print("Administrator privileges required to modify registry")
        return False
    
    # Default to all files if file_types not specified
    if file_types is None:
        file_types = ['*']
    
    try:
        for file_type in file_types:
            # Normalize file extension to include dot
            if file_type != '*' and not file_type.startswith('.'):
                file_type = f'.{file_type}'
            
            # Determine registry key path based on file type
            if file_type == '*':
                reg_key_path = r'*\shell'
            else:
                reg_key_path = f'{file_type}\shell'
            
            # Try to delete the key and its subkeys
            try:
                winreg.DeleteKey(winreg.HKEY_CLASSES_ROOT, f'{reg_key_path}\\{entry_name}\\command')
                winreg.DeleteKey(winreg.HKEY_CLASSES_ROOT, f'{reg_key_path}\\{entry_name}')
            except FileNotFoundError:
                # Key doesn't exist, which is fine
                pass
        
        return True
    except Exception as e:
        print(f"Error removing context menu entry: {str(e)}")
        return False

def create_application_shortcut(
    target_path: str, 
    shortcut_path: str, 
    arguments: str = "", 
    description: str = "", 
    icon_path: str = ""
) -> bool:
    """
    Create a Windows shortcut (.lnk) file.
    
    Args:
        target_path: Path to the target file or application
        shortcut_path: Path where to create the shortcut
        arguments: Optional arguments to pass to the target
        description: Optional description for the shortcut
        icon_path: Optional path to an icon file
    
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        import pythoncom
        from win32com.client import Dispatch
        
        shell = Dispatch("WScript.Shell")
        shortcut = shell.CreateShortCut(shortcut_path)
        shortcut.Targetpath = target_path
        shortcut.Arguments = arguments
        shortcut.Description = description
        if icon_path:
            shortcut.IconLocation = icon_path
        shortcut.save()
        return True
    except Exception as e:
        print(f"Error creating shortcut: {str(e)}")
        return False

def register_version_control_context_menu(
    executable_path: str, 
    supported_extensions: Optional[List[str]] = None,
    icon_path: Optional[str] = None
) -> bool:
    """
    Register the version control system in the Windows Explorer context menu.
    
    Args:
        executable_path: Path to the version control executable
        supported_extensions: List of file extensions to support
        icon_path: Optional path to an icon file
    
    Returns:
        bool: True if successful, False otherwise
    """
    # Default supported extensions if not specified
    if supported_extensions is None:
        supported_extensions = ['txt', 'py', 'md', 'js', 'html', 'css', 'xml', 'json']
    
    # Add dots to extensions
    supported_extensions = [f'.{ext}' if not ext.startswith('.') else ext for ext in supported_extensions]
    
    # Define menu entries
    menu_entries = [
        ("Create Version", f'"{executable_path}" create "{{file}}"'),
        ("View Version History", f'"{executable_path}" history "{{file}}"'),
        ("Compare Versions", f'"{executable_path}" compare "{{file}}"'),
        ("Restore Version", f'"{executable_path}" restore "{{file}}"'),
        ("Export Version", f'"{executable_path}" export "{{file}}"')
    ]
    
    # Add the cascading menu
    return add_context_menu_cascade(
        "File Version Control", 
        menu_entries, 
        supported_extensions,
        icon_path
    )

def unregister_version_control_context_menu(supported_extensions: Optional[List[str]] = None) -> bool:
    """
    Unregister the version control system from the Windows Explorer context menu.
    
    Args:
        supported_extensions: List of file extensions to unregister from
    
    Returns:
        bool: True if successful, False otherwise
    """
    # Default supported extensions if not specified
    if supported_extensions is None:
        supported_extensions = ['txt', 'py', 'md', 'js', 'html', 'css', 'xml', 'json']
    
    # Add dots to extensions
    supported_extensions = [f'.{ext}' if not ext.startswith('.') else ext for ext in supported_extensions]
    
    # Remove the menu entry
    return remove_context_menu_entry("File Version Control", supported_extensions)
