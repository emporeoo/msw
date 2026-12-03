"""Use the reviewed read-only exporter with fresh phase-local output paths."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

if __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('k0b_exporter',
        ROOT / 'analysis/phase7j0-native-movement/export_native_sight.py')
    exporter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(exporter)
    exporter.PHASE = HERE
    exporter.PRIVATE = HERE / 'private/native'
    exporter.PRIVATE.mkdir(parents=True, exist_ok=True)
    exporter.main()
