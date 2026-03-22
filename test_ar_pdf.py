from app.pdf.customer_pdf import generate_customer_pdf

generate_customer_pdf(
    "arabic_test.pdf",
    (1, "أحمد محمد", "01000000000", 28, None),
    []
)

print("done -> arabic_test.pdf")
