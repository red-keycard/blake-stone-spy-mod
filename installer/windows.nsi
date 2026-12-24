Unicode true
!include "MUI2.nsh"
!include "nsDialogs.nsh"
!include "LogicLib.nsh"
!define NAME "Blake Stone Spy Mod"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\BlakeStoneSpyMod"
Name "${NAME}"
OutFile "${OUT}"
InstallDir "$LOCALAPPDATA\Programs\Blake Stone Spy Mod"
InstallDirRegKey HKCU "Software\BlakeStoneSpyMod" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
!define MUI_ICON "icon.ico"
!define MUI_UNICON "icon.ico"
!define MUI_WELCOMEPAGE_TEXT "Unofficial fan mod for Blake Stone: Aliens of Gold.$\r$\n$\r$\nThe original game is NOT included: you need your own copy from Steam or GOG.$\r$\n$\r$\nClick Next to continue."
!define MUI_FINISHPAGE_RUN "$INSTDIR\bstone-mod.exe"
!define MUI_FINISHPAGE_RUN_FUNCTION Launch
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
Page custom DataPage DataLeave
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Italian"
LangString T1 ${LANG_ENGLISH} "Original game data"
LangString T2 ${LANG_ENGLISH} "Choose the folder that contains the .BS6 files of Blake Stone: Aliens of Gold."
LangString T3 ${LANG_ENGLISH} "VSWAP.BS6 is not in this folder. Choose the folder of the original game (Steam or GOG) that contains the .BS6 files."
LangString T1 ${LANG_ITALIAN} "Dati del gioco originale"
LangString T2 ${LANG_ITALIAN} "Scegli la cartella che contiene i file .BS6 di Blake Stone: Aliens of Gold."
LangString T3 ${LANG_ITALIAN} "VSWAP.BS6 non e' in questa cartella. Scegli la cartella del gioco originale (Steam o GOG) che contiene i file .BS6."
Var Data
Var Field
Var Browse

!macro TRY PATH
	${If} $Data == ""
	${AndIf} ${FileExists} "${PATH}\VSWAP.BS6"
		StrCpy $Data "${PATH}"
	${EndIf}
!macroend

Function .onInit
	ReadRegStr $Data HKCU "Software\BlakeStoneSpyMod" "DataDir"
	!define SUB "steamapps\common\Blake Stone Aliens of Gold\Blake Stone - Aliens of Gold"
	!define SUB2 "steamapps\common\Blake Stone Aliens of Gold"
	ReadRegStr $0 HKCU "Software\Valve\Steam" "SteamPath"
	${If} $0 != ""
		!insertmacro TRY "$0\${SUB}"
		!insertmacro TRY "$0\${SUB2}"
	${EndIf}
	!insertmacro TRY "$PROGRAMFILES32\Steam\${SUB}"
	!insertmacro TRY "D:\SteamLibrary\${SUB}"
	!insertmacro TRY "E:\SteamLibrary\${SUB}"
	; Steam registry entry (also libraries on other disks)
	SetRegView 64
	ReadRegStr $0 HKLM "SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Steam App 358190" "InstallLocation"
	SetRegView 32
	${If} $0 != ""
		!insertmacro TRY "$0\Blake Stone - Aliens of Gold"
		!insertmacro TRY "$0"
	${EndIf}
	; GOG: product 1207658728
	ReadRegStr $0 HKLM "SOFTWARE\GOG.com\Games\1207658728" "path"
	${If} $0 != ""
		!insertmacro TRY "$0"
	${EndIf}
	!insertmacro TRY "C:\GOG Games\Blake Stone - Aliens of Gold"
	!insertmacro TRY "$PROGRAMFILES32\GOG Galaxy\Games\Blake Stone - Aliens of Gold"
FunctionEnd

Function DataPage
	!insertmacro MUI_HEADER_TEXT "$(T1)" "$(T2)"
	nsDialogs::Create 1018
	Pop $0
	${NSD_CreateLabel} 0 0 100% 24u "$(T2)"
	Pop $0
	${NSD_CreateDirRequest} 0 32u 80% 13u "$Data"
	Pop $Field
	${NSD_CreateBrowseButton} 82% 32u 18% 13u "..."
	Pop $Browse
	${NSD_OnClick} $Browse DataBrowse
	nsDialogs::Show
FunctionEnd

Function DataBrowse
	nsDialogs::SelectFolderDialog "$(T2)" "$Data"
	Pop $0
	${If} $0 != error
		${NSD_SetText} $Field "$0"
	${EndIf}
FunctionEnd

Function DataLeave
	${NSD_GetText} $Field $Data
	${IfNot} ${FileExists} "$Data\VSWAP.BS6"
		MessageBox MB_ICONEXCLAMATION "$(T3)"
		Abort
	${EndIf}
FunctionEnd

Function Launch
	SetOutPath "$INSTDIR"
	Exec '"$INSTDIR\bstone-mod.exe" --data_dir "$Data"'
FunctionEnd

Section
	SetOutPath "$INSTDIR"
	File /r "${SRC}/*"
	WriteUninstaller "$INSTDIR\uninstall.exe"
	WriteRegStr HKCU "Software\BlakeStoneSpyMod" "InstallDir" "$INSTDIR"
	WriteRegStr HKCU "Software\BlakeStoneSpyMod" "DataDir" "$Data"
	CreateShortcut "$SMPROGRAMS\${NAME}.lnk" "$INSTDIR\bstone-mod.exe" '--data_dir "$Data"' "$INSTDIR\icon.ico"
	CreateShortcut "$DESKTOP\${NAME}.lnk" "$INSTDIR\bstone-mod.exe" '--data_dir "$Data"' "$INSTDIR\icon.ico"
	WriteRegStr HKCU "${KEY}" "DisplayName" "${NAME}"
	WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\icon.ico"
	WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\uninstall.exe"'
	WriteRegDWORD HKCU "${KEY}" "NoModify" 1
	WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
SectionEnd

Section "Uninstall"
	RMDir /r "$INSTDIR\bstone_mod"
	RMDir /r "$INSTDIR\licenses"
	Delete "$INSTDIR\bstone-mod.exe"
	Delete "$INSTDIR\icon.ico"
	Delete "$INSTDIR\README.txt"
	Delete "$INSTDIR\uninstall.exe"
	RMDir "$INSTDIR"
	Delete "$SMPROGRAMS\${NAME}.lnk"
	Delete "$DESKTOP\${NAME}.lnk"
	DeleteRegKey HKCU "${KEY}"
	DeleteRegKey HKCU "Software\BlakeStoneSpyMod"
SectionEnd
