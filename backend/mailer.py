# Kirim email konfirmasi (issue #9)
# Kalau SMTP_HOST kosong, link dicetak ke log supaya tetap bisa dites tanpa server email.
#
# Email dikirim sebagai multipart/alternative: versi teks biasa dan versi HTML
# yang memakai warna serta bentuk yang sama dengan aplikasi (violet, lime,
# hitam, garis putus-putus seperti potongan tiket).

import os
import smtplib
from email.message import EmailMessage
from email.utils import formataddr
from html import escape

# Palet sama dengan assets/css/style.css
DARK = "#0A0A0D"
WHITE = "#FEFFFC"
VIOLET = "#8116E0"
LIME = "#D0FF00"
LINE = "#DEDED6"
MUTE = "#6B6A76"
PAPER = "#F2F2EC"


def teks_konfirmasi(name, link):
    return (
        f"Halo {name},\n\n"
        "Terima kasih sudah mendaftar di Tavrena.\n"
        f"Buka link berikut untuk mengaktifkan akun kamu:\n\n{link}\n\n"
        "Link ini hanya bisa dipakai satu kali. Kalau kamu tidak merasa mendaftar, "
        "abaikan email ini dan akun tidak akan aktif.\n\n"
        "Salam,\nTim Tavrena\n"
    )


def html_konfirmasi(name, link):
    """HTML email dengan gaya yang sama seperti aplikasi.

    Aturan yang dipegang: semua CSS inline, layout memakai tabel, tanpa font
    atau gambar dari luar, supaya tampilannya tetap utuh di Gmail, Outlook,
    dan aplikasi mail di ponsel.
    """
    nama = escape(name)
    tautan = escape(link, quote=True)

    return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Konfirmasi akun Tavrena</title>
</head>
<body style="margin:0;padding:0;background:{PAPER};">
<div style="display:none;font-size:1px;color:{PAPER};line-height:1px;max-height:0;max-width:0;opacity:0;overflow:hidden;">
  Satu langkah lagi: aktifkan akun Tavrena kamu.
</div>

