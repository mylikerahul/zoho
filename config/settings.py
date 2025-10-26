"""
Configuration settings for Zoho KSA Sync
Author: Your Team
Date: 2025-10-25
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Main configuration class"""
    
    # AWS Configuration
    AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
    AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
    
    # S3 Configuration
    S3_BUCKET = os.getenv('S3_BUCKET', 'sothebysdatawarehouse')
    S3_LEAVES_PREFIX = os.getenv('S3_LEAVES_PREFIX', 'Zoho/leaves')
    S3_HOLIDAYS_PREFIX = os.getenv('S3_HOLIDAYS_PREFIX', 'Zoho/holidays')
    
    # Athena Configuration
    ATHENA_DB = os.getenv('ATHENA_DB', 'zoho')
    ATHENA_RESULTS = os.getenv('ATHENA_RESULTS', 's3://sothebysdatawarehouse/athena-query-results/')
    
    # Zoho OAuth Configuration
    ZOHO_REFRESH_TOKEN = os.getenv('ZOHO_REFRESH_TOKEN')
    ZOHO_CLIENT_ID = os.getenv('ZOHO_CLIENT_ID')
    ZOHO_CLIENT_SECRET = os.getenv('ZOHO_CLIENT_SECRET')
    
    # Zoho API URLs
    ZOHO_TOKEN_URL = "https://accounts.zoho.com/oauth/v2/token"
    ZOHO_LEAVES_API = "https://people.zoho.com/people/api/forms/leave/getRecords"
    ZOHO_HOLIDAYS_API = "https://people.zoho.com/people/api/attendance/getHolidays"
    
    # KSA Employee Filter
    KSA_EMPLOYEE_PREFIX = "KSA-"
    KSA_COUNTRY_CODE = "KSA"
    
    # Sync Settings
    API_REQUEST_LIMIT = 200
    API_RATE_LIMIT_DELAY = 1  # seconds
    TOKEN_RETRY_ATTEMPTS = 3
    
    @classmethod
    def validate(cls):
        """Validate required configuration"""
        required_vars = [
            'AWS_ACCESS_KEY_ID',
            'AWS_SECRET_ACCESS_KEY',
            'S3_BUCKET',
            'ZOHO_REFRESH_TOKEN',
            'ZOHO_CLIENT_ID',
            'ZOHO_CLIENT_SECRET'
        ]
        
        missing = []
        for var in required_vars:
            if not getattr(cls, var):
                missing.append(var)
        
        if missing:
            raise ValueError(f"Missing required configuration: {', '.join(missing)}")
        
        return True
    
    @classmethod
    def print_config(cls):
        """Print configuration (masked sensitive data)"""
        from utils.helpers import mask_sensitive_data
        
        print("\n[INFO] Configuration Loaded:")
        print(f"   AWS Region: {cls.AWS_REGION}")
        print(f"   S3 Bucket: {cls.S3_BUCKET}")
        print(f"   Leaves Path: {cls.S3_LEAVES_PREFIX}")
        print(f"   Holidays Path: {cls.S3_HOLIDAYS_PREFIX}")
        print(f"   Zoho Client ID: {mask_sensitive_data(cls.ZOHO_CLIENT_ID) if cls.ZOHO_CLIENT_ID else 'NOT SET'}")
        print(f"   Zoho Token: {mask_sensitive_data(cls.ZOHO_REFRESH_TOKEN) if cls.ZOHO_REFRESH_TOKEN else 'NOT SET'}")
        print(f"   KSA Filter: {cls.KSA_EMPLOYEE_PREFIX}* or Country={cls.KSA_COUNTRY_CODE}")