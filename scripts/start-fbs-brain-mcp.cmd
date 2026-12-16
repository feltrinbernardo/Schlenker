@echo off
setlocal
set "PYTHON_EXE="
if defined FBS_BRAIN_MCP_PYTHON_EXE (
  set "PYTHON_EXE=%FBS_BRAIN_MCP_PYTHON_EXE%"
  if not exist "%FBS_BRAIN_MCP_PYTHON_EXE%" (
    echo Configured Codex bundled Python runtime was not found. 1>&2
    exit /b 1
  )
)
for /f "delims=" %%D in ('dir /b /ad /o-n "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime*" 2^>nul') do (
  if not defined PYTHON_EXE if exist "C:\Program Files\WindowsApps\%%D\dependencies\python\python.exe" set "PYTHON_EXE=C:\Program Files\WindowsApps\%%D\dependencies\python\python.exe"
)
if not defined PYTHON_EXE (
  echo Codex bundled Python runtime was not found. 1>&2
  exit /b 1
)
"%PYTHON_EXE%" "C:\www\Schlenker\services\fbs-brain-mcp\server.py"
exit /b %errorlevel%
