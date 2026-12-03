@echo off
chcp 65001 >nul
title Cai Dat Tu Dong 1-Click - Skill Ngu Van GDPT 2018

echo.
echo ====================================================================
echo    HE THONG CAI DAT TU DONG 1-CLICK - SKILL NGU VAN GDPT 2018
echo              Tac gia: Thay Nguyen Van Thien - THCS Ung Hoe
echo ====================================================================
echo.

set "PYTHON_EXE="
py -c "import sys" >nul 2>nul && set "PYTHON_EXE=py"
if "%PYTHON_EXE%"=="" python -c "import sys" >nul 2>nul && set "PYTHON_EXE=python"
if "%PYTHON_EXE%"=="" (
    for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" set "PYTHON_EXE=%%D\python.exe"
)
if "%PYTHON_EXE%"=="" (
    for /d %%D in ("C:\Program Files\Python3*") do if exist "%%D\python.exe" set "PYTHON_EXE=%%D\python.exe"
)

if "%PYTHON_EXE%"=="" (
    echo [!] May tinh chua co Python. Dang tu dong tai Python ve cai dat...
    set "PY_URL=https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe"
    set "PY_INSTALLER=%TEMP%\python-installer.exe"
    powershell -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; (New-Object Net.WebClient).DownloadFile('%PY_URL%', '%PY_INSTALLER%')"
    if exist "%PY_INSTALLER%" (
        echo [*] Dang cai dat Python che do am tham...
        start /wait "" "%PY_INSTALLER%" /quiet InstallAllUsers=0 PrependPath=1 Include_test=0
        del /f /q "%PY_INSTALLER%" >nul 2>nul
    )
    set "PYTHON_EXE=python"
)

echo [OK] Python da san sang!
echo [*] Dang cai dat thu vien can thiet (python-docx, pymupdf)...
%PYTHON_EXE% -m pip install --upgrade pip --quiet
%PYTHON_EXE% -m pip install -r "%~dp0requirements.txt" --quiet

echo.
echo ====================================================================
echo   [CHUC MUNG] CAI DAT MOI TRUONG THANH CONG!
echo   Thay/Co nhap dup tiep vao "NAP_VAO_ANTIGRAVITY.bat" de su dung!
echo ====================================================================
echo.
pause
