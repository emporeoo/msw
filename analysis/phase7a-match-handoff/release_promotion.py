"""Run the unchanged original account proof watcher against this evidence cycle."""
from pathlib import Path

OUT = Path(__file__).resolve().parent
source = (OUT.parent / 'phase6b-persistence/release_promotion.py').read_text()
exec(compile(source, __file__, 'exec'))
