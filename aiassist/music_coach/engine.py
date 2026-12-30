"""So đầu ngón tay nhìn thấy với các thế bấm hợp âm mở, theo hướng thận trọng."""
from .geometry import Fretboard

VERSION = '0.1.0'
# Từ dây Mi trầm (dây 6) tới Mi cao (dây 1); -1 là không gảy, 0 là dây buông.
CHORDS = {
    'C': (-1,3,2,0,1,0), 'D': (-1,-1,0,2,3,2),
    'E': (0,2,2,1,0,0), 'G': (3,2,0,0,0,3),
    'A': (-1,0,2,2,2,0), 'Am': (-1,0,2,2,1,0),
    'Dm': (-1,-1,0,2,3,1), 'Em': (0,2,2,0,0,0),
}
# Thế bấm Sol mở khác. Bản thử này không có chặn dây hay thế bấm khác.
ALTERNATIVES = {'G': [(3,2,0,0,3,3)]}
FINGERS = {8:'trỏ', 12:'giữa', 16:'áp út', 20:'út'}


def assess(chord, corners, hands=(), tips=None):
    """`hands`: 21 điểm mỗi bàn tay do mô hình tìm. `tips`: đầu ngón do người dùng tự chỉ, dùng khi máy không có mô hình."""
    if not isinstance(chord,str) or chord not in CHORDS:
        raise ValueError('Unsupported chord')
    board = Fretboard(corners)
    response = {'schema_version':1, 'engine_version':VERSION, 'target_chord':chord,
                'status':'insufficient_evidence', 'candidates':[], 'missing':[], 'extra':[],
                'audio_status':'not_analyzed', 'contact_verified':False,
                'limitations':['Vị trí 2D không chứng minh dây được bấm, lực bấm hay âm thanh đúng.',
                               'Chỉ kiểm tra các thế bấm mở có trong danh mục, không kiểm tra dây buông/tịt.']}
    response['source'] = 'model' if tips is None else 'manual'
    if tips is None and (len(hands) != 1 or len(hands[0]) != 21):
        response['message'] = 'Cần đúng một bàn tay bấm đàn nhìn rõ. Hãy chụp lại.'
        return response
    observed=set(); unclear=[]
    fingers=[(name,hands[0][i]) for i,name in FINGERS.items()] if tips is None else [(f'số {i}',xy) for i,xy in enumerate(tips,1)]
    for name,xy in fingers:
        try:
            place=board.locate(xy)
        except (ValueError,TypeError):
            continue
        if not place:
            unclear.append(name)
        if place:
            s,f=place; observed.add(place)
            response['candidates'].append({'finger':name,'string':s,'fret':f,'x':float(xy[0]),'y':float(xy[1])})
    if tips is not None and unclear:
        response['message']=f"Điểm {', '.join(unclear)} nằm sát thanh phím, giữa hai dây hoặc ngoài ba ngăn đầu. Hãy xóa mốc và đặt lại."
        return response
    shapes=[CHORDS[chord], *ALTERNATIVES.get(chord,[])]
    required=[{(6-i,f) for i,f in enumerate(shape) if f>0} for shape in shapes]
    # Chọn thế bấm gần nhất đang hỗ trợ, không suy ra phải dùng ngón nào.
    target=min(required,key=lambda cells:len(cells-observed)+len(observed-cells))
    missing=target-observed; extra=observed-target
    response['missing']=[{'string':s,'fret':f} for s,f in sorted(missing,reverse=True)]
    response['extra']=[{'string':s,'fret':f} for s,f in sorted(extra,reverse=True)]
    if not missing and not extra:
        response['status']='position_match'
        response['message']='Các vị trí đầu ngón quan sát được khớp một thế bấm mẫu. Chưa xác nhận âm thanh.'
    elif extra:
        response['status']='position_difference'
        response['message']='Có vị trí đầu ngón khác mẫu. Kiểm tra lại; ngón có thể đang lơ lửng hoặc bị chiếu lệch.'
    else:
        response['message']='Chưa quan sát đủ vị trí cần thiết; không kết luận bấm sai.'
    return response
