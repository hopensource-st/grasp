# Genera dist\Grasp.exe: un único archivo con Python y Grasp dentro.
# Uso:  .\build_exe.ps1
.venv\Scripts\pyinstaller --onefile --windowed --name Grasp --noconfirm `
  --paths src `
  --icon assets/grasp.ico `
  --add-data "src/grasp/views/static;grasp/views/static" `
  --collect-submodules uvicorn `
  src/grasp/__main__.py
