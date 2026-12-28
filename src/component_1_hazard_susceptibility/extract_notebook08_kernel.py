"""Extract the reviewed Notebook 08 geometry kernel without executing notebook cells."""

import argparse
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK = ROOT / "notebooks/component_1/08_road_hazard_assessment.ipynb"
DESTINATION = ROOT / "backend/notebook08_kernel.py"


def extract():
    cells = {cell["id"]: "".join(cell["source"])
             for cell in json.loads(NOTEBOOK.read_text(encoding="utf-8-sig"))["cells"]}
    setup = cells["road-hazard-02"]
    scoring = cells["road-hazard-06"]
    members = [
        ast.get_source_segment(setup, node)
        for node in ast.parse(setup).body
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id in ("absolute_tol_m", "relative_tol")
        or isinstance(node, ast.FunctionDef) and node.name == "require"
    ]
    functions = {node.name: ast.get_source_segment(scoring, node)
                 for node in ast.parse(scoring).body if isinstance(node, ast.FunctionDef)}
    return ('"""Generated from Notebook 08. Use extract_notebook08_kernel.py to update."""\n\n'
            'import math\n\nimport numpy as np\n\n\n'
            + "\n\n\n".join([*members, *(functions[name] for name in
                                            ("grid_intervals", "line_parts", "assess_edge"))]) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Update the generated backend module.")
    args = parser.parse_args()
    expected = extract()
    if args.write:
        DESTINATION.write_text(expected, encoding="utf-8")
    elif DESTINATION.read_text(encoding="utf-8") != expected:
        raise SystemExit("Notebook 08 geometry kernel differs from the generated backend module.")
    else:
        print("PASS: generated geometry kernel matches Notebook 08.")
