#!/usr/bin/env python3
"""
Halaman cek manual foto tanpa wajah, dengan tombol simpan langsung.

  python3 tools/review_server.py                    Jakarta, http://localhost:8800
  python3 tools/review_server.py --kota medan       Medan,   http://localhost:8801

Tombol "Simpan & tandai semua sudah dicek":
  - foto yang TIDAK dicentang ditambahkan ke keep.txt (tampil lagi di galeri),
  - sisanya dicatat di reviewed.txt (tetap disembunyikan, tidak muncul lagi di review).
Galeri ikut berubah pada putaran update_loop.sh berikutnya.
Server hanya bisa dibuka dari PC ini sendiri (127.0.0.1). Hentikan dengan Ctrl+C.
"""
import argparse
import http.server
import json
import os
import re
import subprocess
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, 'find_noface.py')
ID_RE = re.compile(r'^[A-Za-z0-9._-]+$')
CFG = {'args': ['--combined', 'removed_all.txt'], 'report': 'review_noface.html', 'keep': 'keep.txt', 'thumbs': '/output/thumb/'}


def city_args(kota):
    return ['--out', f'output/{kota}', '--removed', f'removed_{kota}.txt', '--keep', f'keep_{kota}.txt',
            '--reviewed', f'reviewed_{kota}.txt', '--combined', f'removed_all_{kota}.txt',
            '--report', f'review_noface_{kota}.html', '--list', f'noface_candidates_{kota}.txt']


def run_tool(*extra):
    res = subprocess.run([sys.executable, TOOL, *CFG['args'], *extra],
                         capture_output=True, text=True)
    return res.returncode, (res.stdout + res.stderr).strip()


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send_json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path in ('/', '/' + CFG['report']):
            run_tool('--no-scan')
            self.path = '/' + CFG['report']
            return super().do_GET()
        if path.startswith(CFG['thumbs']) and path.endswith('.jpg') and '..' not in path:
            return super().do_GET()
        self.send_error(404)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def do_POST(self):
        if urllib.parse.urlparse(self.path).path != '/save':
            return self.send_error(404)
        if self.headers.get('Host', '').split(':')[0] not in ('localhost', '127.0.0.1'):
            return self.send_error(403)
        try:
            n = int(self.headers.get('Content-Length', '0'))
            data = json.loads(self.rfile.read(min(n, 5_000_000)) or b'{}')
            keep = [i for i in data.get('keep', []) if isinstance(i, str) and ID_RE.match(i)]
        except (ValueError, AttributeError):
            return self.send_json(400, {'error': 'data tidak valid'})
        if keep:
            with open(CFG['keep'], 'a', encoding='utf-8') as f:
                f.write(''.join(i + '\n' for i in keep))
        code, out = run_tool('--mark-reviewed')
        if code != 0:
            return self.send_json(500, {'error': out[-300:]})
        m = re.search(r'(\d+) kandidat dicatat sudah dicek', out)
        print(f'Disimpan: {len(keep)} ke keep.txt, {m.group(1) if m else 0} dicatat sudah dicek.', flush=True)
        self.send_json(200, {'kept': len(keep), 'reviewed': int(m.group(1)) if m else 0})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', type=int, default=0)
    ap.add_argument('--kota', default='', help='kota lain, misalnya medan atau yogyakarta')
    args = ap.parse_args()
    kota = args.kota.strip().lower()
    if kota and kota != 'jakarta':
        CFG.update({'args': city_args(kota), 'report': f'review_noface_{kota}.html',
                    'keep': f'keep_{kota}.txt', 'thumbs': f'/output/{kota}/thumb/'})
        args.port = args.port or {'yogyakarta': 8801, 'medan': 8802}.get(kota, 8809)
        if not os.path.exists(os.path.join('output', kota, 'photos.csv')):
            sys.exit(f'Belum ada foto {kota} yang diolah (output/{kota}/photos.csv tidak ada).')
    args.port = args.port or 8800
    if not os.path.exists(os.path.join('output', 'photos.csv')):
        sys.exit('Jalankan dari folder repo (yang berisi output/photos.csv).')
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    print(f'Halaman review: http://localhost:{args.port}   (Ctrl+C untuk berhenti)', flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
