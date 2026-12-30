#!/usr/bin/env python3
"""Build the pinned ROOT core-subset Doxygen XML used by the Nift pipeline."""
import argparse, json, os, subprocess, time
from pathlib import Path
MODULES = ['core/base','core/foundation','core/meta','core/cont','core/rint','math/mathcore','hist/hist','tree/tree','io/io','core/thread','core/zip']
EXTRA_MODULES = ['hist/histpainter','tree/treeplayer','graf2d/graf','graf2d/gpad','math/minuit2','math/matrix','math/smatrix','net/net','io/xml']
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source-root',required=True)
    ap.add_argument('--out',required=True)
    ap.add_argument('--doxygen',default=os.environ.get('DOXYGEN','doxygen'))
    ap.add_argument('--filter',default='')
    ap.add_argument('--expanded',action='store_true')
    a=ap.parse_args()
    src=Path(a.source_root).resolve(); out=Path(a.out).resolve(); out.mkdir(parents=True,exist_ok=True)
    modules = MODULES + (EXTRA_MODULES if a.expanded else [])
    # explicit directory list
    dirs=[]
    for m in modules:
        for sub in ('inc','src'):
            p=src/m/sub
            if p.exists(): dirs.append(str(p))
    cfg=f'''PROJECT_NAME = ROOT
PROJECT_NUMBER = 6.40.00-core-subset
PROJECT_BRIEF = "Reference Guide (pinned core subset)"
OUTPUT_DIRECTORY = {out}
INPUT = {' '.join(dirs)}
FILE_PATTERNS = *.h *.cxx
RECURSIVE = YES
EXCLUDE_PATTERNS = */LinkDef*.h */G__*.h */RStipples.h */Byteswap.h */tests/*
EXTRACT_ALL = YES
EXTRACT_PRIVATE = YES
EXTRACT_STATIC = YES
JAVADOC_AUTOBRIEF = YES
QT_AUTOBRIEF = YES
INHERIT_DOCS = YES
BUILTIN_STL_SUPPORT = YES
MARKDOWN_SUPPORT = YES
AUTOLINK_SUPPORT = YES
SORT_MEMBER_DOCS = YES
SORT_BRIEF_DOCS = YES
TAB_SIZE = 3
MAX_INITIALIZER_LINES = 30
ENABLE_PREPROCESSING = YES
MACRO_EXPANSION = YES
EXPAND_ONLY_PREDEF = NO
PREDEFINED = R__CLING_PTRCHECK=1 __CINT__=0
QUIET = YES
WARNINGS = NO
GENERATE_HTML = NO
GENERATE_LATEX = NO
GENERATE_XML = YES
XML_OUTPUT = xml
XML_PROGRAMLISTING = NO
'''
    dfile=out/'Doxyfile'
    dfile.write_text(cfg,encoding='utf-8')
    env=dict(os.environ)
    # Support portable extracted doxygen plus libs when provided via LD_LIBRARY_PATH externally
    t0=time.perf_counter()
    p=subprocess.run([a.doxygen,str(dfile)],text=True,capture_output=True,env=env)
    if p.returncode!=0:
        raise SystemExit(p.stdout+p.stderr)
    xml=out/'xml'
    files=list(xml.glob('*.xml')) if xml.exists() else []
    print(json.dumps({'seconds':round(time.perf_counter()-t0,3),'xml_files':len(files),'xml_bytes':sum(f.stat().st_size for f in files),'out':str(xml)}))
if __name__=='__main__': main()