<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{PAPER};padding:28px 12px;">
  <tr>
    <td align="center">

      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
             style="max-width:560px;background:{WHITE};border:2px solid {DARK};">

        <!-- kepala violet -->
        <tr>
          <td style="background:{VIOLET};padding:22px 26px;">
            <span style="font-family:Arial,Helvetica,sans-serif;font-size:15px;font-weight:bold;letter-spacing:6px;color:{WHITE};text-transform:uppercase;">
              Tavrena
            </span>
          </td>
        </tr>

        <!-- judul -->
        <tr>
          <td style="padding:26px 26px 0 26px;">
            <p style="margin:0 0 6px 0;font-family:'Courier New',monospace;font-size:11px;letter-spacing:1.5px;color:{MUTE};text-transform:uppercase;">
              Konfirmasi akun
            </p>
            <h1 style="margin:0;font-family:Arial,Helvetica,sans-serif;font-size:28px;line-height:1.1;letter-spacing:-1px;color:{DARK};">
              Buka tiket.<br><span style="color:{VIOLET};">Tutup</span> masalah.
            </h1>
          </td>
        </tr>

        <!-- isi -->
        <tr>
          <td style="padding:18px 26px 0 26px;font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.6;color:{DARK};">
            <p style="margin:0 0 14px 0;">Halo {nama},</p>
            <p style="margin:0 0 18px 0;">
              Terima kasih sudah mendaftar di Tavrena. Klik tombol di bawah untuk
              mengaktifkan akun kamu, lalu masuk dan kirim tiket pertama.
            </p>
          </td>
        </tr>

        <!-- tombol -->
        <tr>
          <td style="padding:0 26px 4px 26px;">
            <table role="presentation" cellpadding="0" cellspacing="0" border="0">
              <tr>
                <td style="background:{LIME};border:2px solid {DARK};">
                  <a href="{tautan}"
                     style="display:inline-block;padding:14px 26px;font-family:Arial,Helvetica,sans-serif;font-size:15px;font-weight:bold;color:{DARK};text-decoration:none;">
                    Aktifkan akun
                  </a>
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- potongan tiket: rincian -->
        <tr>
          <td style="padding:20px 26px 0 26px;">
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
                   style="border-top:2px dashed {LINE};border-bottom:2px dashed {LINE};">
              <tr>
                <td style="padding:12px 0;font-family:'Courier New',monospace;font-size:12px;color:{MUTE};width:45%;">
                  Status akun
                </td>
                <td style="padding:12px 0;font-family:'Courier New',monospace;font-size:12px;color:{DARK};">
                  <span style="display:inline-block;padding:3px 8px;background:{VIOLET};color:{WHITE};font-weight:bold;letter-spacing:1px;">
                    MENUNGGU KONFIRMASI
                  </span>
                </td>
              </tr>
              <tr>
                <td style="padding:0 0 12px 0;font-family:'Courier New',monospace;font-size:12px;color:{MUTE};">
                  Link berlaku
                </td>
                <td style="padding:0 0 12px 0;font-family:'Courier New',monospace;font-size:12px;color:{DARK};">
                  satu kali pakai
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- tautan cadangan -->
        <tr>
          <td style="padding:16px 26px 0 26px;font-family:Arial,Helvetica,sans-serif;font-size:13px;line-height:1.6;color:{MUTE};">
            <p style="margin:0 0 6px 0;">Kalau tombolnya tidak bisa diklik, salin alamat ini ke browser:</p>
            <p style="margin:0;font-family:'Courier New',monospace;font-size:12px;color:{VIOLET};word-break:break-all;">
              {tautan}
            </p>
          </td>
        </tr>

        <!-- catatan -->
        <tr>
          <td style="padding:20px 26px 26px 26px;font-family:Arial,Helvetica,sans-serif;font-size:12px;line-height:1.6;color:{MUTE};">
            Kalau kamu tidak merasa mendaftar, abaikan email ini. Akun tidak akan aktif
            sebelum link di atas dibuka.
          </td>
        </tr>

        <!-- kaki -->
        <tr>
          <td style="background:{DARK};padding:16px 26px;font-family:'Courier New',monospace;font-size:11px;letter-spacing:1px;color:#B9B8C2;">
            TAVRENA &middot; SISTEM TIKET SUPPORT &middot; EMAIL OTOMATIS, JANGAN DIBALAS
          </td>
        </tr>
      </table>

      <p style="margin:14px 0 0 0;font-family:'Courier New',monospace;font-size:11px;color:{MUTE};">
        Tavrena &middot; buka tiket, tutup masalah
      </p>

    </td>
  </tr>
