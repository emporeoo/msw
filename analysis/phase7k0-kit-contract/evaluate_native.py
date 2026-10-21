"""Compatibility entry point for the complete 7K-0 native evaluator."""
import runpy
from pathlib import Path
if __name__=="__main__":
    runpy.run_path(str(Path(__file__).with_name("evaluate_contracts.py")),run_name="__main__")
