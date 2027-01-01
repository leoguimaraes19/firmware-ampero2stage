@echo off
rem Abre o painel do pedal simulado. uso: abrir_emulador.cmd "<firmware .bin>"
cd /d "%~dp0ampero_mod"
if "%~1"=="" (echo Informe o caminho completo do firmware .bin & pause & exit /b 1)
python -I tools\sim\emu_janela_fav.py ..\externos\ampero2-emu "%~1" emulador_saida
if errorlevel 1 pause
