@echo off
cd /d C:\Users\User\Desktop\family_tasks
start "" "C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe" app.py
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:5000
