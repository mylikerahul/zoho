"""
AWS S3 Handler
Manages S3 operations for reading and writing parquet files
"""

import boto3
import pandas as pd
from io import BytesIO
from datetime import datetime
from config.settings import Config
from src.logger import logger
from utils.helpers import format_file_size, validate_s3_path


class S3Handler:
    """Handler for AWS S3 operations"""
    
    def __init__(self):
        self.config = Config
        self.s3_client = boto3.client(
            's3',
            region_name=self.config.AWS_REGION,
            aws_access_key_id=self.config.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=self.config.AWS_SECRET_ACCESS_KEY
        )
        self.bucket = self.config.S3_BUCKET
    
    def test_connection(self):
        """Test S3 connection and list existing files"""
        try:
            logger.info("Testing S3 connection...")
            
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket,
                Prefix=self.config.S3_LEAVES_PREFIX,
                MaxKeys=5
            )
            
            if 'Contents' in response:
                logger.success(f"S3 accessible! Found {len(response['Contents'])} files")
                for obj in response['Contents'][:3]:
                    size = format_file_size(obj['Size'])
                    logger.debug(f"  - {obj['Key']} ({size})")
            else:
                logger.info(f"S3 accessible but no files at {self.config.S3_LEAVES_PREFIX}")
            
            return True
            
        except Exception as e:
            logger.error(f"S3 connection failed: {str(e)}")
            logger.warning("Check AWS credentials in .env file")
            return False
    
    def read_parquet(self, s3_key):
        """Read parquet file from S3"""
        try:
            logger.debug(f"Reading: s3://{self.bucket}/{s3_key}")
            
            obj = self.s3_client.get_object(Bucket=self.bucket, Key=s3_key)
            df = pd.read_parquet(BytesIO(obj['Body'].read()))
            
            logger.success(f"Loaded {len(df)} existing records")
            return df
            
        except self.s3_client.exceptions.NoSuchKey:
            logger.info("No existing file found (will create new)")
            return pd.DataFrame()
            
        except Exception as e:
            logger.error(f"Error reading S3 file: {str(e)}")
            return pd.DataFrame()
    
    def write_parquet(self, df, s3_key):
        """Write parquet file to S3"""
        try:
            # Validate S3 path
            if not validate_s3_path(s3_key):
                raise ValueError(f"Invalid S3 path: {s3_key}")
            
            logger.info(f"Uploading to S3...")
            logger.progress(f"Records: {len(df)}")
            logger.progress(f"Columns: {len(df.columns)}")
            
            # Convert to parquet
            buffer = BytesIO()
            df.to_parquet(buffer, index=False, engine='pyarrow')
            buffer.seek(0)
            
            # Get file size using helper
            size = format_file_size(buffer.getbuffer().nbytes)
            
            # Upload to S3
            self.s3_client.put_object(
                Bucket=self.bucket,
                Key=s3_key,
                Body=buffer.getvalue()
            )
            
            logger.success(f"Upload completed!")
            logger.info(f"Location: s3://{self.bucket}/{s3_key}")
            logger.info(f"Size: {size}")
            
            return True
            
        except Exception as e:
            logger.error(f"Upload failed: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            raise
    
    def get_file_info(self, s3_key):
        """Get metadata for S3 file"""
        try:
            response = self.s3_client.head_object(
                Bucket=self.bucket,
                Key=s3_key
            )
            
            return {
                'size': response['ContentLength'],
                'last_modified': response['LastModified'],
                'exists': True
            }
            
        except self.s3_client.exceptions.NoSuchKey:
            return {'exists': False}
            
        except Exception as e:
            logger.error(f"Error getting file info: {str(e)}")
            return {'exists': False}
    
    def list_files(self, prefix, max_keys=10):
        """List files in S3 with given prefix"""
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket,
                Prefix=prefix,
                MaxKeys=max_keys
            )
            
            files = []
            if 'Contents' in response:
                for obj in response['Contents']:
                    files.append({
                        'key': obj['Key'],
                        'size': obj['Size'],
                        'last_modified': obj['LastModified']
                    })
            
            return files
            
        except Exception as e:
            logger.error(f"Error listing files: {str(e)}")
            return []