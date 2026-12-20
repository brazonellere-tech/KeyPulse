[Setup]
AppId=KeyPulse.Desktop
AppName=KeyPulse
AppVersion=1.6.4
DefaultDirName={localappdata}\Programs\KeyPulse
DefaultGroupName=KeyPulse
PrivilegesRequired=lowest
OutputDir=installer
OutputBaseFilename=KeyPulse_Setup_1.6.4
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=KeyPulse.ico
UninstallDisplayIcon={app}\KeyPulse.exe
[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
[Tasks]
Name: "desktopicon"; Description: "Créer un raccourci sur le bureau"; Flags: unchecked
[Files]
Source: "dist\KeyPulse\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\KeyPulse"; Filename: "{app}\KeyPulse.exe"
Name: "{userdesktop}\KeyPulse"; Filename: "{app}\KeyPulse.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\KeyPulse.exe"; Description: "Lancer KeyPulse"; Flags: nowait postinstall skipifsilent
