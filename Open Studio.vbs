Option Explicit
Dim shell, fs, folder, command
Set shell = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
folder = fs.GetParentFolderName(WScript.ScriptFullName)
command = "pythonw.exe " & Chr(34) & folder & "\scripts\launch_studio.py" & Chr(34)
On Error Resume Next
shell.Run command, 0, False
If Err.Number <> 0 Then
  MsgBox "Python could not start. Install Python 3.10 or later, or open the README for the command-line option.", 48, "Macsara Studio"
End If
