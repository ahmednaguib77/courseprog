from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QLineEdit, QMessageBox, QCheckBox
)

from .db import user_list, user_set_password, user_create
from .auth import hash_password


class AdminToolsPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        layout.addWidget(QLabel("أدوات المدير: استرجاع/تغيير كلمات السر"))

        # ===== Reset Password =====
        row = QHBoxLayout()
        row.addWidget(QLabel("المستخدم:"))
        self.users = QComboBox()
        row.addWidget(self.users, 1)
        layout.addLayout(row)

        self.reload_users()

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("كلمة سر جديدة:"))
        self.pw = QLineEdit()
        self.pw.setEchoMode(QLineEdit.Password)
        row2.addWidget(self.pw, 1)
        layout.addLayout(row2)

        self.btn = QPushButton("Reset Password")
        self.btn.clicked.connect(self.reset_pw)
        layout.addWidget(self.btn)

        # ===== Create User =====
        layout.addSpacing(10)
        layout.addWidget(QLabel("— إنشاء مستخدم جديد —"))

        row3 = QHBoxLayout()
        row3.addWidget(QLabel("Username:"))
        self.new_user = QLineEdit()
        row3.addWidget(self.new_user, 1)
        layout.addLayout(row3)

        row4 = QHBoxLayout()
        row4.addWidget(QLabel("Password:"))
        self.new_pw = QLineEdit()
        self.new_pw.setEchoMode(QLineEdit.Password)
        row4.addWidget(self.new_pw, 1)
        layout.addLayout(row4)

        row5 = QHBoxLayout()
        self.chk_admin = QCheckBox("Admin")
        row5.addWidget(self.chk_admin)
        row5.addStretch(1)
        layout.addLayout(row5)

        self.btn_create = QPushButton("Create User")
        self.btn_create.clicked.connect(self.create_user)
        layout.addWidget(self.btn_create)

        layout.addStretch(1)
        self.setLayout(layout)

    def reload_users(self):
        self.users.clear()
        for uid, username, is_admin in user_list():
            self.users.addItem(f"{username} ({'Admin' if is_admin else 'User'})", username)

    def reset_pw(self):
        username = self.users.currentData()
        new_pw = self.pw.text().strip()

        if not username:
            QMessageBox.warning(self, "خطأ", "لا يوجد مستخدم.")
            return
        if not new_pw:
            QMessageBox.warning(self, "خطأ", "اكتب كلمة السر الجديدة.")
            return

        try:
            affected = user_set_password(username, hash_password(new_pw))
            if affected == 0:
                QMessageBox.warning(self, "خطأ", "لم يتم العثور على المستخدم.")
                return
            QMessageBox.information(self, "تم", f"تم تغيير كلمة السر للمستخدم: {username}")
            self.pw.clear()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل تغيير كلمة السر.\n\n{e}")

    def create_user(self):
        username = self.new_user.text().strip()
        password = self.new_pw.text().strip()
        is_admin = 1 if self.chk_admin.isChecked() else 0

        if not username:
            QMessageBox.warning(self, "خطأ", "اكتب اسم المستخدم.")
            return
        if not password:
            QMessageBox.warning(self, "خطأ", "اكتب كلمة السر.")
            return

        try:
            user_create(username, hash_password(password), is_admin=is_admin)
            QMessageBox.information(self, "تم", f"تم إنشاء المستخدم: {username}")
            self.new_user.clear()
            self.new_pw.clear()
            self.chk_admin.setChecked(False)
            self.reload_users()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر إنشاء المستخدم.\n\n{e}")
