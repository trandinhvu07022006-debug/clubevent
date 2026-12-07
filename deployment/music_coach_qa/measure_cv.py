"""Run the licensed photo manifest through real MediaPipe and the loopback API."""

import argparse
import base64
from collections import Counter
import hashlib
from http.client import HTTPConnection
import io
import json
import math
import os
from pathlib import Path
from statistics import median
import sys
import threading
from time import perf_counter_ns
from unittest.mock import patch
from urllib.request import Request, urlopen
from wsgiref.simple_server import make_server

from browser_check import COACH_PATH, CHECKOUT, QuietHandler


def photo_bytes(sample, directory):
    from PIL import Image, ImageOps

    path = directory / (sample['id'] + '.jpg')
    if not path.is_file():
        request = Request(sample['url'], headers={'User-Agent': 'KMG-Music-Coach-QA/1.0 (licensed photo evaluation)'})
        with urlopen(request, timeout=30) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != sample['sha256']:
            raise ValueError(f"Thumbnail checksum changed for sample {sample['id']}")
        path.write_bytes(data)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sample['sha256']:
        raise ValueError(f"Thumbnail checksum mismatch for sample {sample['id']}")
    with Image.open(io.BytesIO(data)) as photo:
        image = ImageOps.exif_transpose(photo).convert('RGB')
        image.thumbnail((960, 960))
    output = io.BytesIO()
    image.save(output, format='JPEG', quality=90)
    return output.getvalue()


def ms_since(start):
    return (perf_counter_ns() - start) / 1_000_000


def summary(values):
    ordered = sorted(values)
    return {'n': len(values), 'p50_ms': round(median(values), 2),
            'p95_ms': round(ordered[math.ceil(len(values) * .95) - 1], 2), 'max_ms': round(max(values), 2)}


def measure(args, samples):
    sys.path.insert(0, str(CHECKOUT))
    os.environ.update(DJANGO_SETTINGS_MODULE='config.settings_test', KMG_TEST_DB_ENGINE='sqlite',
                      MUSIC_COACH_ENABLED='1', MUSIC_COACH_MODEL_PATH=str(args.model))

    from django.conf import settings
    from django.contrib.auth import get_user_model
    from django.core.cache import cache
    from django.core.management import call_command
    from django.core.wsgi import get_wsgi_application
    from django.test import Client

    started = perf_counter_ns()
    import mediapipe
    from mediapipe.tasks.python import vision

    print('MediaPipe import (ms):', round(ms_since(started), 2), flush=True)
    print('Python:', sys.version.split()[0], 'MediaPipe:', mediapipe.__version__, flush=True)
    with args.model.open('rb') as checkpoint:
        print('Checkpoint SHA-256:', hashlib.file_digest(checkpoint, 'sha256').hexdigest(), flush=True)

    from aiassist.music_coach.detector import decode_jpeg, detect
    from aiassist.music_coach.geometry import Fretboard

    application = get_wsgi_application()
    call_command('migrate', interactive=False, verbosity=0)
    client = Client(enforce_csrf_checks=True)
    client.force_login(get_user_model().objects.create_user(username='music-coach-cv-qa'))
    if client.get(COACH_PATH).status_code != 200:
        raise RuntimeError('Cannot establish an authenticated session and CSRF cookie')
    session = client.cookies[settings.SESSION_COOKIE_NAME]
    csrf = client.cookies[settings.CSRF_COOKIE_NAME]
    headers = {'Content-Type': 'application/json', 'X-CSRFToken': csrf.value,
               'Cookie': f'{session.key}={session.value}; {csrf.key}={csrf.value}'}

    create = vision.HandLandmarker.create_from_options
    infer = vision.HandLandmarker.detect
    timing = {}

    def timed(stage, function, *arguments):
        start = perf_counter_ns()
        value = function(*arguments)
        timing[stage] = ms_since(start)
        return value

    def timed_create(options):
        return timed('init_ms', create, options)

    def timed_infer(model, image):
        result = timed('infer_ms', infer, model, image)
        timing['hands'] = [len(hand) for hand in result.hand_landmarks]
        return result

    rows = []
    with patch.object(vision.HandLandmarker, 'create_from_options', staticmethod(timed_create)), \
         patch.object(vision.HandLandmarker, 'detect', timed_infer), \
         make_server('127.0.0.1', 0, application, handler_class=QuietHandler) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for sample in samples:
                encoded = photo_bytes(sample, args.photos)
                timing.clear()
                record = {'id': sample['id'], 'target': sample['target'], 'api_status': None, 'verdict': None}
                if sample['corners'] is None:
                    detect(decode_jpeg(encoded), args.model)
                else:
                    Fretboard(sample['corners'])
                    body = json.dumps({'chord': sample['target'], 'corners': sample['corners'],
                                       'image': base64.b64encode(encoded).decode('ascii')}).encode()
                    # Keep this timing run off the throttling path. The Django suite checks 6+1 separately.
                    cache.clear()
                    connection = HTTPConnection('127.0.0.1', server.server_port, timeout=15)
                    try:
                        start = perf_counter_ns()
                        connection.request('POST', COACH_PATH + 'phan-tich/', body, headers)
                        response = connection.getresponse()
                        raw = response.read()
                        record.update(api_ms=ms_since(start), api_status=response.status)
                    finally:
                        connection.close()
                    if response.status == 200:
                        verdict = json.loads(raw)
                        if verdict['target_chord'] != sample['target'] or verdict['contact_verified'] or verdict['audio_status'] != 'not_analyzed':
                            raise ValueError(f"Unexpected evidence contract for sample {sample['id']}")
                        record.update(verdict=verdict['status'], candidates=len(verdict['candidates']),
                                      missing=verdict['missing'], extra=verdict['extra'])
                record.update(timing)
                rows.append(record)
                print(json.dumps(record, sort_keys=True), flush=True)
        finally:
            server.shutdown()
            worker.join()

    print('Hand counts:', sorted(Counter(len(row['hands']) for row in rows).items()), flush=True)
    print('Landmark counts:', sorted(Counter(count for row in rows for count in row['hands']).items()), flush=True)
    print('API status:', sorted(Counter(row['api_status'] for row in rows if row['api_status'] is not None).items()), flush=True)
    print('API verdicts:', sorted(Counter(row['verdict'] for row in rows if row['verdict'] is not None).items()), flush=True)
    for field in ('init_ms', 'infer_ms', 'api_ms'):
        print(field, json.dumps(summary([row[field] for row in rows if field in row])), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('manifest', 'photos', 'model'):
        parser.add_argument('--' + name, required=True, type=lambda value: Path(value).resolve())
    args = parser.parse_args()
    samples = json.loads(args.manifest.read_text(encoding='utf-8'))
    if len({sample['sha256'] for sample in samples}) != len(samples) or len(samples) < 20:
        parser.error('Expected at least 20 distinct photo checksums')
    args.photos.mkdir(parents=True, exist_ok=True)
    measure(args, samples)


if __name__ == '__main__':
    main()
