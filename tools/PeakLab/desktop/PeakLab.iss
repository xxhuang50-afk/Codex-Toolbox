[Setup]
AppId={{7DE8D6A6-2B8A-48ED-B970-47B88F02896F}
AppName=PeakLab
AppVersion=2.0.0
AppPublisher=PeakLab contributors
AppPublisherURL=https://github.com/xxhuang50-afk/Codex-Toolbox
AppSupportURL=https://github.com/xxhuang50-afk/Codex-Toolbox/issues
DefaultDirName={localappdata}\Programs\PeakLab
DefaultGroupName=PeakLab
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
VersionInfoVersion=2.0.0.0

[Files]
Source: "..\dist\PeakLab\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked

[Icons]
Name: "{group}\PeakLab"; Filename: "{app}\PeakLab.exe"
Name: "{autodesktop}\PeakLab"; Filename: "{app}\PeakLab.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\PeakLab.exe"; Description: "Launch PeakLab"; Flags: nowait postinstall skipifsilent
