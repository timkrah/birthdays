# ZEN Geburtstage

Geburtstagsübersicht der aktiven Mitglieder des ZEN Taekwon-Do Center Feldkirch, gebaut aus den täglichen DojoExpert-Exporten.

Ein Skript läuft einmal am Tag und

1. erzeugt eine statische Seite `dist/index.html` mit Geburtstagsliste und Dashboard,
2. lädt sie per SFTP auf den Webspace (Ordner mit Passwortschutz),
3. verschickt eine HTML-E-Mail, wenn heute jemand Geburtstag hat.

## Die Seite

- **Nächster Geburtstag** oben als Hervorhebung: Name, Datum, neues Alter, Gürtel.
- **Tabelle aller aktiven Mitglieder**: Vorname, Nachname, Geburtsdatum, Alter.
  - Klick auf eine Spaltenüberschrift sortiert, nochmal Klick dreht die Richtung um.
  - „Geburtsdatum“ sortiert nach Tag und Monat (Kalenderreihenfolge), das Jahr steckt im Alter.
  - Beim Öffnen und nach jedem Sortieren springt die Tabelle zum nächsten Geburtstag und hebt ihn hervor.
  - Maus über eine Zeile zeigt den Gürtel.
- **Dashboard**: aktive Mitglieder, Durchschnittsalter, Geburtstage im laufenden Monat, männlich/weiblich, Altersgruppen, die nächsten 30 Tage, Gruppenwechsel in den nächsten 90 Tagen, runde Geburtstage (10er und 18) in den nächsten 12 Monaten, Verteilung der Gürtel.

Altersgruppen: Minis unter 6, Kinder 6–11, Jugendliche 12–15, Erwachsene ab 16.

Gürtelreihenfolge (aufsteigend): kein Gürtel eingetragen, 10. Kup, 10.1, 9., 9.1, 9.2, 8., 8.1, 7. … 1. Kup, 1. … 6. Dan.

Wer am 29. Februar geboren ist, hat in Nicht-Schaltjahren am 28. Februar Geburtstag.

Die Seite ist eine einzige HTML-Datei: Daten, CSS, JavaScript, Schriften und Logo sind eingebettet. Alter und nächster Geburtstag werden erst beim Öffnen berechnet, die Seite stimmt also auch Tage nach dem letzten Lauf. Gestaltung nach dem Design System „ZEN Taekwon-Do Center“ (Farben, Univers Condensed, Logo).

## Daten

Das Skript nimmt den neuesten Unterordner im Schema `YYYY-MM-DD_HHmmss` und darin die Datei `Members-*.xlsx`. Verwendet werden die Spalten `Vorname`, `Nachname`, `Geburtsdatum`, `Gürtel`, `Männlich` und `Aktiv`; nur Zeilen mit `Aktiv` = True kommen auf die Seite.

## Die E-Mail

Hat am Tag des Laufs jemand Geburtstag, geht eine HTML-E-Mail (mit Textfassung) raus:

- Betreff, z. B. „Geburtstag heute: Max Mustermann (10)“
- je Geburtstagskind: Name, neues Alter, Gürtel, Gruppe, ggf. Gruppenwechsel („Kinder → Jugendliche“)
- die Geburtstage der nächsten 7 Tage
- die verwendete Exportdatei

Ohne Geburtstag wird keine E-Mail verschickt.

## Einrichtung

Voraussetzungen: Python 3.8 oder neuer, `sftp` (OpenSSH-Client).

```
python3 -m pip install --user -r requirements.txt
cp config.example.ini config.ini
```

Dann `config.ini` ausfüllen. Sie ist in `.gitignore` und kommt nie ins Repository.

| Abschnitt | Inhalt |
|---|---|
| `[data]` | `dir`: Ordner mit den Export-Unterordnern. Ohne Angabe: der Ordner von `build.py`. |
| `[mail]` | `from`, `to` (mehrere mit Komma). Optional `sendmail`: Pfad zum `sendmail` eines Mailservers auf derselben Maschine, z. B. `/var/packages/MailServer/target/sbin/sendmail` auf einer Synology. Ist er gesetzt, wird `[smtp]` ignoriert. |
| `[smtp]` | Nur ohne `sendmail`: `host`, `port` (465 = SSL, 587 = STARTTLS), optional `user`/`password`. Für ein selbst signiertes Zertifikat (z. B. Synology-Standardzertifikat) `tls_fingerprint` mit dem SHA-256-Fingerabdruck; dann wird genau dieses Zertifikat akzeptiert, sonst bricht der Versand vor der Anmeldung ab. |
| `[upload]` | `host`, `port`, `user`, `remote_dir` (muss existieren), optional `identity_file`. |

### SSH-Schlüssel für den Upload

Der geplante Lauf kann kein Passwort eingeben, deshalb meldet sich der Upload mit einem Schlüssel ohne Passphrase an:

