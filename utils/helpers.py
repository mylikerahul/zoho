"""
Helper utilities for Zoho KSA Sync
Common functions used across the project
"""

import re
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional


def mask_sensitive_data(text: str, show_chars: int = 4) -> str:
    """
    Mask sensitive data like tokens, passwords
    
    Example:
        mask_sensitive_data("abc123def456") -> "abc1...f456"
    """
    if not text or len(text) <= show_chars * 2:
        return "***"
    
    return f"{text[:show_chars]}...{text[-show_chars:]}"


def format_file_size(size_bytes: int) -> str:
    """
    Convert bytes to human-readable format
    
    Example:
        format_file_size(1024) -> "1.00 KB"
        format_file_size(1048576) -> "1.00 MB"
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"


def get_date_range(start_date: str, end_date: str) -> List[datetime]:
    """
    Generate list of dates between start and end
    
    Args:
        start_date: "YYYY-MM-DD"
        end_date: "YYYY-MM-DD"
    
    Returns:
        List of datetime objects
    """
    start = datetime.strptime(start_date, '%Y-%m-%d')
    end = datetime.strptime(end_date, '%Y-%m-%d')
    
    dates = []
    current = start
    
    while current <= end:
        dates.append(current)
        current += timedelta(days=1)
    
    return dates


def validate_employee_id(employee_id: str, prefix: str = "KSA-") -> bool:
    """
    Validate if employee ID is valid KSA format
    
    Example:
        validate_employee_id("KSA-001") -> True
        validate_employee_id("UAE-001") -> False
    """
    if not employee_id:
        return False
    
    return str(employee_id).upper().startswith(prefix.upper())


def sanitize_filename(filename: str) -> str:
    """
    Remove invalid characters from filename
    
    Example:
        sanitize_filename("leaves/2025:10") -> "leaves_2025_10"
    """
    # Replace invalid chars with underscore
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Remove multiple underscores
    sanitized = re.sub(r'_+', '_', sanitized)
    
    return sanitized


def parse_date_flexible(date_str: str) -> Optional[datetime]:
    """
    Parse date from multiple formats
    
    Supports:
        - "2025-10-25"
        - "25/10/2025"
        - "25-Oct-2025"
        - "2025-10-25 14:30:00"
    """
    formats = [
        '%Y-%m-%d',
        '%d/%m/%Y',
        '%d-%b-%Y',
        '%Y-%m-%d %H:%M:%S',
        '%d/%m/%Y %H:%M:%S',
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%dT%H:%M:%SZ'
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except (ValueError, TypeError):
            continue
    
    return None


def get_sync_type() -> str:
    """
    Determine sync type based on current time
    
    Returns:
        "morning" if 6 AM - 12 PM
        "evening" if 12 PM - 11 PM
        "night" if 11 PM - 6 AM
    """
    current_hour = datetime.now().hour
    
    if 6 <= current_hour < 12:
        return "morning"
    elif 12 <= current_hour < 23:
        return "evening"
    else:
        return "night"


def chunk_list(data: List, chunk_size: int) -> List[List]:
    """
    Split list into chunks
    
    Example:
        chunk_list([1,2,3,4,5], 2) -> [[1,2], [3,4], [5]]
    """
    return [data[i:i + chunk_size] for i in range(0, len(data), chunk_size)]


def flatten_dict(nested_dict: Dict, parent_key: str = '', sep: str = '_') -> Dict:
    """
    Flatten nested dictionary
    
    Example:
        flatten_dict({"a": {"b": 1}}) -> {"a_b": 1}
    """
    items = []
    
    for key, value in nested_dict.items():
        new_key = f"{parent_key}{sep}{key}" if parent_key else key
        
        if isinstance(value, dict):
            items.extend(flatten_dict(value, new_key, sep=sep).items())
        else:
            items.append((new_key, value))
    
    return dict(items)


def calculate_duration(start_date: str, end_date: str) -> int:
    """
    Calculate number of days between two dates
    
    Args:
        start_date: "YYYY-MM-DD"
        end_date: "YYYY-MM-DD"
    
    Returns:
        Number of days (inclusive)
    """
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        return (end - start).days + 1
    except:
        return 0


def is_weekend(date: datetime) -> bool:
    """Check if date is weekend (Friday/Saturday in KSA)"""
    # In KSA, weekend is Friday (4) and Saturday (5)
    return date.weekday() in [4, 5]


def get_month_name(month_num: int) -> str:
    """
    Convert month number to name
    
    Example:
        get_month_name(10) -> "October"
    """
    months = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"
    ]
    
    if 1 <= month_num <= 12:
        return months[month_num - 1]
    return "Unknown"


def retry_on_failure(max_attempts: int = 3, delay: int = 5):
    """
    Decorator to retry function on failure
    
    Usage:
        @retry_on_failure(max_attempts=3, delay=5)
        def my_function():
            # your code
    """
    import time
    from functools import wraps
    
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_attempts:
                        raise
                    print(f"Attempt {attempt} failed: {str(e)}")
                    print(f"Retrying in {delay} seconds...")
                    time.sleep(delay)
        return wrapper
    return decorator


def validate_s3_path(path: str) -> bool:
    """
    Validate S3 path format
    
    Example:
        validate_s3_path("s3://bucket/key") -> True
        validate_s3_path("bucket/key") -> True
        validate_s3_path("invalid//path") -> False
    """
    # Remove s3:// prefix if exists
    clean_path = path.replace('s3://', '')
    
    # Check for invalid characters
    invalid_chars = ['\\', '<', '>', '|', '*', '?']
    if any(char in clean_path for char in invalid_chars):
        return False
    
    # Check for double slashes
    if '//' in clean_path:
        return False
    
    return True


def format_timestamp(dt: datetime = None, format_str: str = '%Y-%m-%d %H:%M:%S') -> str:
    """
    Format datetime to string
    
    Args:
        dt: datetime object (default: now)
        format_str: format string
    
    Returns:
        Formatted datetime string
    """
    if dt is None:
        dt = datetime.now()
    
    return dt.strftime(format_str)


def extract_metadata(record: Dict) -> Dict[str, Any]:
    """
    Extract common metadata from record
    
    Returns:
        Dict with employee_id, country, date fields
    """
    metadata = {}
    
    # Extract employee ID (multiple possible field names)
    for field in ['EmployeeID', 'employee_id', 'Employee_ID', 'empId']:
        if field in record:
            metadata['employee_id'] = record[field]
            break
    
    # Extract country
    for field in ['Country', 'country', 'Country_Code']:
        if field in record:
            metadata['country'] = record[field]
            break
    
    # Extract dates
    for field in ['From', 'from', 'start_date', 'StartDate']:
        if field in record:
            metadata['start_date'] = record[field]
            break
    
    for field in ['To', 'to', 'end_date', 'EndDate']:
        if field in record:
            metadata['end_date'] = record[field]
            break
    
    return metadata


# Configuration helpers
def load_env_as_dict() -> Dict[str, str]:
    """Load .env file as dictionary"""
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    return {
        'AWS_REGION': os.getenv('AWS_REGION'),
        'S3_BUCKET': os.getenv('S3_BUCKET'),
        'ZOHO_CLIENT_ID': os.getenv('ZOHO_CLIENT_ID'),
        # Add more as needed
    }


def validate_config(config: Dict[str, Any], required_keys: List[str]) -> bool:
    """
    Validate if all required config keys are present
    
    Returns:
        True if valid, False otherwise
    """
    missing = [key for key in required_keys if not config.get(key)]
    
    if missing:
        print(f"Missing configuration: {', '.join(missing)}")
        return False
    
    return True