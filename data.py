import yfinance as yf
import os

# Set file path (same directory as your script)
output_file = "nvda_data.csv"

# Download data
df = yf.download("NVDA", period="6mo", interval="1d")

# Save to CSV
df.to_csv(output_file, index=True)

print(f"Data downloaded and saved to: {os.path.abspath(output_file)}")