</table>
</body>
</html>"""


def html_reset_password(nama, tautan, berlaku_menit):
    """Email tautan atur ulang password, satu tema dengan email lain."""
    return f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Atur ulang password Tavrena</title></head>
<body style="margin:0;padding:0;background:{PAPER};">
<div style="display:none;font-size:1px;color:{PAPER};line-height:1px;max-height:0;max-width:0;opacity:0;overflow:hidden;">
  Tautan atur ulang password Tavrena, berlaku {berlaku_menit} menit.
</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{PAPER};padding:28px 12px;">
  <tr><td align="center">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
           style="max-width:560px;background:{WHITE};border:2px solid {DARK};">
      <tr><td style="background:{VIOLET};padding:22px 26px;">
        <span style="font-family:Arial,Helvetica,sans-serif;font-size:15px;font-weight:bold;letter-spacing:6px;color:{WHITE};text-transform:uppercase;">Tavrena</span>
      </td></tr>
      <tr><td style="padding:26px 26px 0 26px;">
        <p style="margin:0 0 6px 0;font-family:'Courier New',monospace;font-size:11px;letter-spacing:1.5px;color:{MUTE};text-transform:uppercase;">Atur ulang password</p>
        <h1 style="margin:0;font-family:Arial,Helvetica,sans-serif;font-size:26px;line-height:1.1;letter-spacing:-1px;color:{DARK};">
          Kunci baru,<br><span style="color:{VIOLET};">akses lagi.</span>
        </h1>
      </td></tr>
      <tr><td style="padding:18px 26px 0 26px;font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.6;color:{DARK};">
        <p style="margin:0 0 14px 0;">Halo {escape(nama)},</p>
        <p style="margin:0 0 18px 0;">
          Kami menerima permintaan untuk mengatur ulang password akun Tavrena kamu.
          Klik tombol di bawah untuk membuat password baru.
        </p>
      </td></tr>
      <tr><td style="padding:0 26px 4px 26px;">
        <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
          <td style="background:{LIME};border:2px solid {DARK};">
            <a href="{escape(tautan, quote=True)}" style="display:inline-block;padding:14px 26px;font-family:Arial,Helvetica,sans-serif;font-size:15px;font-weight:bold;color:{DARK};text-decoration:none;">Buat password baru</a>
          </td></tr></table>
      </td></tr>
      <tr><td style="padding:20px 26px 0 26px;">
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
               style="border-top:2px dashed {LINE};border-bottom:2px dashed {LINE};">
          <tr><td style="padding:12px 0;font-family:'Courier New',monospace;font-size:12px;color:{MUTE};width:45%;">Berlaku</td>
              <td style="padding:12px 0;font-family:'Courier New',monospace;font-size:12px;color:{DARK};">{berlaku_menit} menit sejak email ini dikirim</td></tr>
          <tr><td style="padding:0 0 12px 0;font-family:'Courier New',monospace;font-size:12px;color:{MUTE};">Dipakai</td>
              <td style="padding:0 0 12px 0;font-family:'Courier New',monospace;font-size:12px;color:{DARK};">satu kali saja</td></tr>
        </table>
      </td></tr>
      <tr><td style="padding:16px 26px 0 26px;font-family:Arial,Helvetica,sans-serif;font-size:13px;line-height:1.6;color:{MUTE};">
        <p style="margin:0 0 6px 0;">Kalau tombolnya tidak bisa diklik, salin alamat ini ke browser:</p>
        <p style="margin:0;font-family:'Courier New',monospace;font-size:12px;color:{VIOLET};word-break:break-all;">{escape(tautan, quote=True)}</p>
      </td></tr>
      <tr><td style="padding:18px 26px 26px 26px;font-family:Arial,Helvetica,sans-serif;font-size:12px;line-height:1.6;color:{MUTE};">
        Kalau kamu tidak meminta pengaturan ulang password, abaikan email ini.
        Password lama tetap berlaku dan tidak ada yang berubah.
      </td></tr>
      <tr><td style="background:{DARK};padding:16px 26px;font-family:'Courier New',monospace;font-size:11px;letter-spacing:1px;color:#B9B8C2;">
        TAVRENA &middot; SISTEM TIKET SUPPORT &middot; EMAIL OTOMATIS, JANGAN DIBALAS
      </td></tr>
    </table>
  </td></tr>
</table>
</body></html>"""


def kirim_reset_password(to_email, nama, tautan, berlaku_menit=60):
    """Kirim tautan atur ulang password."""
    host = os.getenv("SMTP_HOST")
    if not host:
        print(f"[mailer] Link reset password untuk {to_email}: {tautan}", flush=True)
        return False

    msg = EmailMessage()
    msg["Subject"] = "Atur ulang password Tavrena"
    msg["From"] = formataddr(("Tavrena", os.getenv("SMTP_FROM_ADDRESS", "no-reply@tavrena.afatyo.web.id")))
    msg["To"] = to_email
    msg.set_content(
        f"Halo {nama},\n\n"
        f"Buka link berikut untuk membuat password baru (berlaku {berlaku_menit} menit):\n"
        f"{tautan}\n\n"
        "Kalau kamu tidak meminta pengaturan ulang password, abaikan email ini.\n")
    msg.add_alternative(html_reset_password(nama, tautan, berlaku_menit), subtype="html")

    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=15) as smtp:
        smtp.starttls()
        if os.getenv("SMTP_USER"):
            smtp.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD", ""))
        smtp.send_message(msg)
    return True


def html_pemberitahuan(judul, ringkas, nama_tiket, tautan, nama):
    """Email pemberitahuan perubahan tiket, memakai gaya yang sama."""
    return f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(judul)}</title></head>
