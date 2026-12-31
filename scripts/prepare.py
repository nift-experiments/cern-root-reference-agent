#!/usr/bin/env python3
"""ROOT Reference Guide preparation pipeline: Doxygen XML -> normalised API -> Nift contexts."""
from __future__ import annotations
import argparse, json, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cernlib import (read_json, write_json_if_changed, write_text_if_changed, write_bytes_if_changed,
                     sha256_file, strip_tags, load_manifest, save_manifest)

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'generated'; PUBLIC = ROOT / 'public'
SOURCE_META = read_json(ROOT / 'source' / 'upstream.json', {}) or {}
PREFIX = 'reference'
SOURCE_URL = 'https://github.com/root-project/root/blob/' + SOURCE_META.get('commit', '') + '/'
NIFT = __import__('os').environ.get('NIFT_BIN') or __import__('shutil').which('nift') or '/home/nick/.local/bin/nift'


def run(cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd or ROOT, text=True, capture_output=True)
    if p.returncode != 0:
        sys.stderr.write(p.stdout + p.stderr)
        raise SystemExit(p.returncode)
    return p.stdout.strip()


def extract_stage(xml_dir: Path, api_dir: Path, force=False):
    t0 = time.perf_counter()
    state_path = api_dir / '_state.json'
    if not force and state_path.exists() and (api_dir / '_index.json').exists():
        state = read_json(state_path, {}) or {}
        cur = {}; ok = True
        for p in sorted(Path(xml_dir).glob('*.xml')):
            if p.name in ('index.xml', 'Doxyfile.xml'): continue
            st = p.stat(); cur[p.name] = [st.st_size, st.st_mtime_ns]
        if state == cur:
            return {'seconds': round(time.perf_counter() - t0, 4), 'compounds': len(read_json(api_dir / '_index.json', {}).get('compounds', {})), 'written': 0, 'unchanged': 0, 'changed_xml': 0, 'parsed_files': 0, 'removed_xml': 0, 'skipped': True}
    out = run([sys.executable, str(ROOT / 'scripts' / 'doxygen_extract.py'),
               '--xml', str(xml_dir), '--out', str(api_dir), '--source-url', SOURCE_URL]
              + (['--full'] if force else []))
    try: info = json.loads(out.strip().splitlines()[-1])
    except Exception: info = {'raw': out[-500:]}
    info['seconds'] = round(time.perf_counter() - t0, 3)
    return info


def api_stage(api_dir: Path, force=False):
    t0 = time.perf_counter()
    sig_path = GEN / 'api-input-sig.json'
    cur = [[p.name, p.stat().st_size, p.stat().st_mtime_ns] for p in sorted(api_dir.glob('*.json')) if p.name != '_index.json']
    old_sig = read_json(sig_path, [])
    if not force and old_sig == cur and (GEN / 'api-tracked.json').exists() and (GEN / 'routes' / PREFIX).exists():
        return {'api_pages': len(read_json(GEN / 'api-tracked.json', []) or []) + 1, 'compounds': len(read_json(api_dir / '_index.json', {}).get('compounds', {})), 'prefix': PREFIX, 'changed': 0, 'unchanged': len(cur), 'index_written': 0, 'read': 0, 'changed_routes': [], 'skipped': True, 'seconds': round(time.perf_counter() - t0, 4)}
    out = run([sys.executable, str(ROOT / 'scripts' / 'api_build2.py'),
               '--api-json', str(api_dir), '--prefix', PREFIX, '--label', 'ROOT',
               '--tracked-out', str(GEN / 'api-tracked.json')])
    try: info = json.loads(out.strip().splitlines()[-1])
    except Exception: info = {'raw': out[-500:]}
    write_json_if_changed(sig_path, cur, compact=True)
    info['seconds'] = round(time.perf_counter() - t0, 3)
    return info


