"""Kiểm tra dữ liệu bằng Python thuần. Thế bấm ứng viên chưa phải do chuyên gia duyệt."""
import json
from pathlib import Path

PATH = Path(__file__).parent / 'data' / 'catalog_v1.json'

def load_catalog():
    data = json.loads(PATH.read_text(encoding='utf-8'))
    validate_catalog(data)
    return data

def validate_catalog(data):
    if data['schema_version'] != 1:
        raise ValueError('Unsupported catalog schema')
    def unique(rows, keys):
        ids = [tuple(r[k] for k in keys) for r in rows]
        if len(ids) != len(set(ids)):
            raise ValueError(f'Duplicate keys: {keys}')
    for group in ('instruments','errors','exercises','metrics'):
        unique(data[group], ('code',))
    for group in ('datasets','models'):
        unique(data[group], ('code','version'))
    unique(data['chords'], ('symbol',))
    tuning = next(r['tuning'] for r in data['instruments'] if r['code']=='guitar-acoustic')
    for instrument in data['instruments']:
        if len(instrument['tuning']) != instrument['string_count']:
            raise ValueError('Tuning length mismatch')
    symbols = {c['symbol'] for c in data['chords']}
    for chord in data['chords']:
        unique(chord['voicings'], ('code',))
        shapes=set()
        pcs={(chord['root_pc']+i)%12 for i in chord['intervals']}
        for v in chord['voicings']:
            f=v['frets']
            if len(f)!=len(tuning) or any(type(n) is not int or not -1<=n<=24 for n in f):
                raise ValueError(f'Invalid frets: {chord["symbol"]}')
            if tuple(f) in shapes or {(t+n)%12 for t,n in zip(tuning,f) if n>=0}!=pcs:
                raise ValueError(f'Invalid/duplicate pitches: {chord["symbol"]} {v["code"]}')
            if v['status']!='draft': raise ValueError('Seed voicings must be draft')
            shapes.add(tuple(f))
    for ex in data['exercises']:
        if not ex['targets'] or not set(ex['targets'])<=symbols:
            raise ValueError('Invalid exercise targets')
    return True
