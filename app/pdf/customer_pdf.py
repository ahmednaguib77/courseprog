from pathlib import Path
from datetime import datetime
import os
from ..resources import resource_path
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader

from .rtl import rtl
from ..paths import media_abs

FONT_PATH = Path(resource_path("app/pdf/tahoma.ttf"))
if not FONT_PATH.exists():
    raise FileNotFoundError(f"Arabic font not found: {FONT_PATH}")
pdfmetrics.registerFont(TTFont("Arabic", str(FONT_PATH)))
FONT = "Arabic"


def _abs_media_path(maybe_rel: str | None) -> str | None:
    seen = str(maybe_rel or "").strip()
    if not seen:
        return None
    # paths محفوظة عندنا كنِسبي داخل media
    if ":" not in seen and (seen.startswith("customers/") or seen.startswith("certificates/")):
        return str(media_abs(seen))
    # قديم absolute
    return seen


def generate_customer_pdf(out_path: str, customer, enrollments):
    c = canvas.Canvas(out_path, pagesize=A4)
    w, h = A4
    margin = 2 * cm
    x = w - margin
    y = h - margin

    def line(label, value):
        nonlocal y
        text = f"{label} : {value}"
        c.setFont(FONT, 12)
        c.drawRightString(x, y, rtl(text))
        y -= 0.9 * cm

    # ===== العنوان =====
    c.setFont(FONT, 20)
    c.drawRightString(x, y, rtl("بيانات العميل"))
    y -= 1.5 * cm

    _id, name, phone, age, photo = customer

    # ===== بيانات العميل =====
    line("رقم العميل", _id)
    line("الاسم", name)
    line("الموبايل", phone)
    line("السن", age)

    y -= 0.5 * cm

    # ===== صورة العميل =====
    photo_abs = _abs_media_path(photo)
    if photo_abs:
        try:
            img = ImageReader(photo_abs)
            iw, ih = img.getSize()
            box_w, box_h = 5 * cm, 5 * cm
            scale = min(box_w / iw, box_h / ih)
            c.drawImage(
                img,
                margin,
                y - box_h,
                iw * scale,
                ih * scale,
                mask="auto"
            )
        except Exception:
            pass

    y -= 5.5 * cm

    # ===== الاشتراكات =====
    c.setFont(FONT, 16)
    c.drawRightString(x, y, rtl("الاشتراكات"))
    y -= 1 * cm

    c.setFont(FONT, 12)

    if not enrollments:
        c.drawRightString(x, y, rtl("لا توجد اشتراكات مسجلة"))
        y -= 1 * cm
    else:
        current_year = datetime.now().year
        for e in enrollments:
            (
                eid, year_taken, cert, card, repl,
                cert_img, course_id, course_name, duration
            ) = e

            expires = "—"
            needs = "لا"
            if duration > 0:
                expires = year_taken + duration
                if current_year >= expires:
                    needs = "نعم"

            text = (
                f"الكورس: {course_name} | "
                f"سنة: {year_taken} | "
                f"ينتهي: {expires} | "
                f"تجديد: {needs}"
            )

            c.drawRightString(x, y, rtl(text))
            y -= 0.8 * cm

            if y < 3 * cm:
                c.showPage()
                c.setFont(FONT, 12)
                y = h - margin

    # ===== تذييل =====
    c.setFont(FONT, 10)
    c.drawRightString(
        x,
        2 * cm,
        rtl(f"تاريخ الطباعة: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    )

    c.showPage()
    c.save()



##################################
def generate_certificate_pdf(out_path: str, certificate_image_path: str | None):
    """
    يحول صورة الشهادة إلى PDF صفحة A4
    """
    c = canvas.Canvas(out_path, pagesize=A4)
    w, h = A4
    margin = 1.5 * cm

    cert_abs = _abs_media_path(certificate_image_path)
    if not cert_abs or not Path(cert_abs).exists():
        c.setFont(FONT, 14)
        c.drawRightString(w - margin, h - margin, rtl("لا توجد صورة شهادة لهذا الاشتراك."))
        c.showPage()
        c.save()
        return

    img = ImageReader(cert_abs)
    iw, ih = img.getSize()
    box_w, box_h = w - 2*margin, h - 2*margin
    scale = min(box_w/iw, box_h/ih)
    new_w, new_h = iw*scale, ih*scale
    x = (w - new_w)/2
    y = (h - new_h)/2
    c.drawImage(img, x, y, new_w, new_h, mask="auto")
    c.showPage()
    c.save()


def open_file(path: str):
    try:
        os.startfile(path)  # Windows
    except Exception:
        pass
