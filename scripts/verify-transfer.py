"""Verify a byte-preserving prototype snapshot or transfer ZIP without running source."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile


def digest(stream):
    value = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b''):
        value.update(block)
    return value.hexdigest()


def safe_name(name):
    path = PurePosixPath(name)
    if not name or path.is_absolute() or '..' in path.parts or '\\' in name or ':' in name:
        raise ValueError('Unsafe transfer path')
    return path


def snapshot(root):
    root = Path(root).resolve()
    value = json.loads((root / 'snapshot.json').read_text(encoding='utf-8-sig'))
    if value['schema'] != 'ci-diagnosis-prototype-snapshot-v1':
        raise ValueError('Unknown snapshot schema')
    counts, identities = {}, set()
    for row in value['records']:
        name = row['sample_id']
        if len(safe_name(name).parts) != 1 or name in identities:
            raise ValueError('Duplicate or unsafe sample ID')
        identities.add(name)
        if set(row['files']) != {'manifest.json', 'input.json', 'reference.json', 'assessment.json'}:
            raise ValueError('Incomplete sample')
        folder = root / 'records' / name
        for relative, expected in row['files'].items():
            path = folder / relative
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                raise ValueError('Linked sample payload')
            with path.open('rb') as stream:
                if digest(stream) != expected:
                    raise ValueError('Sample hash mismatch: ' + name + '/' + relative)
        meta = json.loads((folder / 'manifest.json').read_text(encoding='utf-8-sig'))
        if meta['sample_id'] != name or meta['role'] != row['role']:
            raise ValueError('Identity or role mismatch')
        for kind in ('input', 'reference', 'assessment'):
            if meta[kind + '_sha256'] != row['files'][kind + '.json']:
                raise ValueError('Manifest payload binding mismatch')
        if set(json.loads((folder / 'input.json').read_text(encoding='utf-8-sig'))) != {'execution_log', 'code'}:
            raise ValueError('Input/reference boundary mismatch')
        counts[row['role']] = counts.get(row['role'], 0) + 1
    if counts != value['counts'] or value['final_selected'] != 0:
        raise ValueError('Prototype denominator changed')
    return {'status': 'verified', 'records': len(identities), 'counts': counts,
            'qualification': 'Byte integrity, identity and input boundary only; no gold/training approval.'}


def archive(path):
    with zipfile.ZipFile(path) as bundle:
        names = bundle.namelist()
        if len(names) != len(set(names)) or 'TRANSFER-MANIFEST.json' not in names:
            raise ValueError('Duplicate ZIP members or missing manifest')
        value = json.loads(bundle.read('TRANSFER-MANIFEST.json'))
        if value['schema'] != 'ci-diagnosis-transfer-part-v1':
            raise ValueError('Unknown transfer schema')
        expected = {'TRANSFER-MANIFEST.json'}
        for item in value['files']:
            name = item['archive_path']
            safe_name(name)
            if name in expected:
                raise ValueError('Duplicate manifest member')
            expected.add(name)
            if bundle.getinfo(name).file_size != item['bytes']:
                raise ValueError('Member size mismatch')
            with bundle.open(name) as stream:
                if digest(stream) != item['sha256']:
                    raise ValueError('Member hash mismatch: ' + name)
        if expected != set(names):
            raise ValueError('Unexpected ZIP members')
    return {'status': 'verified', 'package_id': value['package_id'], 'files': len(value['files']),
            'qualification': 'ZIP decompressed and every payload hash checked; no source execution.'}


def transfer_index(index_path, directory):
    index = json.loads(Path(index_path).read_text(encoding='utf-8-sig'))
    if index.get('schema') != 'ci-diagnosis-transfer-index-v1' or not index.get('parts'):
        raise ValueError('Unknown or empty transfer index')
    directory = Path(directory).resolve()
    names, packages, files = set(), set(), 0
    for item in index['parts']:
        name = item['filename']
        if len(safe_name(name).parts) != 1 or name in names or item['package_id'] in packages:
            raise ValueError('Duplicate or unsafe transfer part')
        names.add(name)
        packages.add(item['package_id'])
        path = directory / name
        if path.is_symlink() or not path.resolve().is_relative_to(directory):
            raise ValueError('Linked transfer part')
        if path.stat().st_size != item['bytes']:
            raise ValueError('ZIP size mismatch: ' + name)
        with path.open('rb') as stream:
            if digest(stream) != item['sha256']:
                raise ValueError('ZIP hash mismatch: ' + name)
        result = archive(path)
        if result['package_id'] != item['package_id'] or result['files'] != item['files']:
            raise ValueError('Transfer index/part identity mismatch')
        files += result['files']
    return {'status': 'verified', 'parts': len(names), 'files': files,
            'qualification': 'Every indexed ZIP and decompressed payload verified; no source/model run or automatic resume.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--snapshot', type=Path)
    group.add_argument('--archive', type=Path)
    group.add_argument('--index', type=Path)
    parser.add_argument('--directory', type=Path, help='Folder containing indexed ZIP files')
    args = parser.parse_args()
    if args.index and not args.directory:
        parser.error('--index requires --directory')
    result = (snapshot(args.snapshot) if args.snapshot else
              transfer_index(args.index, args.directory) if args.index else archive(args.archive))
    print(json.dumps(result, ensure_ascii=False))
