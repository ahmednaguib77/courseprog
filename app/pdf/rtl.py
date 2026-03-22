from bidi.algorithm import get_display
import arabic_reshaper

def rtl(text: str) -> str:
    text = str(text or "")
    reshaped = arabic_reshaper.reshape(text)
    return get_display(reshaped)
