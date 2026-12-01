@echo off
cd /d "%~dp0"
py interfaz_gps.py
if errorlevel 1 (
 echo.
 echo Si faltan librerias, abre PowerShell en esta carpeta y ejecuta:
 echo py -m pip install -r requirements.txt
 pause
)
