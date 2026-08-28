@echo off
echo Starting NHAA Mental Health Monitor...
echo.

echo [1/2] Starting Django backend on http://localhost:8000
start "Django Backend" cmd /k "cd /d %~dp0backend && python manage.py runserver"

timeout /t 3 /nobreak >nul

echo [2/2] Starting React frontend on http://localhost:3000
start "React Frontend" cmd /k "cd /d %~dp0frontend && npm start"

echo.
echo Both servers are starting...
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:3000
echo Admin:    http://localhost:8000/admin  (admin / admin123)
echo.
pause
