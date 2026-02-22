@echo off
setlocal
cd /d %~dp0\..

set PYTHON_BIN=python
where python >nul 2>nul
if errorlevel 1 (
  set PYTHON_BIN=py
)

echo [1/3] Python 확인
%PYTHON_BIN% --version
if errorlevel 1 exit /b 1

echo [2/3] 테스트 실행
%PYTHON_BIN% -m unittest discover -s tests -v
if errorlevel 1 exit /b 1

echo [3/3] 웹 서버 시작

echo 접속 주소: http://127.0.0.1:8000
%PYTHON_BIN% web_app.py
