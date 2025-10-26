# 🚀 Zoho KSA Leaves & Holidays Sync

Automated synchronization of KSA employee leaves and holidays data from Zoho People to AWS S3.

## 📋 Overview

This project automatically fetches leave and holiday data for KSA (Saudi Arabia) employees from Zoho People API and stores it in AWS S3 as Parquet files. The sync runs twice daily (10 AM & 7 PM) to ensure data is up-to-date.

## 🏗️ Project Structure

```
zoho-ksa-sync/
├── config/
│   ├── __init__.py
│   └── settings.py          # Configuration & Environment Variables
├── src/
│   ├── __init__.py
│   ├── zoho_client.py       # Zoho API Handler
│   ├── s3_handler.py        # AWS S3 Operations
│   ├── data_processor.py    # Data Processing & Deduplication
│   └── logger.py            # Custom Logging
├── utils/
│   ├── __init__.py
│   └── helpers.py           # Helper Functions
├── logs/                    # Application logs (auto-created)
├── .env                     # Credentials (SECRET - DO NOT COMMIT)
├── .gitignore              # Git ignore file
├── main.py                 # Main Entry Point
├── requirements.txt        # Dependencies
└── README.md              # This file
```

## 🔧 Setup Instructions

### 1. Clone/Download Project

```bash
cd zoho-ksa-sync
```

### 2. Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```bash
# AWS Configuration
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your_access_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here

# S3 Configuration
S3_BUCKET=sothebysdatawarehouse
S3_LEAVES_PREFIX=Zoho/leaves
S3_HOLIDAYS_PREFIX=Zoho/holidays

# Athena Configuration
ATHENA_DB=zoho
ATHENA_RESULTS=s3://sothebysdatawarehouse/athena-query-results/

# Zoho OAuth Configuration
ZOHO_REFRESH_TOKEN=your_refresh_token_here
ZOHO_CLIENT_ID=your_client_id_here
ZOHO_CLIENT_SECRET=your_client_secret_here
```

**⚠️ IMPORTANT:** Never commit the `.env` file to Git!

## 🚀 Usage

### Normal Sync (Daily Run)

```bash
python main.py
```

### Test Mode (No S3 Upload)

```bash
python main.py --test
```

### Backfill Entire Year

```bash
python main.py --backfill
```

## 📊 What Gets Synced?

### Leaves Data
- Employee ID (KSA employees only)
- Leave Type (Annual, Sick, etc.)
- From Date
- To Date
- Status
- All other available fields

**S3 Path:** `Zoho/leaves/YYYY/MM/leaves_YYYY_MM_DD.parquet`

### Holidays Data
- Holiday Date
- Holiday Name
- Country (KSA only)
- All other available fields

**S3 Path:** `Zoho/holidays/YYYY/holidays_YYYY_MM.parquet`

## 🔄 Scheduling (Automated Runs)

### Linux/Mac (Crontab)

```bash
# Edit crontab
crontab -e

# Add these lines (update paths):
0 10 * * * cd /path/to/zoho-ksa-sync && /path/to/venv/bin/python main.py >> logs/cron.log 2>&1
0 19 * * * cd /path/to/zoho-ksa-sync && /path/to/venv/bin/python main.py >> logs/cron.log 2>&1
```

### Windows (Task Scheduler)

1. Open Task Scheduler
2. Create Basic Task
3. Trigger: Daily at 10:00 AM
4. Action: Start a program
   - Program: `C:\path\to\venv\Scripts\python.exe`
   - Arguments: `C:\path\to\zoho-ksa-sync\main.py`
5. Repeat for 7:00 PM

## 🔍 Verification

### Check Logs

```bash
# View today's log
cat logs/sync_20251025.log

# Watch live
tail -f logs/sync_20251025.log
```

### Check S3

1. Go to: https://s3.console.aws.amazon.com/
2. Open bucket: `sothebysdatawarehouse`
3. Navigate to: `Zoho/leaves/` or `Zoho/holidays/`
4. Verify files exist with today's date

### Verify Data

```python
import pandas as pd

# Read parquet file
df = pd.read_parquet('s3://sothebysdatawarehouse/Zoho/leaves/2025/10/leaves_2025_10_25.parquet')

print(f"Total records: {len(df)}")
print(df.head())
```

## 🐛 Troubleshooting

### Zoho Token Issues

**Error:** `Token generation failed: Rate limited`

**Solution:** Wait 15 minutes and try again

**Error:** `Invalid refresh token`

**Solution:** Generate new token from Zoho API Console

### S3 Connection Issues

**Error:** `Access Denied`

**Solution:** Check AWS credentials in `.env` file

**Error:** `Bucket not found`

**Solution:** Verify bucket name is correct

### No Data Fetched

**Solution:** 
1. Check Zoho credentials
2. Verify KSA employees exist in Zoho
3. Check API permissions

## 📞 Support

For issues:
1. Check logs in `logs/` folder
2. Run in test mode: `python main.py --test`
3. Contact your team lead

## 📝 Notes

- Files are **appended**, not overwritten
- Duplicates are automatically removed
- Data is segregated by year/month
- All timestamps are in local timezone
- Logs are created daily in `logs/` folder

## 🔐 Security

- Never commit `.env` file
- Keep AWS credentials secure
- Rotate Zoho tokens regularly
- Use IAM roles when possible

## 📈 Future Enhancements

- [ ] Add email notifications on failures
- [ ] Add data validation rules
- [ ] Create dashboard for monitoring
- [ ] Add retry mechanism for failed syncs
- [ ] Implement incremental sync (only changed records)

---

**Last Updated:** October 25, 2025  
**Version:** 1.0.0  
**Author:** Your Team