def home_stage():
    t0 = time.perf_counter()
    idx = read_json(GEN / 'api' / '_index.json', {}).get('compounds', {})
    from collections import Counter
    kinds = Counter(v.get('kind') for v in idx.values())
    # count members from extracted JSON index metadata (bmembers unavailable; use route contexts if present)
    stats = {'classes': kinds.get('class', 0) + kinds.get('struct', 0) + kinds.get('union', 0),
             'namespaces': kinds.get('namespace', 0),
             'files': kinds.get('file', 0) + kinds.get('dir', 0),
             'members': 0}
    stats_cache = GEN / 'home-stats.json'
    cached_stats = read_json(stats_cache, None)
    if cached_stats and cached_stats.get('kinds_total') == len(idx) and cached_stats.get('members'):
        stats = {k: cached_stats[k] for k in ('classes','namespaces','files','members')}
    else:
        mem_path = GEN / 'api-members.json'
        if mem_path.exists():
            try: stats['members'] = int(json.loads(mem_path.read_text()).get('members', 0))
            except Exception: pass
        if not stats.get('members'):
            mroutes = list((GEN / 'routes' / PREFIX).glob('*.json')) if (GEN / 'routes' / PREFIX).exists() else []
            for p in mroutes:
                try: r = json.loads(p.read_text(encoding='utf-8'))
                except Exception: continue
                stats['members'] += sum(len(s.get('members', [])) for s in r.get('sections', []))
        write_json_if_changed(stats_cache, {**stats, 'kinds_total': len(idx)}, compact=True)
    rec = {
        'title': 'ROOT Reference Guide',
        'lede': 'A fast, dependency-aware publication of the ROOT C++ API reference, extracted with Doxygen XML from a pinned ROOT core source subset (core, mathcore, hist, tree and io headers and implementation files).',
        'provenance': f"Doxygen {SOURCE_META.get('doxygen', '')} XML extraction is retained as the semantic C++ parser; Nift renders deterministic structured contexts. Scope: {SOURCE_META.get('scope', '')}.",
        'stats': stats, 'commit': SOURCE_META.get('commit', ''),
        'canonical': 'https://root.cern/doc/master/', 'url': '/', 'name': 'index'
    }
    changed = write_json_if_changed(GEN / 'routes' / 'index.json', rec, compact=True)
    write_json_if_changed(ROOT / '.nift' / 'home-tracked.json', [{'name': 'index', 'title': 'ROOT Reference Guide', 'template': 'templates/home.html'}])
    return {'home': True, 'changed': changed, 'stats': stats, 'seconds': round(time.perf_counter() - t0, 3)}


def search_stage(changed_routes=None, force=False):
    t0 = time.perf_counter()
    cache_path = GEN / 'search-cache.json'
    cache = read_json(cache_path, {}) or {'entries': {}}
    entries = dict(cache.get('entries', {}))
    routes_dir = GEN / 'routes'
    if not force and changed_routes is not None and not changed_routes and (PUBLIC / 'search-index.json').exists() and cache_path.exists():
        return {'docs': len(entries), 'parsed': 0, 'skipped': True, 'seconds': round(time.perf_counter() - t0, 4)}
    if not force and changed_routes is not None and (PUBLIC / 'search-index.json').exists():
        for r in changed_routes:
            rf = routes_dir / (r + '.json')
            if not rf.exists():
                entries.pop(r, None); continue
            rec = read_json(rf)
            entries[r] = entry_for(r, rec)
        parsed = len(changed_routes)
    else:
        entries = {}; parsed = 0
        for rf in sorted(routes_dir.rglob('*.json')):
            r = rf.relative_to(routes_dir).with_suffix('').as_posix()
            rec = read_json(rf)
            entries[r] = entry_for(r, rec)
            parsed += 1
    docs = sorted(entries.values(), key=lambda e: e['u'])
    write_json_if_changed(cache_path, {'entries': entries}, compact=True)
    write_text_if_changed(PUBLIC / 'search-index.json', json.dumps({'version': 1, 'docs': docs}, ensure_ascii=False, separators=(',', ':')))
    return {'docs': len(docs), 'parsed': parsed, 'seconds': round(time.perf_counter() - t0, 3)}


def entry_for(route, rec):
    if 'search_entry' in rec:
        return rec['search_entry']
    if 'index_type' in rec:
        return {'u': '/reference/' + route.split('/', 1)[1] + '.html' if '/' in route else '/reference/' + route + '.html',
                't': rec.get('title', ''), 'h': [], 'x': ' '.join(str(i.get('name', '')) for i in rec.get('items', []))[:20000]}
    if 'kind' in rec and 'id' in rec:
        rid = route.split('/', 1)[1] if '/' in route else route
        members = [m.get('name', '') for s in rec.get('sections', []) for m in s.get('members', [])]
        brief = strip_tags(rec.get('brief', ''))
        detail = strip_tags(rec.get('detail', ''))[:4000]
        return {'u': '/reference/' + rid + '.html', 't': rec.get('name', rid),
                'h': members[:80], 'x': (brief + ' ' + detail + ' ' + ' '.join(members[:250]))[:16000]}
    return {'u': rec.get('url', '/'), 't': rec.get('title', route), 'h': [], 'x': (rec.get('lede', '') or strip_tags(rec.get('detail', '')))[:12000]}


def track_stage():
    t0 = time.perf_counter()
    api = read_json(GEN / 'api-tracked.json', []) or []
    home = read_json(ROOT / '.nift' / 'home-tracked.json', []) or []
    seen = set(); final = []
    for t in home + api:
        if t['name'] in seen: continue
        seen.add(t['name']); final.append(t)
    write_json_if_changed(ROOT / '.nift' / 'tracked.json', {'tracked': final})
    return {'tracked': len(final), 'seconds': round(time.perf_counter() - t0, 3)}


