; The setup file of the standalone build. Compile it with: python -s setup/build_installer.py
; Installs for the current Windows user, without administrator rights. Projects, settings and the star catalogue live
; outside the program folder and stay when it is removed.
#define Name "SkyRadar Astro Studio"

[Setup]
AppId={{6F0C1B0E-9B0D-4E57-9E0B-7B1D0A6C2F41}
AppName={#Name}
AppVersion={#Version}
AppVerName={#Name} {#Version}
AppPublisher=SkyRadar
DefaultDirName={localappdata}\Programs\{#Name}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
DisableProgramGroupPage=yes
DisableWelcomePage=no
OutputDir={#Out}
OutputBaseFilename=SkyRadar-Astro-Studio-{#Version}-setup
SetupIconFile=..\..\astrostudio\gui\icon.ico
UninstallDisplayIcon={app}\{#Name}.exe
UninstallDisplayName={#Name}
WizardStyle=modern
Compression=lzma2/normal
SolidCompression=yes
LZMAUseSeparateProcess=yes
LZMANumBlockThreads=4
; exact file times: Python compares them with its compiled files, and would compile everything again at the first start
TimeStampRounding=0
CloseApplications=yes
RestartApplications=no
VersionInfoVersion={#Version}
VersionInfoDescription={#Name}

[Languages]
Name: "vi"; MessagesFile: "compiler:Default.isl,vi.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
en.Desktop=Create a desktop shortcut
vi.Desktop=Tạo biểu tượng ngoài màn hình (Desktop)
en.Open=Open {#Name}
vi.Open=Mở {#Name}

[Tasks]
Name: "desktop"; Description: "{cm:Desktop}"

[InstallDelete]
; an update must not leave files of the older version behind; only in a folder this setup made before
Type: filesandordirs; Name: "{app}\app\astrostudio"; Check: Ours
Type: filesandordirs; Name: "{app}\python\Lib"; Check: Ours
Type: filesandordirs; Name: "{app}\siril"; Check: Ours

[Files]
Source: "{#Source}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#Name}"; Filename: "{app}\{#Name}.exe"; AppUserModelID: "SkyRadar.AstroStudio"
Name: "{autodesktop}\{#Name}"; Filename: "{app}\{#Name}.exe"; AppUserModelID: "SkyRadar.AstroStudio"; Tasks: desktop

[Run]
Filename: "{app}\{#Name}.exe"; Description: "{cm:Open}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; compiled files Python adds while it runs
Type: filesandordirs; Name: "{app}\app\astrostudio"
Type: filesandordirs; Name: "{app}\python\Lib"

[Code]
function Ours: Boolean;
begin
  Result := FileExists(ExpandConstant('{app}\bundle.json')) and FileExists(ExpandConstant('{app}\{#Name}.exe'));
end;
