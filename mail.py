"""Send the bind-email code the same way the juben project sends mail."""

import html
import json
import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTBOX = ROOT / "data" / "outbox"
ENV_FILES = (
    ROOT / ".env",
    Path(r"D:\juben\.env.local"),
)
MAIL_KEYS = ("SMTP_HOST", "SMTP_PORT", "SMTP_SECURE", "SMTP_USER", "SMTP_PASS", "MAIL_FROM")


def _load_env():
    for path in ENV_FILES:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            if key not in MAIL_KEYS or os.environ.get(key):
                continue
            value = value.strip().strip('"').strip("'")
            if value:
                os.environ[key] = value


_load_env()


def configured():
    return bool(os.environ.get("SMTP_HOST") and os.environ.get("MAIL_FROM"))


def _send(address, subject, text, stamp, html_body=""):
    if not configured():
        OUTBOX.mkdir(parents=True, exist_ok=True)
        safe = "".join(ch if ch.isalnum() or ch in "@._-" else "_" for ch in address)
        file = OUTBOX / f"{safe}.{stamp}.json"
        file.write_text(json.dumps({
            "to": address,
            "subject": subject,
            "text": text,
            "html": html_body,
        }, ensure_ascii=False), encoding="utf-8")
        return "outbox"
    port = int(os.environ.get("SMTP_PORT") or 587)
    message = EmailMessage()
    message["From"] = os.environ["MAIL_FROM"]
    message["To"] = address
    message["Subject"] = subject
    message.set_content(text)
    if html_body:
        message.add_alternative(html_body, subtype="html")
    secure = os.environ.get("SMTP_SECURE") == "1" or port == 465
    if secure:
        smtp = smtplib.SMTP_SSL(os.environ["SMTP_HOST"], port, timeout=20)
    else:
        smtp = smtplib.SMTP(os.environ["SMTP_HOST"], port, timeout=20)
        smtp.starttls()
    try:
        user = os.environ.get("SMTP_USER")
        if user:
            smtp.login(user, os.environ.get("SMTP_PASS") or "")
        smtp.send_message(message)
    finally:
        smtp.quit()
    return "smtp"


def send_code(address, code, name):
    subject = "绑定赛马账号邮箱"
    warning = "邮件有可能发到垃圾邮箱，请到垃圾邮箱里找。"
    text = "\n".join([
        warning,
        "",
        f"{name}，你好。",
        "",
        "绑定赛马账号的验证码：",
        code,
        "",
        "10 分钟内有效。",
        "",
        warning,
        "如果不是你本人操作，忽略这封信即可。",
    ])
    safe_name = html.escape(str(name or ""))
    safe_code = html.escape(str(code or ""))
    html_body = f"""<!DOCTYPE html>
<html><body style="margin:0;padding:24px;font-family:sans-serif;color:#222;background:#f6f7f8;">
<p style="margin:0 0 16px;padding:12px 14px;background:#fff3cd;border:1px solid #e0b000;font-size:16px;font-weight:700;">{warning}</p>
<p style="margin:0 0 8px;">{safe_name}，你好。</p>
<p style="margin:0 0 8px;">绑定赛马账号的验证码：</p>
<p style="margin:16px 0;padding:16px;background:#fff;border:2px solid #b00020;text-align:center;font-size:40px;font-weight:700;letter-spacing:8px;color:#b00020;">{safe_code}</p>
<p style="margin:0 0 12px;">10 分钟内有效。</p>
<p style="margin:0 0 12px;font-size:16px;font-weight:700;color:#b00020;">{warning}</p>
<p style="margin:0;color:#555;">如果不是你本人操作，忽略这封信即可。</p>
</body></html>"""
    return _send(address, subject, text, "code", html_body)


def send_recover(address, name, username, password):
    subject = "找回赛马账号"
    text = "\n".join([
        f"{name}，你好。",
        "",
        "你的赛马账号和密码如下：",
        f"账号：{username}",
        f"密码：{password}",
        "",
        "请用这组账号密码登录。原来的密码已经换成上面这个。",
        "邮件有可能发到垃圾邮箱，请到垃圾邮箱里找。",
        "如果不是你本人操作，请尽快登录。",
    ])
    return _send(address, subject, text, "recover")
