import os
import json
import yfinance as yf
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from a local .env file if present
load_dotenv()

# Configuration
STOCKS = {
    "DELL": {"initial": 431.46, "strike": 271.82},
    "AVGO": {"initial": 377.75, "strike": 237.99},
    "ASML": {"initial": 1989.44, "strike": 1253.35}
}

# Google Sheets Config
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']
SHEET_ID = os.environ.get("GOOGLE_SHEET_ID")
SERVICE_ACCOUNT_INFO = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")

def main():
    if not SHEET_ID or not SERVICE_ACCOUNT_INFO:
        print("Error: GOOGLE_SHEET_ID or GOOGLE_SERVICE_ACCOUNT_JSON environment variable not set.")
        return

    # Authenticate with Google
    try:
        credentials = Credentials.from_service_account_info(
            json.loads(SERVICE_ACCOUNT_INFO),
            scopes=SCOPES
        )
        gc = gspread.authorize(credentials)
        sheet = gc.open_by_key(SHEET_ID).sheet1
    except Exception as e:
        print(f"Failed to authenticate with Google Sheets: {e}")
        return

    today = datetime.now().strftime("%Y-%m-%d")
    
    # Process each ticker
    rows_to_append = []
    for ticker, config in STOCKS.items():
        try:
            # Fetch stock data
            stock = yf.Ticker(ticker)
            hist = stock.history(period="1d")
            
            if hist.empty:
                print(f"Warning: No data found for {ticker} today.")
                continue
                
            close_price = float(hist['Close'].iloc[0])
            
            # Calculations
            unrealized_gl = close_price - config['initial']
            dist_to_strike = close_price - config['strike']
            
            # Formatting (Date, Ticker, Close, Initial, Unrealized G/L, Strike, Distance to Strike)
            row = [
                today,
                ticker,
                round(close_price, 2),
                config['initial'],
                round(unrealized_gl, 2),
                config['strike'],
                round(dist_to_strike, 2)
            ]
            rows_to_append.append(row)
            
            print(f"Processed {ticker}: Close=${close_price:.2f}, UGL=${unrealized_gl:.2f}, DistToStrike=${dist_to_strike:.2f}")
            
        except Exception as e:
            print(f"Error processing {ticker}: {e}")

    # Append to sheet
    if rows_to_append:
        try:
            # Check if sheet is empty by attempting to get the first row. 
            # If empty, add headers first.
            try:
                first_row = sheet.row_values(1)
            except:
                first_row = []

            if not first_row:
                headers = ["Date", "Ticker", "Closing Price", "Initial Price", "Unrealized G/L", "Strike Price", "Distance to Strike"]
                sheet.append_row(headers)
            
            # Append all rows at once
            sheet.append_rows(rows_to_append)
            print(f"Successfully appended {len(rows_to_append)} rows to Google Sheet.")
        except Exception as e:
            print(f"Failed to append to Google Sheet: {e}")

if __name__ == "__main__":
    main()
