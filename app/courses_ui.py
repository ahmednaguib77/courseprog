from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QMessageBox, QDialog, QFormLayout, QSpinBox
)
from PySide6.QtCore import Qt
from .db import course_list_all, course_create, course_update, course_delete

class CourseDialog(QDialog):
    def __init__(self, parent=None, initial=None):
        super().__init__(parent)
        self.setWindowTitle("بيانات الكورس")
        initial = initial or {}

        layout = QVBoxLayout()
        form = QFormLayout()

        self.name = QLineEdit(initial.get("name", ""))
        form.addRow("اسم الكورس:", self.name)

        self.duration = QSpinBox()
        self.duration.setRange(0, 20)
        self.duration.setValue(int(initial.get("duration_years", 0) or 0))
        form.addRow("مدة التجديد (سنين):", self.duration)

        layout.addLayout(form)

        row = QHBoxLayout()
        btn_save = QPushButton("حفظ")
        btn_cancel = QPushButton("إلغاء")
        btn_save.clicked.connect(self.accept)
        btn_cancel.clicked.connect(self.reject)
        row.addWidget(btn_save)
        row.addWidget(btn_cancel)
        layout.addLayout(row)

        self.setLayout(layout)

    def get_data(self):
        return {
            "name": self.name.text().strip(),
            "duration_years": int(self.duration.value()),
        }

class CoursesPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        top = QHBoxLayout()
        top.addWidget(QLabel("الكورسات"))

        self.btn_add = QPushButton("إضافة كورس")
        self.btn_edit = QPushButton("تعديل")
        self.btn_delete = QPushButton("حذف")

        self.btn_add.clicked.connect(self.add_course)
        self.btn_edit.clicked.connect(self.edit_course)
        self.btn_delete.clicked.connect(self.delete_course)

        top.addStretch(1)
        top.addWidget(self.btn_add)
        top.addWidget(self.btn_edit)
        top.addWidget(self.btn_delete)

        layout.addLayout(top)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["ID", "اسم الكورس", "مدة التجديد (سنين)", "ملاحظة"])
        self.table.setColumnHidden(0, True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.doubleClicked.connect(self.edit_course)
        layout.addWidget(self.table)

        self.setLayout(layout)
        self.refresh()

    def refresh(self):
        rows = course_list_all()
        self.table.setRowCount(0)
        for cid, name, duration in rows:
            r = self.table.rowCount()
            self.table.insertRow(r)
            self.table.setItem(r, 0, QTableWidgetItem(str(cid)))
            self.table.setItem(r, 1, QTableWidgetItem(name))
            self.table.setItem(r, 2, QTableWidgetItem(str(duration)))
            self.table.setItem(r, 3, QTableWidgetItem("لا يحتاج تجديد" if int(duration) == 0 else ""))
        self.table.resizeColumnsToContents()

    def current_id(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        return int(self.table.item(row, 0).text())

    def add_course(self):
        dlg = CourseDialog(self)
        if dlg.exec() != QDialog.Accepted:
            return
        data = dlg.get_data()
        if not data["name"]:
            QMessageBox.warning(self, "خطأ", "اسم الكورس مطلوب.")
            return
        try:
            course_create(data["name"], data["duration_years"])
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر الحفظ.\n\n{e}")
            return
        self.refresh()

    def edit_course(self):
        cid = self.current_id()
        if not cid:
            QMessageBox.information(self, "تنبيه", "اختر كورس من الجدول.")
            return
        row = self.table.currentRow()
        initial = {
            "name": self.table.item(row, 1).text(),
            "duration_years": int(self.table.item(row, 2).text()),
        }
        dlg = CourseDialog(self, initial=initial)
        if dlg.exec() != QDialog.Accepted:
            return
        data = dlg.get_data()
        if not data["name"]:
            QMessageBox.warning(self, "خطأ", "اسم الكورس مطلوب.")
            return
        try:
            course_update(cid, data["name"], data["duration_years"])
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر التعديل.\n\n{e}")
            return
        self.refresh()

    def delete_course(self):
        cid = self.current_id()
        if not cid:
            QMessageBox.information(self, "تنبيه", "اختر كورس من الجدول.")
            return
        ok = QMessageBox.question(self, "تأكيد", "هل تريد حذف الكورس؟")
        if ok != QMessageBox.Yes:
            return
        try:
            course_delete(cid)
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر الحذف.\n\n{e}\n\n(لو الكورس مرتبط باشتراكات لازم تحذف الاشتراكات أولاً)")
            return
        self.refresh()
