@echo off
rem Opens the station scene. Needs Godot 4.8 in %USERPROFILE%\tools\godot-4.8
set "GODOT=%USERPROFILE%\tools\godot-4.8\Godot_v4.8-stable_win64.exe"
if not exist "%~dp0.godot\imported" "%GODOT%" --headless --path "%~dp0." --import
"%GODOT%" --path "%~dp0." %*
