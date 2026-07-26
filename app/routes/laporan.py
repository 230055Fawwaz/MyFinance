# ==========================================
# Nama File: laporan.py
# Deskripsi: Rute khusus fitur-fitur halaman laporan
# Penulis:   Fawwaz Yaqzhan
# Tanggal:   20-05-2026
# Catatan:
#   - Hanya rute yang ada di halaman laporan
#   - Rute lain ada di file tersendiri
# ==========================================

from io import StringIO, BytesIO
import csv
from datetime import datetime, timedelta, timezone
from sqlalchemy import func

from flask import render_template, request, Blueprint, Response
from app.models import db, Category, Transaction, SubCategory

from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

laporan_bp = Blueprint("laporan", __name__)


@laporan_bp.route("/laporan_hasil")
def laporan_hasil():
    # 1. Ambil string dari filter HTML
    start_date_str = request.args.get("start_date")
    end_date_str = request.args.get("end_date")

    # 2. Konversi Tanggal
    if start_date_str and end_date_str:
        start_date_obj = datetime.strptime(start_date_str, "%Y-%m-%d")
        end_date_raw = datetime.strptime(end_date_str, "%Y-%m-%d")
        end_date_obj = end_date_raw.replace(hour=23, minute=59, second=59)
    else:
        hari_ini = datetime.now(timezone.utc).replace(tzinfo=None)
        start_date_obj = hari_ini - timedelta(days=30)
        end_date_obj = hari_ini

        start_date_str = start_date_obj.strftime("%Y-%m-%d")
        end_date_str = end_date_obj.strftime("%Y-%m-%d")

    # 3. Ambil data terpisah untuk Pemasukan dan Pengeluaran
    income_by_category, income_by_subcategory = ambil_data_agregasi(start_date_obj, end_date_obj, transaction_type="income")
    expense_by_category, expense_by_subcategory = ambil_data_agregasi(start_date_obj, end_date_obj, transaction_type="expense")

    # 4. Hitung Grand Total untuk Ringkasan Laporan
    total_income = sum(item.total for item in income_by_category)
    total_expense = sum(item.total for item in expense_by_category)
    net_income = total_income - total_expense  # Selisih / Laba-Rugi

    return render_template(
        "laporan.html",
        # Data Pemasukan
        income_categories=income_by_category,
        income_subcategories=income_by_subcategory,
        # Data Pengeluaran
        expense_categories=expense_by_category,
        expense_subcategories=expense_by_subcategory,
        # Summary Angka
        total_income=total_income,
        total_expense=total_expense,
        net_income=net_income,
        # Filter Date String
        start_date=start_date_str,
        end_date=end_date_str,
    )


def ambil_data_agregasi(start_date, end_date, transaction_type="expense"):
    """
    Fungsi pembantu untuk memfilter dan mengagregasi total transaksi.
    transaction_type: "expense", "income", atau "all"
    """
    # Mengonversi string tanggal ke datetime jika dikirim berupa string
    if isinstance(start_date, str) and start_date:
        start_date = datetime.strptime(start_date, "%Y-%m-%d")
    if isinstance(end_date, str) and end_date:
        end_date = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)

    # Base Query Kategori Utama
    query = (
        db.session.query(
            Category.nama.label("category_name"),
            Category.type.label("category_type"),
            func.sum(Transaction.amount).label("total"),
        )
        .join(SubCategory, Transaction.subcategory_id == SubCategory.id)
        .join(Category, SubCategory.category_id == Category.id)
    )

    # Base Query Subkategori
    query_sub = (
        db.session.query(
            Category.nama.label("category_name"),
            SubCategory.nama.label("subcategory_name"),
            Category.type.label("category_type"),
            func.sum(Transaction.amount).label("total"),
        )
        .join(SubCategory, Transaction.subcategory_id == SubCategory.id)
        .join(Category, SubCategory.category_id == Category.id)
    )

    # Filter berdasarkan Tipe (Expense / Income / All)
    if transaction_type in ["expense", "income"]:
        query = query.filter(Category.type == transaction_type)
        query_sub = query_sub.filter(Category.type == transaction_type)

    # Filter Rentang Tanggal
    if start_date:
        query = query.filter(Transaction.date >= start_date)
        query_sub = query_sub.filter(Transaction.date >= start_date)
    if end_date:
        query = query.filter(Transaction.date <= end_date)
        query_sub = query_sub.filter(Transaction.date <= end_date)

    # Pengelompokan & Pengurutan
    categories = query.group_by(Category.id, Category.nama, Category.type).order_by(func.sum(Transaction.amount).desc()).all()
    subcategories = (
        query_sub.group_by(Category.id, Category.nama, SubCategory.id, SubCategory.nama, Category.type)
        .order_by(Category.nama, func.sum(Transaction.amount).desc())
        .all()
    )

    return categories, subcategories


