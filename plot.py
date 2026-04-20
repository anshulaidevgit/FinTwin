import yfinance as yf
import plotly.graph_objects as go

# Download NVDA
df = yf.download("NVDA", period="1y", interval="1d", threads=False)

# Flatten MultiIndex columns
df.columns = [col[0] if col[0] != "" else col[1] for col in df.columns]

# Debug print
print(df.head())

# Reset index
df = df.reset_index()

# Build candlestick
fig = go.Figure(data=[go.Candlestick(
    x=df["Date"],
    open=df["Open"],
    high=df["High"],
    low=df["Low"],
    close=df["Close"]
)])

fig.update_layout(
    title="NVDA Candlestick Chart",
    xaxis_rangeslider_visible=False
)

fig.show(renderer="browser")
