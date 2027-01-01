@echo off
rem Reads the CCES install and writes only to the "out" folder beside this file.
setlocal
set "CCES=C:\analog\cces\3.1.0"
if not "%~1"=="" set "CCES=%~1"
cd /d "%~dp0"
if not exist out mkdir out
if not exist "%CCES%\cc21k.exe" (echo cc21k.exe not found in "%CCES%" & exit /b 1)
"%CCES%\cc21k.exe" -version > out\version.txt 2>&1
"%CCES%\elfdump.exe" -help > out\elfdump-help.txt 2>&1
dir /b "%CCES%\*.exe" > out\tools.txt
dir /b "%CCES%\SHARC\ldf" > out\ldf.txt 2>&1
for %%P in (ADSP-21573 ADSP-21583 ADSP-21584 ADSP-21569) do for %%E in (gain tremolo echo) do (
  "%CCES%\cc21k.exe" -proc %%P -char-size-8 -O -I include -c %%E.c -o out\%%E-%%P.doj > out\%%E-%%P.txt 2>&1
  if errorlevel 1 (echo FAIL %%E %%P) else (echo ok   %%E %%P)
)
echo Results are in "%~dp0out"
