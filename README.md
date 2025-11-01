# Simple Version Control System

A user-friendly version control system that integrates with Windows Explorer and provides basic version control functionality for individual files.

## Features

- **Easy-to-use interface**: Access version control directly from the Windows Explorer context menu when you right-click compatible files
- **Space-efficient storage**: Uses patches to store only the differences between versions
- **No technical knowledge required**: Simple, intuitive interface for non-technical users
- **Local control**: All versions stored locally, no cloud dependencies
- **Core version control operations**:
  - Create versions with descriptions
  - View version history
  - Compare different versions
  - Restore previous versions
  - Export versions to new files

## Installation

1. Run the installer script `installer.py`
2. Follow the on-screen instructions to complete the installation
3. The installer will:
   - Copy necessary files to the installation directory
   - Create an executable file
   - Register context menu entries for selected file types
   - Optionally add the application to your PATH

## Usage

### From Windows Explorer

1. Right-click on a file
2. Select "File Version Control" from the context menu
3. Choose one of the following options:
   - **Create Version**: Save the current state of the file as a new version
   - **View Version History**: View all previous versions of the file
   - **Compare Versions**: View differences between versions
   - **Restore Version**: Revert the file to a previous version
   - **Export Version**: Save a previous version as a new file

### From Command Line

The application can also be used from the command line (post-installation):

```
version_control.exe [command] [options]
```

Available commands:

- `create <file> [--description "Description"]`: Create a new version
- `history <file>`: View version history
- `restore <file> [--version N]`: Restore to a specific version
- `compare <file> [--version1 N --version2 M]`: Compare two versions
- `export <file> [--version N --output path]`: Export a version to a new file
- `register [--extensions txt py ...]`: Register context menu for file types
- `unregister [--extensions txt py ...]`: Unregister context menu entries
- `migrate <directory> [--recursive]`: Migrate version directories to the new naming format
- `debug <file> [--verbose]`: Show debug information for a file and its version directory

Add `--gui` to any command to use the graphical interface.

## How It Works

The system works by:

1. Storing the original file as-is
2. Creating "patch" files that contain only the differences between versions
3. Using these patches to reconstruct any version when needed
4. Organizing the versions in a hidden folder next to the original file

This approach saves disk space compared to storing complete copies of each version.

## System Requirements

- Windows 10 or 11
- Python 3.6 or higher (if running from source)
- Administrator privileges (for installation only)

## Troubleshooting

- **Context menu doesn't appear**: Try reinstalling with administrator privileges
- **Can't create version**: Make sure you have write permissions in the file's directory
- **Version history not showing**: Check if the file has any versions created

## Uninstallation

To uninstall:

1. Run `version_control.exe unregister` to remove context menu entries
2. Delete the installation directory and Start Menu shortcut