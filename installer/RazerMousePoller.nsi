; -*- coding: utf-8 -*-
Unicode true
!include "..\build\installer\metadata.nsh"
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"
!include "Sections.nsh"
!include "FileFunc.nsh"

Name "${APP_NAME}"
OutFile "${OUTPUT}"
InstallDir "$PROGRAMFILES64\LordVaderCW\Utilities\Mouse\Razer\Deathadder"
InstallDirRegKey HKLM "Software\RazerMousePoller" "InstallLocation"
RequestExecutionLevel admin
ManifestDPIAware true
SetCompressor /SOLID lzma
SetCompressorDictSize 16
ShowInstDetails show
ShowUninstDetails show
BrandingText "${APP_NAME} ${APP_VERSION} | ${APP_PUBLISHER}"
!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\RazerMousePoller"

VIProductVersion "${WIN_VERSION}"
VIAddVersionKey /LANG=1033 "ProductName" "${APP_NAME}"
VIAddVersionKey /LANG=1033 "ProductVersion" "${APP_VERSION}"
VIAddVersionKey /LANG=1033 "FileVersion" "${WIN_VERSION}"
VIAddVersionKey /LANG=1033 "FileDescription" "${APP_NAME} Setup"
VIAddVersionKey /LANG=1033 "CompanyName" "${APP_PUBLISHER}"
VIAddVersionKey /LANG=1033 "LegalCopyright" "${APP_COPYRIGHT}"
VIAddVersionKey /LANG=1033 "LegalTrademarks" "${BRANDING_NOTICE}"

!define MUI_ICON "${ROOT}\assets\mouse.ico"
!define MUI_UNICON "${ROOT}\assets\mouse.ico"
!define MUI_BGCOLOR "101010"
!define MUI_TEXTCOLOR "44D62C"
!define MUI_INSTFILESPAGE_COLORS "44D62C 101010"
!define MUI_ABORTWARNING
!define MUI_LICENSEPAGE_CHECKBOX
!define MUI_LICENSEPAGE_CHECKBOX_TEXT "I accept the GNU GPL v3 terms"
!define MUI_LICENSEPAGE_TEXT_TOP "Application code: GNU GPL v3. Razer branding: copyright Razer, Inc.; excluded from the GPL. See the notices below."
!insertmacro MUI_PAGE_LICENSE "${ROOT}\build\installer\license-display.txt"
!insertmacro MUI_PAGE_COMPONENTS
!define MUI_DIRECTORYPAGE_TEXT_TOP "Install offline polling-rate controls for your DeathAdder Essential. All application files are kept in the folder below. Setup adds a Start menu shortcut for all users; Windows Startup is optional."
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
; Launch from Start rather than inheriting the installer's administrator token.
!define MUI_FINISHPAGE_TEXT "${APP_NAME} has been installed.$\r$\n$\r$\nOpen it from the Start menu to use the tray controls. If you selected Start with Windows, it will also launch at sign-in. The utility itself does not need administrator privileges."
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function un.onInit
    SetRegView 64
    SetShellVarContext all
FunctionEnd

; An exclusive file handle detects an installed copy that is still running.
; Silent mode fails with code 2; interactive mode lets the user exit and retry.
!macro EnsureClosed PREFIX
Function ${PREFIX}EnsureClosed
retry:
    IfFileExists "$INSTDIR\RazerMousePoller.exe" 0 done
    System::Call 'kernel32::CreateFileW(w "$INSTDIR\RazerMousePoller.exe", i 0xC0000000, i 0, p 0, i 3, i 0, p 0) p.r0'
    ${If} $0 == -1
        MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "Exit ${APP_NAME} using its tray menu, then click Retry. If it is already closed, check that the installation folder is writable." /SD IDCANCEL IDRETRY retry
        SetErrorLevel 2
        Quit
    ${EndIf}
    System::Call 'kernel32::CloseHandle(p r0)'
done:
FunctionEnd
!macroend
!insertmacro EnsureClosed ""
!insertmacro EnsureClosed "un."

