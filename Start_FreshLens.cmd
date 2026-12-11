@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>nul
    if errorlevel 1 (
        python -m venv .venv
    ) else (
        py -3.12 -m venv .venv
    )
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, multipart, numpy, PIL, cv2, onnxruntime, torch, transformers, sentencepiece, google.protobuf" >nul 2>nul
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)
echo Open FreshLens at http://127.0.0.1:3010/ (Vision Scanner at /#vision or /vision)
echo Keep this window open during use.
".venv\Scripts\python.exe" -B -m uvicorn services.app:app --host 127.0.0.1 --port 3010
if errorlevel 1 goto failed
exit /b 0
:failed
echo FreshLens Vision could not start. Check Python 3.12 and the error above.
pause
exit /b 1
