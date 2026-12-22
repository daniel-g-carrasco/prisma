#ifndef AppVersion
  #define AppVersion "0.1.1"
#endif
[Setup]
AppId={{6B75138B-E034-4235-8BBC-291A1AC5AC78}
AppName=Prisma
AppVersion={#AppVersion}
AppPublisher=Daniel Grasso
AppPublisherURL=https://github.com/daniel-g-carrasco/prisma
DefaultDirName={autopf}\Prisma
DefaultGroupName=Prisma
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog commandline
OutputDir=..\..\dist
OutputBaseFilename=prisma-setup-v{#AppVersion}-windows-x64
UninstallDisplayIcon={app}\Prisma.exe
SetupIconFile=prisma.ico
#ifdef TestBuild
Compression=none
#else
Compression=lzma2
SolidCompression=yes
#endif
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no
#ifdef TestBuild
CreateUninstallRegKey=no
UsePreviousAppDir=no
UsePreviousGroup=no
UsePreviousPrivileges=no
#else
ChangesAssociations=yes
#endif
[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
#ifndef Bundle
  #define Bundle "..\..\dist\Prisma"
#endif
[Files]
Source: "{#Bundle}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
#ifndef TestBuild
[Registry]
Root: HKA; Subkey: "Software\Classes\Prisma.Document"; ValueType: string; ValueData: "Prisma"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Prisma.Document\DefaultIcon"; ValueType: string; ValueData: "{app}\Prisma.exe,0"
Root: HKA; Subkey: "Software\Classes\Prisma.Document\shell\open\command"; ValueType: string; ValueData: """{app}\Prisma.exe"" -- ""%1"""
Root: HKA; Subkey: "Software\Classes\.ifc\OpenWithProgids"; ValueType: string; ValueName: "Prisma.Document"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.ifczip\OpenWithProgids"; ValueType: string; ValueName: "Prisma.Document"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.ifcview\OpenWithProgids"; ValueType: string; ValueName: "Prisma.Document"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.bcfzip\OpenWithProgids"; ValueType: string; ValueName: "Prisma.Document"; ValueData: ""; Flags: uninsdeletevalue
[Icons]
Name: "{group}\Prisma"; Filename: "{app}\Prisma.exe"
#endif
[Run]
Filename: "{app}\Prisma.exe"; Description: "Prisma"; Flags: nowait postinstall skipifsilent
Filename: "{app}\Prisma.exe"; Flags: nowait runasoriginaluser skipifnotsilent; Check: RestartRequested

[Code]
function RestartRequested: Boolean;
begin
  Result := ExpandConstant('{param:RESTARTAPP|0}') = '1';
end;
