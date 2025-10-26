"""
Zoho People API Client
Handles authentication and data fetching from Zoho
"""

import requests
import time
import pandas as pd
from config.settings import Config
from src.logger import logger
from utils.helpers import retry_on_failure, validate_employee_id, mask_sensitive_data


class ZohoClient:
    """Client for Zoho People API"""
    
    def __init__(self):
        self.config = Config
        self.access_token = None
        self.token_expiry = None
    
    def get_access_token(self):
        """Get or refresh Zoho OAuth access token"""
        try:
            logger.info("Requesting access token from Zoho...")
            
            params = {
                'refresh_token': self.config.ZOHO_REFRESH_TOKEN,
                'client_id': self.config.ZOHO_CLIENT_ID,
                'client_secret': self.config.ZOHO_CLIENT_SECRET,
                'grant_type': 'refresh_token'
            }
            
            response = requests.post(self.config.ZOHO_TOKEN_URL, params=params)
            logger.debug(f"Token API Status: {response.status_code}")
            
            if response.status_code != 200:
                logger.error(f"Token Error: {response.text}")
                raise Exception(f"Token generation failed: {response.text}")
            
            data = response.json()
            
            if 'access_token' not in data:
                raise Exception("Access token not found in response")
            
            self.access_token = data['access_token']
            logger.success(f"Access token generated: {mask_sensitive_data(self.access_token)}...")
            
            return self.access_token
            
        except Exception as e:
            logger.error(f"Token generation failed: {str(e)}")
            logger.warning("SOLUTION:")
            logger.warning("  1. Check if Zoho credentials are correct in .env file")
            logger.warning("  2. Refresh token might be expired - generate new one")
            logger.warning("  3. Wait 15 minutes if rate limited")
            raise
    
    def _get_headers(self):
        """Get authorization headers"""
        if not self.access_token:
            self.get_access_token()
        
        return {
            'Authorization': f'Zoho-oauthtoken {self.access_token}',
            'Content-Type': 'application/json'
        }
    
    def _filter_ksa_employees(self, records):
        """Filter records for KSA employees only"""
        ksa_records = []
        
        for record in records:
            employee_id = str(record.get('EmployeeID', record.get('employee_id', '')))
            country = str(record.get('Country', record.get('country', ''))).upper()
            
            # Use helper function for validation
            if (validate_employee_id(employee_id, self.config.KSA_EMPLOYEE_PREFIX) or 
                country == self.config.KSA_COUNTRY_CODE):
                ksa_records.append(record)
        
        return ksa_records
    
    @retry_on_failure(max_attempts=3, delay=5)
    def fetch_leaves_data(self):
        """Fetch leaves data from Zoho People API (with auto-retry)"""
        try:
            logger.section("FETCHING LEAVES DATA")
            
            headers = self._get_headers()
            all_leaves = []
            page_num = 1
            
            params = {
                'sIndex': 1,
                'limit': self.config.API_REQUEST_LIMIT
            }
            
            while True:
                logger.info(f"Fetching page {page_num}...")
                
                response = requests.get(
                    self.config.ZOHO_LEAVES_API,
                    headers=headers,
                    params=params
                )
                
                logger.debug(f"API Status: {response.status_code}")
                
                # Handle token expiry
                if response.status_code == 401:
                    logger.warning("Token expired, refreshing...")
                    self.get_access_token()
                    headers = self._get_headers()
                    continue
                
                if response.status_code != 200:
                    logger.warning(f"API Response: {response.text[:300]}")
                    break
                
                data = response.json()
                logger.debug(f"Response keys: {list(data.keys())}")
                
                # Parse response
                leaves = []
                if 'response' in data and 'result' in data['response']:
                    leaves = data['response']['result']
                elif 'data' in data:
                    leaves = data['data']
                
                if not leaves:
                    logger.info("No more records found")
                    break
                
                # Filter KSA employees
                ksa_leaves = self._filter_ksa_employees(leaves)
                logger.progress(f"Found {len(ksa_leaves)} KSA records (out of {len(leaves)} total)")
                
                all_leaves.extend(ksa_leaves)
                
                # Check pagination
                if len(leaves) < params['limit']:
                    break
                
                params['sIndex'] += params['limit']
                page_num += 1
                time.sleep(self.config.API_RATE_LIMIT_DELAY)
            
            logger.success(f"Total KSA leave records fetched: {len(all_leaves)}")
            
            if all_leaves:
                logger.debug(f"Sample columns: {list(all_leaves[0].keys())[:8]}")
            
            return pd.DataFrame(all_leaves) if all_leaves else pd.DataFrame()
            
        except Exception as e:
            logger.error(f"Failed to fetch leaves: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            return pd.DataFrame()
    
    def fetch_holidays_data(self):
        """Fetch holidays data from Zoho People API"""
        try:
            logger.section("FETCHING HOLIDAYS DATA")
            
            headers = self._get_headers()
            
            # Try multiple API endpoints
            endpoints = [
                f"{self.config.ZOHO_HOLIDAYS_API}?year={2025}",
                "https://people.zoho.com/people/api/forms/json/Holidays/getAllRecords",
                "https://people.zoho.com/people/api/holidays"
            ]
            
            for idx, endpoint in enumerate(endpoints, 1):
                logger.info(f"Trying endpoint {idx}/{len(endpoints)}")
                logger.debug(f"URL: {endpoint}")
                
                response = requests.get(endpoint, headers=headers)
                logger.debug(f"Status: {response.status_code}")
                
                if response.status_code == 401:
                    self.get_access_token()
                    headers = self._get_headers()
                    response = requests.get(endpoint, headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    logger.debug(f"Response keys: {list(data.keys())}")
                    
                    # Parse response
                    holidays = []
                    if 'response' in data and 'result' in data['response']:
                        holidays = data['response']['result']
                    elif 'data' in data:
                        holidays = data['data']
                    
                    if holidays:
                        # Filter KSA holidays
                        ksa_holidays = [
                            h for h in holidays
                            if str(h.get('Country', h.get('country', ''))).upper() == self.config.KSA_COUNTRY_CODE
                        ]
                        
                        logger.success(f"Found {len(ksa_holidays)} KSA holidays")
                        
                        if ksa_holidays:
                            logger.debug(f"Sample columns: {list(ksa_holidays[0].keys())}")
                        
                        return pd.DataFrame(ksa_holidays) if ksa_holidays else pd.DataFrame()
                
                logger.debug(f"Response: {response.text[:200]}")
            
            logger.warning("No holidays found from any endpoint")
            return pd.DataFrame()
            
        except Exception as e:
            logger.error(f"Failed to fetch holidays: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            return pd.DataFrame()