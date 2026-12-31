#!/usr/bin/env python3
"""Incremental normalised-API-JSON -> Nift route contexts (Round 2).

Only changed compounds are read/normalised; index metadata is cached; index
pages and tracked list are written only when their content changes.
"""
from __future__ import annotations
import argparse, html as htmlmod, json, os, re, sys, time
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from r2lib import read_json, write_json_if_changed, write_text_if_changed, sha256_file, _orjson

ROOT = Path(__file__).resolve().parents[1]

def plain_brief(s):
    return ' '.join(re.sub(r'<[^>]+>', ' ', s or '').split())[:240]

def normalize(data, prefix, label):
    data = dict(data)
    data['api_prefix'] = prefix; data['label'] = label
    for key, default in [('title', data.get('name','')), ('brief',''), ('detail',''), ('includes',[]), ('bases',[]), ('derived',[]), ('inner',[]), ('templateparams',[]), ('sections',[]), ('source_href','')]:
        data.setdefault(key, default)
    for sec in data.get('sections',[]):
        sec.setdefault('kind',''); sec.setdefault('header',''); sec.setdefault('description',''); sec.setdefault('members',[])
        for m in sec.get('members',[]):
            for k, dv in [('id',''),('alias_id',''),('kind',''),('name',''),('qualifiedname',''),('type',''),('definition',''),('argsstring',''),('signature',''),('brief',''),('detail',''),('params',[]),('return_doc',''),('enumvalues',[]),('attrs',{}),('location',{}),('source_href',''),('initializer','')]:
                m.setdefault(k, dv)
            m['attrs_text'] = ', '.join(f'{k}={v}' for k, v in sorted((m.get('attrs') or {}).items()) if v)
            for pp in m.get('params',[]):
                for k in ('type','name','default','dir'): pp.setdefault(k,'')
            for e in m.get('enumvalues',[]):
                for k in ('alias_id','name','value','brief','detail'): e.setdefault(k,'')
    for k in ('bases','derived','inner','includes'):
        for x in data.get(k,[]):
            for kk in ('href','name','file','kind','prot','virt','local','refid'): x.setdefault(kk,'')
    for t in data.get('templateparams',[]):
        for k in ('type','name','default'): t.setdefault(k,'')
    data.setdefault('location',{})
    return data

def _esc(v): return htmlmod.escape(str(v or ''), quote=False)
def _attr(v): return htmlmod.escape(str(v or ''), quote=True)
def _striptags(v): return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', str(v or ''))).strip()


