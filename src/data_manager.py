import json
import uuid
import os
import copy
from datetime import datetime, timedelta

from src.config import SLIDES_JSON_FILE

class DataManager:
    def __init__(self, json_path):
        self.json_path = json_path
        self.data = self._load_data()

    def _load_data(self):
        if not os.path.exists(self.json_path):
            return self._create_empty_schedule()       
        with open(self.json_path, 'r', encoding='utf-8') as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return self._create_empty_schedule()

    def save_data(self):
        self._ensure_complete_rooms_list()
        
        current_version = self.data.get('schedule', {}).get('version', '2.0')
        try:
            version_parts = current_version.split('.')
            major = int(version_parts[0])
            minor = int(version_parts[1]) if len(version_parts) > 1 else 0
            new_version = f"{major}.{minor + 1}"
            self.data['schedule']['version'] = new_version
        except:
            self.data['schedule']['version'] = "2.1"
        
        self._create_backup()
        
        os.makedirs(os.path.dirname(self.json_path), exist_ok=True)
        with open(self.json_path, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)
            
        slides_data = copy.deepcopy(self.data)
        days = slides_data['schedule']['conference']['days']
        blocked_types = ['infobooth', 'infostand','exhibition', 'ausstellung']
        
        for day in days:
            for room_key in list(day['rooms'].keys()):
                original_events = day['rooms'][room_key]
                filtered_events = []
                
                for event in original_events:
                    raw_type = event.get('type', 'talk')
                    type_check = str(raw_type).lower()
                    
                    if type_check not in blocked_types:
                        filtered_events.append(event)
                        
                    else:
                        print(f"Entferne: {event.get('title')} (Typ: {type_check})")
                day['rooms'][room_key] = filtered_events
                
        with open(SLIDES_JSON_FILE, 'w', encoding='utf-8') as f:
            json.dump(slides_data, f, indent=2, ensure_ascii=False)

    def _create_backup(self):
        if not os.path.exists(self.json_path):
            return  
            
        try:
            backup_dir = os.path.join(os.path.dirname(self.json_path), 'backups')
            os.makedirs(backup_dir, exist_ok=True)

            from datetime import datetime
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            current_version = self.data.get('schedule', {}).get('version', '2.0')

            backup_filename = f"schedule_backup_v{current_version}_{timestamp}.json"
            backup_path = os.path.join(backup_dir, backup_filename)
            
            import shutil
            shutil.copy2(self.json_path, backup_path)
            print(f"Backup erstellt: {backup_filename}")
            
        except Exception as e:
            print(f"Backup-Erstellung fehlgeschlagen: {e}")

    def _ensure_complete_rooms_list(self):
        if 'schedule' not in self.data or 'conference' not in self.data['schedule']:
            return
            
        rooms = self.data['schedule']['conference'].get('rooms', [])
        
        existing_room_names = {room.get('name') for room in rooms if room.get('name')}
        
        if 'SoS-Kubus' not in existing_room_names:
            rooms.append({"name": "SoS-Kubus", "guid": str(uuid.uuid4())})
            
        if 'Shedhalle' not in existing_room_names:
            rooms.append({"name": "Shedhalle", "guid": str(uuid.uuid4())})
        
        self.data['schedule']['conference']['rooms'] = rooms

    def reload_data(self):
        self.data = self._load_data()
        return self.data

    def _create_empty_schedule(self):
        sos_guid = str(uuid.uuid4())
        shedhalle_guid = str(uuid.uuid4())
        
        return {
            "schedule": {
                "version": "2.0",
                "conference": {
                    "acronym": "shedhalle-wk26",
                    "title": "Programm Shedhalle Winterkongress 2026",
                    "start": "2027-03-05",
                    "end": "2026-03-06",
                    "daysCount": 2,
                    "timeslot_duration": "00:15",
                    "days": [
                        {
                            "index": 1,
                            "date": "2027-02-20",
                            "day_start": "2027-03-05T19:00:00+01:00",
                            "day_end": "2027-03-05T22:00:00+01:00",
                            "rooms": {"SoS-Kubus": [], "Shedhalle": []}
                        },
                        {
                            "index": 2,
                            "date": "2027-03-06",
                            "day_start": "2027-03-06T11:00:00+01:00",
                            "day_end": "2027-03-06T23:59:00+01:00",
                            "rooms": {"SoS-Kubus": [], "Shedhalle": []}
                        }
                    ],
                    "rooms": [
                        {"name": "SoS-Kubus", "guid": sos_guid}, 
                        {"name": "Shedhalle", "guid": shedhalle_guid}
                    ]
                }
            }
        }

    def _find_existing_person_guid(self, speaker_name):
        if not speaker_name:
            return None
            
        days = self.data['schedule']['conference']['days']
        for day in days:
            for room, events in day['rooms'].items():
                for event in events:
                    persons = event.get('persons', [])
                    for person in persons:
                        existing_name = person.get('name', '').strip().lower()
                        new_name = speaker_name.strip().lower()
                        if existing_name == new_name and person.get('guid'):
                            return person['guid']
        return None

    def get_time_options(self, step_minutes=15):
        options = []
        if 'schedule' not in self.data: 
             self.data = self._create_empty_schedule()
        days = self.data['schedule']['conference']['days']
        for day in days:
            try:
                fmt = "%Y-%m-%dT%H:%M:%S"
                start_clean = day['day_start'][:19]
                end_clean = day['day_end'][:19]
                current_time = datetime.strptime(start_clean, fmt)
                end_time = datetime.strptime(end_clean, fmt)
                while current_time < end_time:
                    day_name = "Fr" if current_time.weekday() == 4 else "Sa"
                    label = f"{day_name}, {current_time.strftime('%d.%m. - %H:%M')} Uhr"
                    value_iso = current_time.strftime(fmt) + "+01:00"
                    options.append({'label': label, 'value': value_iso})
                    current_time += timedelta(minutes=step_minutes)
            except Exception as e:
                continue
        return options

    def get_event_by_guid(self, guid):
        days = self.data['schedule']['conference']['days']
        for day in days:
            for room, events in day['rooms'].items():
                for event in events:
                    if event.get('guid') == guid:
                        return event
        return None

    def delete_event(self, guid):
        self.reload_data()
        days = self.data['schedule']['conference']['days']
        something_deleted = False
        for day in days:
            for room_key in day['rooms']:
                original_list = day['rooms'][room_key]
                new_list = [e for e in original_list if e.get('guid') != guid]
                if len(new_list) < len(original_list):
                    day['rooms'][room_key] = new_list
                    something_deleted = True
        if something_deleted:
            self.save_data()
        return something_deleted

    def update_event(self, guid, title, description, speaker, start_time_iso, duration, room_name, room_details, event_type, language):
        self.reload_data()
        lang_map = {"Deutsch": "de", "English": "en", "Français": "fr"}
        type_map = {
            "Talk": "talk", "Workshop": "workshop", "Hands-On": "hands-on",
            "Diskussion": "discussion", "Treffen": "meeting", "Game": "game", 
            "Ausstellung": "exhibition", "Infostand": "infobooth", "Anderes": "other"
        }

        if room_name not in ["SoS-Kubus", "Shedhalle"]:
            room_name = "SoS-Kubus"

        if room_name == "SoS-Kubus":
            room_details = "SoS-Kubus"  

        try:
            dur_parts = duration.split(':')
            dur_hours = int(dur_parts[0])
            dur_minutes = int(dur_parts[1]) if len(dur_parts) > 1 else 0
            total_minutes = dur_hours * 60 + dur_minutes
            
            track_value = "permanent" if total_minutes > 241 else "timed"
        except:
            track_value = "timed"

        persons_list = []
        if speaker:
            existing_guid = self._find_existing_person_guid(speaker)
            if existing_guid:
                persons_list = [{"name": speaker, "public_name": speaker, "guid": existing_guid}]
            else:
                persons_list = [{"name": speaker, "public_name": speaker, "guid": str(uuid.uuid4())}]

        event_data = {
            "guid": guid if guid else str(uuid.uuid4()),
            "id": int(datetime.now().timestamp()),
            "date": start_time_iso, 
            "start": start_time_iso.split("T")[-1][:5], 
            "duration": duration,
            "room": room_name,  
            "room_details": room_details or "",  
            "slug": title.lower().replace(" ", "-") if title else "event",
            "url": "",
            "title": title,
            "subtitle": "",
            "track": track_value,
            "type": type_map.get(event_type, "other"),
            "language": lang_map.get(language, "de"),
            "abstract": description[:50] + "..." if description else "",
            "description": description,
            "persons": persons_list,  
            "links": [],
            "attachments": [], 
            "do_not_record": True
        }
        if guid:
            self.delete_event(guid)
        return self._insert_event_into_schedule(event_data)

    def _insert_event_into_schedule(self, new_event):
        self.reload_data()
        days = self.data['schedule']['conference']['days']
        event_date_str = new_event['date'].split("T")[0]
        target_day = None
        for d in days:
            if d['date'] == event_date_str:
                target_day = d
                break
        if not target_day:
            return False

        room_key = new_event['room']
        if room_key not in target_day['rooms']:
            target_day['rooms'][room_key] = []          
        target_day['rooms'][room_key].append(new_event)
        self.save_data()
        return True

    def add_event(self, title, description, speaker, start_time_iso, duration, room_name, room_details, event_type, language):
        return self.update_event(None, title, description, speaker, start_time_iso, duration, room_name, room_details, event_type, language)

    def check_time_conflict(self, start_time_iso, duration, room_name='SoS-Kubus', exclude_guid=None):
        if room_name != 'SoS-Kubus':
            return {'conflict': False, 'conflicting_events': []}

        try:
            new_start = datetime.fromisoformat(start_time_iso)
            dur_parts = duration.split(':')
            dur_delta = timedelta(hours=int(dur_parts[0]), minutes=int(dur_parts[1]))
            new_end = new_start + dur_delta

            event_date_str = start_time_iso.split("T")[0]
            days = self.data['schedule']['conference']['days']
            target_day = None
            for d in days:
                if d['date'] == event_date_str:
                    target_day = d
                    break

            if not target_day:
                return {'conflict': False, 'conflicting_events': []}

            room_events = target_day['rooms'].get(room_name, [])
            conflicting_events = []

            for event in room_events:
                if exclude_guid and event.get('guid') == exclude_guid:
                    continue

                event_start = datetime.fromisoformat(event['date'])
                event_dur_parts = event['duration'].split(':')
                event_dur_delta = timedelta(hours=int(event_dur_parts[0]), minutes=int(event_dur_parts[1]))
                event_end = event_start + event_dur_delta

                if new_start < event_end and new_end > event_start:
                    conflicting_events.append({
                        'title': event['title'],
                        'start': event_start.strftime('%H:%M'),
                        'end': event_end.strftime('%H:%M'),
                        'guid': event['guid'],
                        'room_details': event.get('room_details', '')
                    })

            return {
                'conflict': len(conflicting_events) > 0,
                'conflicting_events': conflicting_events
            }

        except Exception as e:
            return {'conflict': False, 'conflicting_events': []}
