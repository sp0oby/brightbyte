@echo off
REM Double-click this to run Brightbyte. Optional: run.bat coloring  /  run.bat picture
powershell -ExecutionPolicy Bypass -File "%~dp0run.ps1" %*
pause
