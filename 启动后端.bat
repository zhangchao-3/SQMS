@echo off
chcp 65001 > nul
echo ================================================
echo   SQMS 后端服务启动中...
echo   地址: http://127.0.0.1:8000
echo   API文档: http://127.0.0.1:8000/docs
echo ================================================
echo.

cd /d D:\SQMS\sqms_backend
"C:\Users\admin\.workbuddy\binaries\python\envs\sqms_backend\Scripts\python.exe" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

pause
