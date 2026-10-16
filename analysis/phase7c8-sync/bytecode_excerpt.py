"""Show selected normalized instructions for decompiler ambiguity checks."""
import json
from pathlib import Path
import sys

rows = json.loads((Path(__file__).resolve().parent / 'private/bytecode-details.json').read_text())
for row in rows:
    if row['method'].endswith(sys.argv[1]):
        print(row['stem'], row['method'], row['arguments'])
        for instruction in row['instructions']:
            print(instruction['offset'], instruction['opcode'], instruction['argument'])
