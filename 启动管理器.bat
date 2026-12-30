@echo off
title 模型统一管理器 本地启动器
cd /d "%~dp0"
where python >nul 2>&1 || (echo [错误] 未找到 Python 3，请先安装并加入 PATH & pause & exit /b 1)
echo 正在启动本地服务，浏览器将自动打开模型统一管理器...
echo 关闭本窗口即停止服务。
python "%~dp0local_server.py"
echo 服务已停止。
pause >nul
