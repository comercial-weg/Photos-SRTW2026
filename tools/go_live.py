#!/usr/bin/env python3
"""
Buka tab kota di galeri secara otomatis begitu foto pertamanya sudah ada di index.

  python3 tools/go_live.py medan

Kalau site/data/<kota>/meta.json berisi minimal 1 foto dan status kota itu di
site/config.js masih 'soon', status diubah ke 'live' (facts diisi '5K' bila kosong)
dan angka ?v= config.js di index.html dinaikkan supaya browser mengambil versi baru.
Mencetak "LIVE <kota>" kalau ada perubahan; selain itu diam.
"""
import datetime
import json
import os
import re
import sys


def main():
    if len(sys.argv) != 2:
        sys.exit('pakai: python3 tools/go_live.py <kota>')
    kota = sys.argv[1].strip().lower()
    meta = os.path.join('site', 'data', kota, 'meta.json')
    try:
        total = json.load(open(meta, encoding='utf-8')).get('totalPhotos', 0)
    except (OSError, ValueError):
        return
    if not total:
        return
    cfg_path = os.path.join('site', 'config.js')
    cfg = open(cfg_path, encoding='utf-8').read()
    pat = re.compile(r"(\{\s*id:\s*'" + re.escape(kota) + r"'[^}]*?status:\s*)'soon'([^}]*?facts:\s*)\[\s*\]")
    new, n = pat.subn(r"\1'live'\2['5K']", cfg)
    if not n:
        pat2 = re.compile(r"(\{\s*id:\s*'" + re.escape(kota) + r"'[^}]*?status:\s*)'soon'")
        new, n = pat2.subn(r"\1'live'", cfg)
    if not n:
        return
    open(cfg_path, 'w', encoding='utf-8').write(new)
    ver = datetime.datetime.now().strftime('%Y%m%d-%H%M')
    for page in ('index.html', '404.html'):
        p = os.path.join('site', page)
        if os.path.exists(p):
            s = open(p, encoding='utf-8').read()
            s2 = re.sub(r'(/config\.js\?v=)[0-9A-Za-z-]+', r'\g<1>' + ver, s)
            if s2 != s:
                open(p, 'w', encoding='utf-8').write(s2)
    print(f'LIVE {kota} ({total} foto)')


if __name__ == '__main__':
    main()