```
ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519_zen_birthdays
chmod 600 ~/.ssh/id_ed25519_zen_birthdays
```

Den öffentlichen Schlüssel (`.pub`) auf dem Webspace in `.ssh/authorized_keys` eintragen. Bei Zugängen, die nur SFTP erlauben (z. B. IONOS), geht das per `sftp`: Ordner `.ssh` anlegen (`chmod 700`), Datei hochladen (`chmod 600`). Eine vorhandene `authorized_keys` vorher herunterladen und ergänzen, nicht überschreiben.

Danach einmal von Hand als der Benutzer, unter dem der Lauf später stattfindet, verbinden und den Server mit `yes` bestätigen. Sonst bricht der unbeaufsichtigte Upload ab:

```
sftp -P 22 -i ~/.ssh/id_ed25519_zen_birthdays USER@HOST
```

### Passwortschutz auf dem Webspace

`webspace/.htaccess` ist die Vorlage für den Zielordner (Basic Auth). Sie

- verlangt einen Login, aber nur über HTTPS; ein Aufruf über HTTP wird gesperrt und auf HTTPS umgeleitet, damit das Passwort nie unverschlüsselt übertragen wird,
- enthält `ErrorDocument 401 default`, weil WordPress im übergeordneten Ordner die Login-Abfrage sonst mit seiner 404-Seite beantwortet,
- sperrt `.htaccess` und `.htpasswd` auch für eingeloggte Besucher,
- verhindert Ordnerlisten und Suchmaschinen-Indexierung.

`AuthUserFile` muss der absolute Serverpfad des Zielordners sein. Die `.htpasswd` entsteht aus einem Hash, ohne dass das Passwort irgendwo im Klartext landet:

```
openssl passwd -apr1          # fragt das Passwort zweimal ab, gibt den Hash aus
echo 'BENUTZER:HASH' > .htpasswd
```

`.htaccess` und `.htpasswd` einmalig per `sftp` in den Zielordner laden. Der tägliche Lauf überschreibt nur `index.html`.

## Aufruf

```
python3 build.py                                # bauen, hochladen, ggf. E-Mail
python3 build.py --no-upload                    # nur lokal bauen
python3 build.py --date 2026-12-08              # so tun, als wäre dieser Tag (E-Mail testen)
python3 build.py --mail-preview vorschau.html   # E-Mail in eine Datei schreiben statt senden
python3 build.py pfad/zur/ausgabe.html          # anderer Ausgabeort
```

Ablauf: Zuerst wird immer die Seite gebaut. Upload und E-Mail laufen danach unabhängig voneinander; schlägt einer der beiden fehl, wird der andere trotzdem versucht und das Skript endet mit Fehlercode 1.

## Täglicher Lauf auf der Synology

Systemsteuerung → Aufgabenplaner → Erstellen → Geplante Aufgabe → Benutzerdefiniertes Script:

- täglich, z. B. 05:00 (die Exporte kommen gegen 03:05 und müssen erst per Dropbox synchronisiert sein),
- als normaler Benutzer, nicht als root (derselbe Benutzer, dessen `~/.ssh` den Schlüssel enthält),
- Befehl: `cd /pfad/zu/birthdays && python3 build.py`
- „Ausführungsdetails per E-Mail senden, nur wenn das Script abnormal beendet wird“ aktivieren: Fehler bei Upload oder E-Mail kommen dann als Warnung an.

## Projektstruktur

```
build.py              Einstieg: Export lesen, Seite bauen, Upload und E-Mail anstoßen
birthday_mail.py      Geburtstage von heute ermitteln, HTML-E-Mail bauen und senden
upload.py             Upload per sftp
config.example.ini    Vorlage für config.ini
requirements.txt      Python-Abhängigkeiten (openpyxl)
static/               Quellen der Seite: index.html, style.css, app.mjs, logic.mjs (Datumslogik)
static/ds/            Auszug aus dem Design System: Tokens, Komponenten-CSS, Schriften, Logo
webspace/.htaccess    Vorlage für den Passwortschutz auf dem Webspace
test/                 Tests
dist/                 Ausgabe (nicht im Repository, enthält Mitgliederdaten)
```

## Tests

```
python3 -m unittest discover -s test   # E-Mail, Excel-Werte, sendmail
node --test test/                      # Datumslogik der Seite (Alter, nächster Geburtstag, Gruppen, Gürtel)
```

## Datenschutz

Seite und E-Mail enthalten Namen, Geburtsdaten und Gürtel von Mitgliedern, überwiegend Kindern.

- `dist/`, `config.ini` und die Export-Ordner sind in `.gitignore`.
- Die Seite gehört nur in einen Ordner mit Passwortschutz und HTTPS (siehe oben).
- Schriften: Univers Condensed ist in der Regel lizenzpflichtig. Vor einer Veröffentlichung des Repositorys prüfen, ob `static/ds/fonts/` mit hinein darf.
