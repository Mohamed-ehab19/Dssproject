"""Read suppliers, criteria and numbers from an Excel/CSV file, and build the template file.

Layout: first column = supplier names, one column per criterion.
Optional rows "Type" (Benefit / Cost) and "Unit" sit under the header."""
from io import BytesIO

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

MIN_ITEMS, MAX_ITEMS = 2, 10
RESERVED = {"", "Supplier", "Alternative", "Score", "Weight", "Sum", "_index"}


def _text(v):
    return "" if pd.isna(v) else str(v).strip()


def read_file(file, filename):
    """Return dict(names, criteria, units, benefit, data, assumed); raise ValueError with a clear message."""
    try:
        if filename.lower().endswith(".csv"):
            raw = pd.read_csv(file, header=None, dtype=object, encoding="utf-8-sig")
        else:
            raw = pd.read_excel(file, header=None, dtype=object)  # first sheet
    except Exception as exc:
        raise ValueError(f"The file could not be opened: {exc}") from exc
    raw = raw.dropna(how="all").dropna(axis=1, how="all")
    if raw.shape[0] < 2 or raw.shape[1] < 2:
        raise ValueError("The first sheet needs a header row, supplier names in the first column "
                         "and one column for each criterion.")

    criteria = [_text(v) for v in raw.iloc[0, 1:]]
    if len(set(criteria)) != len(criteria) or RESERVED.intersection(criteria):
        raise ValueError("Every criterion column needs a different, non-empty name.")

    kinds, units, rows = None, [""] * len(criteria), []
    for _, row in raw.iloc[1:].iterrows():
        label = _text(row.iloc[0])
        if label.lower() == "type":
            kinds = [_text(v).lower() for v in row.iloc[1:]]
        elif label.lower() == "unit":
            units = [_text(v) for v in row.iloc[1:]]
        else:
            rows.append((label, list(row.iloc[1:])))

    if kinds is not None:
        bad = [c for c, k in zip(criteria, kinds) if k not in ("benefit", "cost")]
        if bad:
            raise ValueError(f"In the Type row, write Benefit or Cost for: {', '.join(bad)}")
    names = [r[0] for r in rows]
    if len(set(names)) != len(names) or "" in names:
        raise ValueError("Every supplier needs a different, non-empty name.")
    for what, count in (("suppliers", len(names)), ("criteria", len(criteria))):
        if not MIN_ITEMS <= count <= MAX_ITEMS:
            raise ValueError(f"The file has {count} {what}; it must have {MIN_ITEMS} to {MAX_ITEMS}.")

    data = np.empty((len(names), len(criteria)))
    for i, (name, values) in enumerate(rows):
        for j, v in enumerate(values):
            number = pd.to_numeric(v, errors="coerce")
            if pd.isna(number) or not np.isfinite(number) or number <= 0:
                raise ValueError(f"{name} / {criteria[j]}: a number greater than zero is required "
                                 f"(found: {_text(v) or 'empty'}).")
            data[i, j] = number

    return dict(names=names, criteria=criteria, units=units,
                benefit=[True] * len(criteria) if kinds is None else [k == "benefit" for k in kinds],
                data=data, assumed=kinds is None)


def template(names, criteria, units, benefit, data):
    """Excel template (bytes) filled with the data given."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Data"
    ws.append(["Supplier"] + list(criteria))
    ws.append(["Type"] + ["Benefit" if b else "Cost" for b in benefit])
    ws.append(["Unit"] + list(units))
    for name, row in zip(names, data):
        ws.append([name] + [float(v) if np.isfinite(v) else None for v in row])
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F3A5F")
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row):
        for cell in row:
            cell.alignment = Alignment(horizontal="center")
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 24
    out = BytesIO()
    wb.save(out)
    return out.getvalue()
