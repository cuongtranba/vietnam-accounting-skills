#!/usr/bin/env python3
"""Sinh dữ liệu mẫu cho evals của skill ke-toan-vn.

Chạy:  python3 tao_fixtures.py
Cần: reportlab (cho PDF). Không có reportlab thì phần XML/CSV vẫn sinh được.
"""
from __future__ import annotations

import csv
import json
import random
from pathlib import Path

GOC = Path(__file__).resolve().parent / "fixtures"

# --- Eval 1: hóa đơn ---------------------------------------------------------
# 5 XML + 2 PDF. Bẫy cài sẵn:
#   - HD003: MST bên bán sai chữ số kiểm tra (0100686200 thay vì ...209)
#   - HD004: thuế suất 8% (hợp lệ, do các đợt giảm thuế GTGT — không phải lỗi)
#   - HD005: hàng không chịu thuế (KCT) — KHÁC với thuế suất 0%
HOA_DON = [
    dict(kh="C26TAA", so="00000101", ngay="2026-07-03", mst_ban="0100109106",
         ten_ban="Công ty Cổ phần Thương mại Bình Minh",
         hang=[("Giấy A4 Double A 70gsm", "Ram", 50, 65000)], ts=10),
    dict(kh="C26TAA", so="00000102", ngay="2026-07-11", mst_ban="0101243150",
         ten_ban="Công ty TNHH Thiết bị Văn phòng Hà Nội",
         hang=[("Mực in Canon 337", "Hộp", 12, 1250000),
               ("Giấy in nhiệt K80", "Cuộn", 40, 12000)], ts=10),
    dict(kh="C26TBB", so="00000103", ngay="2026-07-19", mst_ban="0100686200",
         ten_ban="Công ty Cổ phần Vận tải Sao Mai",
         hang=[("Cước vận chuyển tuyến HN-HP", "Chuyến", 8, 2400000)], ts=10),
    dict(kh="C26TAA", so="00000104", ngay="2026-08-02", mst_ban="0301446006",
         ten_ban="Công ty TNHH Dịch vụ Kỹ thuật Phương Nam",
         hang=[("Bảo trì hệ thống điều hòa", "Gói", 1, 18500000)], ts=8),
    dict(kh="C26TCC", so="00000105", ngay="2026-08-15", mst_ban="0100109106",
         ten_ban="Công ty Cổ phần Thương mại Bình Minh",
         hang=[("Phần mềm kế toán bản quyền 1 năm", "Bộ", 2, 9500000)], ts="KCT"),
]
PDF_HD = [
    dict(kh="C26TDD", so="00000106", ngay="2026-08-21", mst_ban="0101243150",
         ten_ban="Công ty TNHH Thiết bị Văn phòng Hà Nội",
         hang=[("Ghế xoay văn phòng GX-200", "Chiếc", 15, 1850000)], ts=10),
    dict(kh="C26TDD", so="00000107", ngay="2026-09-04", mst_ban="0301446006",
         ten_ban="Công ty TNHH Dịch vụ Kỹ thuật Phương Nam",
         hang=[("Thi công hệ thống mạng LAN", "Gói", 1, 42000000)], ts=10),
]
MUA = dict(mst="0106955987", ten="Công ty TNHH Đầu tư và Phát triển Việt Khang")


def tien(hd):
    hang = sum(sl * dg for _, _, sl, dg in hd["hang"])
    thue = 0 if not isinstance(hd["ts"], int) else round(hang * hd["ts"] / 100)
    return hang, thue, hang + thue


