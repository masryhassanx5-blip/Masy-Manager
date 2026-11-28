[Setup]
AppName=Msry Manager
AppVersion=1.0
DefaultDirName={autopf}\Msry Manager
DefaultGroupName=Msry Manager
OutputDir=output
OutputBaseFilename=MsryManager_Setup
Compression=lzma
SolidCompression=yes

[Files]
Source: "dist\MsryManager.exe"; DestDir: "{app}"

[Icons]
Name: "{group}\Msry Manager"; Filename: "{app}\MsryManager.exe"
Name: "{autodesktop}\Msry Manager"; Filename: "{app}\MsryManager.exe"

[Run]
Filename: "{app}\MsryManager.exe"; Description: "Run Msry Manager"; Flags: nowait postinstall skipifsilent
