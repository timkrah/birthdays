# python -m unittest discover -s test
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from email import message_from_bytes  # noqa: E402
from email.message import EmailMessage  # noqa: E402
from unittest import mock  # noqa: E402

from birthday_mail import group, render_html, send_local, subject, upcoming  # noqa: E402


def member(first, born, belt=None):
    return {"vorname": first, "nachname": "X", "geburtsdatum": born, "guertel": belt, "maennlich": True}


class UpcomingTest(unittest.TestCase):
    def test_today_and_next_days(self):
        ms = [member("A", "2016-12-08"), member("B", "2018-12-17"), member("C", "2000-01-01"), member("D", None)]
        soon = upcoming(ms, date(2026, 12, 8), 10)
        self.assertEqual([(m["vorname"], m["in_tagen"], m["wird"]) for m in soon], [("A", 0, 10), ("B", 9, 8)])

    def test_year_wrap(self):
        soon = upcoming([member("C", "2000-01-02")], date(2026, 12, 30), 7)
        self.assertEqual((soon[0]["datum"], soon[0]["wird"]), (date(2027, 1, 2), 27))

    def test_feb_29_on_feb_28_in_non_leap_year(self):
        self.assertEqual(upcoming([member("L", "2008-02-29")], date(2027, 2, 28), 0)[0]["wird"], 19)
        self.assertEqual(upcoming([member("L", "2008-02-29")], date(2028, 2, 28), 0), [])

    def test_groups(self):
        self.assertEqual([group(a) for a in (5, 6, 11, 12, 15, 16)],
                         ["Minis", "Kinder", "Kinder", "Jugendliche", "Jugendliche", "Erwachsene"])


class RenderTest(unittest.TestCase):
    def test_html_escapes_names_and_shows_group_change(self):
        soon = upcoming([member("<b>Ann</b>", "2014-12-08", "gelb Gurt, 8. Kup")], date(2026, 12, 8), 7)
        html = render_html(soon, soon, date(2026, 12, 8), "src.xlsx")
        self.assertIn("&lt;b&gt;Ann&lt;/b&gt;", html)
        self.assertIn("Gruppenwechsel", html)  # turns 12: Kinder -> Jugendliche
        self.assertEqual(subject(soon), "Geburtstag heute: <b>Ann</b> X (12)")


class SendLocalTest(unittest.TestCase):
    def _msg(self):
        msg = EmailMessage()
        msg["Subject"], msg["From"], msg["To"] = "Geburtstag heute: Ä", "a@x.test", "b@y.test"
        msg.set_content("text")
        msg.add_alternative("<p>html</p>", subtype="html")
        return msg

    def test_pipes_whole_message_to_sendmail(self):
        ok = mock.Mock(returncode=0, stderr=b"")
        with mock.patch("birthday_mail.subprocess.run", return_value=ok) as run:
            send_local("/usr/sbin/sendmail", self._msg())
        args, kwargs = run.call_args
        self.assertEqual(args[0], ["/usr/sbin/sendmail", "-t", "-i"])
        sent = message_from_bytes(kwargs["input"])
        self.assertEqual(sent["To"], "b@y.test")
        self.assertTrue(sent.is_multipart())

    def test_failure_raises(self):
        bad = mock.Mock(returncode=75, stderr=b"queue file write error")
        with mock.patch("birthday_mail.subprocess.run", return_value=bad):
            with self.assertRaisesRegex(RuntimeError, "queue file write error"):
                send_local("/usr/sbin/sendmail", self._msg())


if __name__ == "__main__":
    unittest.main()
