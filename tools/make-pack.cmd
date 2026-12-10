@echo off
rem Build the release zip with the installed Tirgumim launcher. Usage: make-pack.cmd <version>
"%LOCALAPPDATA%\Tirgumim\tirgumim.exe" --make-pack "%~dp0..\pack\pack.config.json" --game-dir "D:\SteamLibrary\steamapps\common\Winx Club - Moonlight Quest" --out "%~dp0..\work\out\winx-club-he-%1.zip"
