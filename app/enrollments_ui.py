from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QMessageBox, QDialog,
    QFormLayout, QSpinBox, QComboBox, QCheckBox, QFileDialog
)
from PySide6.QtCore import Qt

from .db import (
    customer_search_contains,
    course_list_all,
    enrollment_create,
    enrollment_delete,
    enrollments_by_customer,
    customer_get
)
from .media_store import save_to_media, is_relative_media_path
from .pdf.customer_pdf import generate_customer_pdf, generate_certificate_pdf, open_file


CURRENT_YEAR = datetime.now().year


class EnrollmentDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("إضافة اشتراك")
        self.certificate_image = None

        layout = QVBoxLayout()
        form = QFormLayout()

        # العملاء
        self.customer = QComboBox()
        self.customers = customer_search_contains("")
        for cid, name, phone, age, photo in self.customers:
            self.customer.addItem(f"{name} ({phone})", cid)
        form.addRow("العميل:", self.customer)

        # الكورسات
        self.course = QComboBox()
        self.courses = course_list_all()
        for cid, name, duration in self.courses:
            self.course.addItem(f"{name} (تجديد: {duration} سنة)", (cid, duration))
        form.addRow("الكورس:", self.course)

        # سنة الاشتراك
        self.year = QSpinBox()
        self.year.setRange(2000, CURRENT_YEAR + 1)
        self.year.setValue(CURRENT_YEAR)
        form.addRow("سنة الاشتراك:", self.year)

        # خيارات
        self.cert = QCheckBox("تم استلام الشهادة")
        self.card = QCheckBox("تم استلام الكارنيه")
        self.replace = QCheckBox("طلب بدل فاقد")

        form.addRow("", self.cert)
        form.addRow("", self.card)
        form.addRow("", self.replace)

        # صورة الشهادة
        self.btn_img = QPushButton("إضافة صورة الشهادة")
        self.btn_img.clicked.connect(self.pick_image)
        form.addRow("الشهادة:", self.btn_img)

        layout.addLayout(form)

        # أزرار
        row = QHBoxLayout()
        btn_save = QPushButton("حفظ")
        btn_cancel = QPushButton("إلغاء")
        btn_save.clicked.connect(self.accept)
        btn_cancel.clicked.connect(self.reject)
        row.addWidget(btn_save)
        row.addWidget(btn_cancel)
        layout.addLayout(row)

        self.setLayout(layout)

    def pick_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "صورة الشهادة", "", "Images (*.png *.jpg *.jpeg *.bmp)"
        )
        if path:
            self.certificate_image = path
            self.btn_img.setText("تم اختيار صورة")

    def get_data(self):
        customer_id = self.customer.currentData()
        course_id, duration = self.course.currentData()
        return {
            "customer_id": customer_id,
            "course_id": course_id,
            "duration": duration,
            "year": self.year.value(),
            "cert": self.cert.isChecked(),
            "card": self.card.isChecked(),
            "replace": self.replace.isChecked(),
            "image": self.certificate_image,
        }

class EnrollmentsPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        self.label = QLabel("الاشتراكات حسب العميل")
        layout.addWidget(self.label)

        btns = QHBoxLayout()

        self.btn_add = QPushButton("إضافة اشتراك")
        self.btn_del = QPushButton("حذف الاشتراك المحدد")
        self.btn_pdf_customer = QPushButton("PDF بيانات العميل")
        self.btn_pdf_cert = QPushButton("PDF الشهادة (للصف المحدد)")

        self.btn_add.clicked.connect(self.add_enrollment)
        self.btn_del.clicked.connect(self.delete_selected)
        self.btn_pdf_customer.clicked.connect(self.export_customer_pdf)
        self.btn_pdf_cert.clicked.connect(self.export_certificate_pdf)

        btns.addWidget(self.btn_add)
        btns.addWidget(self.btn_del)
        btns.addStretch(1)
        btns.addWidget(self.btn_pdf_customer)
        btns.addWidget(self.btn_pdf_cert)

        layout.addLayout(btns)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels([
            "ID", "الكورس", "سنة", "ينتهي", "محتاج تجديد",
            "شهادة", "كارنيه", "بدل فاقد"
        ])
        self.table.setColumnHidden(0, True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.table)

        self.setLayout(layout)

    def refresh_for_customer(self, customer_id: int):
        self.current_customer_id = customer_id
        rows = enrollments_by_customer(customer_id)
        self.table.setRowCount(0)

        for r in rows:
            (
                eid, year_taken, cert, card, replace, img,
                course_id, course_name, duration
            ) = r

            expires = None
            needs = "لا"
            if duration > 0:
                expires = year_taken + duration
                if CURRENT_YEAR >= expires:
                    needs = "نعم"

            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(eid)))
            self.table.setItem(row, 1, QTableWidgetItem(course_name))
            self.table.setItem(row, 2, QTableWidgetItem(str(year_taken)))
            self.table.setItem(row, 3, QTableWidgetItem(str(expires) if expires else "—"))
            self.table.setItem(row, 4, QTableWidgetItem(needs))
            self.table.setItem(row, 5, QTableWidgetItem("نعم" if cert else "لا"))
            self.table.setItem(row, 6, QTableWidgetItem("نعم" if card else "لا"))
            self.table.setItem(row, 7, QTableWidgetItem("نعم" if replace else "لا"))

        self.table.resizeColumnsToContents()
        self._rows = rows
        
    def add_enrollment(self):
        dlg = EnrollmentDialog(self)
        if dlg.exec() != QDialog.Accepted:
            return

        data = dlg.get_data()
        cert_rel = data["image"]
        if cert_rel and not is_relative_media_path(cert_rel):
            try:
                cert_rel = save_to_media(cert_rel, "certificates")
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"تعذر حفظ صورة الشهادة.\n\n{e}")
                return
        enrollment_create(
            data["customer_id"],
            data["course_id"],
            data["year"],
            data["cert"],
            data["card"],
            data["replace"],
            cert_rel,
                )

        QMessageBox.information(self, "تم", "تم إضافة الاشتراك.")

        if hasattr(self, "current_customer_id") and self.current_customer_id == data["customer_id"]:
            self.refresh_for_customer(self.current_customer_id)

    def selected_enrollment_row(self):
        r = self.table.currentRow()
        return r

    def selected_enrollment_id(self):
        r = self.selected_enrollment_row()
        if r is None or r < 0:
            return None
        return int(self.table.item(r, 0).text())

    def delete_selected(self):
        eid = self.selected_enrollment_id()
        if not eid:
            QMessageBox.information(self, "تنبيه", "اختر اشتراك من الجدول أولاً.")
            return

        if QMessageBox.question(self, "تأكيد", "حذف الاشتراك المحدد؟") != QMessageBox.Yes:
         return

        try:
            enrollment_delete(eid)
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر الحذف.\n\n{e}")
            return

        # تحديث الجدول
        if hasattr(self, "current_customer_id"):
            self.refresh_for_customer(self.current_customer_id)

    def export_customer_pdf(self):
        if not hasattr(self, "current_customer_id"):
            QMessageBox.information(self, "تنبيه", "افتح عميل أولاً.")
            return

        cust = customer_get(self.current_customer_id)
        if not cust:
            QMessageBox.warning(self, "خطأ", "العميل غير موجود.")
            return

        ens = enrollments_by_customer(self.current_customer_id)

        path, _ = QFileDialog.getSaveFileName(self, "حفظ PDF", "customer.pdf", "PDF Files (*.pdf)")
        if not path:
            return

        generate_customer_pdf(path, cust, ens)
        open_file(path)

    def export_certificate_pdf(self):
        if not hasattr(self, "current_customer_id"):
            QMessageBox.information(self, "تنبيه", "افتح عميل أولاً.")
            return

        r = self.selected_enrollment_row()
        if r is None or r < 0:
            QMessageBox.information(self, "تنبيه", "اختر اشتراك من الجدول أولاً.")
            return

        rows = getattr(self, "_rows", [])
        if r >= len(rows):
            # fallback
            rows = enrollments_by_customer(self.current_customer_id)
            if r >= len(rows):
                QMessageBox.warning(self, "خطأ", "الصف المحدد غير متطابق مع البيانات.")
                return

        cert_img = rows[r][5]  # certificate_image_path

        path, _ = QFileDialog.getSaveFileName(self, "حفظ PDF", "certificate.pdf", "PDF Files (*.pdf)")
        if not path:
            return

        generate_certificate_pdf(path, cert_img)
        open_file(path)
        