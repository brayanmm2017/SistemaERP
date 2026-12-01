@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo === 1/4 Criando ambiente virtual e instalando dependencias ===
if not exist .venv python -m venv .venv || goto erro
call .venv\Scripts\activate.bat
python -m pip install -r requirements-build.txt || goto erro

echo === 2/4 Baixando Bootstrap para uso offline ===
if not exist static\vendor\fonts mkdir static\vendor\fonts
set CDN=https://cdn.jsdelivr.net/npm
powershell -NoProfile -Command ^
 "$ProgressPreference='SilentlyContinue';" ^
 "iwr '%CDN%/bootstrap@5.3.2/dist/css/bootstrap.min.css' -OutFile static\vendor\bootstrap.min.css;" ^
 "iwr '%CDN%/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js' -OutFile static\vendor\bootstrap.bundle.min.js;" ^
 "iwr '%CDN%/bootstrap-icons@1.11.3/font/bootstrap-icons.css' -OutFile static\vendor\bootstrap-icons.css;" ^
 "iwr '%CDN%/bootstrap-icons@1.11.3/font/fonts/bootstrap-icons.woff2' -OutFile static\vendor\fonts\bootstrap-icons.woff2;" ^
 "iwr '%CDN%/bootstrap-icons@1.11.3/font/fonts/bootstrap-icons.woff' -OutFile static\vendor\fonts\bootstrap-icons.woff" || goto erro

echo === 3/4 Gerando o executavel ===
pyinstaller --noconfirm --clean --onefile --name SistEstoque ^
  --add-data "templates;templates" ^
  --add-data "static;static" ^
  --add-data "schema.sql;." ^
  run.py || goto erro

echo === 4/4 Pronto! ===
echo O programa esta em: dist\SistEstoque.exe
pause
exit /b 0

:erro
echo.
echo *** Algo deu errado. Veja a mensagem acima. ***
pause
exit /b 1
