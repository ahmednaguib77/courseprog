import zipfile
import shutil
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QMessageBox
)

from .paths import app_data_dir, db_path, media_dir


def _safe_copytree(src: Path, dst: Path):
    if not src.exists():
        return
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


class BackupPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        layout.addWidget(QLabel("نسخ احتياطي / استعادة (DB + الصور)"))

        row = QHBoxLayout()
        self.btn_export = QPushButton("عمل Backup (ZIP)")
        self.btn_restore = QPushButton("استعادة Backup (ZIP)")
        row.addWidget(self.btn_export)
        row.addWidget(self.btn_restore)
        layout.addLayout(row)

        self.btn_export.clicked.connect(self.export_backup)
        self.btn_restore.clicked.connect(self.restore_backup)

        self.info = QLabel(
            f"مسار البيانات:\n{app_data_dir()}\n\n"
            f"DB:\n{db_path()}\n\n"
            f"Media:\n{media_dir()}"
        )
        self.info.setTextInteractionFlags(self.info.textInteractionFlags())
        layout.addWidget(self.info)

        layout.addStretch(1)
        self.setLayout(layout)

    def export_backup(self):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"training_center_backup_{ts}.zip"

        out_path, _ = QFileDialog.getSaveFileName(
            self, "حفظ ملف Backup", default_name, "ZIP Files (*.zip)"
        )
        if not out_path:
            return

        try:
            with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
                # DB
                if db_path().exists():
                    z.write(db_path(), arcname="data.sqlite3")
                # media folder
                mdir = media_dir()
                if mdir.exists():
                    for p in mdir.rglob("*"):
                        if p.is_file():
                            arc = str(Path("media") / p.relative_to(mdir))
                            z.write(p, arcname=arc)

            QMessageBox.information(self, "تم", f"تم إنشاء Backup:\n{out_path}")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل إنشاء Backup.\n\n{e}")

    def restore_backup(self):
        in_path, _ = QFileDialog.getOpenFileName(
            self, "اختيار ملف Backup", "", "ZIP Files (*.zip)"
        )
        if not in_path:
            return

        ok = QMessageBox.question(
            self,
            "تأكيد",
            "الاستعادة ستستبدل البيانات الحالية (قاعدة البيانات + الصور). هل تريد المتابعة؟"
        )
        if ok != QMessageBox.Yes:
            return

        try:
            tmp = app_data_dir() / "_restore_tmp"
            if tmp.exists():
                shutil.rmtree(tmp)
            tmp.mkdir(parents=True, exist_ok=True)

            with zipfile.ZipFile(in_path, "r") as z:
                z.extractall(tmp)

            # توقعاتنا داخل zip:
            # data.sqlite3
            # media/...
            src_db = tmp / "data.sqlite3"
            src_media = tmp / "media"

            if not src_db.exists():
                raise FileNotFoundError("Backup لا يحتوي على data.sqlite3")

            # استبدال DB
            shutil.copy2(src_db, db_path())

            # استبدال media
            _safe_copytree(src_media, media_dir())

            shutil.rmtree(tmp, ignore_errors=True)

            QMessageBox.information(self, "تم", "تمت الاستعادة بنجاح.\nأغلق وافتح البرنامج مرة أخرى.")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل الاستعادة.\n\n{e}")
