# Configuration

These are imported by the app at runtime:

```python
from config import SHARE_ROOT, LOCAL_ROOT
```

- **SHARE_ROOT**: network root for logs (YYYY\MM\ files). *Note:* In v0.9.10 the **Calibration_Master.csv** still lives next to the EXE; will move to `SHARE_ROOT` in v0.9.11.
- **LOCAL_ROOT**: local mirror for offline logging.

Update `config.py` accordingly.
