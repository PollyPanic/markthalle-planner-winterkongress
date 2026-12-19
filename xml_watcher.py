import sys
import time
import json
import os
import xmltodict
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

WATCH_DIR = "/var/www/flaskapp/data"

class XMLConverterHandler(FileSystemEventHandler):
    def on_modified(self, event):
        if event.is_directory:
            return
        
        filename = os.path.basename(event.src_path)
        
        if filename in ["schedule.json", "slides.json"]:
            self.convert_to_xml(event.src_path)

    def convert_to_xml(self, json_path):
        try:
            time.sleep(0.1)

            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
          
            xml_path = json_path.replace('.json', '.xml')

            xml_output = xmltodict.unparse({'root': data}, pretty=True)

            with open(xml_path, 'w', encoding='utf-8') as f:
                f.write(xml_output)
            
        except Exception as e:
            print(f"Fehler bei der Konvertierung von {json_path}: {e}", file=sys.stderr)

if __name__ == "__main__":
    
    handler = XMLConverterHandler()
    for f in ["schedule.json", "slides.json"]:
        full_path = os.path.join(WATCH_DIR, f)
        if os.path.exists(full_path):
            handler.convert_to_xml(full_path)

    observer = Observer()
    observer.schedule(handler, WATCH_DIR, recursive=False)
    observer.start()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
