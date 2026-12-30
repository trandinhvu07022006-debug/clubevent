"""Cổng xuất dữ liệu nghiên cứu: chỉ thông tin mô tả, không chép tệp hay danh tính người tham gia."""
from pathlib import PurePosixPath
import re
from .models import DatasetSample

ALLOWED_SPLITS={'train','validation','test'}

def safe_media_ref(value):
    if not isinstance(value,str) or not value or len(value)>255 or '\\' in value or ':' in value:
        raise ValueError('Require relative private-storage key')
    path=PurePosixPath(value)
    if path.is_absolute() or '..' in path.parts or str(path)!=value or str(path)=='.':
        raise ValueError('Unsafe storage key')
    return value

def reviewed_manifest(dataset,split):
    """Chỉ cho tác vụ nghiên cứu ngoại tuyến tin cậy. Quyền dùng bộ dữ liệu phải được duyệt độc lập.
    Bước nạp dữ liệu phía sau phải kiểm mã băm của tệp và nhãn trước khi huấn luyện.
    """
    if isinstance(dataset.research_config, dict) and dataset.research_config.get("source_type") == "synthetic":
        raise ValueError("Synthetic fixture cannot enter independent research export.")
    if split not in ALLOWED_SPLITS or dataset.status!='approved': raise ValueError('Dataset/split not approved')
    rows=DatasetSample.objects.filter(subject__dataset=dataset,subject__split=split,
        subject__consent_status='granted',review_status='approved').select_related('subject').order_by('pk')
    for row in rows.iterator():
        if not row.subject.consent_ref or not re.fullmatch('[a-f0-9]{64}',row.sha256):
            raise ValueError('Missing consent reference or SHA256')
        yield {'sample_key':row.sample_key,'subject_code':row.subject.subject_code,'split':split,
            'media_ref':safe_media_ref(row.media_ref),'sha256':row.sha256,'annotation':row.annotation}
