#define MyAppName "IMTE Logger"
#define MyAppExeName "IMTE-Logger.exe"
#define MyAppVersion "1.0.0"
#define MyInstallDir "{autopf}\IMTE Logger"
#define MyAppPublisher "Your Company"

[Setup]
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={#MyInstallDir}
DefaultGroupName={#MyAppName}
OutputBaseFilename=IMTE-Logger-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64

[Files]
Source: "{#SourcePath}\..\dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{commondesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop icon"; GroupDescription: "Additional icons:";
Name: "runatlogon"; Description: "Run at Windows &logon (per-user)"; GroupDescription: "Startup options:";

[Run]
; 1) Do the 5-year precreate silently via the app itself
Filename: "{app}\{#MyAppExeName}"; Parameters: "--precreate 5"; Flags: runhidden waituntilterminated skipifsilent; StatusMsg: "Preparing IMTE log folders..."
; 2) Launch the GUI for the user
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName} now"; Flags: nowait postinstall skipifsilent

[Code]
var
  ShouldRunAtLogon: Boolean;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
    ShouldRunAtLogon := WizardIsTaskSelected('runatlogon');
end;

procedure DeinitializeSetup;
var
  RunKey: string;
begin
  if ShouldRunAtLogon then
  begin
    RunKey := 'Software\Microsoft\Windows\CurrentVersion\Run';
    RegWriteStringValue(HKCU, RunKey, '{#MyAppName}', ExpandConstant('"{app}\{#MyAppExeName}"'));
  end;
end;
