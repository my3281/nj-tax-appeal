"""Make English-named copies of the project's local data files.

Usage (from the pipeline folder):
    python rename_local_files.py "C:/path/to/NJ"          (add --force to overwrite existing English copies)

For every file in names.FILES that exists in the folder, writes a copy under the English name.
The 21-field home datasets also get English column headers and values (garage type, check notes).
Original files are left untouched; delete them yourself once the copies look right.
Files that already exist under the English name are not overwritten, unless --force is given.
"""
import os, sys, shutil
import pandas as pd
from names import FILES, translate_homes

args = [a for a in sys.argv[1:] if a != '--force']
force = '--force' in sys.argv
folder = args[0] if args else '../raw/'
for old, new in FILES.items():
    src, dst = os.path.join(folder, old), os.path.join(folder, new)
    if not os.path.exists(src):
        continue
    if os.path.exists(dst) and not force:
        print('exists, skipped:', new)
        continue
    if old.startswith('NJ_3县_单户住宅_21字段'):
        df = pd.read_csv(src, dtype=str, encoding='utf-8-sig')
        translate_homes(df).to_csv(dst, index=False, encoding='utf-8')
        print(f'{old} -> {new} (headers and values in English, {len(df)} rows)')
    else:
        shutil.copy2(src, dst)
        print(f'{old} -> {new} (copied)')
