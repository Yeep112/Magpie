@echo off
REM ============================================================
REM  Magpie desktop app (Windows). Double-click to open.
REM  First run: installs the download engines (yt-dlp, gallery-dl)
REM  and creates a Magpie icon on the Desktop and in the Start menu.
REM  After that you can just use the Desktop icon.
REM ============================================================
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY if exist "%USERPROFILE%\anaconda3\python.exe" set "PY=%USERPROFILE%\anaconda3\python.exe"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY goto nopython

%PY% "%~dp0run.py" launch
if errorlevel 1 pause
exit /b

:nopython
echo  [ERROR] Python not found. Install Python (python.org) or Anaconda first.
pause
exit /b 1
