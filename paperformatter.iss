; ===========================================================================
; PaperFormatter — установщик (Inno Setup 6)
;
; Устанавливает самодостаточную сборку из папки dist\app (embedded Python +
; PyQt6 + python-docx + пакет paperformatter). На целевой машине Python и
; административные права не требуются: по умолчанию установка выполняется
; в профиль пользователя ({localappdata}\Programs\PaperFormatter).
;
; Сборка папки dist\app:  powershell -File scripts\build_app.ps1
; Компиляция:              ISCC.exe paperformatter.iss
; ===========================================================================

#ifndef MyAppVersion
  #define MyAppVersion "0.1.0"
#endif
#define MyAppName "PaperFormatter"
#define MyAppPublisher "PaperFormatter"
#define MyAppExe "pythonw.exe"
#define MyAppArgs "-m paperformatter ui"
#define MyAppCommander "python.exe"
#define MyAppId "{{FE3C6B9A-8D24-4F57-9A0E-5B2C14D8E731}"
#define MyAppSource "dist\app\*"

[Setup]
AppId={#MyAppId}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppVerName={#MyAppName} {#MyAppVersion}

; Чистая установка без прав администратора: в профиль пользователя.
; Для установки в "C:\Program Files\PaperFormatter" замените строки ниже
; на DefaultDirName={autopf}\PaperFormatter и PrivilegesRequired=admin.
DefaultDirName={localappdata}\Programs\PaperFormatter
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

SetupLogging=yes
DisableProgramGroupPage=yes
AlwaysRestart=no
RestartApplications=no
CloseApplications=no

OutputDir=dist
OutputBaseFilename=PaperFormatter-Setup-{#MyAppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ShowLanguageDialog=no
DefaultDialogFontName="Segoe UI"

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "fileassoc"; Description: "Ассоциировать файлы .md с PaperFormatter"; GroupDescription: "Дополнительно:"; Flags: unchecked

[Files]
Source: "{#MyAppSource}"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "packaging\paperformatter.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\PaperFormatter"; Filename: "{app}\{#MyAppExe}"; Parameters: "{#MyAppArgs}"; WorkingDir: "{app}"; IconFilename: "{app}\paperformatter.ico"; Comment: "PaperFormatter — редактор статей ВАК"
Name: "{autodesktop}\PaperFormatter"; Filename: "{app}\{#MyAppExe}"; Parameters: "{#MyAppArgs}"; WorkingDir: "{app}"; IconFilename: "{app}\paperformatter.ico"; Tasks: desktopicon

[Registry]
; Регистрирует "PaperFormatter.exe" для запуска из меню "Выполнить".
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\App Paths\PaperFormatter.exe"; ValueType: string; ValueName: ""; ValueData: "{app}\{#MyAppExe}"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\App Paths\PaperFormatter.exe"; ValueType: string; ValueName: "Path"; ValueData: "{app}"; Flags: uninsdeletekey
; Ассоциация .md (опциональная задача).
Root: HKCU; Subkey: "Software\Classes\.md"; ValueType: string; ValueName: ""; ValueData: "PaperFormatter.MdFile"; Tasks: fileassoc; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\PaperFormatter.MdFile\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#MyAppExe}"" {#MyAppArgs} ""%1"""; Tasks: fileassoc; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\PaperFormatter.MdFile\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\paperformatter.ico"; Tasks: fileassoc; Flags: uninsdeletekey

[Run]
; Инициализация базы правил (совместима даже без установленных зависимостей).
Filename: "{app}\{#MyAppCommander}"; Parameters: "-m paperformatter init-db"; WorkingDir: "{app}"; StatusMsg: "Инициализация базы правил…"; Flags: runhidden waituntilterminated
; Запуск редактора после установки (по желанию пользователя).
Filename: "{app}\{#MyAppExe}"; Parameters: "{#MyAppArgs}"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,PaperFormatter}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Полное удаление: папка приложения и пользовательские данные (база, примеры).
Type: filesandordirs; Name: "{app}\data"
Type: filesandordirs; Name: "{app}\__pycache__"

[Code]
function InitializeUninstall(): Boolean;
begin
  Result := True;
end;
