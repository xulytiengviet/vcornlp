"""Additional 74 authored everyday FAQs. Combined with qa_seed.py: exactly 100."""
from qa_seed import rows as seed
import argparse,json
from pathlib import Path
FACTS = """
Số chẵn nhỏ nhất không âm là số nào?|0.
Số nguyên tố nhỏ nhất là số nào?|2.
Mười nhân mười bằng bao nhiêu?|100.
Hình chữ nhật có bao nhiêu cạnh?|4 cạnh.
Hình tròn có bao nhiêu đỉnh?|Không có đỉnh.
Góc vuông bằng bao nhiêu độ?|90 độ.
Góc bẹt bằng bao nhiêu độ?|180 độ.
Một tá là bao nhiêu đơn vị?|12 đơn vị.
Một nửa của số 50 là bao nhiêu?|25.
Một lít bằng bao nhiêu mi-li-lít?|1.000 mi-li-lít.
Một tấn bằng bao nhiêu ki-lô-gam?|1.000 ki-lô-gam.
Một thế kỷ có bao nhiêu năm?|100 năm.
Một thiên niên kỷ có bao nhiêu năm?|1.000 năm.
Một ngày có bao nhiêu giờ?|24 giờ.
Năm nhuận có bao nhiêu ngày?|366 ngày.
Một năm có bao nhiêu tháng?|12 tháng.
Tháng hai năm thường có bao nhiêu ngày?|28 ngày.
Một quý có bao nhiêu tháng?|3 tháng.
Từ trái nghĩa với dài là gì?|Ngắn.
Từ trái nghĩa với nhanh là gì?|Chậm.
Từ trái nghĩa với sáng là gì?|Tối.
Từ trái nghĩa với rộng là gì?|Hẹp.
Từ trái nghĩa với mới là gì?|Cũ.
Từ trái nghĩa với đúng là gì?|Sai.
Từ trái nghĩa với lên là gì?|Xuống.
Từ trái nghĩa với mở là gì?|Đóng.
Từ trái nghĩa với khô là gì?|Ướt.
Từ trái nghĩa với trước là gì?|Sau.
Từ trái nghĩa với sạch là gì?|Bẩn.
Từ trái nghĩa với nặng là gì?|Nhẹ.
Từ trái nghĩa với gần là gì?|Xa.
Tiếng Việt có bao nhiêu thanh điệu theo mô tả chuẩn?|Sáu thanh điệu.
Dấu chấm thường dùng để làm gì?|Kết thúc câu trần thuật.
Dấu phẩy thường dùng để làm gì?|Ngăn cách các thành phần trong câu.
Danh từ thường chỉ gì?|Người, sự vật, hiện tượng hoặc khái niệm.
Động từ thường chỉ gì?|Hoạt động hoặc trạng thái.
Tính từ thường chỉ gì?|Đặc điểm hoặc tính chất.
Từ nhà cửa có bao nhiêu âm tiết?|Hai âm tiết.
Từ sách có bao nhiêu âm tiết?|Một âm tiết.
Từ học tập có bao nhiêu âm tiết?|Hai âm tiết.
Hành tinh nào gần Mặt Trời nhất?|Sao Thủy.
Hành tinh nào được gọi là hành tinh đỏ?|Sao Hỏa.
Vệ tinh tự nhiên của Trái Đất là gì?|Mặt Trăng.
Trái Đất có một vệ tinh tự nhiên lớn tên gì?|Mặt Trăng.
Nước đóng băng ở bao nhiêu độ C trong điều kiện tiêu chuẩn?|0 độ C.
Nước tinh khiết sôi ở bao nhiêu độ C tại áp suất khí quyển tiêu chuẩn?|100 độ C.
Cây xanh hấp thụ khí nào để quang hợp?|Khí carbon dioxide.
Bộ phận nào của cây thường hấp thụ nước từ đất?|Rễ.
Cơ quan nào bơm máu đi khắp cơ thể?|Tim.
Cơ quan nào chủ yếu giúp con người hô hấp?|Phổi.
Mắt có chức năng chính là gì?|Nhìn.
Tai có chức năng chính là gì?|Nghe.
Con ong tạo ra thực phẩm ngọt nào?|Mật ong.
Động vật nào thường kêu meo meo?|Mèo.
Động vật nào thường kêu gâu gâu?|Chó.
Cá thường hô hấp bằng bộ phận nào?|Mang.
Châu lục nào có diện tích lớn nhất?|Châu Á.
Đại dương nào nằm giữa châu Mỹ và châu Âu?|Đại Tây Dương.
Việt Nam có đường bờ biển hay không?|Có.
Quốc kỳ Việt Nam có nền màu gì?|Màu đỏ.
Ngôi sao trên quốc kỳ Việt Nam có màu gì?|Màu vàng.
Đơn vị tiền tệ chính thức của Việt Nam là gì?|Đồng Việt Nam.
Máy in dùng để làm gì?|In văn bản hoặc hình ảnh ra vật liệu in.
Màn hình máy tính dùng để làm gì?|Hiển thị thông tin.
Chuột máy tính dùng để làm gì?|Điều khiển con trỏ và tương tác.
Tệp TXT thường lưu loại dữ liệu nào?|Văn bản thuần.
Tệp CSV thường lưu dữ liệu theo dạng nào?|Dữ liệu dạng bảng phân tách bằng dấu phân cách.
URL dùng để làm gì?|Xác định địa chỉ một tài nguyên.
HTML thường dùng để làm gì?|Mô tả cấu trúc nội dung trang web.
CSS thường dùng để làm gì?|Định kiểu trình bày trang web.
SQLite là loại công cụ gì?|Hệ quản trị cơ sở dữ liệu quan hệ nhúng.
Git dùng để làm gì?|Quản lý phiên bản mã nguồn và tệp.
Mật khẩu mạnh có nên dùng lại ở nhiều tài khoản không?|Không.
Sao lưu dữ liệu có tác dụng gì?|Giúp khôi phục dữ liệu khi bản gốc bị mất hoặc hỏng.
"""
def rows():
    items=[x.split("|",1) for x in FACTS.strip().splitlines()]
    if len(items)!=74:raise ValueError(f"Expected 74 extra, found {len(items)}")
    for i,(q,a) in enumerate(items,27):
        yield {"id":f"general-{i}","doc_id":"general-v4","split":"train","question":q,"answers":[{"text":a}],"answerable":True,"task":"general","origin":"AI-authored-fixture","review":"needs-human-review","evidence":[{"type":"local-authored-unreviewed","note":"User-authorized local FAQ; not independent factual gold"}]}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("output");a=p.parse_args()
    Path(a.output).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows()),encoding="utf-8")
