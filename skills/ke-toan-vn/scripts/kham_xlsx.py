#!/usr/bin/env python3
"""Khám cấu trúc file Excel trước khi xử lý — không in dòng dữ liệu nào.

    kham_xlsx.py "SO TAI SAN T09.xlsx"
    kham_xlsx.py thu_muc_thang/                 # mọi .xlsx/.xlsm/.xls/.csv trong thư mục (không đệ quy)
    kham_xlsx.py file.xlsx --toi-da-dong 20000  # quét sâu hơn để đếm công thức

Trả JSON cho từng file: các sheet (hiện / ẩn / ẩn sâu), kích thước, dòng tiêu đề đoán được và
tên cột, số ô công thức và số ô công thức CHƯA CÓ giá trị tính sẵn, ô gộp, macro, file khoá `~$`.

Vì sao cần: trước mỗi việc Excel, mô hình hay tự viết lại cùng một đoạn openpyxl để xem file —
và hay vấp cùng mấy cái bẫy:
- **Sheet ẩn** bị cộng vào tổng. Sheet ẩn có thể là dữ liệu kỳ cũ, hoặc do macro virus chèn vào.
- **Công thức chưa có giá trị tính sẵn** (file do thư viện ghi ra, chưa mở bằng Excel/LibreOffice):
  đọc `data_only=True` sẽ được ô trống, rồi tổng thành 0 mà không ai thấy.
- **Dòng tiêu đề không nằm ở dòng 1** (bản kết xuất có vài dòng tên đơn vị, tên báo cáo ở trên).
- **Tên cột dạng NFD** (file đi qua macOS): nhìn giống hệt nhưng so chuỗi không khớp.
- **File `~$...`** là file khoá của Excel: file gốc đang được mở trên máy đó, không phải dữ liệu.
- **.xls đời cũ**: openpyxl không đọc được.

Script chỉ đưa ra tên sheet, tên cột và con số đếm — không đưa nội dung ô dữ liệu, nên dùng được
với file có dữ liệu cá nhân.
"""
from __future__ import annotations

import argparse
import sys
import unicodedata
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _chung import can_thu_vien, in_json  # noqa: E402

DUOI_DOC = {".xlsx", ".xlsm", ".xls", ".csv"}
# File lớn hơn ngưỡng này đọc ở chế độ read_only: nhanh và ít RAM, nhưng openpyxl không cho
# biết ô gộp ở chế độ đó.
NGUONG_READ_ONLY_MB = 15
SO_DONG_DO_TIEU_DE = 30


def _co_chu(v) -> bool:
    return isinstance(v, str) and v.strip() != ""


def doan_dong_tieu_de(cac_dong: list[tuple]) -> int | None:
    """Dòng (1-based) có nhiều ô chữ nhất trong các dòng đầu; hoà thì lấy dòng trên cùng.

    Dòng tiêu đề của bản kết xuất là dòng chữ dày nhất; các dòng tên đơn vị/tên báo cáo phía trên
    thường chỉ có một hai ô."""
    tot, dong_tot = 1, None
    for i, dong in enumerate(cac_dong, 1):
        n = sum(1 for v in dong if _co_chu(v))
        if n > tot:
            tot, dong_tot = n, i
    return dong_tot


def _ten_cot(dong: tuple) -> list[str]:
    return [str(v).strip() if v is not None else "" for v in dong]


def kham_sheet(ws, ws_gia_tri, toi_da_dong: int, read_only: bool) -> dict:
    so_dong, so_cot = ws.max_row or 0, ws.max_column or 0
    dau = [tuple(c.value for c in r) for r in ws.iter_rows(max_row=min(so_dong, SO_DONG_DO_TIEU_DE))]
    dong_td = doan_dong_tieu_de(dau)
    tieu_de = _ten_cot(dau[dong_td - 1]) if dong_td else []
    while tieu_de and tieu_de[-1] == "":
        tieu_de.pop()

    canh_bao = []
    khong_nfc = [t for t in tieu_de if t and unicodedata.normalize("NFC", t) != t]
    if khong_nfc:
        canh_bao.append(f"{len(khong_nfc)} tên cột không ở dạng NFC — chuẩn hoá NFC trước khi so tên cột")
    trung = sorted({t for t in tieu_de if t and tieu_de.count(t) > 1})
    if trung:
        canh_bao.append(f"tên cột trùng: {', '.join(trung)} — đọc theo tên sẽ lấy nhầm cột")

    so_ct = ct_chua_tinh = 0
    da_quet = min(so_dong, toi_da_dong)
    hang_gt = ws_gia_tri.iter_rows(max_row=da_quet, values_only=True) if ws_gia_tri is not None else None
    for r in ws.iter_rows(max_row=da_quet, values_only=True):
        gt = next(hang_gt) if hang_gt is not None else None
        for j, v in enumerate(r):
            if isinstance(v, str) and v.startswith("="):
                so_ct += 1
                if gt is not None and (j >= len(gt) or gt[j] is None):
                    ct_chua_tinh += 1
    if ct_chua_tinh:
        canh_bao.append(f"{ct_chua_tinh} ô công thức chưa có giá trị tính sẵn — đọc data_only sẽ ra ô trống; "
                        "tính lại bằng LibreOffice trước khi đọc số")

    kq = {
        "ten": ws.title,
        "trang_thai": ws.sheet_state,  # visible | hidden | veryHidden
        "so_dong": so_dong,
        "so_cot": so_cot,
        "dong_tieu_de": dong_td,
        "tieu_de": tieu_de,
        "so_cong_thuc": so_ct,
        "cong_thuc_chua_co_gia_tri": ct_chua_tinh,
        "da_quet_dong": da_quet,
        "quet_het": da_quet >= so_dong,
        "canh_bao": canh_bao,
    }
    if not read_only:
        kq["so_vung_gop"] = len(ws.merged_cells.ranges)
    return kq


