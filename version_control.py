"""
Main module for the Version Control application.
This module provides the entry point for the application and handles command-line arguments.
"""

import os
import sys
import tkinter as tk
from pathlib import Path
import argparse

# Import our other modules here
from file_diff_patch import create_handler
from version_history_manager import create_version_manager
from windows_integration import (
    is_admin, 
    run_as_admin, 
    register_version_control_context_menu, 
    unregister_version_control_context_menu
)
from version_control_ui import create_version_gui

def main():
    """Main entry point for the application."""
    parser = argparse.ArgumentParser(description="Simple Version Control System")
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # Register command
    register_parser = subparsers.add_parser("register", help="Register the application in the Windows context menu")
    register_parser.add_argument("--extensions", nargs="+", default=None, help="File extensions to register for")
    register_parser.add_argument("--icon", default=None, help="Path to icon file")
    
    # Unregister command
    unregister_parser = subparsers.add_parser("unregister", help="Unregister the application from the Windows context menu")
    unregister_parser.add_argument("--extensions", nargs="+", default=None, help="File extensions to unregister from")
    
    # Create version command
    create_parser = subparsers.add_parser("create", help="Create a new version of a file")
    create_parser.add_argument("file", help="Path to the file")
    create_parser.add_argument("--description", default="", help="Version description")
    create_parser.add_argument("--gui", action="store_true", help="Use GUI for creating version")
    
    # View history command
    history_parser = subparsers.add_parser("history", help="View version history of a file")
    history_parser.add_argument("file", help="Path to the file")
    
    # Restore version command
    restore_parser = subparsers.add_parser("restore", help="Restore a file to a specific version")
    restore_parser.add_argument("file", help="Path to the file")
    restore_parser.add_argument("--version", type=int, help="Version number to restore")
    restore_parser.add_argument("--gui", action="store_true", help="Use GUI for selecting version")
    
    # Export version command
    export_parser = subparsers.add_parser("export", help="Export a specific version to a new file")
    export_parser.add_argument("file", help="Path to the file")
    export_parser.add_argument("--version", type=int, help="Version number to export")
    export_parser.add_argument("--output", help="Path to export to")
    export_parser.add_argument("--gui", action="store_true", help="Use GUI for selecting version")
    
    # Compare versions command
    compare_parser = subparsers.add_parser("compare", help="Compare two versions of a file")
    compare_parser.add_argument("file", help="Path to the file")
    compare_parser.add_argument("--version1", type=int, help="First version number")
    compare_parser.add_argument("--version2", type=int, help="Second version number")
    
    # Parse arguments
    args = parser.parse_args()
    
    # Handle no command
    if not args.command:
        parser.print_help()
        return
    
    # Create utility instances
    diff_handler = create_handler()
    
    # Handle commands
    if args.command == "register":
        # Need admin privileges to modify registry
        if not is_admin():
            script_path = Path(sys.argv[0]).resolve()
            run_as_admin(str(script_path), sys.argv[1:])
            return
        
        # Get the path to the executable
        if getattr(sys, 'frozen', False):
            # Running as compiled executable
            exe_path = sys.executable
        else:
            # Running as script
            exe_path = f'"{sys.executable}" "{Path(sys.argv[0]).resolve()}"'
        
        print(f"Registering application with executable path: {exe_path}")
        success = register_version_control_context_menu(
            exe_path,
            args.extensions,
            args.icon
        )
        
        if success:
            print("Successfully registered context menu entries")
        else:
            print("Failed to register context menu entries")
    
    elif args.command == "unregister":
        # Need admin privileges to modify registry (had to make sure as program wasn't sufficiently installing itself into context menu)
        if not is_admin():
            script_path = Path(sys.argv[0]).resolve()
            run_as_admin(str(script_path), sys.argv[1:])
            return
        
        success = unregister_version_control_context_menu(args.extensions)
        if success:
            print("Successfully unregistered context menu entries")
        else:
            print("Failed to unregister context menu entries")
    
    else:
        # All other commands need a file path
        file_path = Path(args.file).resolve()
        if not file_path.exists():
            print(f"Error: File '{file_path}' not found")
            return
        
        # Create version manager instance
        version_manager = create_version_manager(diff_handler)
        
        if args.command == "create":
            # Handle version creation
            if args.gui:
                # Create using GUI
                root = tk.Tk()
                root.withdraw()  # Hide main window
                
                def on_create(description):
                    """Callback for create version dialog."""
                    try:
                        version_number = version_manager.create_version(file_path, description)
                        print(f"Created version {version_number}")
                    except Exception as e:
                        print(f"Error creating version: {str(e)}")
                
                from version_control_ui import CreateVersionDialog
                CreateVersionDialog(root, file_path, on_create)
                root.mainloop()
            else:
                # Create from command line
                try:
                    version_number = version_manager.create_version(file_path, args.description)
                    print(f"Created version {version_number}")
                except Exception as e:
                    print(f"Error creating version: {str(e)}")
        
        elif args.command == "history":
            # Display version history
            try:
                versions = version_manager.get_versions(file_path)
                if not versions:
                    print(f"No version history for {file_path}")
                    return
                
                print(f"Version history for {file_path}:")
                print(f"{'Version':<8} {'Date':<20} {'Description':<40}")
                print("-" * 70)
                
                for version in versions:
                    try:
                        timestamp = version.get("timestamp", "N/A")
                        if timestamp != "N/A":
                            import datetime
                            timestamp = datetime.datetime.fromisoformat(timestamp).strftime("%Y-%m-%d %H:%M:%S")
                    except (ValueError, TypeError):
                        timestamp = "N/A"
                    
                    print(f"{version['version_number']:<8} {timestamp:<20} {version.get('description', ''):<40}")
            except Exception as e:
                print(f"Error retrieving version history: {str(e)}")
            
            # If no specific command line options, show the GUI
            if len(sys.argv) == 3:  # Only the command and file path
                create_version_gui(None, file_path, version_manager, diff_handler)
        
        elif args.command == "restore":
            if args.gui or args.version is None:
                # Restore using GUI
                create_version_gui(None, file_path, version_manager, diff_handler)
            else:
                # Restore from command line
                try:
                    version_manager.restore_version(file_path, args.version)
                    print(f"Restored {file_path} to version {args.version}")
                except Exception as e:
                    print(f"Error restoring version: {str(e)}")
        
        elif args.command == "export":
            if args.gui or args.version is None or args.output is None:
                # Export using GUI
                create_version_gui(None, file_path, version_manager, diff_handler)
            else:
                # Export from command line
                try:
                    output_path = Path(args.output)
                    version_manager.export_version(file_path, args.version, output_path)
                    print(f"Exported version {args.version} to {output_path}")
                except Exception as e:
                    print(f"Error exporting version: {str(e)}")
        
        elif args.command == "compare":
            if args.version1 is None or args.version2 is None:
                # Compare using GUI
                create_version_gui(None, file_path, version_manager, diff_handler)
            else:
                # Compare from command line
                try:
                    diff = version_manager.get_diff_between_versions(file_path, args.version1, args.version2)
                    print(f"Comparing version {args.version1} with version {args.version2} of {file_path}:")
                    print("-" * 70)
                    print(diff)
                except Exception as e:
                    print(f"Error comparing versions: {str(e)}")

def setup_logging():
    """Set up logging for the application."""
    import logging
    
    # Create logs directory if it doesn't exist
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    
    # Set up logging configuration
    log_file = logs_dir / "version_control.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    
    # Log application start
    logging.info("Application started")

if __name__ == "__main__":
    setup_logging()
    try:
        main()
    except Exception as e:
        import logging
        logging.exception(f"Unhandled exception: {str(e)}")
        print(f"An error occurred: {str(e)}")
        sys.exit(1)