@laporan_bp.route("/laporan/download/csv")
def download_csv():
    start_date = request.args.get("start_date", "")
    end_date = request.args.get("end_date", "")

    # Ambil kedua tipe data
    inc_categories, inc_subcategories = ambil_data_agregasi(start_date, end_date, transaction_type="income")
    exp_categories, exp_subcategories = ambil_data_agregasi(start_date, end_date, transaction_type="expense")

    si = StringIO()
    cw = csv.writer(si)

    # Header CSV baru
    cw.writerow(["Tipe", "Kategori / Subkategori", "Jenis Tingkat", "Total"])

    # Tulis Pemasukan
    for cat in inc_categories:
        cw.writerow(["Pemasukan", cat.category_name, "Kategori Utama", cat.total])
        for sub in inc_subcategories:
            if sub.category_name == cat.category_name:
                cw.writerow(["Pemasukan", sub.subcategory_name, "Subkategori", sub.total])

    # Tulis Pengeluaran
    for cat in exp_categories:
        cw.writerow(["Pengeluaran", cat.category_name, "Kategori Utama", cat.total])
        for sub in exp_subcategories:
            if sub.category_name == cat.category_name:
                cw.writerow(["Pengeluaran", sub.subcategory_name, "Subkategori", sub.total])

    response = Response(si.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = (
        f"attachment; filename=laporan_keuangan_{start_date}_to_{end_date}.csv"
    )
    return response


@laporan_bp.route("/laporan/download/pdf")
def download_pdf():
    start_date = request.args.get("start_date", "")
    end_date = request.args.get("end_date", "")

    # Ambil kedua tipe data
    inc_categories, inc_subcategories = ambil_data_agregasi(start_date, end_date, transaction_type="income")
    exp_categories, exp_subcategories = ambil_data_agregasi(start_date, end_date, transaction_type="expense")

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    story = []

    styles = getSampleStyleSheet()
    story.append(Paragraph("<b>Laporan Arus Kas & Analisis Keuangan</b>", styles["Title"]))
    if start_date and end_date:
        story.append(Paragraph(f"<font color='grey'>Periode: {start_date} s/d {end_date}</font>", styles["Normal"]))
    story.append(Spacer(1, 20))

    # Header Tabel PDF
    table_data = [["Tipe", "Kategori / Subkategori", "Total"]]
    table_styles = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#343a40")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (0, 0), (1, -1), "LEFT"),
        ("ALIGN", (2, 0), (2, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dee2e6")),
    ]

    row_idx = 1
    # Gabungkan data untuk dimasukkan ke tabel
    # Masukkan data Pemasukan terlebih dahulu
    for cat in inc_categories:
        table_data.append(["Pemasukan", cat.category_name, f"Rp {cat.total:,.2f}"])
        table_styles.append(("FONTNAME", (0, row_idx), (-1, row_idx), "Helvetica-Bold"))
        table_styles.append(("BACKGROUND", (0, row_idx), (-1, row_idx), colors.HexColor("#e6f4ea"))) # Hijau tipis
        row_idx += 1
        for sub in inc_subcategories:
            if sub.category_name == cat.category_name:
                table_data.append(["Pemasukan", f"   • {sub.subcategory_name}", f"Rp {sub.total:,.2f}"])
                table_styles.append(("TEXTCOLOR", (0, row_idx), (-1, row_idx), colors.HexColor("#6c757d")))
                row_idx += 1

    # Masukkan data Pengeluaran setelahnya
    for cat in exp_categories:
        table_data.append(["Pengeluaran", cat.category_name, f"Rp {cat.total:,.2f}"])
        table_styles.append(("FONTNAME", (0, row_idx), (-1, row_idx), "Helvetica-Bold"))
        table_styles.append(("BACKGROUND", (0, row_idx), (-1, row_idx), colors.HexColor("#fce8e6"))) # Merah tipis
        row_idx += 1
        for sub in exp_subcategories:
            if sub.category_name == cat.category_name:
                table_data.append(["Pengeluaran", f"   • {sub.subcategory_name}", f"Rp {sub.total:,.2f}"])
                table_styles.append(("TEXTCOLOR", (0, row_idx), (-1, row_idx), colors.HexColor("#6c757d")))
                row_idx += 1

    t_table = Table(table_data, colWidths=[100, 250, 182])
    t_table.setStyle(TableStyle(table_styles))
    story.append(t_table)
    doc.build(story)

    buffer.seek(0)
    response = Response(buffer.getvalue(), mimetype="application/pdf")
    response.headers["Content-Disposition"] = (
        f"attachment; filename=laporan_keuangan_{start_date}_to_{end_date}.pdf"
    )
    return response
