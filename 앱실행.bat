@echo off
setlocal
cd /d "%~dp0"
set "APP_PY="
for %%P in ("%~dp0.venv\Scripts\python.exe" "%CONDA_PREFIX%\python.exe" "C:\Anaconda3\envs\agent\python.exe" "%USERPROFILE%\miniconda3\envs\agent\python.exe") do if not defined APP_PY if exist "%%~P" call :check "%%~P"
for /f "delims=" %%P in ('where python.exe 2^>nul') do if not defined APP_PY call :check "%%P"
if not defined APP_PY (
 echo Python with Streamlit was not found. Activate the agent environment and try again.
 pause
 exit /b 1
)
"%APP_PY%" "%~dp0launcher.py" %*
if errorlevel 1 (
 pause
 exit /b 1
)
exit /b 0
:check
"%~1" -c "import streamlit" >nul 2>&1
if not errorlevel 1 set "APP_PY=%~1"
exit /b 0