Section "${APP_NAME} (required)" SEC_APP
    SectionIn RO
    Call EnsureClosed
    SetOverwrite on
    !include "..\build\installer\install-files.nsh"
    SetOutPath "$INSTDIR"
    WriteUninstaller "$INSTDIR\Uninstall.exe"
    CreateDirectory "$SMPROGRAMS\${APP_NAME}"
    CreateShortcut "$SMPROGRAMS\${APP_NAME}\${APP_NAME}.lnk" "$INSTDIR\RazerMousePoller.exe"
    CreateShortcut "$SMPROGRAMS\${APP_NAME}\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
    ; Apply an unchecked Startup choice during upgrades as well as fresh installs.
    Delete "$SMSTARTUP\${APP_NAME}.lnk"
    WriteRegStr HKLM "Software\RazerMousePoller" "InstallLocation" "$INSTDIR"
    WriteRegStr HKLM "${UNINSTALL_KEY}" "DisplayName" "${APP_NAME}"
    WriteRegStr HKLM "${UNINSTALL_KEY}" "DisplayVersion" "${APP_VERSION}"
    WriteRegStr HKLM "${UNINSTALL_KEY}" "Publisher" "${APP_PUBLISHER}"
    WriteRegStr HKLM "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\RazerMousePoller.exe,0"
    WriteRegStr HKLM "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKLM "${UNINSTALL_KEY}" "URLInfoAbout" "${APP_URL}"
    WriteRegStr HKLM "${UNINSTALL_KEY}" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
    WriteRegStr HKLM "${UNINSTALL_KEY}" "QuietUninstallString" '$\"$INSTDIR\Uninstall.exe$\" /S'
    WriteRegDWORD HKLM "${UNINSTALL_KEY}" "NoModify" 1
    WriteRegDWORD HKLM "${UNINSTALL_KEY}" "NoRepair" 1
    WriteRegDWORD HKLM "${UNINSTALL_KEY}" "EstimatedSize" ${INSTALLED_KB}
SectionEnd

Section /o "Start with Windows" SEC_STARTUP
    CreateShortcut "$SMSTARTUP\${APP_NAME}.lnk" "$INSTDIR\RazerMousePoller.exe"
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
    !insertmacro MUI_DESCRIPTION_TEXT ${SEC_APP} "Install the utility, documentation, GNU GPL v3 license, and Start menu shortcut."
    !insertmacro MUI_DESCRIPTION_TEXT ${SEC_STARTUP} "Launch at Windows sign-in for all users. Optional; unchecked on a fresh installation."
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Function .onInit
    ${IfNot} ${RunningX64}
        MessageBox MB_OK|MB_ICONSTOP "This application requires 64-bit Windows." /SD IDOK
        SetErrorLevel 2
        Quit
    ${EndIf}
    SetRegView 64
    SetShellVarContext all
    ReadRegStr $0 HKLM "Software\RazerMousePoller" "InstallLocation"
    ${If} $0 != ""
        StrCpy $INSTDIR $0
    ${EndIf}
    ; Preserve the existing choice on reinstall; fresh installs default to off.
    IfFileExists "$SMSTARTUP\${APP_NAME}.lnk" 0 +2
        SectionSetFlags ${SEC_STARTUP} ${SF_SELECTED}
    ; An explicit option for unattended installs and the integration check.
    ${GetParameters} $1
    ClearErrors
    ${GetOptions} $1 "/STARTUP=" $2
    ${IfNot} ${Errors}
        ${If} $2 == "1"
            SectionSetFlags ${SEC_STARTUP} ${SF_SELECTED}
        ${ElseIf} $2 == "0"
            SectionSetFlags ${SEC_STARTUP} 0
        ${Else}
            MessageBox MB_OK|MB_ICONSTOP "Use /STARTUP=1 or /STARTUP=0." /SD IDOK
            SetErrorLevel 2
            Quit
        ${EndIf}
    ${EndIf}
FunctionEnd

Section "Uninstall"
    Call un.EnsureClosed
    ; Delete only shipped files. Preserve anything the user added to this folder.
    !include "..\build\installer\uninstall-files.nsh"
    Delete "$SMPROGRAMS\${APP_NAME}\${APP_NAME}.lnk"
    Delete "$SMPROGRAMS\${APP_NAME}\Uninstall.lnk"
    Delete "$SMSTARTUP\${APP_NAME}.lnk"
    RMDir "$SMPROGRAMS\${APP_NAME}"
    DeleteRegKey HKLM "${UNINSTALL_KEY}"
    DeleteRegKey HKLM "Software\RazerMousePoller"
    Delete "$INSTDIR\Uninstall.exe"
    SetOutPath "$TEMP"
    RMDir "$INSTDIR"
SectionEnd
