@echo off
REM Double-click to open Brightbyte Studio. Keep this window open while you use it; close it to stop.
cd /d "%~dp0"
powershell -ExecutionPolicy Bypass -File "%~dp0run.ps1" studio
pause
