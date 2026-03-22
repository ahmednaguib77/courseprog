import csv
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QMessageBox
)

from .db import export_all_customers, export_all_courses, export_all_enrollments


def _write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            w.writerow(r)


class ExportPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        layout.addWidget(QLabel("تصدير كامل للـ Access / Excel (CSV)"))

        row = QHBoxLayout()
        self.btn_export = QPushButton("Export All (3 CSV)")
        row.addWidget(self.btn_export)
        row.addStretch(1)
        layout.addLayout(row)

        self.btn_export.clicked.connect(self.export_all)

        layout.addStretch(1)
        self.setLayout(layout)

    def export_all(self):
        folder = QFileDialog.getExistingDirectory(self, "اختر فولدر للحفظ")
        if not folder:
            return

        try:
            customers = export_all_customers()
            courses = export_all_courses()
            enrollments = export_all_enrollments()

            _write_csv(
                f"{folder}/customers.csv",
                ["id","full_name","phone","age","photo_path"],
                customers
            )
            _write_csv(
                f"{folder}/courses.csv",
                ["id","name","duration_years"],
                courses
            )
            _write_csv(
                f"{folder}/enrollments.csv",
                ["id","customer_id","course_id","year_taken",
                 "certificate_received","card_received","replacement_requested",
                 "certificate_image_path","created_at"],
                enrollments
            )

            QMessageBox.information(self, "تم", "تم التصدير بنجاح:\ncustomers.csv\ncourses.csv\nenrollments.csv")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل التصدير.\n\n{e}")
