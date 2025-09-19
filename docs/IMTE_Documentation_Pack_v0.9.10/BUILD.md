# Build & Packaging (Windows)

## Requirements
- Python 3.11+ (currently running on 3.13 as of v0.9.10)
- PyInstaller
- `pyodbc` (bundled into the EXE by the .spec file)
- **Microsoft Access Database Engine 2016 Redistributable** (bitness must match your Python/EXE) for `.gpg/.mdb/.accdb` imports

## Steps
1. Ensure you have Python on PATH:
   ```bat
   where python
   python -c "import platform; print(platform.architecture()[0])"   :: prints 64bit or 32bit
   ```

2. Install dependencies:
   ```bat
   python -m pip install --upgrade pip
   python -m pip install pyodbc pyinstaller
   ```

3. Ensure your `.spec` has `hiddenimports=['pyodbc']` in the first `Analysis(...)`. If not, add it.

4. Build:
   ```bat
   python -m PyInstaller IMTE-Logger.spec --clean
   ```

5. Launch:
   ```bat
   dist\IMTE-Logger.exe
   ```

### Driver Check
```bat
python -c "import pyodbc; print(pyodbc.drivers())"
```
Look for **Microsoft Access Driver (*.mdb, *.accdb)**. If missing, install the Access Database Engine **matching your bitness**.
