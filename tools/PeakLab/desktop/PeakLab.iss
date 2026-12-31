[Setup]
AppId={{925ADD50-BB10-431B-973C-3EF7679D6B23}
AppName=PeakLab DEV21
AppVersion=2.7.2
AppPublisher=PeakLab contributors
AppPublisherURL=https://github.com/xxhuang50-afk/Codex-Toolbox
AppSupportURL=https://github.com/xxhuang50-afk/Codex-Toolbox/issues
DefaultDirName={localappdata}\Programs\PeakLab-DEV21
DefaultGroupName=PeakLab DEV21
DisableProgramGroupPage=yes
DisableDirPage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\release
OutputBaseFilename=PeakLab_Setup_Windows_x64
SetupIconFile=PeakLab.ico
UninstallDisplayIcon={app}\PeakLab.exe
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
CloseApplications=no
VersionInfoVersion=2.7.2.0

[Files]
Source: "..\dist\PeakLab\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked

[Icons]
Name: "{group}\PeakLab DEV21"; Filename: "{app}\PeakLab.exe"
Name: "{autodesktop}\PeakLab DEV21"; Filename: "{app}\PeakLab.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\PeakLab.exe"; Description: "Launch PeakLab"; Flags: nowait postinstall skipifsilent
