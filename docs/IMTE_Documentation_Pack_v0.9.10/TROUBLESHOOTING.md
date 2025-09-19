# Troubleshooting

## ODBC error HY024 / "Text Driver 'unknown' is not a valid path"
- The **ODBC Text Driver** was picked instead of the **Access** driver.
- Fix: ensure **Microsoft Access Driver (*.mdb, *.accdb)** is installed and visible via:
  ```bat
  python -c "import pyodbc; print(pyodbc.drivers())"
  ```

## "pyodbc not installed"
- Install in the build environment:
  ```bat
  python -m pip install pyodbc
  ```
- Ensure `hiddenimports=['pyodbc']` in your `.spec` and rebuild.

## .gpg import shows success but preview unchanged
- Confirm that `Calibration_Master.csv` near the EXE changed (timestamp & row count).
- If row count is 0, export via CSV from GAGEpack and use that path.
- Check that your CSV headers include synonyms such as **Last Cal**/**Cal Date** and **Next Due**/**Cal Due**.
