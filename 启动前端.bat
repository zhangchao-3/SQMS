@echo off
chcp 65001 > nul
echo ================================================
echo   SQMS 前端服务启动中...
echo   所在目录: %~dp0
echo   地址: http://localhost:5173
echo ================================================
echo.

cd /d "%~dp0sqms_web"
"%~dp0sqms_web\node_modules\.bin\vite.cmd" --host 0.0.0.0 --port 5173

pause
