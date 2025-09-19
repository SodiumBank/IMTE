# Troubleshooting

### ModuleNotFoundError: No module named 'tabs.imte_usage'
- Ensure you run from the project **root** (where `app.py` lives).
- Ensure `tabs/` exists and contains `__init__.py` and your tab modules.

### Missing end time in search results
- Search uses **effective rows**; if you looked at raw CSV, you might only see base entries.

### Row colors not showing
- Ensure the treeview tags `need` and `ok` are configured. v9.4.9 sets red/green backgrounds.

### Actual duration stays blank
- It only appears after you set an **End Time** (Edit) or at approval fallback; the app writes a `set_duration_actual` correction row.
