import json
import uuid
import os
from datetime import datetime
from src.config import JSON_FILE

def migrate_existing_events(json_path):
    """
    Einmalige Migration aller bestehenden Events auf das neue Schema:
    - Adds room_details
    - Sets proper track values based on duration  
    - Ensures do_not_record: true
    - Converts person IDs to GUIDs with deduplication
    - Ensures both rooms in rooms list
    """
    print("🔄 Starting migration of existing events...")
    
    if not os.path.exists(json_path):
        print("❌ JSON file not found!")
        return
    
    # Load existing data
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Create backup
    backup_path = json_path.replace('.json', f'_backup_before_migration_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json')
    with open(backup_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"✅ Backup created: {backup_path}")
    
    # Person deduplication - build mapping of names to GUIDs
    person_name_to_guid = {}
    
    # First pass: collect all unique person names and assign GUIDs
    days = data.get('schedule', {}).get('conference', {}).get('days', [])
    for day in days:
        for room_name, events in day.get('rooms', {}).items():
            for event in events:
                persons = event.get('persons', [])
                for person in persons:
                    name = person.get('name', '').strip()
                    if name and name not in person_name_to_guid:
                        # Use existing GUID if available, otherwise create new
                        existing_guid = person.get('guid')
                        if existing_guid:
                            person_name_to_guid[name] = existing_guid
                        else:
                            person_name_to_guid[name] = str(uuid.uuid4())
    
    # Second pass: update all events
    events_updated = 0
    for day in days:
        for room_name, events in day.get('rooms', {}).items():
            for event in events:
                updated = False
                
                # 1. Add/fix room_details
                if 'room_details' not in event:
                    if event.get('room') == 'SoS-Kubus':
                        event['room_details'] = 'SoS-Kubus'
                    else:
                        # Try to extract from old room field or set to room name
                        event['room_details'] = event.get('room', room_name)
                    updated = True
                
                # 2. Fix track based on duration
                try:
                    duration = event.get('duration', '00:30')
                    dur_parts = duration.split(':')
                    dur_hours = int(dur_parts[0])
                    dur_minutes = int(dur_parts[1]) if len(dur_parts) > 1 else 0
                    total_minutes = dur_hours * 60 + dur_minutes
                    
                    correct_track = "permanent" if total_minutes > 241 else "timed"
                    if event.get('track') != correct_track:
                        event['track'] = correct_track
                        updated = True
                except:
                    if event.get('track') != 'timed':
                        event['track'] = 'timed'
                        updated = True
                
                # 3. Ensure do_not_record
                if not event.get('do_not_record'):
                    event['do_not_record'] = True
                    updated = True
                
                # 4. Fix persons - convert IDs to GUIDs with deduplication
                persons = event.get('persons', [])
                for person in persons:
                    name = person.get('name', '').strip()
                    if name:
                        # Replace old id with guid, use deduplicated GUID
                        if 'id' in person:
                            del person['id']
                            updated = True
                        
                        correct_guid = person_name_to_guid.get(name)
                        if person.get('guid') != correct_guid:
                            person['guid'] = correct_guid
                            updated = True
                
                if updated:
                    events_updated += 1
    
    # 3. Ensure both rooms in rooms list
    conference = data.get('schedule', {}).get('conference', {})
    rooms = conference.get('rooms', [])
    existing_room_names = {room.get('name') for room in rooms if room.get('name')}
    
    if 'SoS-Kubus' not in existing_room_names:
        rooms.append({"name": "SoS-Kubus", "guid": str(uuid.uuid4())})
        print("✅ Added SoS-Kubus to rooms list")
    
    if 'Shedhalle' not in existing_room_names:
        rooms.append({"name": "Shedhalle", "guid": str(uuid.uuid4())})
        print("✅ Added Shedhalle to rooms list")
    
    conference['rooms'] = rooms
    
    # Save updated data
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Migration completed!")
    print(f"   - Updated {events_updated} events")
    print(f"   - Deduplicated {len(person_name_to_guid)} unique persons")
    print(f"   - Backup saved as: {backup_path}")

if __name__ == "__main__":
    # Replace with your actual JSON path
    JSON_PATH = JSON_FILE  # Adjust path as needed
    migrate_existing_events(JSON_PATH)
