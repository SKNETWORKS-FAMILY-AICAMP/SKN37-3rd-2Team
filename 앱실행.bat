@echo off
setlocal
cd /d "%~dp0"
set "APP_PY=%~dp0.venv\Scripts\python.exe"
if not exist "%APP_PY%" (
    if exist "%CONDA_PREFIX%\python.exe" (
        "%CONDA_PREFIX%\python.exe" -m venv "%~dp0.venv"
    ) else (
        where py >nul 2>&1
        if errorlevel 1 (
            python -m venv "%~dp0.venv"
        ) else (
            py -3 -m venv "%~dp0.venv"
        )
    )
    if errorlevel 1 goto setup_failed
)
"%APP_PY%" -c "from importlib.metadata import version; import streamlit, langchain_qdrant, langchain_chroma, langchain_openai, langgraph, dotenv, socksio; assert hasattr(streamlit, 'bottom') and version('qdrant-client') == '1.20.0'" >nul 2>&1
if errorlevel 1 (
    echo Installing chatbot dependencies...
    "%APP_PY%" -m pip install -r requirements.txt
    if errorlevel 1 goto setup_failed
    "%APP_PY%" -m pip install --no-deps -r requirements-extra.txt
    if errorlevel 1 goto setup_failed
)
"%APP_PY%" "%~dp0launcher.py" %*
if errorlevel 1 goto setup_failed
exit /b 0

:setup_failed
echo Setup or startup failed. Check the error above and make sure Python 3.11+ is installed.
if /i not "%~1"=="--check" pause
exit /b 1
