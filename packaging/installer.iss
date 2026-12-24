[Setup]
AppId={{7C4A9A36-1C2E-4E71-9A8F-6D23B1C5F4A2}
AppName=CafeTLU
AppVersion=2.1
DefaultDirName={autopf}\CafeTLU
DefaultGroupName=CafeTLU
DisableProgramGroupPage=yes
OutputDir=..\dist\installer
OutputBaseFilename=CafeTLU-Setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequiredOverridesAllowed=dialog

[Tasks]
Name: "desktopicon"; Description: "Tao bieu tuong CafeTLU tren Desktop"; GroupDescription: "Bieu tuong"; Flags: unchecked

[Files]
Source: "..\dist\CafeTLU.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\CafeTLU-Server.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "start_cafetlu.cmd"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\.env.example"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\CafeTLU\Start CafeTLU"; Filename: "{app}\start_cafetlu.cmd"; WorkingDir: "{app}"
Name: "{autoprograms}\CafeTLU\CafeTLU Server"; Filename: "{app}\CafeTLU-Server.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\CafeTLU"; Filename: "{app}\start_cafetlu.cmd"; WorkingDir: "{app}"; IconFilename: "{app}\CafeTLU.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\start_cafetlu.cmd"; Description: "Mo CafeTLU ngay sau khi cai"; Flags: nowait postinstall skipifsilent

[Code]
function InitializeSetup(): Boolean;
begin
  Result := MsgBox('CafeTLU can MySQL 8 da cai va dang chay tren may nay (database cafe_tlu). Ban da cai MySQL chua?', mbConfirmation, MB_YESNO) = IDYES;
end;
