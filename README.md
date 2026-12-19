# Winterkongress SoS-/Markthalle App

Flask/Dash-App für Programm in der Shedhalle inkl. Self Organized Sessions (JSON).

- `pip install -r requirements.txt` (venv)
- `data/schedule.example.json` nach `data/schedule.json` kopieren und anpassen (oder die echten aktuellen Daten nehmen, als json-Export via Website verfügbar (those who know...))
- starten (via WSGI / Apache / Reverse Proxy)

Achtung: Beiträge, die länger als 4 Std. dauern, landen automatisch bei "Ausstellung und Infostände". 

Achtung Teil 2: Evtl. Pfade checken ^^ 

Info: In "archivedassets" befindet sich das letztjährige, helle Layout ohne Darkmode. Falls das verwendet wird, dark_mode.js nicht nutzen. Zur Zeitlogik: Beiträge über 4 Stunden landen automatisch bei "Ausstellungen und Infostände" und werden als "permanent" gespeichert.

