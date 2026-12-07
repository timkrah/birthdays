"""HTML e-mail about today's birthdays, sent by build.py.

SMTP settings live in config.ini next to this file (see config.example.ini; config.ini is gitignored).
"""
from __future__ import annotations  # type hints like list[dict] on older Python (Synology)

import calendar
import configparser
import hashlib
import smtplib
import ssl
import subprocess
from datetime import date, timedelta
from email.message import EmailMessage
from html import escape
from pathlib import Path

CONFIG = Path(__file__).resolve().parent / "config.ini"
GROUPS = [(6, "Minis"), (12, "Kinder"), (16, "Jugendliche")]


def group(age: int) -> str:
    return next((name for limit, name in GROUPS if age < limit), "Erwachsene")


def birthday_in(born: date, year: int) -> date:
    # Same rule as static/logic.mjs: Feb 29 birthdays fall on Feb 28 in non-leap years.
    if born.month == 2 and born.day == 29 and not calendar.isleap(year):
        return date(year, 2, 28)
    return born.replace(year=year)


def next_birthday(born: date, today: date) -> date:
    d = birthday_in(born, today.year)
    return d if d >= today else birthday_in(born, today.year + 1)


def upcoming(members: list[dict], today: date, days: int) -> list[dict]:
    """Members whose birthday is within [today, today + days], soonest first."""
    out = []
    for m in members:
        if not m["geburtsdatum"]:
            continue
        born = date.fromisoformat(m["geburtsdatum"])
        nxt = next_birthday(born, today)
        if nxt <= today + timedelta(days=days):
            turns = nxt.year - born.year
            out.append({**m, "datum": nxt, "in_tagen": (nxt - today).days, "wird": turns})
    return sorted(out, key=lambda m: (m["datum"], m["nachname"] or ""))


def name(m: dict) -> str:
    return f"{m['vorname'] or ''} {m['nachname'] or ''}".strip()


def subject(today_list: list[dict]) -> str:
    names = ", ".join(f"{name(m)} ({m['wird']})" for m in today_list)
    return f"Geburtstag heute: {names}" if len(today_list) == 1 else f"{len(today_list)} Geburtstage heute: {names}"


def render_html(today_list: list[dict], soon: list[dict], today: date, source: str) -> str:
    # Inline styles only: most mail clients drop <style> blocks. Colours from the ZEN design system.
    font = "'Univers Condensed','Arial Narrow',Arial,sans-serif"
    cards = []
    for m in today_list:
        before, after = group(m["wird"] - 1), group(m["wird"])
        grp = escape(after) if before == after else f"{escape(before)} &rarr; <strong>{escape(after)}</strong> (Gruppenwechsel)"
        cards.append(f"""
        <tr><td style="padding:0 0 16px">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#98c048;border-radius:4px">
            <tr><td style="padding:20px 24px;color:#0d0f01;font-family:{font}">
              <div style="font-size:28px;line-height:32px;font-weight:700">{escape(name(m))}</div>
              <div style="font-size:18px;line-height:27px;padding-top:4px">wird heute <strong>{m['wird']}</strong></div>
              <div style="font-size:16px;line-height:24px;padding-top:8px">Gürtel: {escape(m['guertel'] or 'kein Gürtel eingetragen')}<br>Gruppe: {grp}</div>
            </td></tr>
          </table>
        </td></tr>""")

    later = [m for m in soon if m["in_tagen"] > 0]
    soon_rows = "".join(
        f"""<tr><td style="padding:6px 0;border-bottom:1px solid #d1d1d1">{escape(name(m))} <span style="color:#666666">wird {m['wird']}</span></td>
        <td style="padding:6px 0;border-bottom:1px solid #d1d1d1;text-align:right;color:#666666;white-space:nowrap">{m['datum']:%d.%m.} &middot; in {m['in_tagen']} {'Tag' if m['in_tagen'] == 1 else 'Tagen'}</td></tr>"""
        for m in later
    ) or '<tr><td style="padding:6px 0;color:#666666">Keine weiteren Geburtstage in den nächsten 7 Tagen.</td></tr>'

    return f"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><title>{escape(subject(today_list))}</title></head>
