@echo off
cd /d "%~dp0"
echo Starting local server at http://localhost:8000  (close this window to stop)
start "" cmd /c "timeout /t 2 >/dev/null & start http://localhost:8000/index.html"
where python >/dev/null 2>/dev/null && (python -m http.server 8000) || (py -m http.server 8000)
pause
