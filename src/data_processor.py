import pandas as pd
from datetime import datetime
from src.logger import logger


class DataProcessor:
    """Process and transform data"""
    
    @staticmethod
    def add_metadata(df, sync_type='manual'):
        """Add processing metadata to dataframe"""
        if df.empty:
            return df
        
        df['processed_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        df['sync_run_time'] = datetime.now().strftime('%H:%M')
        df['sync_type'] = sync_type  # 'morning', 'evening', 'manual'
        
        return df
    
    @staticmethod
    def deduplicate(df, subset_cols=None):
        """Remove duplicate records"""
        if df.empty:
            return df, 0
        
        original_count = len(df)
        
        if subset_cols:
            # Use specific columns for deduplication
            df = df.drop_duplicates(subset=subset_cols, keep='last')
        else:
            # Auto-detect key columns
            id_cols = [col for col in df.columns 
                      if any(keyword in col.lower() 
                            for keyword in ['id', 'employee', 'date', 'from', 'to'])]
            
            if id_cols:
                df = df.drop_duplicates(subset=id_cols[:3], keep='last')
            else:
                df = df.drop_duplicates(keep='last')
        
        duplicates_removed = original_count - len(df)
        
        return df, duplicates_removed
    
    @staticmethod
    def merge_with_existing(df_new, df_existing):
        """Merge new data with existing data"""
        if df_existing.empty:
            logger.info("No existing data, using new data only")
            return df_new
        
        if df_new.empty:
            logger.warning("No new data to merge")
            return df_existing
        
        logger.info(f"Merging data:")
        logger.info(f"  Existing: {len(df_existing)} records")
        logger.info(f"  New: {len(df_new)} records")
        
        # Combine dataframes
        df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        
        logger.info(f"  Combined: {len(df_combined)} records (before dedup)")
        
        return df_combined
    
    @staticmethod
    def validate_dataframe(df, required_cols=None):
        """Validate dataframe structure"""
        if df.empty:
            logger.warning("DataFrame is empty")
            return False
        
        logger.info(f"Validating dataframe:")
        logger.info(f"  Rows: {len(df)}")
        logger.info(f"  Columns: {len(df.columns)}")
        
        if required_cols:
            missing_cols = set(required_cols) - set(df.columns)
            if missing_cols:
                logger.error(f"Missing required columns: {missing_cols}")
                return False
        
        # Check for null values
        null_counts = df.isnull().sum()
        if null_counts.any():
            logger.warning("Null values found:")
            for col, count in null_counts[null_counts > 0].items():
                logger.warning(f"  {col}: {count} nulls")
        
        return True
    
    @staticmethod
    def get_data_summary(df, name='Data'):
        """Get summary statistics of dataframe"""
        if df.empty:
            logger.info(f"{name}: No data")
            return
        
        logger.progress(f"{name} Summary:")
        logger.progress(f"  Total Records: {len(df)}")
        logger.progress(f"  Columns: {len(df.columns)}")
        logger.progress(f"  Memory Usage: {df.memory_usage(deep=True).sum() / 1024:.2f} KB")
        
        # Show column list
        logger.debug(f"  Columns: {', '.join(df.columns[:10])}")
        if len(df.columns) > 10:
            logger.debug(f"  ... and {len(df.columns) - 10} more")
    
    @staticmethod
    def segregate_by_date(df, date_column='From'):
        """Segregate data by year and month"""
        if df.empty:
            return {}
        
        try:
            # Convert to datetime
            df[date_column] = pd.to_datetime(df[date_column], errors='coerce')
            
            # Group by year and month
            df['year'] = df[date_column].dt.year
            df['month'] = df[date_column].dt.month
            
            grouped = df.groupby(['year', 'month'])
            
            result = {}
            for (year, month), group in grouped:
                key = f"{int(year)}-{int(month):02d}"
                result[key] = group.drop(['year', 'month'], axis=1)
                logger.debug(f"  {key}: {len(group)} records")
            
            return result
            
        except Exception as e:
            logger.error(f"Error segregating by date: {str(e)}")
            return {'unknown': df}