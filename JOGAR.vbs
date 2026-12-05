Option Explicit
Dim fso, shell, folder, exePath, distExe, batPath
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
folder = fso.GetParentFolderName(WScript.ScriptFullName)
exePath = folder & "\SupercopaPixel.exe"
distExe = folder & "\dist\SupercopaPixel\SupercopaPixel.exe"
batPath = folder & "\JOGAR.bat"
If fso.FileExists(exePath) Then
  shell.Run """" & exePath & """", 0, False
ElseIf fso.FileExists(distExe) Then
  shell.Run """" & distExe & """", 0, False
Else
  shell.CurrentDirectory = folder
  shell.Run "cmd.exe /c """ & batPath & """", 0, False
End If
