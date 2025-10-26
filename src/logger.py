"""
Custom logging module for Zoho KSA Sync
Provides colorful console output and file logging
"""

import logging
import sys
from datetime import datetime
from pathlib import Path


class ColoredFormatter(logging.Formatter):
    """Custom formatter with colors for console output"""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
        'RESET': '\033[0m'      # Reset
    }
    
    def format(self, record):
        log_color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        record.levelname = f"{log_color}{record.levelname}{self.COLORS['RESET']}"
        return super().format(record)


class SyncLogger:
    """Main logger class for sync operations"""
    
    def __init__(self, name='zoho_sync', log_dir='logs'):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        # Create logs directory
        Path(log_dir).mkdir(exist_ok=True)
        
        # Console handler with UTF-8 encoding
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        
        # Force UTF-8 encoding for Windows
        if sys.platform == 'win32':
            import io
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        
        console_formatter = ColoredFormatter(
            '%(levelname)s - %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        
        # File handler with UTF-8
        log_file = f"{log_dir}/sync_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(file_formatter)
        
        # Add handlers
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)
    
    def header(self, message):
        """Print header with separator"""
        separator = "=" * 70
        self.logger.info(f"\n{separator}")
        self.logger.info(f"[START] {message}")
        self.logger.info(separator)
    
    def section(self, message):
        """Print section header"""
        self.logger.info(f"\n{'='*70}")
        self.logger.info(f"[SECTION] {message}")
        self.logger.info("="*70)
    
    def success(self, message):
        """Log success message"""
        self.logger.info(f"[SUCCESS] {message}")
    
    def error(self, message):
        """Log error message"""
        self.logger.error(f"[ERROR] {message}")
    
    def warning(self, message):
        """Log warning message"""
        self.logger.warning(f"[WARNING] {message}")
    
    def info(self, message):
        """Log info message"""
        self.logger.info(f"[INFO] {message}")
    
    def debug(self, message):
        """Log debug message"""
        self.logger.debug(f"[DEBUG] {message}")
    
    def progress(self, message):
        """Log progress message"""
        self.logger.info(f"[PROGRESS] {message}")


# Global logger instance
logger = SyncLogger()