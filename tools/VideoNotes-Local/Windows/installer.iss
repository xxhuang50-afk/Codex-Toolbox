#define AppName "VideoNotes Local"
#ifndef AppVersion
#error Pass /DAppVersion from Build_Windows.ps1
#endif
[Setup]
AppId={{AB45580A-4CFA-4BF3-B103-07DA913A7731}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Codex-Toolbox contributors
AppPublisherURL=https://github.com/xxhuang50-afk/Codex-Toolbox
AppSupportURL=https://github.com/xxhuang50-afk/Codex-Toolbox/issues
DefaultDirName={localappdata}\Programs\VideoNotesLocal
DefaultGroupName=VideoNotes Local
DisableProgramGroupPage=yes
DisableDirPage=no
AllowNoIcons=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=release
OutputBaseFilename=VideoNotes_Setup_Windows_x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\VideoNotes.exe
CloseApplications=no
[Files]
Source: "dist\VideoNotes\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked
[Icons]
Name: "{group}\VideoNotes Local"; Filename: "{app}\VideoNotes.exe"
Name: "{autodesktop}\VideoNotes Local"; Filename: "{app}\VideoNotes.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\VideoNotes.exe"; Description: "Launch VideoNotes Local"; Flags: nowait postinstall skipifsilent
