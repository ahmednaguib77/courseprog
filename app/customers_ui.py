from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QMessageBox,
    QFileDialog, QDialog, QFormLayout, QSpinBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap

from .paths import media_abs
from .media_store import save_to_media, is_relative_media_path
from .db import (
    customer_search_contains, customer_create, customer_update,
    customer_delete, customer_get
)


class CustomerDialog(QDialog):
    def __init__(self, parent=None, initial=None):
        super().__init__(parent)
        self.setWindowTitle("بيانات العميل")
        self.initial = initial or {}
        self.photo_path = self.initial.get("photo_path")

        layout = QVBoxLayout()

        form = QFormLayout()

        self.name = QLineEdit(self.initial.get("full_name", ""))
        form.addRow("الاسم:", self.name)

        self.phone = QLineEdit(self.initial.get("phone", ""))
        form.addRow("الموبايل:", self.phone)

        self.age = QSpinBox()
        self.age.setRange(1, 120)
        self.age.setValue(int(self.initial.get("age", 18) or 18))
        form.addRow("السن:", self.age)

        layout.addLayout(form)

        # صورة العميل
        img_row = QHBoxLayout()
        self.photo_label = QLabel("لا توجد صورة")
        self.photo_label.setFixedHeight(140)
        self.photo_label.setAlignment(Qt.AlignCenter)
        self.photo_label.setStyleSheet("border:1px solid #aaa;")
        img_row.addWidget(self.photo_label, 1)

        btns_img = QVBoxLayout()
        self.btn_pick = QPushButton("اختيار صورة")
        self.btn_pick.clicked.connect(self.pick_image)
        btns_img.addWidget(self.btn_pick)

        self.btn_clear = QPushButton("حذف الصورة")
        self.btn_clear.clicked.connect(self.clear_image)
        btns_img.addWidget(self.btn_clear)

        btns_img.addStretch(1)
        img_row.addLayout(btns_img)

        layout.addLayout(img_row)

        self._refresh_preview()

        # أزرار
        row = QHBoxLayout()
        self.btn_save = QPushButton("حفظ")
        self.btn_cancel = QPushButton("إلغاء")
        self.btn_save.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)
        row.addWidget(self.btn_save)
        row.addWidget(self.btn_cancel)
        layout.addLayout(row)

        self.setLayout(layout)

    def get_data(self):
        return {
            "full_name": self.name.text().strip(),
            "phone": self.phone.text().strip(),
            "age": int(self.age.value()),
            "photo_path": self.photo_path
        }


    def pick_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "اختر صورة العميل",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.webp)"
        )
        if path:
            self.photo_path = path
            self._refresh_preview()

    def clear_image(self):
        self.photo_path = None
        self._refresh_preview()

    def _refresh_preview(self):
        if not self.photo_path:
            self.photo_label.setText("لا توجد صورة")
            self.photo_label.setPixmap(QPixmap())
            return

        p = self.photo_path

        # لو مسار نسبي (داخل media) حوّله لمسار فعلي
        if is_relative_media_path(p):
            p = str(media_abs(p))

        pix = QPixmap(p)
        if pix.isNull():
            self.photo_label.setText("الصورة غير صالحة أو غير موجودة")
            self.photo_label.setPixmap(QPixmap())
            return

        scaled = pix.scaled(220, 140, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.photo_label.setPixmap(scaled)
        self.photo_label.setText("")



class CustomersPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        # شريط بحث + أزرار
        top = QHBoxLayout()
        top.addWidget(QLabel("بحث (اسم/موبايل):"))

        self.search = QLineEdit()
        self.search.setPlaceholderText("اكتب أي جزء من الاسم أو رقم الموبايل...")
        self.search.textChanged.connect(self.refresh)  # Live search
        top.addWidget(self.search, 1)

        self.btn_add = QPushButton("إضافة عميل")
        self.btn_edit = QPushButton("تعديل")
        self.btn_delete = QPushButton("حذف")

        self.btn_add.clicked.connect(self.add_customer)
        self.btn_edit.clicked.connect(self.edit_customer)
        self.btn_delete.clicked.connect(self.delete_customer)

        top.addWidget(self.btn_add)
        top.addWidget(self.btn_edit)
        top.addWidget(self.btn_delete)

        layout.addLayout(top)

        # جدول العملاء
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["ID", "الاسم", "الموبايل", "السن"])
        self.table.setColumnHidden(0, True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.doubleClicked.connect(self.edit_customer)
        self.table.doubleClicked.connect(self.open_details)

        layout.addWidget(self.table)

        self.setLayout(layout)
        self.refresh()

    def open_details(self):
        cid = self.current_customer_id()
        if not cid:
            return
    
        from .enrollments_ui import EnrollmentsPage
        dlg = QDialog(self)
        dlg.setWindowTitle("تفاصيل العميل")
    
        layout = QVBoxLayout()
        page = EnrollmentsPage()
        page.refresh_for_customer(cid)
    
        layout.addWidget(page)
        dlg.setLayout(layout)
        dlg.resize(800, 400)
        dlg.exec()

    def current_customer_id(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        return int(self.table.item(row, 0).text())

    def refresh(self):
        q = self.search.text()
        rows = customer_search_contains(q)

        self.table.setRowCount(0)
        for r in rows:
            cid, full_name, phone, age, photo_path = r
            row_index = self.table.rowCount()
            self.table.insertRow(row_index)
            self.table.setItem(row_index, 0, QTableWidgetItem(str(cid)))
            self.table.setItem(row_index, 1, QTableWidgetItem(full_name))
            self.table.setItem(row_index, 2, QTableWidgetItem(phone))
            self.table.setItem(row_index, 3, QTableWidgetItem(str(age)))

        self.table.resizeColumnsToContents()

    
    def add_customer(self):
        dlg = CustomerDialog(self)
        if dlg.exec() != QDialog.Accepted:
            return

        data = dlg.get_data()  # ✅ لازم قبل أي استخدام لـ data

        if not data["full_name"] or not data["phone"]:
            QMessageBox.warning(self, "خطأ", "الاسم والموبايل مطلوبين.")
            return

        # ✅ حفظ الصورة داخل AppData/media لو موجودة
        photo_rel = None
        if data["photo_path"]:
            try:
                photo_rel = save_to_media(data["photo_path"], "customers")
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"تعذر حفظ الصورة.\n\n{e}")
                return

        try:
            customer_create(
            data["full_name"],
            data["phone"],
            data["age"],
            photo_rel
        )
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر الحفظ.\n\n{e}")
            return

        self.refresh()
    def edit_customer(self):
        cid = self.current_customer_id()
        if not cid:
            QMessageBox.information(self, "تنبيه", "اختر عميل من الجدول.")
            return

        cust = customer_get(cid)
        if not cust:
            QMessageBox.warning(self, "خطأ", "العميل غير موجود.")
            return

        _id, full_name, phone, age, photo_path = cust
        initial = {
            "id": _id,
            "full_name": full_name,
            "phone": phone,
            "age": int(age),
            "photo_path": photo_path,
        }

        dlg = CustomerDialog(self, initial=initial)
        if dlg.exec() != QDialog.Accepted:
            return

        data = dlg.get_data()
        if not data["full_name"] or not data["phone"]:
            QMessageBox.warning(self, "خطأ", "الاسم والموبايل مطلوبين.")
            return

        photo_rel = data["photo_path"]
        if photo_rel and not is_relative_media_path(photo_rel):
            try:
                photo_rel = save_to_media(photo_rel, "customers")
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"تعذر حفظ الصورة.\n\n{e}")
                return

        try:
            customer_update(cid, data["full_name"], data["phone"], data["age"], photo_rel)
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر التعديل.\n\n{e}")
            return
        self.refresh()

    def delete_customer(self):
        cid = self.current_customer_id()
        if not cid:
            QMessageBox.information(self, "تنبيه", "اختر عميل من الجدول.")
            return

        ok = QMessageBox.question(self, "تأكيد", "هل تريد حذف العميل؟")
        if ok != QMessageBox.Yes:
            return

        try:
            customer_delete(cid)
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر الحذف.\n\n{e}")
            return

        self.refresh()
