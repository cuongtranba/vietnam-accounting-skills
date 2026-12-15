#!/usr/bin/env python3
"""Kiểm thử hồi quy: chạy từng script trên dữ liệu mẫu và đối chiếu con số đã biết.

    python evals/kiem_thu.py

Chạy được ở cả máy cá nhân lẫn CI. Không cần LibreOffice hay tesseract — chỉ kiểm phần
logic nghiệp vụ, là phần dễ hỏng âm thầm nhất khi sửa code.

Mỗi phép kiểm gắn với một cái bẫy cố ý cài trong dữ liệu mẫu, nên khi nó đỏ thì biết ngay
nghiệp vụ nào vừa vỡ, chứ không phải "có gì đó sai".
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
SCRIPTS = GOC / "skills" / "ke-toan-vn" / "scripts"
FIX = GOC / "evals" / "fixtures"
PY = sys.executable

loi: list[str] = []


def chay(*lenh: str) -> dict:
    kq = subprocess.run([PY, *lenh], capture_output=True, text=True)
    if kq.returncode != 0:
        raise SystemExit(f"Script lỗi: {' '.join(lenh)}\n{kq.stderr[-2000:]}")
    return json.loads(kq.stdout)


def _chuan(v):
    """Số tiền là Decimal, qua JSON thành chuỗi — so sánh phải chịu được cả hai kiểu."""
    if isinstance(v, str):
        try:
            return float(v)
        except ValueError:
            return v
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, list):
        return [_chuan(x) for x in v]
    return v


def kiem(ten: str, thuc_te, mong_doi) -> None:
    if _chuan(thuc_te) == _chuan(mong_doi):
        print(f"  ✅ {ten}")
    else:
        print(f"  ❌ {ten}: được {thuc_te!r}, mong đợi {mong_doi!r}")
        loi.append(ten)


print("Hóa đơn — XML + PDF, thuế suất 8% và KCT, MST sai checksum")
d = chay(str(SCRIPTS / "doc_hoa_don.py"), str(FIX / "hoa-don"))
t = d["tom_tat"]
kiem("đọc đủ 7 hóa đơn (5 XML + 2 PDF)", (t["so_hoa_don"], t["tu_xml"], t["tu_pdf"]), (7, 5, 2))
kiem("tổng tiền hàng", t["tong_tien_hang"], 145180000)
kiem("tổng tiền thuế", t["tong_tien_thue"], 12248000)
kiem("không có hóa đơn trùng số", t["hoa_don_trung"], [])
ts = {h["so_hd"]: h["thue_suat"] for h in d["chi_tiet"]}
kiem("giữ thuế suất 8%, không ép về 10%", ts["00000104"], 8.0)
kiem("giữ KCT, không quy thành 0%", ts["00000105"], "KCT")
mst_xau = [h for h in d["chi_tiet"] if "0100686200" in (h.get("canh_bao") or "")]
kiem("cảnh báo MST 0100686200 sai chữ số kiểm tra", len(mst_xau), 1)

print("\nMã số thuế")
d = chay(str(SCRIPTS / "kiem_tra_mst.py"), "0100109106", "0101243150", "0100686200")
kiem("2 hợp lệ, 1 nghi ngờ", d["tom_tat"], {"hop_le": 2, "nghi_ngo": 1})

print("\nĐối chiếu — thiếu, lệch tiền, ghi trùng")
d = chay(str(SCRIPTS / "doi_chieu.py"),
         str(FIX / "doi-chieu/bang_ke_ban_ra.csv"), str(FIX / "doi-chieu/so_chi_tiet_511.csv"),
         "--khoa-a", "so_hd", "--khoa-b", "so_chung_tu",
         "--tien-a", "tien_hang", "--tien-b", "phat_sinh_co")
t = d["tom_tat"]
kiem("1 hóa đơn có trong bảng kê mà thiếu ở sổ", t["so_chi_co_a"], 1)
kiem("không báo giả chiều ngược lại", t["so_chi_co_b"], 0)
kiem("phát hiện 1 dòng ghi trùng trong sổ", t["so_trung_lap_b"], 1)
kiem("hóa đơn thiếu đúng là 00000205", d["chi_co_a"][0]["khoa"], "205")
lech = {r["khoa"]: r["chenh_lech"] for r in d["lech_tien"]}
kiem("00000207 lệch đúng 900.000", lech.get("207"), "900000")
kiem("chênh lệch tổng giải thích được hết",
     "CÒN" not in t["doi_chieu_tong"]["ket_luan"], True)

print("\nHSDT — trích xuất và bắt lỗi số học")
d = chay(str(SCRIPTS / "doc_hsdt.py"), str(FIX / "goi-thau/hsdt"))
kiem("đọc đủ 4 bộ HSDT", d["tom_tat"]["so_nha_thau"], 4)
theo_ma = {nt["nha_thau"].split(" - ")[0]: nt for nt in d["nha_thau"]}
kiem("nhà thầu A chào thiếu 1 mặt hàng (7/8)", len(theo_ma["Nha thau A"]["danh_muc"]), 7)
kiem("bắt lỗi số học của nhà thầu B",
     sum(1 for x in theo_ma["Nha thau B"]["danh_muc"] if x.get("loi_so_hoc")), 1)
kiem("đọc thư giảm giá của nhà thầu C",
     theo_ma["Nha thau C"]["gia_giam"]["gia_tri"], "35448180")
kiem("đọc hiệu lực bảo đảm dự thầu của D",
     theo_ma["Nha thau D"]["bao_lanh_hieu_luc_den"]["gia_tri"], "2026-10-15")
kiem("mọi trường trích được đều có nguồn trang",
     all(theo_ma["Nha thau A"][k]["nguon_trang"] for k in ("gia_du_thau", "mst")), True)

print("\nChấm kỹ thuật — phân biệt sai lệch khách quan với việc cần người xem")
tmp = Path("/tmp/kt_kiem_thu")
tmp.mkdir(exist_ok=True)
d = chay(str(SCRIPTS / "cham_ky_thuat.py"), str(FIX / "goi-thau/hsdt"),
         "--yeu-cau", str(FIX / "goi-thau/yeu_cau_ky_thuat.csv"),
         "--ra", str(tmp / "phieu.xlsx"))
theo = d["tom_tat"]["theo_nha_thau"]
lay = lambda ma, k: next(v[k] for n, v in theo.items() if n.startswith(f"Nha thau {ma}"))  # noqa: E731
kiem("C: RAM 8GB < 16GB bị bắt bằng số học", lay("C", "thap_hon"), 1)
kiem("B: thiếu hẳn tiêu chí bảo hành", lay("B", "thieu_du_lieu"), 1)
kiem("D: xuất xứ khác loại → để người xem, không tự loại", lay("D", "thap_hon"), 0)
kiem("không tự điền kết luận cho tiêu chí nào",
     all(h["ket_luan"] == "" for h in d["chi_tiet"]), True)

print("\nGiá đánh giá — thứ tự tính và ảnh hưởng của bước kỹ thuật")
d = chay(str(SCRIPTS / "doc_hsdt.py"), str(FIX / "goi-thau/hsdt"), "--ra", str(tmp / "h.json"))
d = chay(str(SCRIPTS / "so_sanh_thau.py"), str(tmp / "h.json"),
         "--danh-muc", str(FIX / "goi-thau/danh_muc_hsmt.csv"))
g = {r["Nhà thầu"].split(" - ")[0]: r for r in d["tong_hop"]}
kiem("sửa lỗi của B đúng -650.000", g["Nha thau B"]["Giá trị sửa lỗi"], "-650000")
kiem("giảm giá của C trừ SAU sửa lỗi và hiệu chỉnh",
     g["Nha thau C"]["Giá đánh giá (G)"], "1146157820")
kiem("chưa có kết quả kỹ thuật thì phải cảnh báo",
     any("kỹ thuật" in c for c in d["tom_tat"]["canh_bao_chung"]), True)
kiem("hiệu chỉnh dùng đơn giá CAO NHẤT (của C), không phải thấp nhất",
     next(r["Thành tiền"] for r in d["doi_chieu_danh_muc"] if r["Tình trạng"] == "CHÀO THIẾU"),
     "73542000")

# Tổ chuyên gia kết luận C không đạt -> C rời nhóm vượt kỹ thuật -> đơn giá hiệu chỉnh đổi
import openpyxl  # noqa: E402

wb = openpyxl.load_workbook(tmp / "phieu.xlsx")
ws = wb["Phieu cham ky thuat"]
hdr = {str(c.value).strip(): int(c.column or 0) for c in ws[3]}
for r in range(4, ws.max_row + 1):
    nt = str(ws.cell(row=r, column=hdr["nha_thau"]).value or "")
    ws.cell(row=r, column=hdr["ket_luan"]).value = (
        "Không đạt" if nt.startswith("Nha thau C") else "Đạt")
wb.save(tmp / "phieu.xlsx")

d = chay(str(SCRIPTS / "so_sanh_thau.py"), str(tmp / "h.json"),
         "--danh-muc", str(FIX / "goi-thau/danh_muc_hsmt.csv"),
         "--ket-qua-ky-thuat", str(tmp / "phieu.xlsx"))
kiem("C bị loại khỏi nhóm vượt kỹ thuật",
     [x.split(" - ")[0] for x in d["tom_tat"]["ky_thuat"]["khong_vuot"]], ["Nha thau C"])
kiem("đơn giá hiệu chỉnh tụt xuống mức của D",
     next(r["Thành tiền"] for r in d["doi_chieu_danh_muc"] if r["Tình trạng"] == "CHÀO THIẾU"),
     "70686000")
kiem("C không còn trong bảng xếp hạng",
     [x["nha_thau"].split(" - ")[0] for x in d["tom_tat"]["xep_hang_so_bo"]],
     ["Nha thau B", "Nha thau D", "Nha thau A"])

print("\nKhoản 4 Điều 31 — đơn giá THẤP NHẤT cho nhà thầu xếp hạng nhất (ngược chiều khoản 2)")
# Dữ liệu dựng tay (không qua doc_hsdt.py): NT Thang chào thiếu 'Muc X' (10 cái), nhưng giá dự
# thầu đủ thấp để vẫn xếp hạng nhất SAU KHI bị cộng hiệu chỉnh bằng đơn giá CAO NHẤT (300, của
# NT Ba) theo khoản 2. Khoản 4 phải dùng đơn giá THẤP NHẤT (200, của NT Hai) khi tính giá đề
# nghị trúng thầu — một con số khác, thấp hơn, cho đúng nhà thầu đó.
d = chay(str(SCRIPTS / "so_sanh_thau.py"), str(FIX / "goi-thau/khoan4_hsdt.json"),
         "--danh-muc", str(FIX / "goi-thau/khoan4_danh_muc.csv"))
g = {r["Nhà thầu"]: r for r in d["tong_hop"]}
kiem("NT Thang xếp hạng nhất dù chào thiếu", g["NT Thang"]["Xếp hạng sơ bộ"], 1)
kiem("giá đánh giá (G) dùng đơn giá CAO NHẤT (300×10=3000 cộng vào 10000)",
     g["NT Thang"]["Giá đánh giá (G)"], "13000")
kiem("giá đề nghị trúng thầu dự kiến dùng đơn giá THẤP NHẤT (200×10=2000 cộng vào 10000)",
     g["NT Thang"]["Giá đề nghị trúng thầu (dự kiến, khoản 4 Điều 31)"], "12000")
kiem("nhà thầu không xếp hạng nhất thì không có giá đề nghị trúng thầu dự kiến",
     (g["NT Hai"]["Giá đề nghị trúng thầu (dự kiến, khoản 4 Điều 31)"],
      g["NT Ba"]["Giá đề nghị trúng thầu (dự kiến, khoản 4 Điều 31)"]), (None, None))
kiem("NT Tu chào 'Muc X' nhưng thiếu đơn giá riêng -> suy từ thành tiền (2500/10=250), có cảnh báo",
     any(c["Nhà thầu"] == "NT Tu" and c["Loại"] == "Đơn giá suy từ thành tiền"
         for c in d["canh_bao"]), True)
kiem("dòng 'Có chào' của NT Tu hiện đơn giá đã suy ra, không bỏ trống",
     next(r["Đơn giá"] for r in d["doi_chieu_danh_muc"]
          if r["Nhà thầu"] == "NT Tu" and r["Tình trạng"] == "Có chào"), "250")
kiem("đơn giá suy ra của NT Tu (250) nằm giữa 200-300 nên không đổi cao/thấp nhất dùng chung",
     (g["NT Thang"]["Giá đánh giá (G)"],
      g["NT Thang"]["Giá đề nghị trúng thầu (dự kiến, khoản 4 Điều 31)"]), ("13000", "12000"))
kiem("NT Nam có thành tiền nhưng thiếu số lượng -> cảnh báo nêu đúng lý do, không nói chung chung",
     any(c["Nhà thầu"] == "NT Nam" and c["Loại"] == "Thiếu đơn giá dòng đã chào"
         and "thiếu số lượng" in c["Nội dung"] and "2000" in c["Nội dung"]
         for c in d["canh_bao"]), True)
kiem("NT Tam có số lượng là chuỗi '0' -> không chia cho 0, không sập báo cáo (script đã chạy tới đây)",
     next(r["Đơn giá"] for r in d["doi_chieu_danh_muc"]
          if r["Nhà thầu"] == "NT Tam" and r["Tình trạng"] == "Có chào"), None)

print("\nThiếu số lượng yêu cầu trong HSMT — không bịa = 1, và KHÔNG xếp hạng khi chưa định giá được")
# HSMT không đọc được số lượng của 'Muc Z'; NT Rot chào thiếu mặt hàng này và không có cách nào
# định giá phần chào thiếu đó. Giá dự thầu riêng của NT Rot rẻ hơn NT Hai2 nhiều, nhưng vì phần
# chưa định giá được CÓ THỂ đổi thứ hạng thật, NT Rot phải bị loại khỏi bảng xếp hạng — không
# được ngầm coi phần thiếu đó bằng 0 rồi vẫn công bố NT Rot xếp hạng nhất.
d = chay(str(SCRIPTS / "so_sanh_thau.py"), str(FIX / "goi-thau/soluong_thieu_hsdt.json"),
         "--danh-muc", str(FIX / "goi-thau/soluong_thieu_danh_muc.csv"))
g = {r["Nhà thầu"]: r for r in d["tong_hop"]}
kiem("dòng CHÀO THIẾU của 'Muc Z' không có Thành tiền vì thiếu số lượng, không bịa = 1",
     next(r["Thành tiền"] for r in d["doi_chieu_danh_muc"] if r["Tình trạng"] == "CHÀO THIẾU"),
     None)
kiem("cảnh báo nêu rõ thiếu số lượng, không âm thầm bỏ qua",
     any("số lượng" in c["Nội dung"] for c in d["canh_bao"]
         if c["Loại"] == "Thiếu dữ liệu để hiệu chỉnh"), True)
kiem("NT Rot KHÔNG được xếp hạng vì còn hạng mục chào thiếu chưa định giá được",
     g["NT Rot"]["Xếp hạng sơ bộ"], None)
kiem("NT Hai2 (không có gì chưa xác định) được xếp hạng nhất thay vào đó",
     g["NT Hai2"]["Xếp hạng sơ bộ"], 1)
kiem("có cảnh báo giải thích vì sao NT Rot chưa được xếp hạng",
     any(c["Nhà thầu"] == "NT Rot"
         and c["Loại"] == "Chưa xếp hạng — sai lệch chưa định giá được" for c in d["canh_bao"]),
     True)
kiem("thiếu số lượng thì KHÔNG công bố giá đề nghị trúng thầu dự kiến (thà để trống còn hơn sai)",
     g["NT Rot"]["Giá đề nghị trúng thầu (dự kiến, khoản 4 Điều 31)"], None)

print("\nBộ nhớ — hạn dùng và bản lưu trữ")
bn = str(SCRIPTS / "bo_nho.py")
import os  # noqa: E402

os.environ["KE_TOAN_VN_HOME"] = str(tmp / "bo-nho")
subprocess.run([PY, bn, "ghi", "--loai", "phap-ly", "--chu-de", "Thu nghiem",
                "--nguon", "https://vanban.chinhphu.vn/x", "--noi-dung", "Mức cũ 500 triệu."],
               capture_output=True, check=True)
subprocess.run([PY, bn, "ghi", "--loai", "phap-ly", "--chu-de", "Thu nghiem",
                "--nguon", "https://vanban.chinhphu.vn/y", "--noi-dung", "Mức mới 1 tỷ."],
               capture_output=True, check=True)
d = chay(bn, "tra", "thu nghiem")
kiem("tra cứu chỉ trả bản hiện hành, bỏ qua bản lưu trữ .cu-", d["so_ghi_chu"], 1)
kiem("nội dung là bản mới", "1 tỷ" in d["ghi_chu"][0]["noi_dung"], True)
kiem("ghi chú còn hạn thì không cần tra web", d["can_tra_web"], False)

print("\nBộ nhớ — khớp chặt, không khớp lẻ từ")
subprocess.run([PY, bn, "ghi", "--loai", "phap-ly", "--chu-de", "Uu dai hang hoa xuat xu Viet Nam",
                "--van-ban", "NĐ 214/2025/NĐ-CP", "--nguon", "https://vanban.chinhphu.vn/z",
                "--noi-dung", "Ưu đãi hàng hóa xuất xứ Việt Nam trong đấu thầu."],
               capture_output=True, check=True)
d = chay(bn, "tra", "thuế suất thuế tiêu thụ đặc biệt rượu bia 2027")
kiem("câu hỏi không liên quan thì vẫn phải tra web", (d["can_tra_web"], d["so_ghi_chu"] <= 3),
     (True, True))
d = chay(bn, "tra", "ưu đãi hàng hóa xuất xứ Việt Nam Nghị định 214/2025")
kiem("hỏi đúng số hiệu văn bản mà ghi chú còn hạn nêu: không cần tra web, ghi chú đó đứng đầu",
     (d["can_tra_web"], d["ghi_chu"][0]["chu_de"]),
     (False, "Uu dai hang hoa xuat xu Viet Nam"))
d = chay(bn, "tra", "ưu đãi hàng hóa xuất xứ Việt Nam Nghị định 99/2026")
kiem("cùng chủ đề nhưng số hiệu văn bản khác thì phải tra web", d["can_tra_web"], True)

print("\nQuy trình định kỳ — tách theo khoa")
import shutil  # noqa: E402

QT = FIX / "quy-trinh"
qt_home = tmp / "quy-trinh-home"
shutil.rmtree(qt_home, ignore_errors=True)
shutil.copytree(QT / "home", qt_home)
qt_ra = tmp / "quy-trinh-ra"
shutil.rmtree(qt_ra, ignore_errors=True)
quy_trinh = str(SCRIPTS / "quy_trinh.py")


def chay_qt(*lenh: str) -> tuple[int, dict]:
    """Chạy quy_trinh.py; khác chay(): mã thoát khác 0 là một kết quả cần kiểm, không phải lỗi."""
    kq = subprocess.run([PY, quy_trinh, "--home", str(qt_home), *lenh],
                        capture_output=True, text=True)
    try:
        return kq.returncode, json.loads(kq.stdout)
    except json.JSONDecodeError:
        raise SystemExit(f"quy_trinh.py không trả JSON: {' '.join(lenh)}\n{kq.stderr[-2000:]}")


ma, d = chay_qt("chay", "tach-tai-san", str(QT / "so-tai-san.xlsx"), "--ky", "T09.2026",
                "--ra-thu-muc", str(qt_ra))
t = {n["sheet"]: (n["so_dong"], n["tong"]["Tháng 9/2026"]) for n in d["ket_qua"][0]["nhom"]}
kiem("gom đúng dòng theo khoa: khớp bỏ qua hoa/thường, dấu cách; một khoa nhiều tên gọi",
     t, {"K. MẮT": (3, 1_000_000), "K. NỘI TIẾT": (1, 100_000), "VI SINH": (2, 500_000),
         "K. NGOẠI TK": (0, 0)})
kiem("khoa trong quy trình mà kỳ này không có dòng nào thì được báo ra",
     d["ket_qua"][0]["gia_tri_khong_co_trong_du_lieu"], ["K. NGOẠI TK"])
ws = openpyxl.load_workbook(qt_ra / "TACH-T09.2026.xlsx")["K. MẮT"]
kiem("đánh lại STT nhưng mã ghép từ STT cũ giữ nguyên", (ws["A4"].value, ws["E4"].value),
     (1, "2-TS02"))
kiem("công thức trong dòng được dời theo dòng mới", ws["F6"].value, "=D6/12")
kiem("cột ghi chú không có tiêu đề vẫn được mang theo", ws["G5"].value, "điều chuyển từ kho")
kiem("dòng tổng dùng SUBTOTAL để SUBTOTAL cả cột ở phần đầu không cộng trùng",
     str(ws["F7"].value).startswith("=SUBTOTAL(9,"), True)
ma, d = chay_qt("chay", "tach-tai-san", str(QT / "so-tai-san.xlsx"), "--ra-thu-muc", str(qt_ra))
kiem("tên cột theo tháng mà thiếu --ky thì dừng, không đoán tháng",
     (ma, "--ky" in d.get("thong_diep", "")), (1, True))

print("\nQuy trình định kỳ — lọc bản kết xuất")
ma, d = chay_qt("chay", "loc-doanh-thu", str(QT / "DT-09.xlsx"), str(QT / "YHCT-09.xlsx"),
                "--ra-thu-muc", str(qt_ra))
kq = {Path(k["nguon"]).name: k for k in d["ket_qua"]}
k = kq["DT-09.xlsx"]
kiem("mỗi quy tắc loại đúng dòng của nó, ngoại lệ được giữ",
     (k["so_dong_giu"], k["tong_tien_giu"], k["ly_do_bo"]),
     (2, 130_000, {"Quy tắc 1": 1, "Quy tắc 2": 1, "Quy tắc 3": 1, "Quy tắc 4": 1}))
k = kq["YHCT-09.xlsx"]
kiem("biến thể theo tên file: YHCT giữ dòng Y học cổ truyền",
     (k["bien_the"], k["so_dong_giu"], k["tong_tien_giu"]), ("YHCT", 3, 200_000))
ma, d = chay_qt("chay", "loc-doanh-thu", str(QT / "DT-10.xlsx"), "--ra-thu-muc", str(qt_ra))
kiem("giá trị chưa từng gặp (MADT 17) thì dừng để hỏi, không ghi file nào",
     (ma, d.get("gia_tri_moi"), (qt_ra / "LOC-DT-10.xlsx").exists()), (2, {"MADT": ["17"]}, False))
ma, d = chay_qt("chay", "loc-doanh-thu", str(QT / "DT-10.xlsx"), "--ra-thu-muc", str(qt_ra),
                "--chap-nhan-gia-tri-moi")
kiem("kế toán xác nhận giá trị mới thì chạy tiếp", (ma, d["ket_qua"][0]["so_dong_giu"]), (0, 3))
ma, d = chay_qt("chay", "loc-doanh-thu", str(QT / "DT-11.xlsx"), "--ra-thu-muc", str(qt_ra))
kiem("bố cục cột khác lần chạy trước thì cảnh báo", d["bo_cuc_thay_doi"][0]["them"], ["GHICHU"])
sai = tmp / "sai-chinh-ta.toml"
sai.write_text('loai = "loc"\n[[quy_tac]]\nma = "1"\nkhii = { A = { bang = ["x"] } }\n',
               encoding="utf-8")
ma, d = chay_qt("kiem", str(sai))
kiem("gõ sai tên khoá trong quy trình bị từ chối thay vì lặng lẽ không chạy", ma, 1)

print("\nQuy trình định kỳ — đối chiếu hai nguồn")
ma, d = chay_qt("chay", "doi-chieu-gop", "--a", str(QT / "vien-phi.xlsx"),
                "--b", str(QT / "xuat-kho.xlsx"), "--ra-thu-muc", str(qt_ra))
k = d["ket_qua"][0]
kiem("cộng theo khoá sau khi loại dòng, chỉ ra cặp chi tiết lệch",
     (k["tong_a"], k["tong_b"], k["lech"][0]["khoa"], k["lech"][0]["cap_lech"]),
     (16, 17, "Hồng cầu 350 ml", [{"chi_tiet": "102", "a": 1, "b": 2}]))
ws = openpyxl.load_workbook(qt_ra / "DC-GOP.xlsx").worksheets[0]
kiem("giữ thứ tự dòng của mẫu, khoá mới nối ở cuối và được báo",
     ([ws.cell(r, 1).value for r in range(2, 6)], "Huyết tương 200 ml" in d["canh_bao"][0]),
     (["Hồng cầu 350 ml", "Tiểu cầu 250 ml", "Tủa lạnh 50 ml", "Huyết tương 200 ml"], True))
ma, d = chay_qt("chay", "doi-chieu-tung-dong", "--a", str(QT / "ban-may.xlsx"),
                "--b", str(QT / "ban-tay.xlsx"), "--ra-thu-muc", str(qt_ra))
kiem("mỗi dòng B chỉ ghép một lần; '007' và '7' là hai bệnh nhân khác nhau",
     d["ket_qua"][0]["theo_ket_qua"], {"KHỚP": 1, "CHỈ CÓ A": 1, "LỆCH": 1, "CHỈ CÓ B": 1})

print()
print("Khám file Excel — sheet ẩn, tiêu đề không ở dòng 1, công thức chưa tính, file khoá")
d = chay(str(SCRIPTS / "kham_xlsx.py"), str(FIX / "excel-bay"))
kiem("file khoá ~$ bị bỏ qua, không khám như dữ liệu", (len(d["tep"]), d["bo_qua_file_khoa"]),
     (1, ["~$doanh_thu_khoa.xlsx"]))
f = d["tep"][0]
sh = {s["ten"]: s for s in f["sheet"]}
kiem("sheet ẩn sâu được báo", sh["Kangatang"]["trang_thai"], "veryHidden")
kiem("dòng tiêu đề thật là dòng 4", (sh["DOANH THU"]["dong_tieu_de"], sh["DOANH THU"]["tieu_de"]),
     (4, ["STT", "Khoa", "Số lượt", "Doanh thu"]))
kiem("2 ô công thức chưa có giá trị tính sẵn", sh["DOANH THU"]["cong_thuc_chua_co_gia_tri"], 2)
kiem("cảnh báo file đang mở và sheet ẩn",
     sum(1 for c in f["canh_bao"] if "~$" in c or "Kangatang" in c), 2)
kiem("không in dòng dữ liệu nào ra JSON", "4350000" in json.dumps(d), False)
d = chay(str(SCRIPTS / "kham_xlsx.py"), str(FIX / "dien-ghi-chu" / "bang_chi_dinh.xlsx"))
kiem("công thức có giá trị tính sẵn thì không cảnh báo",
     d["tep"][0]["sheet"][0]["cong_thuc_chua_co_gia_tri"], 0)

if loi:
    print(f"❌ {len(loi)} phép kiểm thất bại: {', '.join(loi)}")
    sys.exit(1)
print("✅ Tất cả phép kiểm đều đạt")
