@echo off
cd /d "%~dp0"
py -m pip install pyinstaller customtkinter pynput pystray pillow
if errorlevel 1 goto fail
py -m PyInstaller --noconfirm --clean --onedir --windowed --name KeyPulse --icon KeyPulse.ico --add-data "KeyPulse.ico;." --collect-all customtkinter --hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32 --hidden-import pystray._win32 KeyPulse.py
if errorlevel 1 goto fail
 echo Build OK
pause
exit /b 0
:fail
echo Build failed
pause
exit /b 1
