from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from music_coach_data import models as m
from music_coach_data.catalog import load_catalog

class Command(BaseCommand):
    help = 'Validate Music Coach catalog; use --apply to insert missing rows. Never overwrite existing rows.'
    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--database', default='default')

    def handle(self, *args, **opts):
        data=load_catalog(); db=opts['database']
        counts={k:len(v) for k,v in data.items() if isinstance(v,list)}
        counts['voicings']=sum(len(c['voicings']) for c in data['chords'])
        counts['positions']=sum(len(v['frets']) for c in data['chords'] for v in c['voicings'])
        self.stdout.write(str(counts))
        if not opts['apply']:
            self.stdout.write('Dry run: catalog validated; no database changes.');return
        created=0;existing=0
        def put(model, keys, defaults):
            nonlocal created,existing
            obj,new=model.objects.using(db).get_or_create(**keys,defaults=defaults)
            created+=int(new);existing+=int(not new)
            # Giữ kết quả chuyên gia đã duyệt; dữ liệu cấu trúc mâu thuẫn thì từ chối, không âm thầm ghi đè.
            for k,v in defaults.items():
                if k in ('status','notes','guidance','instructions','license_note','name','title','definition','enabled'):continue
                if getattr(obj,k)!=v:
                    raise CommandError(f'Catalog drift: {model.__name__} {keys}, field={k}; resolve manually')
            return obj
        with transaction.atomic(using=db):
            inst={}
            for row in data['instruments']:
                inst[row['code']]=put(m.Instrument,{'code':row['code']},{k:v for k,v in row.items() if k!='code'})
            guitar=inst['guitar-acoustic']
            for c in data['chords']:
                chord=put(m.Chord,{'instrument':guitar,'symbol':c['symbol']},{k:c[k] for k in ('name','root_pc','intervals')})
                for v in c['voicings']:
                    voicing=put(m.Voicing,{'chord':chord,'code':v['code']},{k:val for k,val in v.items() if k!='code'})
                    for i,f in enumerate(v['frets']):
                        put(m.FingerPosition,{'voicing':voicing,'string':6-i},{'fret':f})
            for group,model in [('errors',m.ErrorType),('exercises',m.Exercise),('metrics',m.MetricDefinition),('datasets',m.Dataset),('models',m.ModelVersion)]:
                for row in data[group]:
                    keys={k:row[k] for k in ('code','version') if k in row}
                    defaults={k:v for k,v in row.items() if k not in keys}
                    if group=='exercises':defaults['instrument']=guitar
                    put(model,keys,defaults)
        self.stdout.write(self.style.SUCCESS(f'Created {created}; retained {existing}. No user records or media seeded.'))
