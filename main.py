import sys
from app.backup_ui import BackupPage
from app.export_ui import ExportPage
from app.admin_tools_ui import AdminToolsPage

from PySide6.QtCore import QLocale, Qt
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTabWidget
from app.customers_ui import CustomersPage
from app.courses_ui import CoursesPage
from app.enrollments_ui import EnrollmentsPage
from app.renewals_ui import RenewalsPage
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox
)
from app.db import init_db, admin_exists, create_admin, get_user
from app.auth import hash_password, verify_password


class SetupAdminWindow(QWidget):
    def __init__(self, on_done):
        super().__init__()
        self.on_done = on_done
        self.setWindowTitle("إعداد المدير لأول مرة")

        layout = QVBoxLayout()

        layout.addWidget(QLabel("اسم المستخدم (Admin):"))
        self.username = QLineEdit()
        layout.addWidget(self.username)

        layout.addWidget(QLabel("كلمة المرور:"))
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.password)

        layout.addWidget(QLabel("تأكيد كلمة المرور:"))
        self.password2 = QLineEdit()
        self.password2.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.password2)

        self.btn = QPushButton("إنشاء المدير")
        self.btn.clicked.connect(self.create)
        layout.addWidget(self.btn)

        self.setLayout(layout)
        
    def create(self):
        u = self.username.text().strip()
        p1 = self.password.text()
        p2 = self.password2.text()

        if not u or not p1:
            QMessageBox.warning(self, "خطأ", "اكتب اسم المستخدم وكلمة المرور.")
            return
        if p1 != p2:
            QMessageBox.warning(self, "خطأ", "كلمتا المرور غير متطابقتين.")
            return
        if len(p1) < 6:
            QMessageBox.warning(self, "خطأ", "خلي كلمة المرور 6 أحرف على الأقل.")
            return

        create_admin(u, hash_password(p1))
        QMessageBox.information(self, "تم", "تم إنشاء حساب المدير. ادخل الآن.")
        self.close()
        self.on_done()


        create_admin(u, hash_password(p1))
        QMessageBox.information(self, "تم", "تم إنشاء حساب المدير. ادخل الآن.")
        self.close()
        self.parent().show_login()

class LoginWindow(QWidget):
    def __init__(self, app_controller):
        super().__init__()
        self.app_controller = app_controller
        self.setWindowTitle("تسجيل الدخول")

        layout = QVBoxLayout()

        layout.addWidget(QLabel("اسم المستخدم:"))
        self.username = QLineEdit()
        layout.addWidget(self.username)

        layout.addWidget(QLabel("كلمة المرور:"))
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.password)

        row = QHBoxLayout()
        self.btn = QPushButton("دخول")
        self.btn.clicked.connect(self.login)
        row.addWidget(self.btn)

        layout.addLayout(row)
        self.setLayout(layout)

    def login(self):
        u = self.username.text().strip()
        p = self.password.text()
        user = get_user(u)

        if not user:
            QMessageBox.warning(self, "خطأ", "اسم المستخدم غير صحيح.")
            return

        _id, _u, password_hash, is_admin = user
        if not verify_password(p, password_hash):
            QMessageBox.warning(self, "خطأ", "كلمة المرور غير صحيحة.")
            return

        self.close()
        self.app_controller.show_main(is_admin=bool(is_admin), username=_u)

class MainWindow(QWidget):
    def __init__(self, username: str, is_admin: bool):
        super().__init__()
        self.setWindowTitle("Training Center - البرنامج الرئيسي")
        self.resize(900, 520)

        layout = QVBoxLayout()

        header = QLabel(f"أهلاً {username} — صلاحية: {'Admin' if is_admin else 'User'}")
        layout.addWidget(header)

        tabs = QTabWidget()
        tabs.addTab(CustomersPage(), "العملاء")
        tabs.addTab(CoursesPage(), "الكورسات")
        tabs.addTab(EnrollmentsPage(), "الاشتراكات")
        tabs.addTab(RenewalsPage(), "تجديدات")
        tabs.addTab(BackupPage(), "Backup")
        tabs.addTab(ExportPage(), "تصدير")
        if is_admin:
            tabs.addTab(AdminToolsPage(), "أدوات المدير")


        # لاحقًا: tabs.addTab(CoursesPage(), "الكورسات")
        # لاحقًا: tabs.addTab(EnrollmentsPage(), "الاشتراكات")
        layout.addWidget(tabs)

        self.setLayout(layout)


class AppController(QWidget):
    def __init__(self):
        super().__init__()
        init_db()

        self.login_window = None
        self.main_window = None

        self.setup_window = None
        self.login_window = None
        self.main_window = None

        if not admin_exists():
            self.setup_window = SetupAdminWindow(on_done=self.show_login)
            self.setup_window.show()
        else:
            self.show_login()
            print("App started. Admin exists:", admin_exists())


    def show_login(self):
        self.login_window = LoginWindow(self)
        self.login_window.show()

    def show_main(self, is_admin: bool, username: str):
        self.main_window = MainWindow(username=username, is_admin=is_admin)
        self.main_window.show()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    

    app.setLayoutDirection(Qt.RightToLeft)
    QLocale.setDefault(QLocale(QLocale.Arabic, QLocale.Egypt))

    controller = AppController()
    sys.exit(app.exec())