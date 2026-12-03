@echo off
chcp 65001 >nul
title NAP SKILL NGU VAN GDPT 2018 VAO ANTIGRAVITY

echo.
echo ====================================================================
echo   TU DONG NAP SKILL NGU VAN GDPT 2018 (v4.1) VAO GOOGLE ANTIGRAVITY
echo              Tac gia: Thay Nguyen Van Thien - THCS Ung Hoe
echo ====================================================================
echo.

set "TARGET_DIR=%USERPROFILE%\.gemini\config\skills\ngu-van-gdpt2018"
set "BACKUP_JSON=%TEMP%\nguvan_formulas_backup.json"

if exist "%TARGET_DIR%\cong_thuc_rieng\formulas.json" (
    copy /Y "%TARGET_DIR%\cong_thuc_rieng\formulas.json" "%BACKUP_JSON%" >nul 2>&1
)

echo [*] Dang tao thu muc skill tren may tinh...
if not exist "%TARGET_DIR%" mkdir "%TARGET_DIR%"

echo [*] Dang sao chep toan bo file skill vao Antigravity (bao toan cong thuc rieng cua giao vien)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$src = (Get-Item -LiteralPath '%~dp0').FullName; $dst = '%TARGET_DIR%'; if (!(Test-Path $dst)) { New-Item -ItemType Directory -Path $dst -Force | Out-Null }; Get-ChildItem -LiteralPath $src | Where-Object { $_.Name -notin @('__pycache__', '.git') } | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $dst -Recurse -Force }"

if exist "%BACKUP_JSON%" (
    python -c "import json, os; bk = r'%BACKUP_JSON%'; cur = r'%TARGET_DIR%\cong_thuc_rieng\formulas.json'; b_data = json.load(open(bk, encoding='utf-8')); c_data = json.load(open(cur, encoding='utf-8')); c_ids = {x['id'] for x in c_data.get('formulas', [])}; extras = [x for x in b_data.get('formulas', []) if x.get('source') == 'teacher' and x.get('id') not in c_ids]; c_data['formulas'].extend(extras); json.dump(c_data, open(cur, 'w', encoding='utf-8'), ensure_ascii=False, indent=2); os.remove(bk)" >nul 2>&1
)

echo.
echo ====================================================================
echo   [HOAN TAT] DA NAP SKILL NGU VAN GDPT 2018 VAO ANTIGRAVITY!
echo.
echo   Thay/Co chi can mo Antigravity va nhan:
echo   "Toi muon tao de Ngu van 9..." la dung duoc ngay!
echo ====================================================================
echo.
pause