<body style="margin:0;padding:0;background:#f2f4eb">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f2f4eb">
<tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="560" cellpadding="0" cellspacing="0" style="max-width:560px;width:100%;background:#ffffff;border:1px solid #d1d1d1;border-radius:4px">
  <tr><td style="padding:24px 24px 8px;font-family:{font}">
    <div style="font-size:13px;line-height:20px;letter-spacing:.4em;text-transform:uppercase;color:#666666">ZEN Taekwon-Do Center</div>
    <div style="font-size:32px;line-height:36px;font-weight:700;color:#292d01">Geburtstag heute</div>
    <div style="font-size:16px;line-height:24px;color:#666666">{today:%d.%m.%Y}</div>
  </td></tr>
  <tr><td style="padding:16px 24px 0">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0">{''.join(cards)}</table>
  </td></tr>
  <tr><td style="padding:8px 24px 24px;font-family:{font};font-size:16px;line-height:24px;color:#0d0f01">
    <div style="font-size:20px;line-height:24px;font-weight:700;color:#292d01;padding-bottom:8px">Die nächsten 7 Tage</div>
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-family:{font};font-size:16px;line-height:24px">{soon_rows}</table>
  </td></tr>
  <tr><td style="padding:12px 24px;border-top:1px solid #d1d1d1;font-family:{font};font-size:13px;line-height:20px;color:#666666">
    Quelle: {escape(source)}
  </td></tr>
</table>
</td></tr></table>
</body></html>"""


def render_text(today_list: list[dict]) -> str:
    """Plain-text alternative for clients that do not show HTML."""
    return "\n".join(
        f"{name(m)} wird heute {m['wird']} · Gürtel: {m['guertel'] or 'kein Gürtel eingetragen'} · Gruppe: {group(m['wird'])}"
        for m in today_list
    )


def notify(members: list[dict], source: str, today: date, preview: Path | None = None) -> None:
    """Send the e-mail if someone has a birthday today. With preview, write the HTML there instead of sending."""
    soon = upcoming(members, today, 7)
    today_list = [m for m in soon if m["in_tagen"] == 0]
    if not today_list:
        print(f"No birthday on {today:%Y-%m-%d}, no e-mail.")
        return
    html = render_html(today_list, soon, today, source)
    if preview:
        preview.write_text(html, encoding="utf-8")
        print(f"Wrote e-mail preview {preview}")
        return

    if not CONFIG.exists():
        raise FileNotFoundError(f"{CONFIG.name} missing: copy config.example.ini to config.ini and fill it in.")
    cfg = configparser.ConfigParser(interpolation=None)  # passwords may contain "%"
    cfg.read(CONFIG, encoding="utf-8")
    mail = cfg["mail"]

    msg = EmailMessage()
    msg["Subject"] = subject(today_list)
    msg["From"] = mail["from"]
    msg["To"] = mail["to"]
    msg.set_content(render_text(today_list))
    msg.add_alternative(html, subtype="html")

    if mail.get("sendmail"):
        send_local(mail["sendmail"], msg)
    else:
        send_smtp(cfg["smtp"], msg)
    print(f"Sent birthday e-mail to {mail['to']} ({len(today_list)} birthday(s)).")


def send_local(sendmail: str, msg: EmailMessage) -> None:
    """Hand the mail to the local MTA (mail server on this machine): no login, no TLS needed."""
    # -t: recipients from the To header, -i: a line with a single "." does not end the message
    result = subprocess.run([sendmail, "-t", "-i"], input=msg.as_bytes(), capture_output=True, timeout=60)
    if result.returncode != 0:
        raise RuntimeError(f"{sendmail} failed ({result.returncode}): {result.stderr.decode(errors='replace').strip()}")


def send_smtp(smtp: configparser.SectionProxy, msg: EmailMessage) -> None:
    port = smtp.getint("port", 587)
    pin = smtp.get("tls_fingerprint", "").replace(":", "").lower()
    context = ssl.create_default_context()
    if pin:
        # Self-signed server cert (e.g. Synology default): trust exactly this cert, checked below.
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    if port == 465:
        server = smtplib.SMTP_SSL(smtp["host"], port, context=context, timeout=30)
    else:
        server = smtplib.SMTP(smtp["host"], port, timeout=30)
        server.starttls(context=context)
    with server:
        if pin:
            got = hashlib.sha256(server.sock.getpeercert(binary_form=True)).hexdigest()
            if got != pin:  # check before login, so the password never goes to an unknown server
                raise ssl.SSLError(f"SMTP certificate fingerprint mismatch: expected {pin}, got {got}")
        if smtp.get("user"):  # optional: a server may allow unauthenticated relay from trusted hosts
            server.login(smtp["user"], smtp["password"])
        server.send_message(msg)