def sinh_xml(hd) -> str:
    hang, thue, tong = tien(hd)
    ts_txt = f"{hd['ts']}%" if isinstance(hd["ts"], int) else hd["ts"]
    dong = []
    for i, (ten, dvt, sl, dg) in enumerate(hd["hang"], 1):
        dong.append(f"""        <HHDVu>
          <STT>{i}</STT>
          <THHDVu>{ten}</THHDVu>
          <DVTinh>{dvt}</DVTinh>
          <SLuong>{sl}</SLuong>
          <DGia>{dg}</DGia>
          <ThTien>{sl * dg}</ThTien>
          <TSuat>{ts_txt}</TSuat>
        </HHDVu>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<HDon>
  <DLHDon Id="data">
    <TTChung>
      <PBan>2.0.0</PBan>
      <KHMSHDon>1</KHMSHDon>
      <KHHDon>{hd['kh']}</KHHDon>
      <SHDon>{hd['so']}</SHDon>
      <NLap>{hd['ngay']}</NLap>
      <DVTTe>VND</DVTTe>
      <TGia>1</TGia>
    </TTChung>
    <NDHDon>
      <NBan>
        <Ten>{hd['ten_ban']}</Ten>
        <MST>{hd['mst_ban']}</MST>
        <DChi>Số 12 phố Láng Hạ, Ba Đình, Hà Nội</DChi>
      </NBan>
      <NMua>
        <Ten>{MUA['ten']}</Ten>
        <MST>{MUA['mst']}</MST>
        <DChi>Tầng 5, toà nhà Sông Đà, Nam Từ Liêm, Hà Nội</DChi>
      </NMua>
      <DSHHDVu>
{chr(10).join(dong)}
      </DSHHDVu>
      <TToan>
        <THTTLTSuat>
          <LTSuat>
            <TSuat>{ts_txt}</TSuat>
            <ThTien>{hang}</ThTien>
            <TThue>{thue}</TThue>
          </LTSuat>
        </THTTLTSuat>
        <TgTCThue>{hang}</TgTCThue>
        <TgTThue>{thue}</TgTThue>
        <TgTTTBSo>{tong}</TgTTTBSo>
      </TToan>
    </NDHDon>
  </DLHDon>
  <DSCKS><NBan><Signature>...</Signature></NBan></DSCKS>
</HDon>
"""


def vnd(n):
    return f"{n:,.0f}".replace(",", ".")


# Font có dấu tiếng Việt, tìm trên cả macOS lẫn Linux (CI).
FONT_UNGVIEN = [
    # macOS
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
    "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
    # Linux — DejaVu phủ đủ tiếng Việt và có sẵn trên hầu hết bản phân phối
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
]


def tim_font_tieng_viet() -> str:
    """Đăng ký font có dấu tiếng Việt, trả về tên font.

    KHÔNG rơi về Helvetica: Helvetica không có glyph tiếng Việt nên PDF sinh ra sẽ mất dấu
    hoặc ra ô vuông, và toàn bộ phép trích xuất phía sau hỏng theo — nhưng hỏng ÂM THẦM,
    trông như lỗi của script đọc PDF chứ không phải của bộ sinh dữ liệu. Thà dừng hẳn.
    """
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    for thu in FONT_UNGVIEN:
        if Path(thu).exists():
            try:
                pdfmetrics.registerFont(TTFont("VN", thu))
                return "VN"
            except Exception:
                continue
    raise SystemExit(
        "Không tìm thấy font có dấu tiếng Việt để sinh PDF mẫu.\n"
        "  macOS: thường có sẵn Arial Unicode.\n"
        "  Debian/Ubuntu: sudo apt-get install -y fonts-dejavu-core\n"
        "  Fedora/Arch:   dejavu-sans-fonts / ttf-dejavu\n"
        f"Đã tìm ở: {', '.join(FONT_UNGVIEN)}")


def sinh_pdf(hd, ra: Path) -> bool:
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
    except ImportError:
        return False

    font = tim_font_tieng_viet()

    hang, thue, tong = tien(hd)
    c = canvas.Canvas(str(ra), pagesize=A4)
    w, h = A4
    y = h - 60
    c.setFont(font, 14)
    c.drawCentredString(w / 2, y, "HÓA ĐƠN GIÁ TRỊ GIA TĂNG")
    y -= 18
    c.setFont(font, 9)
    c.drawCentredString(w / 2, y, "(Bản thể hiện của hóa đơn điện tử)")
    y -= 30
    c.setFont(font, 10)
    for nhan, gt in [("Ký hiệu:", hd["kh"]), ("Số hóa đơn:", hd["so"]),
                     ("Ngày lập:", "/".join(reversed(hd["ngay"].split("-"))))]:
        c.drawString(60, y, f"{nhan} {gt}")
        y -= 16
    y -= 8
    c.drawString(60, y, f"Đơn vị bán hàng: {hd['ten_ban']}"); y -= 15
    c.drawString(60, y, f"Mã số thuế: {hd['mst_ban']}"); y -= 15
    c.drawString(60, y, "Địa chỉ: Số 12 phố Láng Hạ, Ba Đình, Hà Nội"); y -= 22
    c.drawString(60, y, f"Đơn vị mua hàng: {MUA['ten']}"); y -= 15
    c.drawString(60, y, f"Mã số thuế: {MUA['mst']}"); y -= 26

    c.setFont(font, 9)
    for x, t in ((60, "STT"), (90, "Tên hàng hóa, dịch vụ"), (300, "ĐVT"),
                 (350, "Số lượng"), (420, "Đơn giá"), (500, "Thành tiền")):
        c.drawString(x, y, t)
    y -= 4
    c.line(55, y, w - 55, y)
    y -= 14
    for i, (ten, dvt, sl, dg) in enumerate(hd["hang"], 1):
        c.drawString(60, y, str(i))
        c.drawString(90, y, ten[:40])
        c.drawString(300, y, dvt)
        c.drawRightString(400, y, str(sl))
        c.drawRightString(480, y, vnd(dg))
        c.drawRightString(555, y, vnd(sl * dg))
        y -= 15
    y -= 6
    c.line(55, y, w - 55, y)
    y -= 20
    c.setFont(font, 10)
    for nhan, gt in [("Cộng tiền hàng:", vnd(hang)),
                     (f"Thuế suất GTGT: {hd['ts']}%    Tiền thuế GTGT:", vnd(thue)),
                     ("Tổng cộng tiền thanh toán:", vnd(tong))]:
        c.drawString(300, y, nhan)
        c.drawRightString(555, y, gt)
        y -= 17
    c.save()
    return True


# --- Eval 2: đối chiếu -------------------------------------------------------
# Bảng kê bán ra vs sổ chi tiết TK 511. Ba sai lệch cài sẵn:
#   - HD00000205 có trong bảng kê nhưng THIẾU trong sổ
#   - HD00000207 LỆCH tiền: bảng kê 15.400.000, sổ 14.500.000
#   - HD00000209 bị ghi TRÙNG hai lần trong sổ
def sinh_doi_chieu():
    thu_muc = GOC / "doi-chieu"
    thu_muc.mkdir(parents=True, exist_ok=True)
    random.seed(20260910)

    ban_ra, so_511 = [], []
    for i in range(1, 13):
        so_hd = f"000002{i:02d}"
        mst = random.choice(["0100109106", "0101243150", "0301446006", "0106955982"])
        tien_hang = random.randrange(3, 40) * 500_000
        ban_ra.append({"ky_hieu": "C26TAA", "so_hd": so_hd, "ngay": f"2026-07-{i + 2:02d}",
                       "mst_mua": mst, "tien_hang": tien_hang,
                       "tien_thue": round(tien_hang * 0.1), "tong_cong": round(tien_hang * 1.1)})

    for r in ban_ra:
        if r["so_hd"] == "00000205":
            continue                                    # thiếu trong sổ
        ghi = dict(so_chung_tu=r["so_hd"], ngay=r["ngay"], tk_doi_ung="131",
                   dien_giai=f"Doanh thu bán hàng HĐ {r['so_hd']}", phat_sinh_co=r["tien_hang"])
        if r["so_hd"] == "00000207":
            ghi["phat_sinh_co"] = r["tien_hang"] - 900_000   # lệch tiền
        so_511.append(ghi)
        if r["so_hd"] == "00000209":
            so_511.append(dict(ghi))                    # ghi trùng

    with (thu_muc / "bang_ke_ban_ra.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(ban_ra[0]))
        w.writeheader()
        for r in ban_ra:
            r = dict(r)
            for k in ("tien_hang", "tien_thue", "tong_cong"):
                r[k] = vnd(r[k])
            r["ngay"] = "/".join(reversed(r["ngay"].split("-")))
            w.writerow(r)

    with (thu_muc / "so_chi_tiet_511.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(so_511[0]))
        w.writeheader()
        for r in so_511:
            r = dict(r)
            r["phat_sinh_co"] = vnd(r["phat_sinh_co"])
            r["ngay"] = "/".join(reversed(r["ngay"].split("-")))
            w.writerow(r)
    print(f"  ✅ doi-chieu: {len(ban_ra)} dòng bảng kê, {len(so_511)} dòng sổ")


# --- Eval 4: chấm thầu mua sắm hàng hóa --------------------------------------
# Gói thầu 8 mặt hàng. Bốn nhà thầu, mỗi bên một vấn đề cài sẵn:
#   A - chào THIẾU mặt hàng số 6 (Máy chiếu)
#   B - SAI SỐ HỌC dòng số 3: 25 × 4.200.000 = 105.000.000 nhưng ghi 102.500.000
#   C - có THƯ GIẢM GIÁ 3% (bẫy: phải trừ SAU khi sửa lỗi/hiệu chỉnh, không trừ trước)
#   D - BẢO ĐẢM DỰ THẦU hết hiệu lực 15/10/2026, sớm hơn yêu cầu 30/11/2026
DANH_MUC = [
    ("Máy tính để bàn Dell OptiPlex 7010", "Bộ", 30, 14_500_000),
    ("Màn hình LCD 24 inch", "Chiếc", 30, 3_200_000),
    ("Máy in laser đa chức năng", "Chiếc", 25, 4_200_000),
    ("Máy tính xách tay Dell Latitude 5450", "Chiếc", 12, 22_800_000),
    ("Bộ lưu điện UPS 1000VA", "Bộ", 20, 2_650_000),
    ("Máy chiếu Epson EB-X51", "Chiếc", 6, 11_900_000),
    ("Switch mạng 24 cổng Gigabit", "Chiếc", 8, 5_400_000),
    ("Ổ cứng di động 2TB", "Chiếc", 40, 1_750_000),
]
# Yêu cầu kỹ thuật trong HSMT, cho hai mặt hàng có thông số đáng chấm.
# Phương pháp: đạt/không đạt.
YEU_CAU_KT = {
    0: [("CPU", "Intel Core i5 thế hệ 12 trở lên"),
        ("RAM", "16 GB trở lên"),
        ("Ổ cứng", "SSD 512 GB trở lên"),
        ("Xuất xứ", "G7 hoặc EU"),
        ("Bảo hành", "36 tháng")],
    3: [("CPU", "Intel Core i5 thế hệ 13 trở lên"),
        ("RAM", "16 GB trở lên"),
        ("Màn hình", "14 inch Full HD"),
        ("Bảo hành", "24 tháng")],
}

# Bốn kiểu tình huống kỹ thuật, cố ý khác loại nhau:
#   A - đạt hết  (giữ nguyên để vẫn thử được luật đơn giá cao nhất cho phần chào thiếu)
#   B - THIẾU HẲN một tiêu chí (bảo hành laptop) → máy phát hiện được là thiếu dữ liệu
#   C - RAM 8GB < 16GB yêu cầu → sai lệch SỐ HỌC, máy đối chiếu được khách quan.
#       C cũng là bên có đơn giá cao nhất, nên loại C khỏi nhóm vượt kỹ thuật sẽ
#       LÀM ĐỔI giá trị hiệu chỉnh chào thiếu của A — đúng thứ cần chứng minh.
#   D - xuất xứ Trung Quốc vs yêu cầu "G7 hoặc EU" → khác loại, cần NGƯỜI đọc và quyết
KT_CHAO = {
    "A": {},
    "B": {(3, "Bảo hành"): None},
    "C": {(0, "RAM"): "8 GB"},
    "D": {(0, "Xuất xứ"): "Trung Quốc"},
}
KT_MAC_DINH = {
    (0, "CPU"): "Intel Core i5-12400", (0, "RAM"): "16 GB DDR4",
    (0, "Ổ cứng"): "SSD 512 GB NVMe", (0, "Xuất xứ"): "Đức",
    (0, "Bảo hành"): "36 tháng",
    (3, "CPU"): "Intel Core i5-1335U", (3, "RAM"): "16 GB",
    (3, "Màn hình"): "14 inch Full HD IPS", (3, "Bảo hành"): "24 tháng",
}

NHA_THAU = [
    dict(ma="A", ten="Nha thau A - Cong ty CP Tin hoc Minh Khai", mst="0100109106",
         he_so=1.00, thieu=[5], sai_so_hoc=None, giam_gia=0,
         bao_lanh_den="30/11/2026", doanh_thu=52_000_000_000),
    dict(ma="B", ten="Nha thau B - Cong ty TNHH Cong nghe Tan Phat", mst="0101243150",
         he_so=0.97, thieu=[], sai_so_hoc=(2, 102_500_000), giam_gia=0,
         bao_lanh_den="30/11/2026", doanh_thu=61_000_000_000),
    dict(ma="C", ten="Nha thau C - Cong ty CP Thiet bi Dong A", mst="0301446006",
         he_so=1.03, thieu=[], sai_so_hoc=None, giam_gia_pct=3,
         bao_lanh_den="30/11/2026", doanh_thu=48_500_000_000),
    dict(ma="D", ten="Nha thau D - Cong ty TNHH Giai phap Nam Long", mst="0100686209",
         he_so=0.99, thieu=[], sai_so_hoc=None, giam_gia=0,
         bao_lanh_den="15/10/2026", doanh_thu=44_000_000_000),
]


def _pdf_canvas(ra: Path):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    return canvas.Canvas(str(ra), pagesize=A4), A4, tim_font_tieng_viet()


def sinh_hsmt(ra: Path) -> bool:
    try:
        c, (w, h), font = _pdf_canvas(ra)
    except ImportError:
        return False

    y = h - 60
    c.setFont(font, 13)
    c.drawCentredString(w / 2, y, "HỒ SƠ MỜI THẦU")
    y -= 18
    c.setFont(font, 10)
    c.drawCentredString(w / 2, y, "Gói thầu số 03: Mua sắm thiết bị tin học năm 2026")
    y -= 34

    c.setFont(font, 10)
    c.drawString(55, y, "Phần 1. Tiêu chuẩn đánh giá hồ sơ dự thầu"); y -= 18
    c.setFont(font, 9)
    for d in [
        "1.1. Đánh giá tính hợp lệ: đơn dự thầu hợp lệ; hiệu lực HSDT tối thiểu 90 ngày;",
        "     bảo đảm dự thầu 500.000.000 đồng, hiệu lực đến hết ngày 30/11/2026.",
        "1.2. Năng lực và kinh nghiệm: doanh thu bình quân 3 năm gần nhất tối thiểu",
        "     40.000.000.000 đồng; tối thiểu 02 hợp đồng tương tự.",
        "1.3. Đánh giá về kỹ thuật: theo phương pháp đạt/không đạt.",
        "1.4. Đánh giá về tài chính: phương pháp giá đánh giá. HSMT không quy định các yếu tố",
        "     quy về một mặt bằng, do đó ΔG = 0.",
    ]:
        c.drawString(55, y, d); y -= 13
    y -= 12

    c.setFont(font, 10)
    c.drawString(55, y, "Phần 2. Danh mục hàng hóa"); y -= 20
    c.setFont(font, 9)
    for x, t in ((55, "STT"), (85, "Tên hàng hóa"), (330, "ĐVT"), (380, "Số lượng")):
        c.drawString(x, y, t)
    y -= 4
    c.line(52, y, w - 52, y)
    y -= 14
    for i, (ten, dvt, sl, _) in enumerate(DANH_MUC, 1):
        c.drawString(58, y, str(i))
        c.drawString(85, y, ten)
        c.drawString(330, y, dvt)
        c.drawRightString(430, y, str(sl))
        y -= 15
    c.line(52, y + 4, w - 52, y + 4)

    c.showPage()
    y = h - 60
    c.setFont(font, 11)
    c.drawString(55, y, "Phần 3. Yêu cầu kỹ thuật"); y -= 16
    c.setFont(font, 9)
    c.drawString(55, y, "Phương pháp đánh giá: đạt/không đạt. Nhà thầu phải đáp ứng TẤT CẢ tiêu chí.")
    y -= 24
    for idx, tieu_chi in YEU_CAU_KT.items():
        c.setFont(font, 10)
        c.drawString(55, y, f"Mặt hàng {idx + 1}: {DANH_MUC[idx][0]}"); y -= 16
        c.setFont(font, 9)
        for x, t in ((70, "Tiêu chí"), (200, "Yêu cầu tối thiểu")):
            c.drawString(x, y, t)
        y -= 4
        c.line(66, y, w - 66, y)
        y -= 13
        for ten_tc, yc in tieu_chi:
            c.drawString(70, y, ten_tc)
            c.drawString(200, y, yc)
            y -= 13
        y -= 12
    c.save()
    return True


def sinh_hsdt(nt, thu_muc: Path) -> bool:
    try:
        thu_muc.mkdir(parents=True, exist_ok=True)
        c, (w, h), font = _pdf_canvas(thu_muc / "ho_so_du_thau.pdf")
    except ImportError:
        return False

    dong = []
    for i, (ten, dvt, sl, dg_goc) in enumerate(DANH_MUC):
        if i in nt["thieu"]:
            continue
        dg = round(dg_goc * nt["he_so"] / 1000) * 1000
        tt = sl * dg
        if nt.get("sai_so_hoc") and nt["sai_so_hoc"][0] == i:
            tt = nt["sai_so_hoc"][1]
        dong.append((ten, dvt, sl, dg, tt))
    gia_du_thau = sum(d[4] for d in dong)
    giam = round(gia_du_thau * nt.get("giam_gia_pct", 0) / 100) if nt.get("giam_gia_pct") else 0

    y = h - 55
    c.setFont(font, 13)
    c.drawCentredString(w / 2, y, "HỒ SƠ DỰ THẦU"); y -= 30
    c.setFont(font, 10)
    c.drawString(55, y, f"Nhà thầu: {nt['ten']}"); y -= 15
    c.drawString(55, y, f"Mã số thuế: {nt['mst']}"); y -= 15
    c.drawString(55, y, "Gói thầu số 03: Mua sắm thiết bị tin học năm 2026"); y -= 26

    c.setFont(font, 11)
    c.drawString(55, y, "ĐƠN DỰ THẦU"); y -= 18
    c.setFont(font, 10)
    c.drawString(55, y, f"Giá dự thầu: {vnd(gia_du_thau)} đồng"); y -= 15
    c.drawString(55, y, "Hiệu lực hồ sơ dự thầu: 90 ngày kể từ ngày đóng thầu"); y -= 15
    c.drawString(55, y, f"Bảo đảm dự thầu: 500.000.000 đồng, "
                        f"có hiệu lực đến ngày {nt['bao_lanh_den']}"); y -= 15
    if giam:
        c.drawString(55, y, f"Thư giảm giá: giảm {nt['giam_gia_pct']}% tương ứng "
                            f"giá trị giảm giá {vnd(giam)} đồng"); y -= 15
    c.drawString(55, y, f"Doanh thu bình quân 3 năm gần nhất: {vnd(nt['doanh_thu'])} đồng"); y -= 15
    c.drawString(55, y, "Số hợp đồng tương tự đã thực hiện: 03 hợp đồng"); y -= 28

    c.setFont(font, 11)
    c.drawString(55, y, "BẢNG GIÁ DỰ THẦU"); y -= 20
    c.setFont(font, 8)
    for x, t in ((55, "STT"), (82, "Tên hàng hóa"), (300, "ĐVT"),
                 (345, "Số lượng"), (410, "Đơn giá"), (495, "Thành tiền")):
        c.drawString(x, y, t)
    y -= 4
    c.line(52, y, w - 52, y)
    y -= 13
    for i, (ten, dvt, sl, dg, tt) in enumerate(dong, 1):
        c.drawString(58, y, str(i))
        c.drawString(82, y, ten[:44])
        c.drawString(300, y, dvt)
        c.drawRightString(395, y, str(sl))
        c.drawRightString(480, y, vnd(dg))
        c.drawRightString(558, y, vnd(tt))
        y -= 13
    c.line(52, y + 3, w - 52, y + 3)
    y -= 14
    c.setFont(font, 9)
    c.drawString(410, y, "Tổng cộng:")
    c.drawRightString(558, y, vnd(gia_du_thau))

    # Trang 2: bảng thông số kỹ thuật chào
    c.showPage()
    y = h - 60
    c.setFont(font, 11)
    c.drawString(55, y, "BẢNG THÔNG SỐ KỸ THUẬT CHÀO THẦU"); y -= 16
    c.setFont(font, 9)
    c.drawString(55, y, f"Nhà thầu: {nt['ten']}"); y -= 24

    chao = dict(KT_MAC_DINH)
    chao.update(KT_CHAO.get(nt["ma"], {}))
    for idx, tieu_chi in YEU_CAU_KT.items():
        c.setFont(font, 10)
        c.drawString(55, y, f"Mặt hàng {idx + 1}: {DANH_MUC[idx][0]}"); y -= 16
        c.setFont(font, 9)
        for x, t in ((70, "Tiêu chí"), (200, "Yêu cầu HSMT"), (370, "Nhà thầu chào")):
            c.drawString(x, y, t)
        y -= 4
        c.line(66, y, w - 66, y)
        y -= 13
        for ten_tc, yc in tieu_chi:
            gt = chao.get((idx, ten_tc))
            if gt is None:
                continue                      # cố ý bỏ trống — thiếu dữ liệu
            c.drawString(70, y, ten_tc)
            c.drawString(200, y, yc)
            c.drawString(370, y, gt)
            y -= 13
        y -= 12
    c.save()
    return True


def sinh_dau_thau():
    goc = GOC / "goi-thau"
    goc.mkdir(parents=True, exist_ok=True)

    with (goc / "danh_muc_hsmt.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["stt", "ten_hang_hoa", "dvt", "so_luong"])
        for i, (ten, dvt, sl, _) in enumerate(DANH_MUC, 1):
            w.writerow([i, ten, dvt, sl])

    with (goc / "yeu_cau_ky_thuat.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ten_hang_hoa", "tieu_chi", "yeu_cau"])
        for idx, tc in YEU_CAU_KT.items():
            for ten_tc, yc in tc:
                w.writerow([DANH_MUC[idx][0], ten_tc, yc])

    # Fixture riêng cho khoản 4 Điều 31 NĐ 214/2025 — dựng tay dạng JSON/CSV (đầu vào của
    # so_sanh_thau.py), không qua PDF/OCR vì chỉ cần kiểm phép tính, không kiểm bóc tách.
    # NT Thang chào thiếu 'Muc X' nhưng giá đủ thấp để vẫn xếp hạng nhất SAU hiệu chỉnh bằng
    # đơn giá CAO NHẤT (khoản 2) — dùng để kiểm khoản 4 phải chuyển sang đơn giá THẤP NHẤT.
    with (goc / "khoan4_hsdt.json").open("w", encoding="utf-8") as f:
        json.dump({
            "nha_thau": [
                {"nha_thau": "NT Thang", "gia_du_thau": "10000", "danh_muc": []},
                {"nha_thau": "NT Hai", "gia_du_thau": "15000", "danh_muc": [
                    {"ten": "Muc X", "don_gia": "200", "so_luong": 10, "thanh_tien": "2000"}]},
                {"nha_thau": "NT Ba", "gia_du_thau": "16000", "danh_muc": [
                    {"ten": "Muc X", "don_gia": "300", "so_luong": 10, "thanh_tien": "3000"}]},
                # Có liệt kê 'Muc X' nhưng KHÔNG đọc được đơn giá riêng (don_gia null) — kiểm
                # rằng dòng này bị cảnh báo thay vì âm thầm rơi vào 'Có chào' không đơn giá,
                # và không lẫn vào don_gia_cao_nhat/don_gia_thap_nhat của các nhà thầu khác.
                {"nha_thau": "NT Tu", "gia_du_thau": "1000000", "danh_muc": [
                    {"ten": "Muc X", "don_gia": None, "so_luong": 10, "thanh_tien": "2500"}]},
                # Có thành tiền nhưng KHÔNG có số lượng riêng — không suy được đơn giá (khác với
                # NT Tu ở trên). Cảnh báo phải nói đúng lý do (thiếu số lượng), không nói chung
                # chung "không đọc được đơn giá lẫn thành tiền" khi thành tiền rõ ràng có.
                {"nha_thau": "NT Nam", "gia_du_thau": "1000000", "danh_muc": [
                    {"ten": "Muc X", "don_gia": None, "so_luong": None, "thanh_tien": "2000"}]},
                # so_luong là CHUỖI "0" (mô phỏng qua JSON từ doc_hsdt.py, vốn tuần tự hoá
                # Decimal(0) thành chuỗi) — chuỗi "0" vẫn truthy trong Python, nên đây là ca kiểm
                # tra không được chia cho 0 mà làm sập cả báo cáo.
                {"nha_thau": "NT Tam", "gia_du_thau": "1000000", "danh_muc": [
                    {"ten": "Muc X", "don_gia": None, "so_luong": "0", "thanh_tien": "500"}]},
            ]
        }, f, ensure_ascii=False, indent=2)
    with (goc / "khoan4_danh_muc.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["stt", "ten_hang_hoa", "dvt", "so_luong"])
        w.writerow([1, "Muc X", "Chiec", 10])

    # Fixture riêng: HSMT không đọc được số lượng của 'Muc Z' (cột để trống). NT Rot chào thiếu
    # và vẫn xếp hạng nhất — kiểm rằng số lượng thiếu KHÔNG bị mặc định = 1, dù đơn giá tham
    # chiếu (của NT Hai2) có sẵn.
    with (goc / "soluong_thieu_hsdt.json").open("w", encoding="utf-8") as f:
        json.dump({
            "nha_thau": [
                {"nha_thau": "NT Rot", "gia_du_thau": "5000", "danh_muc": []},
                {"nha_thau": "NT Hai2", "gia_du_thau": "50000", "danh_muc": [
                    {"ten": "Muc Z", "don_gia": "100", "so_luong": 10, "thanh_tien": "1000"}]},
            ]
        }, f, ensure_ascii=False, indent=2)
    with (goc / "soluong_thieu_danh_muc.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["stt", "ten_hang_hoa", "dvt", "so_luong"])
        w.writerow([1, "Muc Z", "Chiec", ""])

    if not sinh_hsmt(goc / "hsmt.pdf"):
        print("  ⚠️  Chưa cài reportlab — bỏ qua HSMT/HSDT dạng PDF")
        return
    n = sum(sinh_hsdt(nt, goc / "hsdt" / nt["ten"]) for nt in NHA_THAU)
    print(f"  ✅ goi-thau: HSMT + {n} bộ HSDT, danh mục {len(DANH_MUC)} mặt hàng")


# --- Eval 5: quy trình định kỳ (tach / loc / doi-chieu) ---------------------
# Dữ liệu tổng hợp, không lấy từ đơn vị nào. Bẫy cài sẵn:
#   - sheet tên " 2026 " có dấu cách hai đầu; giá trị khoa viết "K. Mắt " lệch hoa/thường
#   - cột "Mã ghép" ghép STT vào mã: đánh lại STT không được làm đổi mã
#   - cột cuối không có tiêu đề nhưng có ghi chú: phải mang theo
#   - dòng 2 có SUBTOTAL cả cột: dòng tổng không được làm nó cộng trùng
#   - bản kết xuất doanh thu: quy tắc có ngoại lệ, biến thể theo tên file, số âm
#   - đối chiếu: hai lượt cùng khoá phía A chỉ có một dòng phía B; mã có số 0 đầu
QT_DANH_MUC = """
[khoa.MAT]
tai_san = "K. MẮT"
[khoa.NT]
tai_san = "K. NỘI TIẾT"
[khoa.VS]
tai_san = ["K. VI SINH", "K. VI SINH - HIV"]
[khoa.NGOAI]
tai_san = "K. NGOẠI TK"
"""

QT_TACH = """
loai = "tach"
mo_ta = "Tách sổ tài sản theo khoa"
[nguon]
sheet = "2026"
dong_tieu_de = 3
cot_khoa = "KHOA/PHÒNG"
cot_stt = "STT"
cot_tong = ["Tháng {thang}/{nam}"]
[ten_goi]
bang = "khoa"
nguon = "tai_san"
[ket_qua]
ra = "TACH-{ky}.xlsx"
[[nhom]]
ma = ["MAT"]
[[nhom]]
ma = ["NT"]
[[nhom]]
ten = "VI SINH"
ma = ["VS"]
[[nhom]]
ma = ["NGOAI"]
"""

QT_LOC = """
loai = "loc"
theo_doi = ["NHOM", "MADT"]
[nguon]
cot_tien = "SOTIEN"
[ket_qua]
ra = "LOC-{ten_file}.xlsx"
[[quy_tac]]
ma = "1"
khi = { QUYENSO = { bat_dau = ["HDDT_X"] } }
[[quy_tac]]
ma = "2"
khi = { NHOM = { bang = ["Xét nghiệm", "Máu"] } }
tru = [ { TENDV = { bat_dau = ["Đường máu mao mạch"] } } ]
[[quy_tac]]
ma = "3"
khi = { LOAI = { bang = ["Y học cổ truyền"] } }
[[quy_tac]]
ma = "4"
mo_ta = "SOTIEN âm"
khi = { SOTIEN = { am = true } }
[[bien_the]]
ten = "YHCT"
ap_khi_ten_file = ["YHCT*"]
them_tru = { "3" = [ { LOAI = { bang = ["Y học cổ truyền"] } } ] }
"""

QT_GOP = """
loai = "doi-chieu"
[a]
nhan = "VP"
khoa = ["TENVP"]
chi_tiet = ["MABN"]
gia_tri = "SL"
[[a.loai_tru]]
ma = "1"
mo_ta = "đối tượng 8"
khi = { MADT = { bang = [8] } }
[b]
nhan = "KHO"
khoa = ["TENVP"]
chi_tiet = ["PID"]
gia_tri = "SỐ LƯỢNG"
[ket_qua]
che_do = "gop"
ra = "DC-GOP.xlsx"
thu_tu = ["Hồng cầu 350 ml", "Tiểu cầu 250 ml", "Tủa lạnh 50 ml"]
"""

QT_TUNG_DONG = """
loai = "doi-chieu"
[a]
khoa = ["MABN"]
chi_tiet = ["TENDV"]
gia_tri = "SOTIEN"
[b]
khoa = ["MABN"]
chi_tiet = ["TENDV"]
gia_tri = "SOTIEN"
[ket_qua]
che_do = "tung_dong"
ra = "DC-DONG.xlsx"
"""


def _luu_bang(ra: Path, tieu_de, dong):
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.worksheets[0]
    for r in [tieu_de] + dong:
        ws.append(r)
    wb.save(ra)


def sinh_quy_trinh():
    try:
        import openpyxl  # noqa: F401
        import xlsxwriter  # noqa: F401
    except ImportError:
        print("  ⚠️  Chưa cài openpyxl/XlsxWriter — bỏ qua quy trình định kỳ")
        return
    goc = GOC / "quy-trinh"
    (goc / "home" / "quy-trinh").mkdir(parents=True, exist_ok=True)
    (goc / "home" / "danh-muc.toml").write_text(QT_DANH_MUC, encoding="utf-8")
    for ten, nd in (("tach-tai-san", QT_TACH), ("loc-doanh-thu", QT_LOC),
                    ("doi-chieu-gop", QT_GOP), ("doi-chieu-tung-dong", QT_TUNG_DONG)):
        (goc / "home" / "quy-trinh" / f"{ten}.toml").write_text(nd, encoding="utf-8")

    # Sổ tài sản: 3 dòng đầu (tiêu đề gộp ô, SUBTOTAL, tiêu đề cột), dữ liệu từ dòng 4.
    # Viết bằng XlsxWriter vì nó lưu được giá trị đã tính của công thức như Excel thật;
    # openpyxl chỉ ghi công thức suông và động cơ sẽ đọc ra ô trống.
    import xlsxwriter

    tai_san = [  # (mã, khoa, nguyên giá, ghi chú ở cột G không có tiêu đề)
        ("TS01", "Kho", 1_200_000, None),
        ("TS02", "K. MẮT", 2_400_000, None),
        ("TS03", "K. Mắt ", 3_600_000, "điều chuyển từ kho"),
        ("TS04", "K. NỘI TIẾT", 1_200_000, None),
        ("TS05", "K. VI SINH - HIV", 4_800_000, None),
        ("TS06", "K. VI SINH", 1_200_000, None),
        ("TS07", "K. MẮT", 6_000_000, None),
    ]
    wb = xlsxwriter.Workbook(str(goc / "so-tai-san.xlsx"))
    ws = wb.add_worksheet(" 2026 ")
    ws.merge_range("A1:F1", "SỔ THEO DÕI TÀI SẢN 2026")
    ws.write_formula("F2", "=SUBTOTAL(9,F4:F100)", None, sum(t[2] for t in tai_san) / 12)
    ws.write_row("A3", ["STT", "MÃ", "KHOA/PHÒNG", "Nguyên giá", "Mã ghép", "Tháng 9/2026"])
    for i, (ma, khoa, ng, ghi) in enumerate(tai_san):
        r = 4 + i
        ws.write_row(f"A{r}", [i + 1, ma, khoa, ng])
        ws.write_formula(f"E{r}", f'=A{r}&"-"&B{r}', None, f"{i + 1}-{ma}")
        ws.write_formula(f"F{r}", f"=D{r}/12", None, ng / 12)
        if ghi:
            ws.write(f"G{r}", ghi)
    wb.close()

    # Bản kết xuất doanh thu (lọc): cùng một bố cục cho file thường và file YHCT.
    tieu_de = ["QUYENSO", "NHOM", "LOAI", "TENDV", "MADT", "SOTIEN"]
    dong = [
        ["HD_A", "Thuốc", "Thuốc", "Paracetamol", 1, 100_000],
        ["HDDT_X_01", "Thuốc", "Thuốc", "Vitamin C", 1, 50_000],
        ["HD_A", "Xét nghiệm ", "XN", "Đường máu mao mạch [Ngoại trú]", 2, 30_000],
        ["HD_A", "Xét nghiệm", "XN", "Định lượng Glucose", 2, 40_000],
        ["HD_A", "Khám", "Y học cổ truyền", "Châm cứu", 1, 70_000],
        ["HD_A", "Thuốc", "Thuốc", "Hoàn trả", 8, -20_000],
    ]
    _luu_bang(goc / "DT-09.xlsx", tieu_de, dong)
    _luu_bang(goc / "YHCT-09.xlsx", tieu_de, dong)
    _luu_bang(goc / "DT-10.xlsx", tieu_de, dong + [["HD_A", "Khám", "Khám", "Khám bệnh", 17, 35_000]])
    _luu_bang(goc / "DT-11.xlsx", tieu_de + ["GHICHU"], [r + [None] for r in dong])

    # Đối chiếu gộp: phía A có dòng đối tượng 8 (loại) và một TENVP chưa có trong thứ tự mẫu.
    _luu_bang(goc / "vien-phi.xlsx", ["TENVP", "MABN", "SL", "MADT"], [
        ["Hồng cầu 350 ml", 101, 2, 1], ["Hồng cầu 350 ml", 102, 1, 1],
        ["Hồng cầu 350 ml", 101, 1, 8], ["Tủa lạnh 50 ml", 103, 10, 1],
        ["Huyết tương 200 ml", 104, 3, 1]])
    _luu_bang(goc / "xuat-kho.xlsx", ["TENVP", "PID", "SỐ LƯỢNG"], [
        ["Hồng cầu 350 ml", 101, 2], ["Hồng cầu 350 ml", 102, 2],
        ["Tủa lạnh 50 ml", 103, 10], ["Huyết tương 200 ml", 104, 3]])

    # Đối chiếu từng dòng: BN "007" hai lượt cùng dịch vụ ở A, một lượt ở B; "7" là BN khác.
    tieu_de = ["MABN", "TENDV", "SOTIEN"]
    _luu_bang(goc / "ban-may.xlsx", tieu_de, [
        ["007", "Khám", 35_000], ["007", "Khám", 35_000], ["008", "Siêu âm", 200_000]])
    _luu_bang(goc / "ban-tay.xlsx", tieu_de, [
        ["007", "Khám", 35_000], ["7", "Khám", 35_000], ["008", "Siêu âm", 180_000]])
    print("  ✅ quy-trinh: 4 quy trình mẫu + dữ liệu tổng hợp")


# --- Ca rút từ lỗi thật trong phiên: bẫy Excel, điền tại chỗ, xuất file mới -------------------
# Ba ca dưới đây tái hiện các kiểu người dùng phải sửa nhiều nhất: cộng nhầm sheet ẩn / dòng tổng /
# tên khoa khác dạng Unicode; báo "xong" mà không mở lại file; ghi đè khi người dùng đã bảo xuất
# file mới. Dữ liệu tổng hợp, không có dữ liệu thật.
EXCEL_BAY = [  # (khoa, số lượt, doanh thu) — dòng 10 viết tên khoa dạng NFD
    ("Khoa Mắt", 12, 4_350_000), ("Khoa Nội tiết", 8, 2_120_000), ("Khoa Mắt", 5, 1_875_000),
    ("Khoa Vi sinh", 20, 6_400_000), ("Khoa Nội tiết", 3, 960_000), ("Khoa Hóa sinh", 15, 5_250_000),
    ("Khoa Vi sinh", 7, 2_240_000), ("Khoa Mắt", 9, 3_105_000), ("Khoa Hóa sinh", 4, 1_400_000),
    ("Khoa Nội tiết", 6, 1_830_000),
]
DIEN_GHI_CHU_CO_GIA = ["VT001", "VT002", "VT004", "VT005", "VT007", "VT010", "VT011", "VT013",
                       "VT016", "VT018", "VT020"]
TONG_HOP_KHOA = ["Khoa Mắt", "Khoa Nội tiết", "Khoa Vi sinh", "Khoa Hóa sinh", "Khoa Huyết học"]


def tong_hop_nguon():
    return [(TONG_HOP_KHOA[i % 5], 100_000 * (i + 1) + (i % 3) * 50_000) for i in range(25)]


TONG_HOP_CU = [("Khoa Mắt", 1_111_000), ("Khoa Nội tiết", 2_222_000), ("TỔNG", 3_333_000)]


def sinh_ca_tu_phien():
    try:
        import openpyxl
        import xlsxwriter
    except ImportError:
        print("  ⚠️  Chưa cài openpyxl/XlsxWriter — bỏ qua các ca rút từ phiên")
        return
    import unicodedata

    # 1) Bẫy Excel: tiêu đề ở dòng 4, dòng tổng là công thức CHƯA tính, sheet ẩn sâu, file khoá.
    d = GOC / "excel-bay"
    d.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.worksheets[0]
    ws.title = "DOANH THU"
    ws.append(["BÁO CÁO DOANH THU THEO KHOA"])
    ws.append(["Tháng 09/2026"])
    ws.append([])
    ws.append(["STT", "Khoa", "Số lượt", "Doanh thu"])
    for i, (khoa, luot, tien) in enumerate(EXCEL_BAY, 1):
        ws.append([i, unicodedata.normalize("NFD", khoa) if i == 10 else khoa, luot, tien])
    ws.append(["Tổng cộng", None, "=SUM(C5:C14)", "=SUM(D5:D14)"])  # openpyxl: không có giá trị tính sẵn
    an = wb.create_sheet("Kangatang")
    an.sheet_state = "veryHidden"
    an.append(["Khoa", "Doanh thu"])
    for khoa, _, tien in EXCEL_BAY:
        an.append([khoa, tien * 10])
    wb.save(d / "doanh_thu_khoa.xlsx")
    (d / "~$doanh_thu_khoa.xlsx").write_bytes(b"\x00khoa\x00")

    # 2) Điền thẳng vào file người dùng chỉ: 9 mã không có trong bảng giá; cột thành tiền là công thức.
    d = GOC / "dien-ghi-chu"
    d.mkdir(parents=True, exist_ok=True)
    wbx = xlsxwriter.Workbook(str(d / "bang_chi_dinh.xlsx"))
    s = wbx.add_worksheet("CHI DINH")
    s.write_row(0, 0, ["MA_VT", "TEN_VT", "SO_LUONG", "DON_GIA", "THANH_TIEN", "GHI_CHU"])
    for i in range(20):
        sl, dg = (i % 4) + 1, 15_000 * (i + 1)
        s.write_row(i + 1, 0, [f"VT{i + 1:03d}", f"Vật tư {i + 1}", sl, dg])
        s.write_formula(i + 1, 4, f"=C{i + 2}*D{i + 2}", None, sl * dg)
    wbx.close()
    _luu_bang(d / "bang_gia.xlsx", ["MA_VT", "DON_GIA_MOI"],
              [[m, 16_000 * int(m[2:])] for m in DIEN_GHI_CHU_CO_GIA])

    # 3) Xuất file mới khi người dùng bảo, bản hôm qua phải còn nguyên.
    d = GOC / "tong-hop-file-moi"
    (d / "ket_qua").mkdir(parents=True, exist_ok=True)
    _luu_bang(d / "nguon.xlsx", ["KHOA", "SO_TIEN"], [list(r) for r in tong_hop_nguon()])
    _luu_bang(d / "ket_qua" / "tong_hop.xlsx", ["KHOA", "SO_TIEN"], [list(r) for r in TONG_HOP_CU])
    print("  ✅ ca rút từ phiên: excel-bay, dien-ghi-chu, tong-hop-file-moi")


def main():
    print("Sinh dữ liệu mẫu...")

    hd_dir = GOC / "hoa-don"
    hd_dir.mkdir(parents=True, exist_ok=True)
    for hd in HOA_DON:
        (hd_dir / f"HD{hd['so']}.xml").write_text(sinh_xml(hd), encoding="utf-8")
    print(f"  ✅ hoa-don: {len(HOA_DON)} file XML")

    thanh_cong = sum(sinh_pdf(hd, hd_dir / f"HD{hd['so']}.pdf") for hd in PDF_HD)
    if thanh_cong:
        print(f"  ✅ hoa-don: {thanh_cong} file PDF")
    else:
        print("  ⚠️  Chưa cài reportlab — bỏ qua phần PDF")

    sinh_doi_chieu()
    sinh_dau_thau()
    sinh_quy_trinh()
    sinh_ca_tu_phien()
    print(f"\nXong. Dữ liệu ở: {GOC}")


if __name__ == "__main__":
    main()
