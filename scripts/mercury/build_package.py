"""Build a checked Mercury snapshot from the tracked working-tree files."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile


def git(source, *args):
    return subprocess.check_output(['git', '-C', str(source), *args])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parents[2] / 'results/archives/LLF-Bio-LLM-mercury.tar.gz')
    parser.add_argument('--include', action='append', default=[], type=Path,
                        help='Explicit additional repository-relative file not yet tracked by Git.')
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    sidecar = output.with_name(output.name + '.sha256')
    if output.exists() or sidecar.exists():
        parser.error('Archive or checksum already exists; choose a fresh --output name.')
    output.parent.mkdir(parents=True, exist_ok=True)
    names = [Path(p.decode()) for p in git(source, 'ls-files', '-z').split(b'\0') if p]
    for name in args.include:
        if name.is_absolute() or '..' in name.parts:
            parser.error('--include requires repository-relative paths without ..')
        if name not in names:
            names.append(name)
    excluded = {'.git', '.venv', '.mercury-venv', '.idea', '__pycache__', '.DS_Store'}
    with tempfile.TemporaryDirectory(prefix='llf-mercury-build-') as temporary:
        package = Path(temporary) / 'LLF-Bio-LLM-mercury'
        project = package / 'project'
        project.mkdir(parents=True)
        included = []
        for name in names:
            if excluded.intersection(name.parts):
                continue
            path = source / name
            if path.is_symlink() or not path.is_file():
                raise ValueError('Tracked input is missing or a symlink: ' + str(name))
            target = project / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            included.append(str(name))
        for path in Path(__file__).with_name('templates').iterdir():
            if path.is_file():
                shutil.copy2(path, package / path.name)
                if path.name == 'ANLEITUNG.txt':
                    target = package / path.name
                    target.write_text(target.read_text().replace('LLF-Bio-LLM-mercury.tar.gz', output.name))
        info = {'created_at': datetime.now(timezone.utc).isoformat(),
                'git_commit': git(source, 'rev-parse', 'HEAD').decode().strip(),
                'git_status': git(source, 'status', '--short').decode().splitlines(),
                'project_file_count': len(included), 'model_weights_included': False,
                'explicit_additional_files': [str(p) for p in args.include],
                'snapshot': 'Tracked working-tree file contents and explicit additional files; no Git metadata or local environments.'}
        (package / 'PACKAGE_INFO.json').write_text(json.dumps(info, indent=2) + '\n')
        files = sorted(p for p in package.rglob('*') if p.is_file())
        checksums = ''.join(hashlib.sha256(p.read_bytes()).hexdigest() + '  ' + str(p.relative_to(package)) + '\n' for p in files)
        (package / 'SHA256SUMS').write_text(checksums)
        with output.open('xb') as stream:
            with tarfile.open(fileobj=stream, mode='w:gz') as archive:
                archive.add(package, arcname=package.name)
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    with sidecar.open('x') as stream:
        stream.write(digest + '  ' + output.name + '\n')
    print(output)
    print('Bytes:', output.stat().st_size)
    print('SHA256:', digest)


if __name__ == '__main__':
    main()