<body style="margin:0;padding:0;background:{PAPER};">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{PAPER};padding:28px 12px;">
  <tr><td align="center">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
           style="max-width:560px;background:{WHITE};border:2px solid {DARK};">
      <tr><td style="background:{VIOLET};padding:20px 26px;">
        <span style="font-family:Arial,Helvetica,sans-serif;font-size:14px;font-weight:bold;letter-spacing:6px;color:{WHITE};text-transform:uppercase;">Tavrena</span>
      </td></tr>
      <tr><td style="padding:24px 26px 0 26px;">
        <h1 style="margin:0;font-family:Arial,Helvetica,sans-serif;font-size:22px;line-height:1.2;color:{DARK};letter-spacing:-0.5px;">
          {escape(judul)}
        </h1>
      </td></tr>
      <tr><td style="padding:14px 26px 0 26px;font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.6;color:{DARK};">
        <p style="margin:0 0 12px 0;">Halo {escape(nama)},</p>
        <p style="margin:0 0 16px 0;">{escape(ringkas)}</p>
      </td></tr>
      <tr><td style="padding:0 26px;">
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
               style="border-top:2px dashed {LINE};border-bottom:2px dashed {LINE};">
          <tr><td style="padding:12px 0;font-family:'Courier New',monospace;font-size:12px;color:{MUTE};width:30%;">Tiket</td>
              <td style="padding:12px 0;font-family:'Courier New',monospace;font-size:12px;color:{DARK};">{escape(nama_tiket)}</td></tr>
        </table>
      </td></tr>
      <tr><td style="padding:20px 26px 4px 26px;">
        <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
          <td style="background:{LIME};border:2px solid {DARK};">
            <a href="{escape(tautan, quote=True)}" style="display:inline-block;padding:13px 24px;font-family:Arial,Helvetica,sans-serif;font-size:15px;font-weight:bold;color:{DARK};text-decoration:none;">Buka tiket</a>
          </td></tr></table>
      </td></tr>
      <tr><td style="padding:18px 26px 24px 26px;font-family:Arial,Helvetica,sans-serif;font-size:12px;line-height:1.6;color:{MUTE};">
        Email ini dikirim otomatis setiap ada perubahan pada tiket kamu.
      </td></tr>
      <tr><td style="background:{DARK};padding:14px 26px;font-family:'Courier New',monospace;font-size:11px;letter-spacing:1px;color:#B9B8C2;">
        TAVRENA &middot; SISTEM TIKET SUPPORT
      </td></tr>
    </table>
  </td></tr>
</table>
</body></html>"""


def kirim_pemberitahuan(to_email, nama, judul, ringkas, nama_tiket, tautan):
    """Kirim email pemberitahuan tiket. Gagal kirim tidak boleh menggagalkan API."""
    if not to_email:
        return False
    host = os.getenv("SMTP_HOST")
    if not host:
        print(f"[mailer] Pemberitahuan untuk {to_email}: {judul} - {ringkas}", flush=True)
        return False

    msg = EmailMessage()
    msg["Subject"] = f"[Tavrena] {judul}"
    msg["From"] = formataddr(("Tavrena", os.getenv("SMTP_FROM_ADDRESS", "no-reply@tavrena.afatyo.web.id")))
    msg["To"] = to_email
    msg.set_content(f"Halo {nama},\n\n{judul}\n\n{ringkas}\n\nTiket: {nama_tiket}\n{tautan}\n")
    msg.add_alternative(html_pemberitahuan(judul, ringkas, nama_tiket, tautan, nama), subtype="html")

    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=15) as smtp:
        smtp.starttls()
        if os.getenv("SMTP_USER"):
            smtp.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD", ""))
        smtp.send_message(msg)
    return True


def send_verification(to_email, name, link):
    host = os.getenv("SMTP_HOST")
    if not host:
        print(f"[mailer] Link konfirmasi untuk {to_email}: {link}", flush=True)
        return False

    msg = EmailMessage()
    msg["Subject"] = "Konfirmasi akun Tavrena"
    msg["From"] = formataddr(("Tavrena", os.getenv("SMTP_FROM_ADDRESS", "no-reply@tavrena.afatyo.web.id")))
    msg["To"] = to_email
    msg.set_content(teks_konfirmasi(name, link))
    msg.add_alternative(html_konfirmasi(name, link), subtype="html")

    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=15) as smtp:
        smtp.starttls()
        if os.getenv("SMTP_USER"):
            smtp.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD", ""))
        smtp.send_message(msg)
    return True
