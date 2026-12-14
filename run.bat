@echo off
cd /d "%~dp0"
echo Compiling C++ backend...
g++ -std=c++11 main.cpp -o nexus.exe -static
if errorlevel 1 (
    echo Compilation failed. Check that g++ is installed.
    pause
    exit /b 1
)
echo Starting GUI...
python gui.py
if errorlevel 1 pause
