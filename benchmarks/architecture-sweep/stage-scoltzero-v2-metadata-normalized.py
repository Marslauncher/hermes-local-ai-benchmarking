"""Derive a Seppia-compatible header while retaining the immutable upstream draft."""
import hashlib
import json
from pathlib import Path
import shutil
import struct


ROOT = Path(__file__).resolve().parent
PIN = '442fe8f9fa198bbf45f0191f309c3f4d2019b592'
ORIGINAL_SHA = 'd1888cc10e72f61d7fbba43e3186a0a2f4cc6d069d6a01d609fab34351845c9f'


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def header(stream):
    length = struct.unpack('<Q', stream.read(8))[0]
    assert 0 < length < 10_000_000
    return json.loads(stream.read(length))


def main():
    source = ROOT / 'weights/seppia-draft-scoltzero-v2'
    target = ROOT / 'weights/seppia-draft-scoltzero-v2-metadata-normalized'
    receipt_path = ROOT / 'stage-scoltzero-v2-metadata-normalized.json'
    original = json.loads((ROOT / 'stage-scoltzero-draft-v2.json').read_text())
    assert original['status'] == 'verified' and original['draft_revision'] == PIN
    assert digest(source / 'model.safetensors') == ORIGINAL_SHA
    assert shutil.disk_usage(source).free > 2 * 2**30
    for item in original['files']:
        src = source / item['name']
        assert src.stat().st_size == item['size'] and digest(src) == item['sha256']
    target.mkdir(exist_ok=False)
    for name in ('config.json', 'configuration.json'):
        shutil.copy2(source / name, target / name)
    old_file = source / 'model.safetensors'
    new_file = target / 'model.safetensors'
    with old_file.open('rb') as src:
        old_header = header(src)
        assert '__metadata__' in old_header and old_header['__metadata__'] is None
        new_header = dict(old_header)
        new_header['__metadata__'] = {}
        encoded = json.dumps(new_header, separators=(',', ':'), ensure_ascii=False).encode()
        encoded += b' ' * (-len(encoded) % 8)
        payload = hashlib.sha256()
        with new_file.open('xb') as dest:
            dest.write(struct.pack('<Q', len(encoded)))
            dest.write(encoded)
            while block := src.read(8 * 1024 * 1024):
                payload.update(block)
                dest.write(block)
    with new_file.open('rb') as dest:
        parsed = header(dest)
        assert parsed == new_header
        assert hashlib.file_digest(dest, 'sha256').hexdigest() == payload.hexdigest()
    assert digest(old_file) == ORIGINAL_SHA
    records = [{'name': path.name, 'size': path.stat().st_size, 'sha256': digest(path)} for path in sorted(target.iterdir())]
    receipt = {'status': 'verified', 'draft_repository': original['draft_repository'], 'draft_revision': PIN,
               'source_sha256': ORIGINAL_SHA, 'tensor_payload_sha256': payload.hexdigest(), 'tensor_count': len(old_header) - 1,
               'transformation': 'Only null __metadata__ became an empty object; header length/padding normalized. Config and tensor payload are byte-identical, all tensor descriptors preserved.',
               'files': records}
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt), flush=True)


if __name__ == '__main__':
    main()
