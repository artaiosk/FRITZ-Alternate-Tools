# FRITZ! Alternate Tools

[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.12%2B-blue.svg?style=for-the-badge)](https://www.home-assistant.io/)
![GitHub Release](https://img.shields.io/github/v/release/artaiosk/FRITZ-Alternate-Tools?style=for-the-badge)
[![GitHub License](https://img.shields.io/github/license/artaiosk/FRITZ-Alternate-Tools?style=for-the-badge)](https://github.com)
[![Languages](https://img.shields.io/badge/Languages-DE%20%7C%20EN-lightseagreen.svg?style=for-the-badge)]()

Eine alternative FRITZ!Box Custom Integration für **Home Assistant (ab Version 2026.12)**, wenn die FRITZ!Box hauptsächlich als WLAN-AP, Telefonanlage oder als reines DSL-Modem genutzt wird. Speziell wenn die FRITZ!Box als DSL-Modem fungiert. Mit der Konfiguration, ohne Internet Zugangsdaten und aktiviertem PPPoE-Passthrough.


## Funktionsübersicht

### Sensoren (DSL-Informationen)
*(Werden bei gewählter „Automatischer Erkennung“ nur angelegt, wenn ein aktives DSL-Modem erkannt wurde.)*
* **DSL-Sync Download & Upload (`Mbit/s`)**: Aktuelle Synchronisationsgeschwindigkeit (`NewDownstreamCurrRate` / `NewUpstreamCurrRate`).
* **Leitungskapazität Download & Upload (`Mbit/s`)**: Maximal verfügbare Leitungskapazität (`NewDownstreamMaxRate` / `NewUpstreamMaxRate`).
* **DSL Verbunden (`binary_sensor`)**: Verbindungsstatus des DSL-Modems. (`NewLinkStatus`: `Up` / `Down`)

### Konfiguration & Steuerung
* **WLAN-Schalter**: Separate Schalter für **WLAN (2,4 GHz)**, **WLAN (5 GHz)** (sowie ggf. **WLAN (6 GHz)**) und **WLAN-Gast** – jeweils mit Zusatzattributen für SSID, Funkkanal und TR-064-Service.
* **Alle WLAN-Module ein-/ausschalten**: Zwei praktische Taster zum gleichzeitigen Aktivieren oder Deaktivieren sämtlicher WLAN-Bänder (werden automatisch erzeugt, sobald mehr als ein WLAN-Modul vorhanden ist).
  > *Hinweis:* Alle WLAN-Steuerungsentitäten sind standardmäßig deaktiviert und können bei Bedarf in den Entitätseinstellungen aktiviert werden.
* **Gerät neu starten**: Taster zum sicheren Neustarten der FRITZ!Box.

### Diagnose & Geräteinformationen
* **Gerät gestartet (`timestamp`)**: Diagnose-Sensor mit dem genauen Zeitpunkt des letzten Systemstarts.
* **Geräteinformationen**: Automatische Erkennung und Anzeige von **Hersteller**, **Modell** und **Firmware-Version** inklusive Direktlink zur Weboberfläche.

## Voraussetzungen auf der FRITZ!Box

Damit Home Assistant auf die Daten und Funktionen zugreifen kann, muss der lokale TR-064-Zugriff auf der FRITZ!Box erlaubt sein:

1. Öffne die Benutzeroberfläche deiner FRITZ!Box.
2. Navigiere zu **Heimnetz → Netzwerk → Netzwerkeinstellungen**.
3. Scrolle nach unten zum Abschnitt **Heimnetzfreigaben** und aktiviere die Option **Zugriff für Anwendungen zulassen**.
4. Stelle unter **System → FRITZ!Box-Benutzer** sicher, dass ein Benutzer mit Passwort und Berechtigung für **FRITZ!Box-Einstellungen** existiert.

## Installation

### Installation über HACS / Marketplace (Custom Repository)
1. Öffne **Marketplace** in deinem Home Assistant.
2. Klicke oben rechts auf das **Drei-Punkte-Menü (⋮)** und wähle **Benutzerdefinierte Repositories** (*Custom repositories*).
3. Trage die URL dieses GitHub-Repositories ein und wähle als Kategorie **Integration**.
4. Klicke auf **Hinzufügen**.
5. Suche nun im Store nach **FRITZ! Alternate Tools**, öffne den Eintrag und klicke auf **Installieren** (*Install*).
6. Starte Home Assistant anschließend neu.

## Einrichtung & Konfiguration

1. Gehe in Home Assistant zu **Einstellungen → Geräte & Dienste**.
2. Klicke unten rechts auf **+ Integration hinzufügen** und suche nach **FRITZ! Alternate Tools**.
3. Fülle das Einrichtungsformular aus:
   * **IP-Adresse oder Hostname**: z. B. `192.168.178.1` oder `fritz.box`
   * **Port (optional)**: Leer lassen, um automatisch den Standard-Port zu verwenden (**49000** ohne TLS, **49443** bei aktiviertem HTTPS/TLS).
   * **Benutzername & Passwort**: Zugangsdaten deines FRITZ!Box-Benutzers (Pflichtfelder).
   * **HTTPS/TLS verwenden**: Aktiviert die verschlüsselte Verbindung (Standard: *Ein*).
   * **SSL-Zertifikat überprüfen**: Für selbstsignierte Standard-Zertifikate der FRITZ!Box deaktiviert lassen (Standard: *Aus*).
   * **DSL-Informationen**: Auswahl zwischen *Automatische Erkennung*, *Aktiviert (DSL-Sensoren erzwingen)* und *Deaktiviert*.
   * **Abruf-Intervall (Sekunden)**: Aktualisierungsintervall in Sekunden (optional, Standard: `30`).

### Nachträgliche Änderungen (Zahnrad-Symbol / Neu konfigurieren)
Alle Einstellungen (IP/Hostname, Port, Zugangsdaten, SSL-Optionen, DSL-Modus und Abruf-Intervall) lassen sich jederzeit im Nachhinein anpassen:
* Klicke auf der Integrationskarte von **FRITZ! Alternate Tools** auf das **Zahnrad-Symbol (Konfigurieren)** oder wähle im Drei-Punkte-Menü **Neu konfigurieren**.
* Nach dem Speichern wird die Verbindung geprüft und die Integration automatisch mit den neuen Einstellungen neu geladen.
