"""Command line entry point for tolerance stack-up analysis."""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml

from plot_results import plot_stackup_result
from tolerance_analysis import analyze_stackup, export_to_excel, load_items_from_csv


def load_config(path: str | Path) -> dict:
    with Path(path).open("r", encoding="utf-8") as file:
        return yaml.safe_load(file) or {}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Tolerance stack-up analysis tool")
    parser.add_argument("--data", default="sample_data.csv", help="Input CSV file")
    parser.add_argument("--config", default="config.yaml", help="YAML configuration file")
    parser.add_argument("--output-dir", default="outputs", help="Directory for generated Excel and plot files")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    analysis_config = config.get("analysis", {})
    output_config = config.get("outputs", {})

    required_min_clearance = float(analysis_config.get("required_min_clearance_mm", 0.0))
    output_dir = Path(args.output_dir)

    items = load_items_from_csv(args.data)
    result = analyze_stackup(items, required_min_clearance_mm=required_min_clearance)

    excel_name = output_config.get("excel_file", "tolerance_stackup_report.xlsx")
    plot_name = output_config.get("plot_file", "tolerance_stackup_result.png")

    excel_path = export_to_excel(result, output_dir / excel_name)
    plot_path = plot_stackup_result(result, output_dir / plot_name)

    print("Tolerance stack-up analysis complete")
    print(f"Nominal assembly clearance: {result.assembly_nominal_mm:.4f} mm")
    print(f"Worst-case minimum clearance: {result.min_clearance_mm:.4f} mm")
    print(f"Worst-case maximum clearance: {result.max_clearance_mm:.4f} mm")
    print(f"RSS statistical range: {result.rss_min_mm:.4f} mm to {result.rss_max_mm:.4f} mm")
    print(f"Interference risk: {'YES' if result.interference_risk else 'NO'}")
    print(f"Excel report: {excel_path}")
    print(f"Plot: {plot_path}")


if __name__ == "__main__":
    main()