def render_api_body(data):
    h = []
    loc = data.get('location') or {}
    src = data.get('source_href','')
    h.append(f'<p class="api-kicker">{_esc(data.get("kind"))}')
    if loc.get('file'):
        h.append(' · ')
        fname = _esc(loc.get('file'))
        line = loc.get('line')
        ftext = fname + (f':{line}' if line else '')
        if src:
            h.append(f'<a href="{_attr(src)}">{ftext}</a>')
        else:
            h.append(ftext)
    h.append('</p>\n')
    h.append(f'<h1>{_esc(data.get("name"))}</h1>\n')
    tps = data.get('templateparams') or []
    if tps:
        h.append('<p class="api-template">template&lt;')
        for i, t in enumerate(tps):
            if i: h.append(', ')
            h.append(f'{_esc(t.get("type"))} {_esc(t.get("name"))}')
            if t.get('default'): h.append(f' = {_esc(t.get("default"))}')
        h.append('&gt;</p>\n')
    h.append(f'<div class="api-brief">{data.get("brief","")}</div>\n')
    h.append(f'{data.get("detail","")}\n')
    for label, key, extra in [('Inherits','bases',True),('Inherited by','derived',False),('Nested Types','inner',True)]:
        items = data.get(key) or []
        if not items: continue
        if key == 'inner':
            h.append('<section><h2>Nested Types</h2><ul class="api-refs">')
            for it in items:
                link = f'<a href="{_attr(it.get("href"))}">{_esc(it.get("name"))}</a>' if it.get('href') else _esc(it.get('name'))
                h.append(f'<li>{link} <span class="api-mod">{_esc(it.get("kind"))}</span></li>')
            h.append('</ul></section>\n')
        elif key == 'bases':
            h.append('<section><h2>Inherits</h2><ul class="api-refs">')
            for b in items:
                link = f'<a href="{_attr(b.get("href"))}">{_esc(b.get("name"))}</a>' if b.get('href') else _esc(b.get('name'))
                h.append(f'<li>{link} <span class="api-mod">{_esc(b.get("prot"))}</span></li>')
            h.append('</ul></section>\n')
        else:
            h.append('<section><h2>Inherited by</h2><ul class="api-refs">')
            for b in items:
                link = f'<a href="{_attr(b.get("href"))}">{_esc(b.get("name"))}</a>' if b.get('href') else _esc(b.get('name'))
                h.append(f'<li>{link}</li>')
            h.append('</ul></section>\n')
    incs = data.get('includes') or []
    if incs:
        h.append('<section><h2>Included Files</h2><ul class="api-refs">')
        for inc in incs:
            code = f'<code>{_esc(inc.get("file"))}</code>'
            link = f'<a href="{_attr(inc.get("href"))}">{code}</a>' if inc.get('href') else code
            h.append(f'<li>{link}</li>')
        h.append('</ul></section>\n')
    for sec in data.get('sections') or []:
        h.append(f'<section class="member-section" aria-label="{_esc(sec.get("kind"))}">')
        hdr = sec.get('header') or sec.get('kind')
        h.append(f'<h2 id="sec-{_attr(sec.get("kind"))}">{_esc(hdr)}</h2>\n')
        if sec.get('description'):
            h.append(f'<div class="section-description">{sec["description"]}</div>\n')
        for m in sec.get('members') or []:
            h.append(f'<article class="member" id="{_attr(m.get("id"))}">')
            if m.get('alias_id'): h.append(f'<span id="{_attr(m.get("alias_id"))}"></span>')
            h.append('<div class="member-head"><span class="member-kind">'+_esc(m.get('kind'))+'</span>')
            if m.get('attrs_text'): h.append(f' <span class="member-attrs">{_esc(m.get("attrs_text"))}</span>')
            if m.get('source_href'): h.append(f' <a class="source-link" href="{_attr(m.get("source_href"))}">source</a>')
            h.append('</div>\n')
            h.append(f'<pre class="member-signature"><code>{_esc(m.get("signature"))}</code></pre>\n')
            if m.get('initializer'):
                h.append(f'<p class="member-init">Initializer: <code>{_esc(m.get("initializer"))}</code></p>\n')
            h.append(f'{m.get("brief","")}\n{m.get("detail","")}\n')
            params = m.get('params') or []
            if params:
                h.append('<dl class="member-params">')
                for pp in params:
                    h.append('<dt>')
                    if pp.get('type'): h.append(f'<code>{_esc(pp.get("type"))}</code> ')
                    h.append(f'<strong>{_esc(pp.get("name"))}</strong>')
                    if pp.get('default'): h.append(f' = <code>{_esc(pp.get("default"))}</code>')
                    h.append('</dt><dd>')
                    if pp.get('dir'): h.append(f'<span class="api-mod">{_esc(pp.get("dir"))}</span>')
                    h.append('</dd>')
                h.append('</dl>\n')
            if m.get('return_doc'): h.append(f'{m.get("return_doc")}\n')
            evs = m.get('enumvalues') or []
            if evs:
                h.append('<table class="enum-values"><caption>Enumerator values</caption><thead><tr><th>Name</th><th>Value</th><th>Description</th></tr></thead><tbody>')
                for e in evs:
                    idattr = f' id="{_attr(e.get("alias_id"))}"' if e.get('alias_id') else ''
                    h.append(f'<tr{idattr}>')
                    if e.get('alias_id'): h.append(f'<span id="{_attr(e.get("alias_id"))}"></span>')
                    h.append(f'<td><code>{_esc(e.get("name"))}</code></td><td>')
                    if e.get('value'): h.append(f'<code>{_esc(e.get("value"))}</code>')
                    h.append(f'</td><td>{e.get("brief","")}{e.get("detail","")}</td></tr>')
                h.append('</tbody></table>\n')
            h.append('</article>\n')
        h.append('</section>\n')
    return ''.join(h).replace('indexpage.html','index.html')


def make_api_context(data, prefix, route_id):
    members = [m.get('name','') for s in data.get('sections',[]) for m in s.get('members',[])]
    brief = _striptags(data.get('brief',''))
    detail = _striptags(data.get('detail',''))[:4000]
    search_entry = {'u': f'/'+prefix+'/'+route_id+'.html', 't': data.get('name', route_id),
                    'h': members[:80], 'x': (brief+' '+detail+' '+' '.join(members[:250]))[:16000]}
    return {'api_prefix': prefix, 'label': data.get('label','ROOT'), 'name': data.get('name', route_id),
            'kind': data.get('kind',''), 'title': data.get('title', data.get('name', route_id)),
            'url': f'/{prefix}/{route_id}.html',
            'body_html': re.sub(r'<pre(?![^>]*tabindex)', '<pre tabindex="0"', render_api_body(data)), 'search_entry': search_entry}


