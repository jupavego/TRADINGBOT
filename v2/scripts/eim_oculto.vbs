' Lanza un script de PowerShell sin ninguna ventana: ni consola fija ni el parpadeo negro que
' deja `powershell.exe -WindowStyle Hidden` al abrirse. Lo usan el acceso del escritorio, el
' menu del icono de bandeja (`icono_bandeja.ps1`) y las tareas programadas de Windows.
'
' Por que hace falta en las tareas programadas (2026-12-09): con Windows Terminal como consola
' predeterminada (Windows 11), `powershell.exe -WindowStyle Hidden` lanzado por el Programador de
' tareas abre una PESTANA NEGRA de Terminal que no se oculta y hay que cerrar a mano. wscript.exe
' no tiene consola y crea el PowerShell ya oculto (SW_HIDE), asi que no se abre nada.
'
' Uso:  wscript.exe eim_oculto.vbs [/esperar] "<ruta del .ps1>" [argumentos del script...]
'   /esperar  espera a que el script termine y devuelve su codigo de salida (para las tareas
'             programadas: asi el Programador sigue viendo la duracion, el resultado,
'             "no iniciar otra instancia" y el limite de tiempo, como antes).
Option Explicit
Dim sh, args, cmd, i, a, primero, esperar
Set sh = CreateObject("WScript.Shell")
Set args = WScript.Arguments
primero = 0
esperar = False
If args.Count > 0 Then
  If LCase(args(0)) = "/esperar" Then
    esperar = True
    primero = 1
  End If
End If
If args.Count <= primero Then
  WScript.Echo "Falta la ruta del .ps1 que hay que lanzar."
  WScript.Quit 1
End If
cmd = "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & args(primero) & """"
For i = primero + 1 To args.Count - 1
  a = args(i)
  If InStr(a, " ") > 0 And Left(a, 1) <> """" Then a = """" & a & """"
  cmd = cmd & " " & a
Next
' 0 = sin ventana. Sin /esperar no se espera a que termine (menus y accesos directos).
If esperar Then
  WScript.Quit sh.Run(cmd, 0, True)
Else
  sh.Run cmd, 0, False
End If