def extras_stage():
    t0 = time.perf_counter()
    for p in sorted((ROOT / 'assets').rglob('*')):
        if p.is_file():
            rel = p.relative_to(ROOT / 'assets').as_posix()
            write_bytes_if_changed(PUBLIC / 'assets' / rel, p.read_bytes())
    routes = sorted(p.relative_to(GEN / 'routes').with_suffix('').as_posix() for p in (GEN / 'routes').rglob('*.json'))
    urls = []
    for r in routes:
        if r == 'index':
            url = '/'
        elif r.startswith(PREFIX + '/'):
            url = '/' + r + '.html'
            if r.endswith('/index'):
                url = '/' + r[:-len('index')]
        else:
            url = '/' + r + '/'
        urls.append(f'<url><loc>https://root.cern/doc/master{url}</loc></url>')
    write_text_if_changed(PUBLIC / 'sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(urls) + '</urlset>\n')
    lines = ['# ROOT Reference Guide', '', 'Unofficial Nift migration of the ROOT C++ Reference Guide.',
             f'Upstream: root-project/root @ {SOURCE_META.get("commit", "")}',
             f"Doxygen {SOURCE_META.get('doxygen', '')} XML extraction -> Nift", '', '## API pages']
    for r in routes:
        if r.startswith(PREFIX + '/'):
            lines.append(f'- https://root.cern/doc/master/{r[len(PREFIX)+1:]}.html')
    write_text_if_changed(PUBLIC / 'llms.txt', '\n'.join(lines) + '\n')
    return {'sitemap_urls': len(urls), 'seconds': round(time.perf_counter() - t0, 3)}


def prepare(xml_dir=None, api_dir=None, stage='all', force=False):
    api_dir = Path(api_dir or GEN / 'api')
    steps = ['extract', 'api', 'home', 'search', 'track', 'extras'] if stage == 'all' else stage.split(',')
    out = {}; changed_routes = []
    if 'extract' in steps:
        if xml_dir is None:
            out['extract'] = {'skipped': True, 'reason': 'no --xml supplied'}
        else:
            out['extract'] = extract_stage(Path(xml_dir), api_dir, force)
    if 'api' in steps:
        api_info = api_stage(api_dir, force)
        out['api'] = api_info
        changed_routes += api_info.get('changed_routes', [])
    if 'home' in steps:
        h = home_stage(); out['home'] = h
        if h.get('changed') or not (GEN / 'routes' / 'index.json').exists():
            changed_routes.append('index')
    if 'search' in steps:
        out['search'] = search_stage(changed_routes, force)
    if 'track' in steps:
        if not force and not changed_routes and (ROOT / '.nift' / 'tracked.json').exists():
            out['track'] = {'tracked': len(read_json(ROOT / '.nift' / 'tracked.json', {}).get('tracked', [])), 'skipped': True, 'seconds': 0.0}
        else:
            out['track'] = track_stage()
    if 'extras' in steps:
        if not force and not changed_routes and (PUBLIC / 'sitemap.xml').exists() and (PUBLIC / 'llms.txt').exists() and (PUBLIC / 'assets' / 'site.css').exists():
            out['extras'] = {'skipped': True, 'seconds': 0.0}
        else:
            out['extras'] = extras_stage()
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--xml', default='')
    ap.add_argument('--api-dir', default='')
    ap.add_argument('--stage', default='all')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--prepare-only', action='store_true')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--nift', default=NIFT)
    a = ap.parse_args()
    t0 = time.perf_counter()
    res = prepare(a.xml or None, a.api_dir or None, a.stage, a.force)
    prep_secs = round(time.perf_counter() - t0, 3)
    if a.prepare_only:
        print(json.dumps({'ok': True, 'prep': res, 'prep_seconds': prep_secs}, separators=(',', ':')))
    else:
        t1 = time.perf_counter()
        cmd = [a.nift, 'build'] + (['--all'] if a.all else [])
        p = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
        if p.returncode != 0:
            sys.stderr.write(p.stdout + p.stderr); raise SystemExit(p.returncode)
        m = re.search(r'(\d+) files? (?:re)?built', p.stdout)
        rebuilt = int(m.group(1)) if m else 0
        print(json.dumps({'ok': True, 'prep': res, 'prep_seconds': prep_secs,
                          'build_seconds': round(time.perf_counter() - t1, 3),
                          'rebuilt': rebuilt, 'total_seconds': round(time.perf_counter() - t0, 3)}, separators=(',', ':')))
