; The setup file of the standalone build. Compile it with: python -s setup/build_installer.py
; Installs for the current Windows user, without administrator rights. Projects, settings and the star catalogue live
; outside the program folder and stay when it is removed.
;
; The app updates itself by starting a newer setup file like this (astrostudio/updates.py):
;   setup.exe /SILENT /LANG=vi /DIR=<where it is> /WAITPID=<the app> /REOPEN=1 /PROJECT=<open project>
; Every later version must keep understanding these, or older copies in use can no longer update.
#define Name "SkyRadar Astro Studio"
; Given from outside only by trials (gate/update_installer.py): those must not touch the shortcuts of the real app
#ifndef Id
  #define Id "6F0C1B0E-9B0D-4E57-9E0B-7B1D0A6C2F41"
  #define Shortcuts
#endif
#ifndef Mark
  #define Mark "SkyRadar.AstroStudio.Open"
#endif

[Setup]
AppId={{{#Id}}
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
en.StillOpen={#Name} is open. Close all its windows, then press OK.
vi.StillOpen={#Name} đang mở. Đóng hết cửa sổ của app rồi bấm OK.

[Tasks]
Name: "desktop"; Description: "{cm:Desktop}"

[InstallDelete]
; an update must not leave files of the older version behind; only in a folder this setup made before
Type: filesandordirs; Name: "{app}\app\astrostudio"; Check: Ours
Type: filesandordirs; Name: "{app}\python\Lib"; Check: Ours
Type: filesandordirs; Name: "{app}\siril"; Check: Ours

[Files]
Source: "{#Source}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

#ifdef Shortcuts
[Icons]
Name: "{autoprograms}\{#Name}"; Filename: "{app}\{#Name}.exe"; AppUserModelID: "SkyRadar.AstroStudio"
Name: "{autodesktop}\{#Name}"; Filename: "{app}\{#Name}.exe"; AppUserModelID: "SkyRadar.AstroStudio"; Tasks: desktop
#endif

[Run]
Filename: "{app}\{#Name}.exe"; Description: "{cm:Open}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\{#Name}.exe"; Parameters: "{code:Project}"; Flags: nowait skipifnotsilent; Check: Reopen

[UninstallDelete]
; compiled files Python adds while it runs
Type: filesandordirs; Name: "{app}\app\astrostudio"
Type: filesandordirs; Name: "{app}\python\Lib"

[Code]
function OpenProcess(Access: DWORD; Inherit: BOOL; Pid: DWORD): THandle; external 'OpenProcess@kernel32.dll stdcall';
function WaitForSingleObject(H: THandle; Ms: DWORD): DWORD; external 'WaitForSingleObject@kernel32.dll stdcall';
function CloseHandle(H: THandle): BOOL; external 'CloseHandle@kernel32.dll stdcall';

{ Nothing is touched while the app is open: replacing files in use would leave half a program behind. }
function InitializeSetup: Boolean;
var
  Pid: Integer;
  H: THandle;
begin
  Pid := StrToIntDef(ExpandConstant('{param:WAITPID|0}'), 0);
  if Pid <> 0 then begin
    H := OpenProcess($00100000, False, Pid);          { SYNCHRONIZE; 0 = already gone }
    if H <> 0 then begin
      WaitForSingleObject(H, 60000);
      CloseHandle(H);
    end;
  end;
  Result := True;
  while Result and CheckForMutexes('{#Mark}') do
    Result := SuppressibleMsgBox(CustomMessage('StillOpen'), mbError, MB_OKCANCEL, IDCANCEL) = IDOK;
end;

function Reopen: Boolean;
begin
  Result := ExpandConstant('{param:REOPEN|0}') = '1';
end;

function Project(Param: String): String;
begin
  Result := ExpandConstant('{param:PROJECT|}');
  if Result <> '' then
    Result := '"' + Result + '"';
end;

function Ours: Boolean;
begin
  Result := FileExists(ExpandConstant('{app}\bundle.json')) and FileExists(ExpandConstant('{app}\{#Name}.exe'));
end;
