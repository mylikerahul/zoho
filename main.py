"""
Zoho KSA Leaves & Holidays Sync - Main Script
Syncs leave and holiday data from Zoho People to AWS S3

Usage:
    python main.py                  # Normal sync
    python main.py --backfill       # Backfill entire year
    python main.py --test           # Test mode (no S3 upload)

Author: Your Team
Date: 2025-10-25
"""

import sys
import argparse
from datetime import datetime

from config.settings import Config
from src.logger import logger
from src.zoho_client import ZohoClient
from src.s3_handler import S3Handler
from src.data_processor import DataProcessor
from utils.helpers import get_sync_type, format_timestamp


class ZohoKSASync:
    """Main sync orchestrator"""
    
    def __init__(self, test_mode=False):
        self.test_mode = test_mode
        
        # Validate configuration
        try:
            Config.validate()
            Config.print_config()
        except ValueError as e:
            logger.error(f"Configuration error: {str(e)}")
            logger.error("Please check your .env file")
            sys.exit(1)
        
        # Initialize components
        self.zoho_client = ZohoClient()
        self.s3_handler = S3Handler()
        self.processor = DataProcessor()
    
    def get_s3_key(self, data_type='leaves'):
        """Generate S3 key for current date"""
        today = datetime.now()
        
        if data_type == 'leaves':
            return f"{Config.S3_LEAVES_PREFIX}/{today.year}/{today.month:02d}/leaves_{today.strftime('%Y_%m_%d')}.parquet"
        else:  # holidays
            return f"{Config.S3_HOLIDAYS_PREFIX}/{today.year}/holidays_{today.year}_{today.month:02d}.parquet"
    
    def sync_leaves(self):
        """Sync leaves data"""
        logger.section("PROCESSING LEAVES DATA")
        
        try:
            # Fetch from Zoho
            df_new = self.zoho_client.fetch_leaves_data()
            
            if df_new.empty:
                logger.warning("No new leaves data fetched")
                return False
            
            # Add metadata with auto-detected sync type
            sync_type = get_sync_type()
            logger.info(f"Detected sync type: {sync_type}")
            df_new = self.processor.add_metadata(df_new, sync_type)
            
            # Get S3 key
            s3_key = self.get_s3_key('leaves')
            
            # Read existing data
            df_existing = self.s3_handler.read_parquet(s3_key)
            
            # Merge and deduplicate
            df_combined = self.processor.merge_with_existing(df_new, df_existing)
            df_final, duplicates = self.processor.deduplicate(df_combined)
            
            if duplicates > 0:
                logger.info(f"Removed {duplicates} duplicate records")
            
            # Validate
            self.processor.validate_dataframe(df_final)
            self.processor.get_data_summary(df_final, "Final Leaves Data")
            
            # Upload to S3 (skip in test mode)
            if not self.test_mode:
                self.s3_handler.write_parquet(df_final, s3_key)
            else:
                logger.warning("TEST MODE: Skipping S3 upload")
                logger.info(f"Would upload {len(df_final)} records to {s3_key}")
            
            return True
            
        except Exception as e:
            logger.error(f"Leaves sync failed: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            return False
    
    def sync_holidays(self):
        """Sync holidays data"""
        logger.section("PROCESSING HOLIDAYS DATA")
        
        try:
            # Fetch from Zoho
            df_new = self.zoho_client.fetch_holidays_data()
            
            if df_new.empty:
                logger.warning("No new holidays data fetched")
                return False
            
            # Add metadata
            df_new = self.processor.add_metadata(df_new)
            
            # Get S3 key
            s3_key = self.get_s3_key('holidays')
            
            # Read existing data
            df_existing = self.s3_handler.read_parquet(s3_key)
            
            # Merge and deduplicate
            df_combined = self.processor.merge_with_existing(df_new, df_existing)
            df_final, duplicates = self.processor.deduplicate(df_combined)
            
            if duplicates > 0:
                logger.info(f"Removed {duplicates} duplicate records")
            
            # Validate
            self.processor.validate_dataframe(df_final)
            self.processor.get_data_summary(df_final, "Final Holidays Data")
            
            # Upload to S3 (skip in test mode)
            if not self.test_mode:
                self.s3_handler.write_parquet(df_final, s3_key)
            else:
                logger.warning("TEST MODE: Skipping S3 upload")
                logger.info(f"Would upload {len(df_final)} records to {s3_key}")
            
            return True
            
        except Exception as e:
            logger.error(f"Holidays sync failed: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            return False
    
    def run(self):
        """Run the complete sync process"""
        logger.header(f"ZOHO KSA SYNC STARTED - {format_timestamp()}")
        
        if self.test_mode:
            logger.warning("RUNNING IN TEST MODE - No data will be uploaded to S3")
        
        # Display sync type
        sync_type = get_sync_type()
        logger.info(f"Sync Type: {sync_type.upper()}")
        
        try:
            # Test S3 connection
            if not self.test_mode:
                if not self.s3_handler.test_connection():
                    logger.warning("S3 connection issue, but continuing...")
            
            # Sync leaves
            leaves_success = self.sync_leaves()
            
            # Sync holidays
            holidays_success = self.sync_holidays()
            
            # Final summary
            logger.header("SYNC COMPLETED")
            logger.info(f"Leaves: {'✅ Success' if leaves_success else '❌ Failed'}")
            logger.info(f"Holidays: {'✅ Success' if holidays_success else '❌ Failed'}")
            
            return leaves_success and holidays_success
            
        except Exception as e:
            logger.error(f"Sync failed: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            return False


def backfill_year():
    """Backfill entire year data"""
    logger.header("BACKFILL MODE - Processing entire year")
    
    sync = ZohoKSASync()
    success = sync.run()
    
    if success:
        logger.success("Backfill completed successfully!")
    else:
        logger.error("Backfill failed!")
    
    return success


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Zoho KSA Leaves & Holidays Sync')
    parser.add_argument('--backfill', action='store_true', help='Backfill entire year')
    parser.add_argument('--test', action='store_true', help='Test mode (no S3 upload)')
    
    args = parser.parse_args()
    
    try:
        if args.backfill:
            success = backfill_year()
        else:
            sync = ZohoKSASync(test_mode=args.test)
            success = sync.run()
        
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        logger.warning("\nSync interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        import traceback
        logger.debug(traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()