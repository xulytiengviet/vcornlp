"""Small QA smoke seed: machine-verified arithmetic + unreviewed everyday questions.
Never inflate the one-million source-sentence count with synthetic QA tasks.
"""
import argparse
import json
from pathlib import Path
def rows():
    for i in range(1,101):
        a=i+7;b=(i*3)%17+1
        for op,val,word in [("add",a+b,"cộng"),("mul",a*b,"nhân")]:
            yield {"id":f"math-{op}-{i}","doc_id":f"math-{op}","split":"train",
              "question":f"{a} {word} {b} bằng bao nhiêu?","answers":[{"text":str(val)}],
              "answerable":True,"task":"math","origin":"deterministic-arithmetic-v1","review":"algorithm-verified",
              "evidence":[{"operator":op,"operands":[a,b],"result":val}]}
    facts=[
      ("Một phút có bao nhiêu giây?","60 giây."),
      ("Một giờ có bao nhiêu phút?","60 phút."),
      ("Một tuần có bao nhiêu ngày?","7 ngày."),
      ("Một năm thường có bao nhiêu ngày?","365 ngày."),
      ("Hình tam giác có bao nhiêu cạnh?","3 cạnh."),
      ("Hình vuông có bao nhiêu góc vuông?","4 góc vuông."),
      ("Một mét bằng bao nhiêu xăng-ti-mét?","100 xăng-ti-mét."),
      ("Một ki-lô-mét bằng bao nhiêu mét?","1.000 mét."),
      ("Một ki-lô-gam bằng bao nhiêu gam?","1.000 gam."),
      ("Số nào đứng ngay sau số 9?","10."),
      ("Từ trái nghĩa với cao là gì?","Thấp."),
      ("Từ trái nghĩa với nóng là gì?","Lạnh."),
      ("Câu hỏi tiếng Việt thường kết thúc bằng dấu gì?","Dấu hỏi chấm."),
      ("Chữ Quốc ngữ dùng hệ chữ viết nào?","Chữ cái Latinh."),
      ("Từ 'học sinh' có mấy âm tiết?","Hai âm tiết."),
      ("Mặt Trời là một ngôi sao hay một hành tinh?","Một ngôi sao."),
      ("Trái Đất quay quanh thiên thể nào?","Mặt Trời."),
      ("Đại dương nào có diện tích lớn nhất?","Thái Bình Dương."),
      ("Việt Nam thuộc khu vực nào của châu Á?","Đông Nam Á."),
      ("Thủ đô của Việt Nam là thành phố nào?","Hà Nội."),
      ("CPU là viết tắt của cụm từ tiếng Anh nào?","Central Processing Unit."),
      ("RAM là viết tắt của cụm từ tiếng Anh nào?","Random Access Memory."),
      ("Bàn phím thường được dùng để làm gì?","Nhập ký tự và lệnh."),
      ("Một byte gồm bao nhiêu bit?","8 bit."),
      ("Dữ liệu nào biểu diễn hai trạng thái 0 và 1?","Dữ liệu nhị phân."),
      ("Khi chưa biết đáp án, nên làm gì?","Nói rõ chưa biết và kiểm tra nguồn đáng tin cậy."),
    ]
    for i,(q,a) in enumerate(facts,1):
        yield {"id":f"general-{i}","doc_id":"general-review","split":"train","question":q,
          "answers":[{"text":a}],"answerable":True,"task":"general","origin":"AI-authored-fixture",
          "review":"needs-human-review","evidence":[{"type":"draft-no-external-reference","note":"Requires independent verification before training"}]}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("output");a=p.parse_args()
    with Path(a.output).open("w",encoding="utf-8") as f:
        for r in rows():f.write(json.dumps(r,ensure_ascii=False)+"\n")
