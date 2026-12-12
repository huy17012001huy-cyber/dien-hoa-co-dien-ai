"""Write the narration scripts of the long video set (specs/20, 22, 23) for voice_layout.py.

    python long_scripts.py
"""
import json, os

SPECS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'specs')


def S(id, *lines, **k):
    return dict(id=id, lines=[[x, None] if isinstance(x, str) else list(x) for x in lines], **k)


def cue(file, at, plus, vol):
    return dict(file=file, at=at, plus=plus, vol=vol)


def dump(name, d):
    json.dump(d, open(os.path.join(SPECS, name), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


WHOOSH, DING, POP = 'chuyen-canh_whoosh-nhanh.mp3', 'hien-chu_ding-3s.mp3', 'hien-chu_pop.mp3'
CTA = ('Tiến độ thi công Cơ Điện, chín ngày.', 'Tiến độ thi công Cơ Điện, 9 ngày')
FEE = ('Ống đúng màu, đúng hệ, đúng chỗ.', 'Ống đúng màu, đúng hệ, đúng chỗ.')   # (spoken, on screen)

dump('20-phim-dai.json', dict(voice='Hải Đăng', gap=0.7, tail=1.2, end_hold=4.0, timeline='../video/l1-timeline.js', sections=[
    S('open', 'Đây là một tầng công trình thật.', 'Năm hệ Cơ Điện, dựng trong Revit.', 'Phim này đi theo tiến độ thi công, từng ngày một.', lead=3.4),
    S('promise', ('Chín ngày thi công, mỗi ngày một phần việc.', '9 ngày thi công, mỗi ngày một phần việc.'),
      'Không phải ví dụ rời rạc.', 'Một tầng công trình thật, từ hệ đầu tiên đến hệ cuối cùng.', FEE, lead=0.6),
    S('air', 'Ngày đầu tiên là ngày khởi công.', 'Đội thi công nắm toàn bộ mặt bằng, rồi bắt tay lắp ống gió ngay trong ngày.', lead=0.8),
    S('air2', 'Từng đoạn ống nối vào nhau, thành tuyến gió chạy dọc công trình.',
      ('Đến mốc ngày hai, hệ ống gió đã xong: đúng hệ, đúng vị trí.', 'Đến mốc ngày 2, hệ ống gió đã xong: đúng hệ, đúng vị trí.'), lead=0.4),
    S('practice', ('Các ngày ba, năm, bảy và chín là ngày kiểm tra.', 'Các ngày 3, 5, 7 và 9 là ngày kiểm tra.'),
      'Phần vừa lắp được rà lại từng đoạn, trước khi sang hệ tiếp theo.', lead=0.5),
    S('chw', ('Ngày bốn là nước lạnh chiller, FCU, van và bảo ôn.', 'Ngày 4 là nước lạnh chiller, FCU, van và bảo ôn.'),
      'Đường cấp, đường hồi tách bạch, từng FCU nối vào hệ.', lead=0.5, tail=1.6),
    S('water', ('Ngày sáu là cấp thoát nước và thiết bị vệ sinh.', 'Ngày 6 là cấp thoát nước và thiết bị vệ sinh.'),
      'Từng hệ tách riêng, đường ống tới đúng thiết bị.', lead=0.3, tail=1.6),
    S('fireelec', ('Ngày tám là chữa cháy và điện.', 'Ngày 8 là chữa cháy và điện.'),
      'Đường ống, đầu phun, máng cáp, đèn, mỗi thứ nằm đúng chỗ của nó.', lead=0.3, tail=1.8),
    S('inside', 'Giờ thử đi vào bên trong công trình.', 'Kiến trúc và kết cấu lùi về màu xám, chỉ còn các hệ Cơ Điện nổi lên trên đầu bạn.',
      'Dọc hành lang, ống gió, ống nước, máng cáp đi chung một khoảng trần.', 'Trong từng phòng, mỗi FCU nối với đúng đường gió, đúng đường nước của nó.', lead=0.8, tail=1.8),
    S('parts', 'Cắt ra từng phần, bạn thấy các hệ nhường chỗ cho nhau như thế nào.', 'Đó là điều bản vẽ hai chiều khó cho bạn thấy hết.', lead=0.6, tail=2.0),
    S('outside', 'Ra bên ngoài, bật lại toàn bộ màu kiến trúc.', 'Đi một vòng quanh công trình, đây là trọn một tầng đã thi công xong.', lead=0.8, tail=4.0),
    S('result', ('Hết chín ngày, tầng công trình có đủ năm hệ Cơ Điện.', 'Hết 9 ngày, tầng công trình có đủ 5 hệ Cơ Điện.'),
      'Mỗi hệ một màu, đúng như filter trong Revit.', lead=0.4),
    S('cta', CTA, 'Mô hình Cơ Điện từ Revit, đúng màu filter của view.', FEE, lead=0.8),
], finish=dict(spec='20-phim-dai.spec.json', video='../renders/l1-wide.mp4', size=[1920, 1080], out='../final/20-phim-dung-hinh-dai-16x9.mp4',
               captions=dict(font_size=46, margin_v=110),
               variants=[dict(spec='20-phim-dai-9x16.spec.json', video='../renders/l1-tall.mp4', size=[1080, 1920], out='../final/20-phim-dung-hinh-dai-9x16.mp4',
                              captions=dict(font_size=52, margin_v=500))],
               sfx=[cue(WHOOSH, 'air', 0.1, 0.25), cue(WHOOSH, 'inside', 0.1, 0.25), cue(WHOOSH, 'outside', 0.1, 0.25), cue(DING, 'result', 0.1, 0.5)],
               bed=dict(file='../audio/bed-l1.wav', vol=0.2))))

dump('22-chu-dong-dai.json', dict(voice='Hải Đăng', gap=0.45, tail=0.6, end_hold=3.4, timeline='../video/l3-timeline.js', sections=[
    S('s1', 'Một tầng, năm hệ Cơ Điện.', 'Thi công theo thứ tự nào?', lead=0.8),
    S('s2', 'Bản vẽ thì phẳng.', 'Mô hình thì rõ.', lead=0.4),
    S('s3', 'Xem từng ngày.', ('Chín ngày thi công.', '9 ngày thi công.'), 'Một tầng công trình thật.', FEE, lead=0.5),
    S('d1', ('Ngày một. Khởi công.', 'Ngày 1. Khởi công.'), 'Nắm toàn bộ mặt bằng.', 'Lắp luôn ống gió.', lead=0.5),
    S('d2', ('Ngày hai. Xong hệ ống gió.', 'Ngày 2. Xong hệ ống gió.'), lead=0.3),
    S('d3', ('Ngày ba. Kiểm tra.', 'Ngày 3. Kiểm tra.'), lead=0.2),
    S('d4', ('Ngày bốn. Chiller và FCU.', 'Ngày 4. Chiller và FCU.'), 'Van và bảo ôn.', lead=0.3),
    S('d5', ('Ngày năm. Kiểm tra.', 'Ngày 5. Kiểm tra.'), lead=0.2),
    S('d6', ('Ngày sáu. Cấp thoát nước.', 'Ngày 6. Cấp thoát nước.'), 'Và thiết bị.', lead=0.3),
    S('d7', ('Ngày bảy. Kiểm tra.', 'Ngày 7. Kiểm tra.'), lead=0.2),
    S('d8', ('Ngày tám. Chữa cháy.', 'Ngày 8. Chữa cháy.'), 'Và điện.', lead=0.3),
    S('d9', ('Ngày chín. Kiểm tra.', 'Ngày 9. Kiểm tra.'), lead=0.2),
    S('in', 'Giờ, nhìn từ bên trong.', 'Kiến trúc để xám.', 'Cơ Điện nổi lên.', lead=0.9),
    S('in2', 'Ống gió dọc hành lang.', 'FCU trong từng phòng.', 'Mỗi hệ một màu.', 'Mỗi hệ một chỗ.', lead=0.4),
    S('out', 'Ra ngoài.', 'Bật màu kiến trúc.', lead=0.9, tail=2.2),
    S('s10', 'Cả một tầng công trình.', 'Đúng màu, đúng chỗ.', lead=0.3, tail=1.2),
    S('cta', CTA, FEE, lead=0.8),
], finish=dict(spec='22-chu-dong-dai.spec.json', video='../renders/l3-tall.mp4', size=[1080, 1920], out='../final/22-chu-dong-dai-9x16.mp4',
               variants=[dict(spec='22-chu-dong-dai-16x9.spec.json', video='../renders/l3-wide.mp4', size=[1920, 1080], out='../final/22-chu-dong-dai-16x9.mp4')],
               sfx=[cue(POP, 'd1', 0.45, 0.4), cue(WHOOSH, 'in', 0.2, 0.7), cue(WHOOSH, 'out', 0.2, 0.25), cue(DING, 's10', 0.2, 0.5)],
               bed=dict(file='../audio/bed-l3.wav', vol=0.2))))

dump('23-lo-trinh-dai.json', dict(voice='Hải Đăng', gap=0.7, tail=1.4, end_hold=4.0, timeline='../video/l4-timeline.js', sections=[
    S('intro', ('Tiến độ thi công Cơ Điện, chín ngày.', 'Tiến độ thi công Cơ Điện, 9 ngày.'),
      ('Chín ngày, xen kẽ giữa lắp đặt và kiểm tra.', '9 ngày, xen kẽ giữa lắp đặt và kiểm tra.'), FEE, lead=1.4),
    S('d1', ('Ngày một là ngày khởi công.', 'Ngày 1 là ngày khởi công.'), 'Đội thi công nhận mặt bằng, rồi bắt đầu lắp phần ống gió.', lead=0.7),
    S('d2', ('Ngày hai: hoàn thành hệ ống gió.', 'Ngày 2: hoàn thành hệ ống gió.'), 'Mốc đầu tiên: mô hình đã có một hệ đầy đủ.', lead=0.5),
    S('d3', ('Ngày ba là ngày kiểm tra.', 'Ngày 3 là ngày kiểm tra.'), 'Phần vừa lắp được rà lại, chỗ giao cắt được xử lý.', lead=0.5),
    S('d4', ('Ngày bốn: nước lạnh chiller, FCU, van và bảo ôn.', 'Ngày 4: nước lạnh chiller, FCU, van và bảo ôn.'), 'Sau mốc này, đường cấp, đường hồi đã nối tới từng FCU.', lead=0.5),
    S('d5', ('Ngày năm, kiểm tra tiếp.', 'Ngày 5, kiểm tra tiếp.'), 'Hai hệ trên cùng một tầng, nhường chỗ cho nhau.', lead=0.5),
    S('d6', ('Ngày sáu: cấp thoát nước và thiết bị vệ sinh.', 'Ngày 6: cấp thoát nước và thiết bị vệ sinh.'), 'Sau mốc này, từng hệ tách riêng, ống tới đúng thiết bị.', lead=0.5),
    S('d7', ('Ngày bảy, kiểm tra.', 'Ngày 7, kiểm tra.'), 'Mô hình lúc này đã có ba nhóm hệ thống.', lead=0.5),
    S('d8', ('Ngày tám: chữa cháy và điện.', 'Ngày 8: chữa cháy và điện.'), 'Đường ống, đầu phun, máng cáp và đèn vào đúng chỗ của chúng.', lead=0.5),
    S('d9', ('Ngày chín, ngày kiểm tra cuối cùng.', 'Ngày 9, ngày kiểm tra cuối cùng.'), 'Trọn một tầng Cơ Điện đã hoàn thành trên mô hình.', lead=0.5),
    S('inside', 'Đi vào bên trong, kiến trúc và kết cấu để màu xám.', 'Từng phần đã lắp hiện rõ, ngay trên đầu.', 'Hành lang, từng căn phòng, từng FCU, từng tuyến ống.', lead=0.9, tail=1.8),
    S('outside', 'Ra ngoài, bật đủ màu kiến trúc.', ('Đi một vòng quanh công trình: đây là tầng đã thi công xong sau chín ngày.', 'Đi một vòng quanh công trình: đây là tầng đã thi công xong sau 9 ngày.'), lead=0.8, tail=4.0),
    S('cta', CTA, 'Mô hình Cơ Điện từ Revit, đúng màu filter của view.', lead=0.6),
], finish=dict(spec='23-lo-trinh-dai.spec.json', video='../renders/l4-wide.mp4', size=[1920, 1080], out='../final/23-lo-trinh-dai-16x9.mp4',
               variants=[dict(spec='23-lo-trinh-dai-9x16.spec.json', video='../renders/l4-tall.mp4', size=[1080, 1920], out='../final/23-lo-trinh-dai-9x16.mp4')],
               sfx=[cue(POP, 'd1', 0.3, 0.4), cue(WHOOSH, 'inside', 0.1, 0.25), cue(WHOOSH, 'outside', 0.1, 0.25), cue(DING, 'cta', 0.1, 0.5)],
               bed=dict(file='../audio/bed-l4.wav', vol=0.2))))
