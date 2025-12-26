# backend/utils.py
from math import radians, sin, cos, sqrt, atan2
from PIL import Image
import io
import base64
from datetime import datetime, timedelta

def calculate_distance(lat1, lon1, lat2, lon2):
    """
    Calculate distance between two coordinates using Haversine formula
    Returns distance in meters
    """
    R = 6371000  # Earth's radius in meters
    
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    distance = R * c
    
    return distance

def is_location_valid(employee_lat, employee_lon, project_lat, project_lon, radius):
    """Check if employee is within project radius"""
    distance = calculate_distance(employee_lat, employee_lon, project_lat, project_lon)
    return distance <= radius

def compress_image(image_data: str, quality: int = 60, max_size: tuple = (1024, 1024)):
    """
    Compress base64 image
    """
    try:
        # Decode base64
        image_bytes = base64.b64decode(image_data.split(',')[1] if ',' in image_data else image_data)
        image = Image.open(io.BytesIO(image_bytes))
        
        # Resize if needed
        image.thumbnail(max_size, Image.Resampling.LANCZOS)
        
        # Compress
        output = io.BytesIO()
        image.save(output, format='JPEG', quality=quality, optimize=True)
        compressed_bytes = output.getvalue()
        
        # Encode back to base64
        compressed_base64 = base64.b64encode(compressed_bytes).decode('utf-8')
        return f"data:image/jpeg;base64,{compressed_base64}"
    except Exception as e:
        print(f"Image compression error: {e}")
        return image_data

def calculate_work_hours(check_in: datetime, check_out: datetime):
    """Calculate total work hours"""
    if check_out and check_in:
        delta = check_out - check_in
        return round(delta.total_seconds() / 3600, 2)
    return 0

def serialize_doc(doc):
    """Convert MongoDB document to JSON serializable format"""
    if doc:
        doc['id'] = str(doc['_id'])
        del doc['_id']
        return doc
    return None

def get_date_range(period: str, custom_start: datetime = None, custom_end: datetime = None):
    """Get date range for filtering"""
    now = datetime.now()
    
    if period == "today":
        start = datetime(now.year, now.month, now.day)
        end = now
    elif period == "week":
        start = now - timedelta(days=7)
        end = now
    elif period == "month":
        start = now - timedelta(days=30)
        end = now
    elif period == "year":
        start = now - timedelta(days=365)
        end = now
    elif period == "custom" and custom_start and custom_end:
        start = custom_start
        end = custom_end
    else:
        start = datetime(now.year, now.month, now.day)
        end = now
    
    return start, end