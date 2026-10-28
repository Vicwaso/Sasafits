"""Package only deployment source and compiled frontend; never local data or secrets."""
import argparse,hashlib,json,zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
FOLDERS=('config','shop','src','public','dist','scripts','deploy')
FILES=('Dockerfile','.dockerignore','.gitignore','.env.example','.env.production.example','compose.yaml','manage.py','index.html','vite.config.js','package.json','pnpm-lock.yaml','pnpm-workspace.yaml','requirements.txt','requirements-lock.txt','requirements-production.txt','README.md','HOSTING.md','SEO.md','VERIFICATION.md')

def package(output):
    if not (ROOT/'dist'/'index.html').is_file():raise RuntimeError('Run the production frontend build first.')
    paths=[ROOT/name for name in FILES]
    for directory in FOLDERS:
        paths.extend(path for path in (ROOT/directory).rglob('*') if path.is_file() and '__pycache__' not in path.parts and path.suffix not in ['.pyc','.sqlite3'])
    for path in paths:
        if path.suffix=='.py':compile(path.read_bytes(),str(path),'exec')
    if any(path.name.startswith('sample-') for path in (ROOT/'dist'/'assets').iterdir()):raise RuntimeError('Use the production frontend build, not the sample preview build.')
    output=output.resolve();output.parent.mkdir(parents=True,exist_ok=True)
    checksums={}
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
        for path in sorted(set(paths)):
            if not path.is_file():raise RuntimeError('Required release file is missing: '+str(path.relative_to(ROOT)))
            relative=path.relative_to(ROOT).as_posix()
            if path.is_symlink():raise RuntimeError('Symlinks are not allowed in a release.')
            content=path.read_bytes()
            archive.writestr('sasa-fits-line/'+relative,content)
            checksums[relative]=hashlib.sha256(content).hexdigest()
        archive.writestr('sasa-fits-line/FILE-CHECKSUMS.json',json.dumps(checksums,indent=2)+'\n')
    with zipfile.ZipFile(output) as archive:
        bad=archive.testzip()
        if bad:raise RuntimeError('Archive verification failed: '+bad)
        names=archive.namelist()
        if any(name.endswith(('/.env','.sqlite3','.dump','.pyc')) or '/.git/' in name or '/node_modules/' in name for name in names):raise RuntimeError('Private/local files found in archive')
    digest=hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix(output.suffix+'.sha256').write_text(digest+'  '+output.name+'\n',encoding='utf-8')
    print(json.dumps({'archive':str(output),'files':len(checksums),'sha256':digest,'size_bytes':output.stat().st_size}))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT.parent/'deliverables'/'SASA_FITS_LINE_HOST_PACKAGE.zip')
    args=parser.parse_args();package(args.output)
