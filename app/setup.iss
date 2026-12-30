; The setup file for Windows, made with Inno Setup. See build.py.
; It installs Movent only for you, so it doesn't need an administrator.

[Setup]
AppId=io.github.kengoon.movent
AppName=Movent
AppVersion={#Version}
AppVerName=Movent {#Version}
AppPublisher=Kenechukwu Akubue
AppPublisherURL=https://kengoon.github.io/movent/
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\Movent
DisableDirPage=yes
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=Movent-Windows
SetupIconFile=movent.ico
UninstallDisplayIcon={app}\Movent.exe
WizardStyle=modern

[Tasks]
Name: desktopicon; Description: "Put Movent on the desktop"

; Old files of an update would be in the way
[InstallDelete]
Type: filesandordirs; Name: "{app}\*"

[Files]
Source: "{#Folder}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\Movent"; Filename: "{app}\Movent.exe"
Name: "{userdesktop}\Movent"; Filename: "{app}\Movent.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Movent.exe"; Description: "Start Movent"; Flags: nowait postinstall skipifsilent
