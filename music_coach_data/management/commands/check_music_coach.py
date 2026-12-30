"""Kiểm tra sẵn sàng, chỉ đọc; không chạy migration, nhận diện, duyệt hay ghi dữ liệu người dùng."""
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django.db import DatabaseError, connections
from pathlib import Path
from aiassist.music_coach.engine import CHORDS, ALTERNATIVES
from music_coach_data import models as m

class Command(BaseCommand):
    help = 'Verify SQL catalog and CV baseline agree (read-only).'
    def add_arguments(self, parser):
        parser.add_argument('--database', default='default')
    def handle(self, *args, **options):
        db=options['database']
        try:
            guitar=m.Instrument.objects.using(db).get(code='guitar-acoustic', enabled=True)
            if guitar.tuning != [40,45,50,55,59,64]:
                raise CommandError('Unexpected guitar tuning; review catalog.')
            for symbol, frets in CHORDS.items():
                chord=m.Chord.objects.using(db).get(instrument=guitar,symbol=symbol)
                shapes=[tuple(v) for v in m.Voicing.objects.using(db).filter(chord=chord).values_list('frets',flat=True)]
                for shape in [frets,*ALTERNATIVES.get(symbol,[])]:
                    if tuple(shape) not in shapes: raise CommandError(f'Baseline missing: {symbol} {shape}')
                for v in m.Voicing.objects.using(db).filter(chord=chord):
                    cells=list(m.FingerPosition.objects.using(db).filter(voicing=v).order_by('-string').values_list('string','fret'))
                    if cells != [(6-i,f) for i,f in enumerate(v.frets)]: raise CommandError(f'Voicing cells drift: {symbol}/{v.code}')
            counts={x.__name__:x.objects.using(db).count() for x in (m.Instrument,m.Chord,m.Voicing,m.FingerPosition,m.ErrorType,m.Exercise,m.MetricDefinition,m.Dataset,m.ModelVersion)}
            if not m.ModelVersion.objects.using(db).filter(code='music-coach-position',version='0.1.0').exists(): raise CommandError('Missing baseline model metadata')
        except (DatabaseError,m.Instrument.DoesNotExist,m.Chord.DoesNotExist) as exc:
            raise CommandError('Database not ready; check migrations and seed in your dev database.') from exc
        self.stdout.write(f'DB backend: {connections[db].vendor}; catalog counts: {counts}')
        self.stdout.write(self.style.SUCCESS('SQL catalog matches CV baseline; draft status does not imply expert approval.'))
        path=getattr(settings,'MUSIC_COACH_MODEL_PATH','')
        self.stdout.write(f'Feature enabled: {getattr(settings,"MUSIC_COACH_ENABLED",False) is True}; checkpoint exists: {bool(path and Path(path).is_file())}')
        self.stdout.write('No real inference performed; no practice history writes enabled.')
