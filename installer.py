"""
Installer script for the Version Control application.
This script uses direct registry edits with a simpler, more reliable approach for cascading menus.
"""

import os
import sys
import ctypes
import subprocess
import shutil
import traceback
from pathlib import Path
import winreg

def is_admin():
    """Check if the script is running with administrator privileges."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False

def run_as_admin(script_path, arguments=None):
    """Restart the current script with administrator privileges."""
    if arguments is None:
        arguments = []
    
    args = [str(a) for a in arguments]
    
    ctypes.windll.shell32.ShellExecuteW(
        None,
        "runas",  # Run as admin
        sys.executable,
        f'"{script_path}" {" ".join(args)}',
        None,
        1  # SW_SHOWNORMAL
    )

def create_start_menu_shortcut(target_path, shortcut_name):
    """Create a shortcut in the Start Menu."""
    try:
        import pythoncom
        from win32com.client import Dispatch
        
        # Get Start Menu programs path
        start_menu = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        
        # Create shortcut
        shell = Dispatch("WScript.Shell")
        shortcut = shell.CreateShortCut(str(start_menu / f"{shortcut_name}.lnk"))
        shortcut.Targetpath = target_path
        shortcut.save()
        return True
    except Exception as e:
        print(f"Error creating shortcut: {str(e)}")
        return False

def setup_context_menu(executable_path, extensions):
    """
    Create individual context menu entries for each operation - simpler approach.
    This is more reliable than cascading menus which can be temperamental in Windows.
    """
    if not is_admin():
        print("ERROR: Not running as admin despite the check!")
        return False
        
    print(f"Setting up context menu entries for {len(extensions)} extensions...")
    
    # Define the operations we want to add
    operations = [
        ("Create Version", f'"{executable_path}" create "%1"'),
        ("View Version History", f'"{executable_path}" history "%1"'),
        ("Restore File Version", f'"{executable_path}" restore "%1" --gui'),
        ("Compare File Versions", f'"{executable_path}" compare "%1"'),
        ("Export File Version", f'"{executable_path}" export "%1" --gui')
    ]
    
    success = True
    
    try:
        # Register for all files as a base case
        print("Registering for all files (*)")
        
        # Create each operation as a separate menu item
        for name, command in operations:
            try:
                # Clean name for registry (no spaces)
                clean_name = name.replace(" ", "")
                reg_key_path = f'*\\shell\\FileVC{clean_name}'
                
                # Create the menu entry
                with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, reg_key_path) as key:
                    winreg.SetValueEx(key, '', 0, winreg.REG_SZ, name)
                    # Add "File Version Control" as a menu group
                    winreg.SetValueEx(key, 'MUIVerb', 0, winreg.REG_SZ, name)
                    winreg.SetValueEx(key, 'ExtendedSubCommandsKey', 0, winreg.REG_SZ, f'FileVC{clean_name}')
                
                # Create the command
                with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, f'{reg_key_path}\\command') as key:
                    winreg.SetValueEx(key, '', 0, winreg.REG_SZ, command)
                
                print(f"  ✓ Registered '{name}' for all files")
                
            except Exception as e:
                print(f"  ! Error registering '{name}' for all files: {str(e)}")
                traceback.print_exc()
                success = False
        
        # Register for specific extensions if requested
        for ext in extensions:
            if not ext.startswith('.'):
                ext = f'.{ext}'
                
            print(f"Registering for extension: {ext}")
            
            # Create each operation as a separate menu item
            for name, command in operations:
                try:
                    # Clean name for registry (no spaces)
                    clean_name = name.replace(" ", "")
                    reg_key_path = f'{ext}\\shell\\FileVC{clean_name}'
                    
                    # Create the menu entry
                    with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, reg_key_path) as key:
                        winreg.SetValueEx(key, '', 0, winreg.REG_SZ, name)
                        # Add "File Version Control" as a menu group
                        winreg.SetValueEx(key, 'MUIVerb', 0, winreg.REG_SZ, name)
                        
                    # Create the command
                    with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, f'{reg_key_path}\\command') as key:
                        winreg.SetValueEx(key, '', 0, winreg.REG_SZ, command)
                    
                    print(f"  ✓ Registered '{name}' for {ext}")
                    
                except Exception as e:
                    print(f"  ! Error registering '{name}' for {ext}: {str(e)}")
                    traceback.print_exc()
                    success = False
        
        return success
        
    except Exception as e:
        print(f"Unexpected error in context menu setup: {str(e)}")
        traceback.print_exc()
        return False

def main():
    """Main installer function."""
    print("=== Version Control System Installer ===")
    
    # Check if we need admin privileges
    if not is_admin():
        print("This installer needs administrator privileges.")
        print("Please confirm the UAC prompt that will appear...")
        run_as_admin(Path(__file__).resolve())
        return
        
    print("✓ Running with administrator privileges")
    
    # Determine installation directory
    default_install_dir = Path(os.environ["PROGRAMFILES"]) / "FileVersionControl"
    
    print(f"\nDefault installation directory: {default_install_dir}")
    custom_path = input("Press Enter to accept or type a different path: ").strip()
    
    install_dir = Path(custom_path) if custom_path else default_install_dir
    
    # Create installation directory
    try:
        install_dir.mkdir(parents=True, exist_ok=True)
        print(f"✓ Created installation directory: {install_dir}")
    except Exception as e:
        print(f"Error creating installation directory: {str(e)}")
        input("Press Enter to exit...")
        return
    
    # Copy files to installation directory
    source_dir = Path(__file__).parent.resolve()
    
    python_files = [
        "file_diff_patch.py",
        "version_history_manager.py",
        "windows_integration.py",
        "version_control_ui.py",
        "version_control.py"  # Main application file
    ]
    
    print("\nCopying files...")
    for file in python_files:
        source_file = source_dir / file
        if source_file.exists():
            try:
                shutil.copy2(source_file, install_dir)
                print(f"  ✓ Copied {file}")
            except Exception as e:
                print(f"  Error copying {file}: {str(e)}")
    
    # Create executable file
    batch_file = install_dir / "version_control.bat"
    with open(batch_file, 'w') as f:
        f.write(f'@echo off\n"{sys.executable}" "{install_dir / "version_control.py"}" %*')
    print(f"✓ Created batch file: {batch_file}")
    
    # Use batch file as the executable for now
    exe_path = batch_file
    
    # Try to create a better executable if PyInstaller is available
    try:
        import PyInstaller.__main__
        
        print("\nCreating executable file...")
        PyInstaller.__main__.run([
            '--onefile',
            '--name=version_control',
            '--noconfirm',
            '--workpath', str(install_dir / "build"),
            '--distpath', str(install_dir),
            str(install_dir / "version_control.py")
        ])
        exe_path = install_dir / "version_control.exe"
        print(f"✓ Created executable: {exe_path}")
    except ImportError:
        print("PyInstaller not found. Using batch file instead.")
    except Exception as e:
        print(f"Error creating executable with PyInstaller: {str(e)}")
        print("Falling back to batch file.")
    
    # Register file extensions
    print("\nSelect file extensions to register:")
    print("1. Default extensions (txt, py, md, js, html, css, xml, json)")
    print("2. Custom selection")
    print("3. Skip registration")
    
    choice = input("Enter your choice (1-3): ").strip()
    
    if choice == "1":
        extensions = ['txt', 'py', 'md', 'js', 'html', 'css', 'xml', 'json']
    elif choice == "2":
        ext_input = input("Enter extensions separated by spaces (e.g. txt py md): ").strip()
        extensions = ext_input.split()
    else:
        extensions = []
    
    if extensions:
        print(f"\nRegistering file extensions: {', '.join(extensions)}")
        
        # Set up individual context menu entries
        success = setup_context_menu(str(exe_path), extensions)
        
        if success:
            print("✓ Successfully registered context menu entries")
        else:
            print("! Some errors occurred during registration")
        
        print("\nYou need to restart your computer (or at least Explorer) for changes to take effect.")
    
    # Create Start Menu shortcut
    if create_start_menu_shortcut(str(exe_path), "File Version Control"):
        print("✓ Created Start Menu shortcut")
    
    # Add to PATH (optional)
    print("\nDo you want to add the application to PATH? (y/n)")
    if input().lower().startswith('y'):
        try:
            # Get the current PATH
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE)
            path, _ = winreg.QueryValueEx(key, "PATH")
            
            # Add our directory if it's not already there
            if str(install_dir) not in path:
                new_path = path + ";" + str(install_dir)
                winreg.SetValueEx(key, "PATH", 0, winreg.REG_EXPAND_SZ, new_path)
                print("✓ Added to PATH successfully")
            else:
                print("✓ Already in PATH")
                
            winreg.CloseKey(key)
        except Exception as e:
            print(f"Error adding to PATH: {str(e)}")
    
    print("\n✓ Installation complete!")
    print(f"The application has been installed to: {install_dir}")
    print("You MUST restart your computer (or at least Windows Explorer) for the context menu entries to appear.")
    print("After restarting, you can right-click on supported files to access version control options.")
    
    input("Press Enter to exit...")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nAn error occurred during installation: {str(e)}")
        traceback.print_exc()
        input("Press Enter to exit...")