_API_WORK = {}


def _api_item(args):
    cid, meta = args
    src = _API_WORK['src']; routes = _API_WORK['routes']; prefix = _API_WORK['prefix']; label = _API_WORK['label']
    sp = src / (cid + '.json')
    st = sp.stat(); sig = [st.st_size, st.st_mtime_ns]
    data_src = json.loads(sp.read_text(encoding='utf-8'))
    data = normalize(data_src, prefix, label)
    route_id = 'index' if cid == 'indexpage' else cid
    ctx = make_api_context(data, prefix, route_id)
    raw = (_orjson.dumps(ctx).decode('utf-8') if _orjson is not None else json.dumps(ctx, ensure_ascii=False, separators=(',',':'))).replace('indexpage.html', 'index.html')
    wrote = write_text_if_changed(routes/(route_id + '.json'), raw)
    bases = [b.get('name','') for b in data.get('bases',[]) if isinstance(b, dict)]
    mcount = sum(len(sec.get('members',[])) for sec in data.get('sections',[]))
    ce = {'sig': sig, 'kind': meta.get('kind', data.get('kind','')), 'name': meta.get('name', data.get('name','')),
          'brief': plain_brief(data.get('brief','')), 'bases': bases, 'members': mcount, 'routes_exist': True}
    tr = {'name': f'{prefix}/{route_id}', 'title': meta.get('name') or cid, 'template': 'templates/api-compound.html'}
    return cid, ce, wrote, tr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--api-json', required=True)
    ap.add_argument('--prefix', default='docs/api')
    ap.add_argument('--label', default='MaterialX')
    ap.add_argument('--tracked-out', default=str(ROOT/'generated'/'api-tracked.json'))
    ap.add_argument('--manifest', default=str(ROOT/'generated'/'api-build-manifest.json'))
    args = ap.parse_args()
    t0 = time.perf_counter(); src = Path(args.api_json); prefix = args.prefix.strip('/')
    idx = json.loads((src/'_index.json').read_text())['compounds']
    routes = ROOT/'generated'/'routes'/prefix
    old_manifest = read_json(args.manifest, {}) or {}
    impl_hash = sha256_file(__file__)
    if old_manifest.get('impl_hash') != impl_hash or old_manifest.get('api_json') != str(src.resolve()):
        old_manifest = {'cache': {}}
    cache = old_manifest.get('cache', {})
    new_cache = {}; tracked = []; changed = 0; unchanged = 0; read_count = 0; changed_routes = []
    current_cids = set(idx)
    # 1) compound route contexts: read/normalise only changed source records
    cached_cids = {}
    jobs = []
    for cid, meta in idx.items():
        sp = src/(cid + '.json'); st = sp.stat(); sig = [st.st_size, st.st_mtime_ns]
        ce = cache.get(cid)
        if ce and ce.get('sig') == sig and ce.get('routes_exist') and (routes/(('index' if cid=='indexpage' else cid)+'.json')).exists():
            cached_cids[cid] = ce
        else:
            jobs.append((cid, meta))
    job_results = {}
    workers = int(os.environ.get('NIFT_CERN_WORKERS', str(min(4, os.cpu_count() or 1))))
    _API_WORK.clear(); _API_WORK.update({'src': src, 'routes': routes, 'prefix': prefix, 'label': args.label})
    if len(jobs) > 8 and workers > 1:
        ctxmp = multiprocessing.get_context('fork')
        with ProcessPoolExecutor(max_workers=workers, mp_context=ctxmp) as ex:
            for cid, ce, wrote, tr in ex.map(_api_item, jobs, chunksize=16):
                job_results[cid] = (ce, wrote, tr)
    else:
        for job in jobs:
            cid, ce, wrote, tr = _api_item(job)
            job_results[cid] = (ce, wrote, tr)
    for cid, meta in idx.items():
        route_id = 'index' if cid == 'indexpage' else cid
        if cid in cached_cids:
            ce = cached_cids[cid]
            new_cache[cid] = ce; unchanged += 1
            tracked.append({'name': f'{prefix}/{route_id}', 'title': ce.get('name') or cid, 'template': 'templates/api-compound.html'})
            continue
        ce, wrote, tr = job_results[cid]
        read_count += 1
        if wrote:
            changed += 1; changed_routes.append(f'{prefix}/{route_id}')
        else: unchanged += 1
        new_cache[cid] = ce; tracked.append(tr)
    # remove stale compound routes
    for cid in list(cache):
        if cid not in current_cids:
            rid = 'index' if cid=='indexpage' else cid
            p = routes/(rid+'.json')
            try:
                p.unlink(); changed_routes.append(f'{prefix}/{rid}')
            except FileNotFoundError: pass
            pub = ROOT/'public'/prefix/(rid+'.html')
            try: pub.unlink()
            except FileNotFoundError: pass
    # 2) index contexts from cached metadata
    def item(cid, meta):
        ce = new_cache.get(cid, {})
        return {'name': ce.get('name', meta.get('name','')), 'href': cid + '.html', 'kind': meta.get('kind',''), 'brief': ce.get('brief','')}
    classes = sorted([item(cid, m) for cid, m in idx.items() if m['kind'] in ('class','struct','union')], key=lambda x: x['name'].lower())
    namespaces = sorted([item(cid, m) for cid, m in idx.items() if m['kind'] == 'namespace'], key=lambda x: x['name'].lower())
    files = sorted([item(cid, m) for cid, m in idx.items() if m['kind'] == 'file'], key=lambda x: x['name'].lower())
    dirs = sorted([item(cid, m) for cid, m in idx.items() if m['kind'] == 'dir'], key=lambda x: x['name'].lower())
    groups = sorted([item(cid, m) for cid, m in idx.items() if m['kind'] == 'group'], key=lambda x: x['name'].lower())
    pages = sorted([item(cid, m) for cid, m in idx.items() if m['kind'] == 'page' and cid != 'indexpage'], key=lambda x: x['name'].lower())
    index_written = 0
    def write_idx(name, title, index_type, items, extra=None):
        nonlocal index_written
        rec = {'index_type': index_type, 'title': title, 'items': items, 'api_prefix': prefix, 'label': args.label}
        if extra: rec.update(extra)
        if write_json_if_changed(routes/(name + '.json'), rec, compact=True):
            index_written += 1; changed_routes.append(f'{prefix}/{name}')
        tracked.append({'name': f'{prefix}/{name}', 'title': title, 'template': 'templates/api-index.html'})
    write_idx('annotated', 'Class List', 'annotated', classes)
    letters = {}
    for it in classes:
        ch = it['name'][:1].upper()
        if not ch.isalpha(): ch = '_'
        letters.setdefault(ch, []).append(it)
    write_idx('classes', 'Class Index', 'classes', [{'letter': k, 'items': letters[k]} for k in sorted(letters)])
    write_idx('namespaces', 'Namespace List', 'namespaces', namespaces)
    write_idx('files', 'File List', 'files', files + dirs)
    write_idx('modules', 'Module List', 'modules', groups)
    write_idx('pages', 'Related Pages', 'pages', pages)
    cids = {m['name']: cid for cid, m in idx.items() if m['kind'] in ('class','struct','union')}
    children = {n: [] for n in cids}; roots = []
    for cid, m in idx.items():
        if m['kind'] not in ('class','struct','union'): continue
        name = m['name']; ce = new_cache.get(cid, {})
        based = [b for b in ce.get('bases', []) if b in cids]
        if based:
            for b in based[:1]: children[b].append(name)
        else: roots.append(name)
    flat = []
    def walk(n, depth):
        flat.append({'name': n, 'href': cids[n] + '.html', 'depth': depth})
        for ch in sorted(children.get(n, []), key=lambda x: x.lower()): walk(ch, depth + 1)
    for r in sorted(set(roots), key=lambda x: x.lower()): walk(r, 0)
    write_idx('hierarchy', 'Class Hierarchy', 'hierarchy', flat)
    write_idx('inherits', 'Class Hierarchy', 'hierarchy', flat)
    write_json_if_changed(Path(args.tracked_out), tracked)
    write_json_if_changed(ROOT/'generated'/'api-members.json', {'members': sum(int(v.get('members',0) or 0) for v in new_cache.values())}, compact=True)
    write_json_if_changed(args.manifest, {'impl_hash': impl_hash, 'api_json': str(src.resolve()), 'cache': new_cache})
    print(json.dumps({'api_pages': len(tracked), 'compounds': len(idx), 'prefix': prefix, 'changed': changed, 'unchanged': unchanged, 'index_written': index_written, 'read': read_count, 'changed_routes': changed_routes, 'seconds': round(time.perf_counter()-t0, 3)}))
    import sys; sys.stdout.flush(); os._exit(0)

if __name__ == '__main__': main()
