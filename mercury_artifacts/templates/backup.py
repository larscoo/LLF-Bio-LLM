"""Create a results archive after jobs have stopped; download it off Mercury."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tarfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New archive path outside the package directory')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    output = args.output.resolve()
    if output == root or root in output.parents:
        parser.error('Write the backup outside the package directory.')
    files = sorted(p for folder in ('project/experiments', 'runtime')
                   for p in (root / folder).rglob('*') if p.is_file()
                   and '__pycache__' not in p.parts and p.name != 'run.lock')
    files += [root / 'PACKAGE_INFO.json']
    if any(p.name in ('active_request.json', 'active_retry_request.json') for p in files):
        parser.error('An active/interrupted request marker exists. Inspect the run before backup.')
    if any(p.is_symlink() for p in files):
        parser.error('Symlinks are not supported in result backups.')
    hashes = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    # Exclusive creation protects existing backups. Hash again while packaging to
    # detect writes during collection; running jobs should be stopped beforehand.
    with output.open('xb') as stream:
        try:
            with tarfile.open(fileobj=stream, mode='w:gz', dereference=True) as archive:
                for path in files:
                    if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[str(path.relative_to(root))]:
                        raise RuntimeError('Results changed during backup: ' + str(path))
                    archive.add(path, arcname=str(path.relative_to(root)), recursive=False)
                import io
                data = (json.dumps({'created_at': datetime.now(timezone.utc).isoformat(),
                                    'files_sha256': hashes}, indent=2) + '\n').encode()
                info = tarfile.TarInfo('BACKUP_MANIFEST.json')
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
        except BaseException:
            output.unlink(missing_ok=True)
            raise
    print('Backup erstellt:', output)
    print('SHA256:', hashlib.sha256(output.read_bytes()).hexdigest())
    print('Jetzt auf deinen Mac herunterladen; eine Kopie auf Mercury überlebt keinen Reset.')


if __name__ == '__main__':
    main()
