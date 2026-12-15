@echo off
title KendeSafe
cd /d "%~dp0"

set PY=python
where python >nul 2>nul || set PY=py
%PY% --version >nul 2>nul
if errorlevel 1 (
  echo.
  echo [ERREUR] Python n'est pas installe ou pas dans le PATH.
  echo Installez Python depuis python.org en cochant "Add Python to PATH".
  pause
  exit /b
)

echo.
echo === 1/3 Installation des modules Python ===
%PY% -m pip install -r requirements.txt
if errorlevel 1 (
  echo [ERREUR] pip n'a pas pu installer les modules. Verifiez la connexion Internet.
  pause
  exit /b
)

if not exist ".base_creee" (
  echo.
  echo === 2/3 Creation de la base MySQL "kendesafe" ===
  %PY% init_db.py
  if errorlevel 1 (
    echo [ERREUR] Impossible de creer la base. MySQL est-il demarre dans XAMPP ?
    echo Si MySQL a un mot de passe, mettez-le dans config.py, ligne DB_PASSWORD.
    pause
    exit /b
  )
  echo ok> .base_creee
) else (
  echo.
  echo === 2/3 Base deja creee : on la garde ===
)

echo.
echo === 3/3 Lancement de KendeSafe sur http://localhost:5000 ===
echo Laissez cette fenetre ouverte. Fermez-la pour arreter l'application.
start "" cmd /c "timeout /t 6 /nobreak >nul && start http://localhost:5000"
%PY% app.py
pause
