"""Nơi lưu dữ liệu, chỉ chạy khi người dùng đồng ý. Không lưu ảnh hay âm thanh, không gọi ra ngoài.
Chỉ gọi từ mã máy chủ sau khi nhận diện xong; không mở thành API nhận dữ liệu thô.
"""
from django.db import transaction
from . import models as m

STATUSES={'position_match','position_difference','insufficient_evidence'}

def _authenticated(user):
    if not getattr(user,'is_authenticated',False) or not getattr(user,'pk',None):
        raise PermissionError('Authentication required')

def _key(value):
    if not isinstance(value,str) or not 1<=len(value)<=64 or not all(c.isascii() and (c.isalnum() or c in '-_') for c in value):
        raise ValueError('Invalid idempotency key')
    return value

def _cells(items):
    if not isinstance(items,list) or len(items)>24: raise ValueError('Invalid cell list')
    out=[]
    for row in items:
        if not isinstance(row,dict): raise ValueError('Invalid cell')
        s,f=row.get('string'),row.get('fret')
        if type(s) is not int or type(f) is not int or not 1<=s<=6 or not 1<=f<=24:
            raise ValueError('Invalid string/fret')
        out.append({'string':s,'fret':f})
    return out

@transaction.atomic
def begin_session(*,user,client_key,consent=False,exercise_code=None):
    _authenticated(user);_key(client_key)
    if consent is not True: raise PermissionError('Opt-in required to save practice history')
    instrument=m.Instrument.objects.get(code='guitar-acoustic',enabled=True)
    exercise=None
    if exercise_code is not None:
        exercise=m.Exercise.objects.get(code=exercise_code,instrument=instrument,status='approved')
    session,_=m.PracticeSession.objects.get_or_create(user=user,client_key=client_key,defaults={'instrument':instrument,'exercise':exercise})
    if session.instrument_id!=instrument.pk or session.exercise_id!=(exercise.pk if exercise else None):
        raise ValueError('Session key already used with different data')
    return session

@transaction.atomic
def save_position_result(*,user,session_id,client_key,result,consent=False):
    _authenticated(user);_key(client_key)
    if consent is not True: raise PermissionError('Opt-in required')
    session=m.PracticeSession.objects.select_for_update().get(pk=session_id,user=user)
    if session.ended_at is not None: raise ValueError('Session closed')
    if not isinstance(result,dict) or result.get('schema_version')!=1 or result.get('engine_version')!='0.1.0' or result.get('status') not in STATUSES:
        raise ValueError('Unsupported result contract')
    if result.get('contact_verified') is not False or result.get('audio_status')!='not_analyzed':
        raise ValueError('v0.1 does not verify contact or audio')
    chord=m.Chord.objects.get(instrument=session.instrument,symbol=result['target_chord'])
    if chord.symbol not in {'C','D','E','G','A','Am','Dm','Em'}: raise ValueError('Unsupported v0.1 chord')
    version=m.ModelVersion.objects.get(code='music-coach-position',version='0.1.0')
    # Bỏ tọa độ điểm ảnh gốc, ảnh, chữ nhập tự do và thông tin danh tính.
    evidence={'candidates':_cells(result['candidates']),'missing':_cells(result['missing']),
              'extra':_cells(result['extra']),'contact_verified':False,'audio_status':'not_analyzed'}
    values={'model_version':version,'target_chord':chord,'status':result['status'],'schema_version':1,'evidence':evidence}
    saved,_=m.AnalysisResult.objects.get_or_create(session=session,client_key=client_key,defaults=values)
    if any(getattr(saved,k)!=v for k,v in values.items()): raise ValueError('Result key already used with different data')
    # Ứng viên 2D chưa xác minh thì không gắn nhãn lỗi. Sau này chỉ thêm bằng chứng lỗi đã được duyệt.
    return saved

@transaction.atomic
def delete_practice_history(*,user):
    """Chỉ gọi sau khi giao diện hỏi xác nhận xóa riêng, rõ ràng."""
    _authenticated(user)
    m.PracticeSession.objects.filter(user=user).delete()
    m.LearningProfile.objects.filter(user=user).delete()
