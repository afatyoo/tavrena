# Kirim email konfirmasi (issue #9)
# Kalau SMTP_HOST kosong, link dicetak ke log supaya tetap bisa dites tanpa server email.

import os
import smtplib
from email.message import EmailMessage


def send_verification(to_email, name, link):
    host = os.getenv("SMTP_HOST")
    if not host:
        print(f"[mailer] Link konfirmasi untuk {to_email}: {link}", flush=True)
        return False

    msg = EmailMessage()
    msg["Subject"] = "Konfirmasi akun Tavrena"
    msg["From"] = os.getenv("SMTP_FROM", "Tavrena <no-reply@tavrena.test>")
    msg["To"] = to_email
    msg.set_content(
        f"Halo {name},\n\n"
        f"Klik link berikut untuk mengaktifkan akun Tavrena kamu:\n{link}\n\n"
        "Kalau kamu tidak merasa mendaftar, abaikan email ini.\n")

    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=15) as smtp:
        smtp.starttls()
        if os.getenv("SMTP_USER"):
            smtp.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD", ""))
        smtp.send_message(msg)
    return True
