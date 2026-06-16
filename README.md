# Tolerance Stackup Analysis Tool

Python-based tolerance stack-up analysis tool for precision robot component assemblies. It is designed for dimensional-chain calculation, axial clearance checks, and early interference-risk screening in mechanical design workflows.

## Features

- Import multiple components with nominal size, upper deviation, and lower deviation from CSV.
- Model signed dimension chains with `+1` dimensions increasing clearance and `-1` dimensions consuming clearance.
- Calculate worst-case maximum assembly dimension, minimum assembly dimension, maximum clearance, and minimum clearance.
- Calculate RSS root-sum-square statistical tolerance range.
- Flag interference risk when the minimum clearance is below the configured limit.
- Export an Excel calculation workbook with component-level and summary sheets.
- Generate a matplotlib tolerance stack-up result chart.
- Includes a robot joint axial clearance example with bearing housing, shaft, shim, and end cover.

## Project Structure

```text
tolerance-stackup-analysis-tool/
├── main.py
├── tolerance_analysis.py
├── sample_data.csv
├── config.yaml
├── plot_results.py
├── requirements.txt
├── README.md
├── .gitignore
└── docs/
    ├── README.md
    └── tolerance_stackup_result.png
```

## Calculation Method

### Worst-Case Method

Each component is represented as:

```text
actual dimension = nominal dimension + deviation
```

The final assembly dimension is a signed stack:

```text
assembly dimension = sum(coefficient_i * actual dimension_i)
```

For a clearance analysis, positive coefficients increase the gap and negative coefficients reduce it. The worst-case maximum and minimum are calculated by selecting each component's limit that maximizes or minimizes its signed contribution.

### RSS Method

The RSS statistical tolerance is calculated as:

```text
RSS tolerance = sqrt(sum((abs(coefficient_i) * tolerance_width_i / 2)^2))
```

The statistical range is:

```text
nominal stack +/- RSS tolerance
```

This assumes the component variations are independent and centered near nominal.

## Example Case

The included sample checks the axial clearance of a robot joint assembly:

- Bearing housing axial pocket depth increases clearance.
- Joint shaft shoulder stack length consumes clearance.
- Precision shim thickness consumes clearance.
- End cover locating step consumes clearance.

With the provided sample data:

```text
Nominal clearance: 0.120 mm
Worst-case minimum clearance: 0.055 mm
Worst-case maximum clearance: 0.185 mm
RSS statistical range: 0.086 mm to 0.154 mm
Required minimum clearance: 0.050 mm
Interference risk: No
```

![Tolerance stack-up result](docs/tolerance_stackup_result.png)

Tolerance stack-up result chart for the robot joint axial clearance example.
机器人关节轴向装配间隙示例的公差叠加分析结果图。

## Engineering Interpretation

The worst-case minimum clearance is `0.055 mm`, which is higher than the required minimum clearance of `0.050 mm`. Therefore, the current axial assembly design passes the clearance requirement.

The available margin is only `0.005 mm`. In real engineering use, this narrow margin should be treated carefully because manufacturing variation, measurement uncertainty, surface treatment thickness, bearing seating behavior, and shim selection can all affect the final assembled clearance. The shim thickness should remain adjustable during prototype validation and production tuning.

极值法最小间隙为 `0.055 mm`，高于要求最小间隙 `0.050 mm`，因此当前方案满足装配间隙要求。但最小裕量仅为 `0.005 mm`，实际工程中仍需关注制造波动、测量误差、表面处理、装配压入和垫片调整等因素。

## Quick Start

Create and activate a virtual environment, then install dependencies:

```bash
python -m venv .venv
python -m pip install -r requirements.txt
```

Run the sample analysis:

```bash
python main.py
```

Generated runtime artifacts are written to `outputs/`:

- `outputs/tolerance_stackup_report.xlsx`
- `outputs/tolerance_stackup_result.png`

The `outputs/` directory is intentionally ignored by Git. The static image used in this README is stored in `docs/`.

## Input Format

`sample_data.csv` uses the following columns:

| Column | Meaning |
| --- | --- |
| `part_name` | Component or feature name |
| `nominal_mm` | Nominal dimension in millimeters |
| `upper_deviation_mm` | Upper deviation from nominal |
| `lower_deviation_mm` | Lower deviation from nominal |
| `coefficient` | Signed stack coefficient, typically `+1` or `-1` |
| `description` | Optional engineering note |

## Configuration

`config.yaml` stores analysis settings and output file names:

```yaml
analysis:
  required_min_clearance_mm: 0.050

outputs:
  excel_file: tolerance_stackup_report.xlsx
  plot_file: tolerance_stackup_result.png
```

## Applicable Scenarios

- Robot joint bearing-seat clearance analysis.
- Shaft, spacer, shim, and end-cover axial stack checks.
- Precision mechanical assembly tolerance budgeting.
- Early-stage interference and assembly-gap screening.
- Engineering documentation for tolerance calculation reviews.

## Limitations

- This tool handles one-dimensional signed dimension chains.
- RSS results are statistical estimates and depend on the assumption of independent component variation.
- It does not replace GD&T analysis, finite element checks, thermal expansion modeling, or manufacturing process capability validation.
- The example focuses on axial clearance; radial fits and complex 3D tolerance zones require additional modeling.
