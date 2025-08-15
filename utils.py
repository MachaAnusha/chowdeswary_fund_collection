import io, base64, qrcode
from urllib.parse import quote

def build_upi_link(vpa: str, payee: str, amount: float, note: str="") -> str:
    pn = quote(payee)
    tn = quote(note or "")
    am = f"{float(amount):.2f}"
    return f"upi://pay?pa={vpa}&pn={pn}&am={am}&cu=INR&tn={tn}"

def qr_base64(data: str) -> str:
    qr = qrcode.QRCode(box_size=6, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return base64.b64encode(buf.read()).decode()
