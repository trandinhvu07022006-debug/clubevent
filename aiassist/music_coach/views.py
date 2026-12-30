"""Các điểm gọi cần đăng nhập và tự chọn bật; mỗi lần một ảnh, không lưu cơ sở dữ liệu, không gọi AI ngoài."""
import base64
import binascii
import json
from pathlib import Path
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import RequestDataTooBig
from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST
from core.security import is_rate_limited
from .detector import MAX_BYTES, DetectorUnavailable, decode_jpeg, detect, ready as detector_ready
from .engine import ALTERNATIVES, CHORDS, assess
from .geometry import Fretboard, point

MAX_BODY = 1_350_000


def enabled():
    return getattr(settings,'MUSIC_COACH_ENABLED',False) is True


# Bộ nhận diện bàn tay chạy trong trình duyệt, để hình từ camera không rời khỏi máy người dùng.
LIVE_FILES = {'bundle': 'vision_bundle.mjs', 'loader': 'vision_wasm_internal.js',
              'wasm': 'vision_wasm_internal.wasm', 'model': 'hand_landmarker.task'}


def live_enabled():
    """Chế độ trực tiếp là bản thử nghiệm nên có công tắc riêng, tắt mặc định."""
    return enabled() and getattr(settings,'MUSIC_COACH_LIVE_ENABLED',False) is True


def live_files():
    """Đường dẫn của bộ nhận diện; None khi máy chủ chưa cài đủ tệp."""
    folder = getattr(settings,'MUSIC_COACH_LIVE_ASSETS','')
    if not folder or not all((Path(folder)/name).is_file() for name in LIVE_FILES.values()):
        return None
    try:
        return {key: static(f'coach-live/{name}') for key,name in LIVE_FILES.items()}
    except ValueError:  # Chưa chạy collectstatic sau khi thêm tệp.
        return None


@never_cache
@require_GET
@login_required
def live_page(request):
    if not live_enabled():
        raise Http404
    files = live_files()
    page = render(request,'aiassist/music_coach_live.html',{'chords':list(CHORDS),'live_ready':files is not None,
        'live':{'files':files,'shapes':{name:[list(s) for s in (shape,*ALTERNATIVES.get(name,[]))] for name,shape in CHORDS.items()}}})
    # Trình duyệt tự chặn mọi kết nối ra ngoài máy chủ này, kể cả khi thư viện nhận diện muốn gửi số liệu đi nơi khác.
    page['Content-Security-Policy'] = "connect-src 'self'"
    return page


@never_cache
@require_GET
@login_required
def coach_page(request):
    if not enabled():
        raise Http404
    return render(request,'aiassist/music_coach.html',{'chords':list(CHORDS),'detector_ready':detector_ready(settings.MUSIC_COACH_MODEL_PATH),'live_enabled':live_enabled()})


@never_cache
@require_POST
@csrf_protect
def analyze(request):
    """Nhận một khung hình, tìm bàn tay và so với thế bấm; ảnh chỉ xử lý trong bộ nhớ, không lưu lại."""
    if not enabled():
        raise Http404
    if not request.user.is_authenticated:
        return JsonResponse({'error':'Cần đăng nhập.'},status=401)
    if is_rate_limited(request,scope='music_coach_image_v1',limit=6,window_seconds=60):
        return JsonResponse({'error':'Quá nhiều yêu cầu hoặc bộ giới hạn chưa sẵn sàng.'},status=429)
    try:
        if request.content_type != 'application/json':
            return JsonResponse({'error':'Chỉ nhận JSON.'},status=415)
        length=int(request.META.get('CONTENT_LENGTH') or 0)
        if not 0 < length <= MAX_BODY:
            return JsonResponse({'error':'Kích thước yêu cầu không hợp lệ.'},status=413)
        raw=request.body
        if len(raw)>MAX_BODY:
            return JsonResponse({'error':'Ảnh quá lớn.'},status=413)
        payload=json.loads(raw)
        if not isinstance(payload,dict):
            raise ValueError
        chord=payload.get('chord'); corners=payload.get('corners')
        if not isinstance(chord,str) or chord not in CHORDS:
            raise ValueError
        Fretboard(corners)
        tips=payload.get('fingers')
        if tips is not None:
            # Người dùng tự chỉ đầu ngón: chỉ cần tọa độ, ảnh không rời khỏi máy họ.
            if not isinstance(tips,list) or not 1<=len(tips)<=4:
                raise ValueError
            return JsonResponse(assess(chord,corners,tips=[point(tip) for tip in tips]),json_dumps_params={'allow_nan':False})
        encoded=payload.get('image')
        if not isinstance(encoded,str) or len(encoded)>((MAX_BYTES+2)//3)*4:
            raise ValueError
        image=decode_jpeg(base64.b64decode(encoded,validate=True))
    except RequestDataTooBig:
        return JsonResponse({'error':'Ảnh quá lớn.'},status=413)
    except (ValueError,TypeError,UnicodeError,binascii.Error,RecursionError):
        return JsonResponse({'error':'Ảnh, hợp âm hoặc 4 mốc hiệu chỉnh không hợp lệ.'},status=400)
    try:
        hands=detect(image,getattr(settings,'MUSIC_COACH_MODEL_PATH',''))
    except DetectorUnavailable:
        return JsonResponse({'error':'Máy chủ không nhận diện được bàn tay. Hãy bật “Tự chỉ đầu ngón” rồi phân tích lại.'},status=503)
    return JsonResponse(assess(chord,corners,hands),json_dumps_params={'allow_nan':False})
