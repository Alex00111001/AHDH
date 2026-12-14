@echo off
py -3.12 "%~dp0launch_ahdh.py" %*
exit /b %errorlevel%