def kham_xlsx(p: Path, toi_da_dong: int) -> dict:
    import openpyxl

    mb = p.stat().st_size / 1_048_576
    read_only = mb > NGUONG_READ_ONLY_MB
    with zipfile.ZipFile(p) as z:
        co_macro = any(n.lower().endswith("vbaproject.bin") for n in z.namelist())
    wb = openpyxl.load_workbook(p, read_only=read_only, data_only=False)
    wb_gt = openpyxl.load_workbook(p, read_only=True, data_only=True)
    try:
        sheets = [kham_sheet(ws, wb_gt[ws.title], toi_da_dong, read_only) for ws in wb.worksheets]
    finally:
        wb_gt.close()
        if read_only:
            wb.close()

    canh_bao = []
    an = [s["ten"] for s in sheets if s["trang_thai"] != "visible"]
    if an:
        canh_bao.append(f"sheet ẩn: {', '.join(an)} — đừng gộp vào tổng; sheet ẩn lạ có thể do macro virus chèn")
    if co_macro:
        canh_bao.append("file chứa macro (vbaProject.bin) — đừng bật macro; chỉ đọc dữ liệu")
    return {"dinh_dang": p.suffix.lower(), "dung_luong": f"{mb:.1f} MB", "che_do_read_only": read_only,
            "co_macro": co_macro, "sheet": sheets, "canh_bao": canh_bao}


def kham_xls(p: Path) -> dict:
    try:
        import xlrd  # noqa: F401
    except ImportError:
        return {"dinh_dang": ".xls", "loi": "định dạng .xls đời cũ — openpyxl không đọc được",
                "goi_y": f'soffice --headless --convert-to xlsx --outdir <thư mục tạm> "{p.name}" '
                         "rồi khám file .xlsx vừa tạo (không ghi đè file gốc)"}
    import xlrd

    wb = xlrd.open_workbook(str(p), on_demand=True)
    sheets = []
    for i in range(wb.nsheets):
        sh = wb.sheet_by_index(i)
        dau = [tuple(sh.row_values(r)) for r in range(min(sh.nrows, SO_DONG_DO_TIEU_DE))]
        dong_td = doan_dong_tieu_de(dau)
        sheets.append({"ten": sh.name, "trang_thai": "hidden" if sh.visibility else "visible",
                       "so_dong": sh.nrows, "so_cot": sh.ncols, "dong_tieu_de": dong_td,
                       "tieu_de": _ten_cot(dau[dong_td - 1]) if dong_td else []})
    return {"dinh_dang": ".xls", "sheet": sheets, "canh_bao": []}


def kham_csv(p: Path) -> dict:
    tho = p.read_bytes()[:65536]
    van_ban, enc = tho.decode("latin-1"), "latin-1"  # latin-1 không bao giờ lỗi: phương án cuối
    for thu in ("utf-8-sig", "cp1258"):
        try:
            van_ban, enc = tho.decode(thu), thu
            break
        except UnicodeDecodeError:
            continue
    dong_dau = van_ban.splitlines()[0] if van_ban else ""
    phan_cach = max((",", ";", "\t"), key=dong_dau.count)
    return {"dinh_dang": ".csv", "ma_hoa": enc, "phan_cach": phan_cach,
            "tieu_de": [c.strip() for c in dong_dau.split(phan_cach)], "canh_bao": []}


def kham_tep(p: Path, toi_da_dong: int) -> dict:
    kq: dict = {"tep": str(p)}
    khoa = p.with_name("~$" + p.name)
    try:
        if p.suffix.lower() in (".xlsx", ".xlsm"):
            kq.update(kham_xlsx(p, toi_da_dong))
        elif p.suffix.lower() == ".xls":
            kq.update(kham_xls(p))
        else:
            kq.update(kham_csv(p))
    except (zipfile.BadZipFile, OSError, KeyError, ValueError) as e:
        kq["loi"] = f"không đọc được: {e}"
    if khoa.exists():
        kq.setdefault("canh_bao", []).append(
            f"có file khoá {khoa.name}: file đang mở trong Excel — có thể chưa lưu thay đổi mới nhất")
    return kq


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("duong_dan", nargs="+", help="File hoặc thư mục")
    ap.add_argument("--toi-da-dong", type=int, default=5000,
                    help="Số dòng tối đa mỗi sheet quét để đếm công thức (mặc định 5000)")
    a = ap.parse_args()
    can_thu_vien("openpyxl")

    tep, bo_qua = [], []
    for d in map(Path, a.duong_dan):
        ds = sorted(d.iterdir()) if d.is_dir() else [d]
        for p in ds:
            if p.name.startswith("~$"):
                bo_qua.append(p.name)
            elif p.is_file() and p.suffix.lower() in DUOI_DOC:
                tep.append(p)
            elif not d.is_dir():
                print(f"Không tìm thấy hoặc không phải file bảng tính: {p}", file=sys.stderr)
                return 1
    in_json({"tep": [kham_tep(p, a.toi_da_dong) for p in tep],
             "bo_qua_file_khoa": bo_qua})
    return 0


if __name__ == "__main__":
    sys.exit(main())
