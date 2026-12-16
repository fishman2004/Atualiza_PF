#ifndef Payload
  #error Informe a pasta do pacote validado.
#endif
#define Version GetVersionNumbersString(Payload + "\AtualizaPF.exe")
#ifdef Sandbox
  #define ProductId TestId
  #define Base Sandbox + "\Local"
  #define Menu Sandbox + "\Menu"
  #define Desk Sandbox + "\Desktop"
#else
  #define ProductId "AtualizaPF.Fishman2004"
  #define Base "{localappdata}"
  #define Menu "{userprograms}"
  #define Desk "{userdesktop}"
#endif

[Setup]
AppId={#ProductId}
AppName=AtualizaPF
AppVersion={#Release}
AppPublisher=Kayo (fishman2004)
AppPublisherURL=https://github.com/fishman2004/Atualiza_PF
AppSupportURL=https://github.com/fishman2004/Atualiza_PF/issues
AppUpdatesURL=https://github.com/fishman2004/Atualiza_PF
VersionInfoVersion={#Version}
VersionInfoDescription=Instalador do AtualizaPF
DefaultDirName={#Base}\Programs\AtualizaPF
UsePreviousAppDir=no
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
SetupIconFile=..\app.ico
WizardStyle=modern dynamic
WizardSizePercent=100
WizardSmallImageFile={#Logo}
OutputBaseFilename=AtualizaPF-v{#Release}-instalador-win-x64
Compression=lzma2/fast
SolidCompression=yes
UninstallDisplayIcon={app}\AtualizaPF.exe
#ifdef Sandbox
UninstallDisplayName=AtualizaPF (teste temporário)
#else
UninstallDisplayName=AtualizaPF
#endif
UninstallFilesDir={app}\uninstall
CloseApplications=no
RestartApplications=no
SetupMutex=Local\AtualizaPF.Install
#ifdef Sandbox
UsePreviousTasks=no
#endif

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Messages]
WizardSelectTasks=Instalar o AtualizaPF
SelectTasksDesc=Escolha como abrir o aplicativo no Windows.
SelectTasksLabel2=O menu Iniciar já terá um atalho. Se quiser abrir o AtualizaPF pela área de trabalho, marque a opção abaixo.
WizardReady=Confirmar instalação
ReadyLabel1=O AtualizaPF será instalado apenas para a sua conta do Windows.
ReadyLabel2a=Confira as opções e clique em Instalar para continuar.
ReadyLabel2b=Clique em Instalar para continuar.
FinishedHeadingLabel=AtualizaPF instalado
FinishedLabel=Abra o AtualizaPF pelo menu Iniciar. Antes de retomar as agendas, confira os caminhos e teste uma cópia de uma planilha.
ConfirmUninstall=Deseja remover o %1 e seus atalhos? Suas planilhas, rotinas, backups e histórico serão mantidos.

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; GroupDescription: "Atalho opcional"; Flags: unchecked

[Files]
Source: "{#Payload}\AtualizaPF.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Payload}\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Payload}\LEIA-ME.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Payload}\licenses\*.txt"; DestDir: "{app}\licenses"; Flags: ignoreversion
Source: "{#Stamp}"; DestDir: "{app}"; DestName: "AtualizaPF.version"; Flags: ignoreversion

[Icons]
Name: "{#Menu}\AtualizaPF"; Filename: "{app}\AtualizaPF.exe"; WorkingDir: "{app}"
Name: "{#Desk}\AtualizaPF"; Filename: "{app}\AtualizaPF.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Code]
const
#ifdef Sandbox
  RunKey = 'Software\{#ProductId}';
#else
  RunKey = 'Software\Microsoft\Windows\CurrentVersion\Run';
#endif
  BusyMessage = 'O AtualizaPF está aberto ou o perfil está ocupado. Aguarde a fila terminar, escolha Sair e tente novamente.';

var
  ProfileLock: TFileStream;

function ReserveProfile: Boolean;
var
  Path: String;
begin
  Result := True;
  if Assigned(ProfileLock) then Exit;
  Path := ExpandConstant('{#Base}\AtualizaPF\session.lock');
  if not FileExists(Path) then Exit;
  try
    ProfileLock := TFileStream.Create(Path, fmOpenReadWrite or fmShareExclusive);
  except
    Result := False;
  end;
end;

function LaunchCommand: String;
begin
  Result := '"' + ExpandConstant('{app}\AtualizaPF.exe') + '" --bandeja';
end;

function UpdateReadyMemo(Space, NewLine, UserInfo, DirInfo, TypeInfo, ComponentsInfo, GroupInfo, TasksInfo: String): String;
begin
  Result := 'AtualizaPF {#Release}  ·  Windows x64' + NewLine;
  if WizardIsTaskSelected('desktopicon') then
    Result := Result + 'Atalhos no menu Iniciar e na área de trabalho.'
  else
    Result := Result + 'Atalho no menu Iniciar.';
  Result := Result + NewLine + NewLine +
    'Antes de instalar, pause as agendas.' + NewLine +
    'Aguarde a fila terminar e escolha Sair.' + NewLine + NewLine +
    'Suas rotinas e seu histórico serão mantidos.' + NewLine +
    'O aplicativo não abrirá automaticamente.';
end;

function ContainsFiles(Folder: String): Boolean;
var
  Entry: TFindRec;
begin
  Result := False;
  if FindFirst(AddBackslash(Folder) + '*', Entry) then begin
    try
      repeat
        if (Entry.Name <> '.') and (Entry.Name <> '..') then begin
          Result := True;
          Exit;
        end;
      until not FindNext(Entry);
    finally
      FindClose(Entry);
    end;
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Folder, Stamp, Installed, Command: String;
  Value: AnsiString;
  OldVersion, NewVersion: Int64;
begin
  Folder := ExpandConstant('{app}');
  Stamp := Folder + '\AtualizaPF.version';
  Installed := Folder + '\AtualizaPF.exe';
  Result := 'Use a pasta padrão do AtualizaPF para instalar esta versão.';
  if CompareText(Folder, ExpandConstant('{#Base}\Programs\AtualizaPF')) <> 0 then Exit;
  Result := 'Há arquivos de outra instalação na pasta de destino. Confira a pasta antes de continuar.';
  if DirExists(Folder) and ContainsFiles(Folder) then begin
    if not LoadStringFromFile(Stamp, Value) then Exit;
    if not StrToVersion(Trim(String(Value)), OldVersion) then Exit;
    if not StrToVersion('{#Version}', NewVersion) then Exit;
    Result := 'Uma versão mais recente do AtualizaPF já está instalada. Use a versão atual ou uma mais nova.';
    if OldVersion > NewVersion then Exit;
    if FileExists(Installed) then begin
      if not GetPackedVersion(Installed, OldVersion) then begin
        Result := 'Não foi possível verificar a versão instalada. Confira o executável antes de continuar.';
        Exit;
      end;
      if OldVersion > NewVersion then Exit;
    end;
  end;
  if RegQueryStringValue(HKCU, RunKey, 'AtualizaPF', Command) then begin
    if CompareText(Command, LaunchCommand) <> 0 then begin
      Result := 'Outra cópia inicia com o Windows. Desative essa opção nas configurações da cópia anterior, saia dela e tente novamente.';
      Exit;
    end;
  end;
  Result := BusyMessage;
  if not ReserveProfile then Exit;
  Result := '';
end;

procedure DeinitializeSetup;
begin
  if Assigned(ProfileLock) then ProfileLock.Free;
end;

function InitializeUninstall: Boolean;
begin
  Result := ReserveProfile;
  if not Result then SuppressibleMsgBox(BusyMessage, mbError, MB_OK, IDOK);
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
var
  Command: String;
begin
  if Step = usPostUninstall then
    if RegQueryStringValue(HKCU, RunKey, 'AtualizaPF', Command) then
      if CompareText(Command, LaunchCommand) = 0 then
        RegDeleteValue(HKCU, RunKey, 'AtualizaPF');
end;

procedure DeinitializeUninstall;
begin
  if Assigned(ProfileLock) then ProfileLock.Free;
end;
