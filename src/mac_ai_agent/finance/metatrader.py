from pathlib import Path

try:
    import pandas as pd
except Exception as exc:
    pd = None
    PANDAS_IMPORT_ERROR = exc
else:
    PANDAS_IMPORT_ERROR = None


class MetaTraderAnalyzer:
    def analyze_export(self, csv_path: Path) -> str:
        if not csv_path.exists():
            raise FileNotFoundError(f"MetaTrader export not found: {csv_path}")
        if pd is None:
            return f"MetaTrader analysis is unavailable because pandas could not load: {PANDAS_IMPORT_ERROR}"

        frame = pd.read_csv(csv_path)
        row_count = len(frame)
        columns = ", ".join(frame.columns.astype(str))

        return f"Loaded MetaTrader export with {row_count} rows. Columns: {columns}"
