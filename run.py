# ==========================================
# Nama File: run.py
# Deskripsi: Entry point bagi aplikasi ini
# Penulis:   Fawwaz Yaqzhan
# Tanggal:   01-04-2026
# ==========================================

from app import app

if __name__ == "__main__":
    app.run(debug=True, exclude_patterns=["*.db", "*.db-wal", "*.db-shm"])
