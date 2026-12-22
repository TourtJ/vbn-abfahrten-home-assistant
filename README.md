# VBN-Abfahrten in Home Assistant

Zeige die nächsten Abfahrten einer Haltestelle im Home-Assistant-Dashboard. Die Karte stellt Fahrplanzeit, Verspätung und voraussichtliche Abfahrtszeit nebeneinander dar. Auf schmalen Karten können Zielnamen auf zwei Zeilen stehen.

![GTFS2-Abfahrtskarte mit frei erfundenen Zielen und Beispieldaten](docs/abfahrtskarte.png)

**VBN-Abfahrten** enthält eine eigenständige Home-Assistant-Integration auf Basis von [GTFS2 0.6.0](https://github.com/vingerha/gtfs2/releases/tag/0.6.0) und die [Dashboard-Karte](departures-gtfs2.js). Die Integration lädt die Fahrpläne und Echtzeitdaten. Die Karte liest die Abfahrten aus den Sensoren von Home Assistant. Alle Haltestellen und Fahrten in den gezeigten Beispielen sind erfunden.

Die Integration verwendet die Kennung `vbn_gtfs2`, eigene Datenordner und eigene Versionsnummern. Updates für die Originalintegration GTFS2 betreffen deren Ordner `gtfs2`. Neue Versionen von VBN-Abfahrten findest du auf der [Release-Seite dieses Projekts](https://github.com/TourtJ/vbn-abfahrten-home-assistant/releases).

Getestet am 17. Dezember 2026 mit **VBN-Abfahrten 2.0.0** in einer frischen Installation von Home Assistant **2026.11.2**. Der Test begann mit der originalen Connect-ZIP und einer leeren Home-Assistant-Konfiguration. Der vollständige Import dauerte auf dem Testsystem rund **7½ Minuten**. Anschließend lieferten drei Testzonen aus dem öffentlichen VBN-Feed und dem neuen Fahrplan 1.252 Abfahrten, darunter 19 mit direkter Echtzeitmeldung und 137 mit fortgeschriebener Verspätung. Mit diesen Sensorwerten wurden auch die Zonenauswahl und Zeitberechnung der Karte geprüft.

## 1. Die Integration installieren

1. Öffne die [Release-Seite](https://github.com/TourtJ/vbn-abfahrten-home-assistant/releases/latest), lade unter **Assets** die Datei **Source code (zip)** herunter und entpacke sie.
2. Öffne deinen Home-Assistant-Konfigurationsordner, zum Beispiel über die App **Samba share**. In Windows erreichst du die Freigabe mit `\\<Home-Assistant-IP>\config`. Dort liegt auch deine `configuration.yaml`. [Home Assistant zum Dateizugriff](https://www.home-assistant.io/common-tasks/os/#installing-and-using-the-samba-share-app)
3. Kopiere aus dem entpackten Projekt den ganzen Ordner `custom_components/vbn_gtfs2` in den gleichnamigen Pfad deiner Home-Assistant-Konfiguration. Das Ergebnis sollte `/config/custom_components/vbn_gtfs2/manifest.json` sein.
4. Starte Home Assistant neu.

### Auf 2.5.0 aktualisieren

1. Lade [VBN-Abfahrten 2.5.0](https://github.com/TourtJ/vbn-abfahrten-home-assistant/releases/tag/v2.5.0) herunter und erstelle zuvor ein Home-Assistant-Backup.
2. Ersetze den Ordner `custom_components/vbn_gtfs2` und die Datei `/config/www/departures-gtfs2.js` durch die Dateien der neuen Version.
3. Starte Home Assistant neu. Die bestehende VBN-Konfiguration, Zonen und Fahrplandaten bleiben erhalten.
4. Ändere die vorhandene Dashboard-Ressource auf `/local/departures-gtfs2.js?v=2.5.0` und lade das Dashboard neu.

Haltestellengruppen mit identischer Echtzeitquelle teilen sich jetzt einen Download- und Dekodierungscache mit 120 Sekunden Gültigkeit. Ein fehlgeschlagener Download ersetzt keine gültige lokale Echtzeitdatei. Die Dashboard-Karte bewertet Abweichungen zwischen −30 und +30 Sekunden einschließlich als pünktlich. Die tatsächliche Abweichung bleibt sekundengenau erhalten; geschätzte Prognosen sind mit `≈` gekennzeichnet. Fehlende Echtzeitdaten gelten nicht als Pünktlichkeitsmeldung.

### Von 2.3.0 auf 2.4.0 aktualisieren

1. Lade [VBN-Abfahrten 2.4.0](https://github.com/TourtJ/vbn-abfahrten-home-assistant/releases/tag/v2.4.0) unter **Assets → Source code (zip)** herunter und entpacke die Datei.
2. Kopiere den Ordner `custom_components/vbn_gtfs2` aus dem ZIP nach `/config/custom_components/` und überschreibe den dort vorhandenen Ordner `vbn_gtfs2`. Die neue Datei `manifest.json` muss direkt unter `/config/custom_components/vbn_gtfs2/` liegen. Deine vorhandenen Fahrplandateien, Zonen und Dashboard-Karten kannst du weiterverwenden.
3. Starte Home Assistant neu.
4. Falls die automatische Umschaltung schon vorgemerkt ist, läuft sie nach dem Neustart weiter. Falls du die Umschaltung noch starten möchtest, öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen → VBN-Abfahrten → Vorhandene GTFS2-Haltestellen übernehmen**. Kontrolliere die angezeigten Zonen, lass die Option zur automatischen Deaktivierung eingeschaltet und bestätige.
5. Unter der **Benachrichtigungsglocke** erscheint **„VBN-Abfahrten: Umschaltung abgeschlossen“**, sobald alle alten Einträge der bestätigten Umschaltung deaktiviert sind. Die Meldung gilt für Umschaltungen, die ab diesem Update abgeschlossen werden.

### Von VBN-Abfahrten 1.x oder GTFS2 umsteigen

1. Erstelle ein Home-Assistant-Backup. Installiere **VBN-Abfahrten** parallel zur vorhandenen Integration wie oben beschrieben.
2. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen → VBN-Abfahrten → Vorhandene GTFS2-Haltestellen übernehmen** und prüfe die angezeigten Zonen. Bei der Übernahme kopiert VBN-Abfahrten die benötigten Fahrplandateien, etwa `vbn.zip` und `vbn.sqlite`, aus `/config/gtfs2/` nach `/config/vbn_gtfs2/`. Die aktiven Haltestelleneinträge werden mitsamt Suchradius, Zeitfenster und Echtzeitoptionen übernommen. Vorhandene vollständige Fahrplanquellen werden weiterverwendet. Für jede neue Kopie brauchst du Platz für ZIP und Datenbank, im VBN-Test zusammen rund 1,25 GB.
3. Lass die vorausgewählte Option **Alte GTFS2-Einträge deaktivieren, sobald alle neuen Einträge Abfahrten liefern** eingeschaltet und bestätige den Dialog einmal. Home Assistant wartet, bis jeder zugehörige VBN-Eintrag mindestens eine kommende Abfahrt meldet. Sobald alle alten Einträge deaktiviert und entladen sind, erscheint unter der Glocke **„VBN-Abfahrten: Umschaltung abgeschlossen“**. Bei bereits übernommenen Einträgen kannst du denselben Menüpunkt aufrufen, um die Umschaltung nachträglich zu starten. Während Home Assistant noch wartet, kannst du die Umschaltung über denselben Dialog abbrechen, indem du die Option ausschaltest und bestätigst.
4. Karten mit **Haltestellenzone** wählen die neuen VBN-Sensoren automatisch, sobald deren Abfahrtsliste vorliegt. Wenn du Entitäten fest eingetragen hast, wähle die neuen Sensoren im Karteneditor aus.

Warte bei einem laufenden Fahrplanimport, bis er abgeschlossen ist. Wenn im VBN-Ordner bereits eine einzelne ZIP- oder SQLite-Datei der Quelle liegt, vervollständige dort das zugehörige Dateipaar, bevor du die Übernahme erneut startest.

Die Übernahme wurde mit vier Zoneneinträgen, einem leeren VBN-Datenordner und echten Fahrplandateien getestet. Eine Bestätigung reichte für die Dateikopie und alle vier Einträge. Anschließend lieferten die neuen Sensoren auch Echtzeitdaten.

## 2. Den VBN-Fahrplan importieren

1. Melde dich im **Connect-OpenData-Portal** an oder registriere dich dort. Aktiviere das GTFS-Fahrplanpaket für Bremen und Niedersachsen, das zum VBN-Echtzeitfeed passt, und lade die ZIP-Datei herunter. Je nach Paket ist der Download sofort verfügbar oder Connect benachrichtigt dich nach der Freischaltung. [Connect-OpenData-Portal](https://www.connect-info.net/opendata/) · [Connect zur Datenbereitstellung](https://connect-fahrplanauskunft.de/datenbereitstellung/)
2. Lege im Home-Assistant-Konfigurationsordner einen Ordner `vbn_gtfs2` an. Kopiere die ZIP-Datei unentpackt als `/config/vbn_gtfs2/vbn.zip` hinein.
3. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen**. Suche nach **VBN-Abfahrten** und wähle **Eine neue Datenquelle einrichten**.
4. Wähle unter **Daten extrahieren von** die Option **ZIP**. Gib bei **Neuer Name der Datenquelle** den Namen `vbn` ohne Dateiendung ein. Belasse das URL-Feld auf `na` und die Schlüsselauswahl auf **kein Schlüssel verwendet (Standard)**. Bestätige den Dialog. [GTFS2 zur Einrichtung einer Datenquelle](https://github.com/vingerha/gtfs2/wiki)
5. Beim Erstimport schließt sich der Dialog mit **„Es werden (noch) Daten extrahiert“**. Der Import läuft im Hintergrund weiter. Lass Home Assistant laufen und plane ausreichend freien Speicher für `vbn.sqlite` ein. Im Test ergab die ZIP-Datei mit rund 45 MB eine Datenbank von rund 1,2 GB. Die Datenbankdatei ist bereits während des Imports sichtbar. Sobald der Import fertig ist, kannst du in **Schritt 3** mit der Datenquelle `vbn` einen Haltestelleneintrag speichern. Erscheint dabei noch einmal die Extraktionsmeldung, warte und wiederhole Schritt 3.

## 3. Haltestelle und Echtzeit einrichten

1. Öffne **Einstellungen → Bereiche, Labels & Zonen → Zonen** und lege eine Zone an der echten Haltestelle an, die du anzeigen möchtest. Wenn du beide Fahrtrichtungen brauchst, setze den Mittelpunkt zwischen die Haltepositionen. Merk dir die Zonen-ID, hier als Beispiel `zone.beispielhaltestelle`. [Home Assistant zum Anlegen von Zonen](https://www.home-assistant.io/integrations/zone/#adding-a-new-zone-or-editing-zones)
2. Wähle erneut **VBN-Abfahrten** unter **Integration hinzufügen** und dann **Geplante Abfahrt an Haltestellen in Ihrer Nähe**. Wähle die Quelle `vbn`, als **Objekt/Person zur Verwendung für Lat/Lon** deine Zone und als Namen zum Beispiel **Beispielhaltestelle**.
3. Öffne bei diesem VBN-Eintrag **Konfigurieren**. Stelle den **Radius für die Suche nach Haltestellen** so ein, dass die Integration die gewünschten Haltepositionen findet. Wenn Home Assistant meldet, dass das Haltestellenlimit erreicht ist, verkleinere zuerst den Radius. Erhöhe das Limit bei Bedarf, wenn du die zusätzlichen Haltepositionen einbeziehen möchtest. Setze die **Prüfung auf zukünftige Abfahrten** zum Beispiel auf 60 Minuten.
4. Aktiviere **Echtzeitintegration einrichten** und bestätige die Optionen, um das zweite Formular zu öffnen. Trage bei **URL zu Reisedaten** `https://gtfsr.vbn.de/gtfsr_connect.bin` ein. Das ist der öffentliche Protobuf-Feed des VBN. Lass das API-Schlüsselfeld leer und wähle **kein Schlüssel verwendet (Standard)**. [VBN zum Echtzeitfeed und seiner Lizenz](https://www.vbn.de/service/entwicklerinfos/open-data-und-open-service/)
5. Lade den VBN-Eintrag nach dem Speichern über sein Menü **⋮ → Neu laden** neu, damit die Echtzeitoptionen und der Suchradius sofort angewendet werden. Alternativ führe unter **Entwicklerwerkzeuge → Aktionen** die Aktion `vbn_gtfs2.update_gtfs_local_stops` für deine Zone aus.
6. Prüfe unter **Entwicklerwerkzeuge → Zustände** einen neu angelegten VBN-Haltestellensensor. Sobald Abfahrten vorliegen, enthält sein Attribut `next_departures_lines` eine Liste. Findest du keine Sensoren, prüfe den Zonenmittelpunkt, den Suchradius und ob der Fahrplanimport abgeschlossen ist.

Der VBN liefert Echtzeitdaten für einen Teil der Fahrten. In `next_departures_lines` steht bei jeder Abfahrt unter `realtime_source`, welche Daten vorliegen. `direct` steht für eine direkte Haltmeldung, `estimated` für eine aus einem früheren Halt derselben Fahrt fortgeschriebene Verspätung und `none` für die Fahrplanzeit ohne Echtzeitmeldung. Wenn alle Abfahrten dauerhaft `none` zeigen, prüfe die Feed-URL und ob der Connect-Fahrplan noch aktuell ist.

Wenn du Home Assistant Core direkt aus einer Python-Umgebung startest, starte den Prozess im Konfigurationsordner mit der `configuration.yaml`. Die Integration legt dort unter `www/vbn_gtfs2` eine Zwischendatei für den Echtzeitfeed an. Das offizielle Container-Image verwendet diesen Arbeitsordner bereits. [Home-Assistant-Startskript](https://github.com/home-assistant/core/blob/2026.11.2/rootfs/etc/services.d/home-assistant/run)

## 4. Dashboard-Karte installieren

1. Kopiere `departures-gtfs2.js` aus dem entpackten Projekt nach `/config/www/departures-gtfs2.js`. Wenn du den Ordner `www` neu angelegt hast, starte Home Assistant einmal neu.
2. Öffne **Einstellungen → Dashboards** und wähle im Menü oben rechts **Ressourcen**. Füge `/local/departures-gtfs2.js?v=2.5.0` als **JavaScript-Modul** hinzu. Falls die Ressource bereits existiert, ändere ihre URL im vorhandenen Eintrag.
3. Lade das Dashboard neu. Erhöhe bei einem späteren Dateiupdate die Zahl hinter `?v=`, damit der Browser die aktualisierte Datei lädt. [Home Assistant zu Dashboard-Ressourcen](https://contributors.home-assistant.io/frontend/custom-ui/resources/)

## 5. Karte hinzufügen

Öffne dein Dashboard und wähle **Dashboard bearbeiten → Karte hinzufügen → GTFS2 Abfahrten**. Gib einen Kartentitel ein, wähle deine **Haltestellenzone** und aktiviere **Minuten bis zur geplanten Abfahrt anzeigen**, wenn du einen Countdown möchtest. Die Karte findet die GTFS2-Sensoren zur Zone automatisch. Unter **Farben nach Linie und Ziel** kannst du dieselbe Linie je nach Fahrtziel unterschiedlich einfärben.

Alternativ wähle beim Hinzufügen **Manuell** und kopiere dieses Beispiel. Ersetze Titel und Zonen-ID durch deine eigenen Werte.

```yaml
type: custom:departures-gtfs2
title: Busabfahrten Beispielhaltestelle
local_stop_zone: zone.beispielhaltestelle
displayed_connections: 8
relativeTime: true
limit: 30
hide_past_departures: true
```

Für jede weitere Haltestelle wiederholst du Schritt 3 und legst eine weitere Karte mit der passenden Zonen-ID an. Den VBN-Fahrplan und die Kartendatei kannst du dabei erneut verwenden.

## Herkunft und Lizenzen

- Die Integration basiert auf [GTFS2 0.6.0 von vingerha](https://github.com/vingerha/gtfs2/releases/tag/0.6.0) und steht unter der [MIT-Lizenz](LICENSE-GTFS2). Die VBN-Echtzeitlogik liegt in `vbn_realtime.py` und wird beim Aufbereiten der Haltestellenabfahrten verwendet.
- Die Dashboard-Karte basiert auf einer TRIAS-Anpassung der [HA Departure Card von BagelBeef](https://github.com/BagelBeef/ha-departureCard). Dafür gilt die [Apache License 2.0](LICENSE-CARD).
- Die Daten werden direkt bei den Anbietern bezogen. Der VBN nennt für seinen Echtzeitfeed die Lizenz **CC BY-SA 4.0**. Für den Fahrplandatensatz gelten die Angaben von Connect. [VBN Open Data](https://www.vbn.de/service/entwicklerinfos/open-data-und-open-service/) · [Connect-OpenData-Portal](https://www.connect-info.net/opendata/)
