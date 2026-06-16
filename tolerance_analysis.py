"""Core tolerance stack-up analysis utilities.

The module models a one-dimensional signed dimension chain. A positive
coefficient increases the final assembly dimension or clearance, while a
negative coefficient consumes it.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from pathlib import Path
from typing import Iterable, Sequence
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd


REQUIRED_COLUMNS = {
    "part_name",
    "nominal_mm",
    "upper_deviation_mm",
    "lower_deviation_mm",
    "coefficient",
}


@dataclass(frozen=True)
class ToleranceItem:
    """A single component in a signed tolerance stack."""

    part_name: str
    nominal_mm: float
    upper_deviation_mm: float
    lower_deviation_mm: float
    coefficient: float = 1.0
    description: str = ""

    @property
    def min_dimension_mm(self) -> float:
        return self.nominal_mm + self.lower_deviation_mm

    @property
    def max_dimension_mm(self) -> float:
        return self.nominal_mm + self.upper_deviation_mm

    @property
    def tolerance_width_mm(self) -> float:
        return self.max_dimension_mm - self.min_dimension_mm

    @property
    def half_tolerance_mm(self) -> float:
        return self.tolerance_width_mm / 2.0

    @property
    def signed_nominal_mm(self) -> float:
        return self.coefficient * self.nominal_mm

    @property
    def signed_min_contribution_mm(self) -> float:
        values = (
            self.coefficient * self.min_dimension_mm,
            self.coefficient * self.max_dimension_mm,
        )
        return min(values)

    @property
    def signed_max_contribution_mm(self) -> float:
        values = (
            self.coefficient * self.min_dimension_mm,
            self.coefficient * self.max_dimension_mm,
        )
        return max(values)


@dataclass(frozen=True)
class AnalysisResult:
    """Computed tolerance stack-up result."""

    items: tuple[ToleranceItem, ...]
    assembly_nominal_mm: float
    assembly_min_mm: float
    assembly_max_mm: float
    max_clearance_mm: float
    min_clearance_mm: float
    rss_tolerance_mm: float
    rss_min_mm: float
    rss_max_mm: float
    required_min_clearance_mm: float
    interference_risk: bool

    def summary(self) -> dict[str, float | bool]:
        return {
            "assembly_nominal_mm": self.assembly_nominal_mm,
            "assembly_min_mm": self.assembly_min_mm,
            "assembly_max_mm": self.assembly_max_mm,
            "max_clearance_mm": self.max_clearance_mm,
            "min_clearance_mm": self.min_clearance_mm,
            "rss_tolerance_mm": self.rss_tolerance_mm,
            "rss_min_mm": self.rss_min_mm,
            "rss_max_mm": self.rss_max_mm,
            "required_min_clearance_mm": self.required_min_clearance_mm,
            "interference_risk": self.interference_risk,
        }


def load_items_from_csv(path: str | Path) -> list[ToleranceItem]:
    """Load tolerance items from a CSV file."""

    csv_path = Path(path)
    data = pd.read_csv(csv_path)
    missing = REQUIRED_COLUMNS.difference(data.columns)
    if missing:
        missing_text = ", ".join(sorted(missing))
        raise ValueError(f"CSV is missing required columns: {missing_text}")

    items: list[ToleranceItem] = []
    for row in data.fillna("").to_dict(orient="records"):
        items.append(
            ToleranceItem(
                part_name=str(row["part_name"]),
                nominal_mm=float(row["nominal_mm"]),
                upper_deviation_mm=float(row["upper_deviation_mm"]),
                lower_deviation_mm=float(row["lower_deviation_mm"]),
                coefficient=float(row["coefficient"]),
                description=str(row.get("description", "")),
            )
        )
    return items


def analyze_stackup(
    items: Sequence[ToleranceItem] | Iterable[ToleranceItem],
    required_min_clearance_mm: float = 0.0,
) -> AnalysisResult:
    """Run worst-case and RSS tolerance analysis for a signed dimension chain."""

    item_tuple = tuple(items)
    if not item_tuple:
        raise ValueError("At least one tolerance item is required.")

    assembly_nominal = sum(item.signed_nominal_mm for item in item_tuple)
    assembly_min = sum(item.signed_min_contribution_mm for item in item_tuple)
    assembly_max = sum(item.signed_max_contribution_mm for item in item_tuple)

    rss_tolerance = sqrt(
        sum((abs(item.coefficient) * item.half_tolerance_mm) ** 2 for item in item_tuple)
    )
    rss_min = assembly_nominal - rss_tolerance
    rss_max = assembly_nominal + rss_tolerance

    min_clearance = assembly_min
    max_clearance = assembly_max
    interference_risk = min_clearance < required_min_clearance_mm

    return AnalysisResult(
        items=item_tuple,
        assembly_nominal_mm=assembly_nominal,
        assembly_min_mm=assembly_min,
        assembly_max_mm=assembly_max,
        max_clearance_mm=max_clearance,
        min_clearance_mm=min_clearance,
        rss_tolerance_mm=rss_tolerance,
        rss_min_mm=rss_min,
        rss_max_mm=rss_max,
        required_min_clearance_mm=required_min_clearance_mm,
        interference_risk=interference_risk,
    )


def build_component_table(result: AnalysisResult) -> pd.DataFrame:
    """Create a per-component table suitable for reports and Excel export."""

    rows = []
    for item in result.items:
        rows.append(
            {
                "part_name": item.part_name,
                "description": item.description,
                "coefficient": item.coefficient,
                "nominal_mm": item.nominal_mm,
                "upper_deviation_mm": item.upper_deviation_mm,
                "lower_deviation_mm": item.lower_deviation_mm,
                "min_dimension_mm": item.min_dimension_mm,
                "max_dimension_mm": item.max_dimension_mm,
                "signed_nominal_mm": item.signed_nominal_mm,
                "signed_min_contribution_mm": item.signed_min_contribution_mm,
                "signed_max_contribution_mm": item.signed_max_contribution_mm,
            }
        )
    return pd.DataFrame(rows)


def export_to_excel(result: AnalysisResult, output_path: str | Path) -> Path:
    """Export component and summary calculation tables to an Excel workbook."""

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    component_table = build_component_table(result)
    summary_table = pd.DataFrame(
        [{"metric": key, "value": value} for key, value in result.summary().items()]
    )

    try:
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            component_table.to_excel(writer, sheet_name="components", index=False)
            summary_table.to_excel(writer, sheet_name="summary", index=False)

            for sheet_name in ("components", "summary"):
                worksheet = writer.sheets[sheet_name]
                for column_cells in worksheet.columns:
                    max_length = max(
                        len(str(cell.value)) if cell.value is not None else 0
                        for cell in column_cells
                    )
                    worksheet.column_dimensions[column_cells[0].column_letter].width = min(
                        max_length + 2, 36
                    )
    except ModuleNotFoundError as exc:
        if exc.name != "openpyxl":
            raise
        _write_minimal_xlsx(
            output,
            {
                "components": component_table,
                "summary": summary_table,
            },
        )

    return output


def _column_name(index: int) -> str:
    name = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        name = chr(65 + remainder) + name
    return name


def _cell_xml(row_index: int, column_index: int, value: object) -> str:
    reference = f"{_column_name(column_index)}{row_index}"
    if value is None:
        return f'<c r="{reference}"/>'
    if isinstance(value, bool):
        return f'<c r="{reference}" t="b"><v>{int(value)}</v></c>'
    if isinstance(value, (int, float)):
        return f'<c r="{reference}"><v>{value}</v></c>'
    text = escape(str(value))
    return f'<c r="{reference}" t="inlineStr"><is><t>{text}</t></is></c>'


def _worksheet_xml(dataframe: pd.DataFrame) -> str:
    rows = [list(dataframe.columns), *dataframe.astype(object).values.tolist()]
    row_xml = []
    for row_index, row_values in enumerate(rows, start=1):
        cells = "".join(
            _cell_xml(row_index, column_index, value)
            for column_index, value in enumerate(row_values, start=1)
        )
        row_xml.append(f'<row r="{row_index}">{cells}</row>')
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{''.join(row_xml)}</sheetData>"
        "</worksheet>"
    )


def _write_minimal_xlsx(output: Path, sheets: dict[str, pd.DataFrame]) -> None:
    sheet_names = list(sheets)
    sheet_entries = "".join(
        f'<sheet name="{escape(name)}" sheetId="{index}" r:id="rId{index}"/>'
        for index, name in enumerate(sheet_names, start=1)
    )
    workbook_rels = "".join(
        (
            f'<Relationship Id="rId{index}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{index}.xml"/>'
        )
        for index in range(1, len(sheet_names) + 1)
    )
    overrides = "".join(
        (
            f'<Override PartName="/xl/worksheets/sheet{index}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )
        for index in range(1, len(sheet_names) + 1)
    )

    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        archive.writestr(
            "[Content_Types].xml",
            (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/xl/workbook.xml" '
                'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                f"{overrides}</Types>"
            ),
        )
        archive.writestr(
            "_rels/.rels",
            (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" '
                'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
                'Target="xl/workbook.xml"/></Relationships>'
            ),
        )
        archive.writestr(
            "xl/workbook.xml",
            (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                f"<sheets>{sheet_entries}</sheets></workbook>"
            ),
        )
        archive.writestr(
            "xl/_rels/workbook.xml.rels",
            (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                f"{workbook_rels}</Relationships>"
            ),
        )
        for index, name in enumerate(sheet_names, start=1):
            archive.writestr(f"xl/worksheets/sheet{index}.xml", _worksheet_xml(sheets[name]))
