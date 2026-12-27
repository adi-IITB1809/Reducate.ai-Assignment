@echo off
cd /d "%~dp0"
where python >nul 2>nul || (echo Python is missing. Install it from https://www.python.org/downloads/ and tick "Add to PATH". & pause & exit /b 1)
set "PATH=%PATH%;%LOCALAPPDATA%\Programs\Ollama"
where ollama >nul 2>nul || (echo Ollama is missing. Install it from https://ollama.com/download then run this file again. & pause & exit /b 1)
echo Getting the AI model. The first time this downloads about 2.5 GB.
ollama pull phi4-mini || (echo Could not get the model. Open the Ollama app, check your internet, and try again. & pause & exit /b 1)
python app.py
pause
