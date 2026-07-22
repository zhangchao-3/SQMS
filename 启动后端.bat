@echo off
chcp 65001 > nul
echo ================================================
echo   SQMS 后端服务启动中...
echo   所在目录: %~dp0
echo   地址: http://127.0.0.1:8000
echo   API文档: http://127.0.0.1:8000/docs
echo ================================================
echo.

cd /d "%~dp0sqms_backend"
"%~dp0sqms_backend\.venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

pause
