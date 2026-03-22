from datetime import datetime
import csv
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QFileDialog, QMessageBox
)
from .db import customers_needing_renewal

CURRENT_YEAR = datetime.now().year

class RenewalsPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        top = QHBoxLayout()
        self.title = QLabel(f"العملاء المحتاجين تجديد (حتى سنة {CURRENT_YEAR})")
        top.addWidget(self.title)

        top.addStretch(1)

        self.btn_refresh = QPushButton("تحديث")
        self.btn_export = QPushButton("تصدير CSV")
        top.addWidget(self.btn_refresh)
        top.addWidget(self.btn_export)

        self.btn_refresh.clicked.connect(self.refresh)
        self.btn_export.clicked.connect(self.export_csv)

        layout.addLayout(top)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels([
            "Customer ID", "الاسم", "الموبايل", "السن",
            "الكورس", "مدة (سنين)", "سنة الاشتراك", "سنة الانتهاء"
        ])
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)

        layout.addWidget(self.table)
        self.setLayout(layout)

        self._rows = []
        self.refresh()

    def refresh(self):
        self._rows = customers_needing_renewal(CURRENT_YEAR)
        self.table.setRowCount(0)

        for (cid, name, phone, age, course_name, dur, year_taken, expires_year) in self._rows:
            r = self.table.rowCount()
            self.table.insertRow(r)
            self.table.setItem(r, 0, QTableWidgetItem(str(cid)))
            self.table.setItem(r, 1, QTableWidgetItem(name))
            self.table.setItem(r, 2, QTableWidgetItem(phone))
            self.table.setItem(r, 3, QTableWidgetItem(str(age)))
            self.table.setItem(r, 4, QTableWidgetItem(course_name))
            self.table.setItem(r, 5, QTableWidgetItem(str(dur)))
            self.table.setItem(r, 6, QTableWidgetItem(str(year_taken)))
            self.table.setItem(r, 7, QTableWidgetItem(str(expires_year)))

        self.table.resizeColumnsToContents()

    def export_csv(self):
        if not self._rows:
            QMessageBox.information(self, "معلومة", "لا يوجد بيانات للتصدير.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "حفظ ملف CSV",
            f"renewals_{CURRENT_YEAR}.csv",
            "CSV Files (*.csv)"
        )
        if not path:
            return

        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                w.writerow([
                    "customer_id", "full_name", "phone", "age",
                    "course_name", "duration_years", "year_taken", "expires_year"
                ])
                for row in self._rows:
                    w.writerow(row)
            QMessageBox.information(self, "تم", f"تم حفظ الملف:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر التصدير.\n\n{e}")
