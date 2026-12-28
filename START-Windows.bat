@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================
echo   Growth OS - تشغيل المنصة
echo ============================================
echo.

where py >nul 2>nul
if %errorlevel%==0 (
  set "PY=py -3"
) else (
  set "PY=python"
)

%PY% --version >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python not found. Install Python 3.10+ from python.org
  echo         and tick "Add Python to PATH".
  echo [خطأ] بايثون مش متثبت. نزّله من python.org وعلّم على Add Python to PATH
  pause
  exit /b 1
)

echo [1/2] Installing requirements...
%PY% -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo [ERROR] pip install failed. Check your internet connection.
  echo [خطأ] تثبيت المكتبات فشل. اتأكد من النت وجرب تاني.
  pause
  exit /b 1
)

echo [2/2] Starting server...
%PY% run.py
pause
