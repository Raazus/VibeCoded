import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime, timedelta
import ta
import warnings
warnings.filterwarnings('ignore')

# Page config
st.set_page_config(
    page_title="Stock Market Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .stMetric {
        background-color: #f0f2f6;
        padding: 10px;
        border-radius: 5px;
        margin: 5px;
    }
    .indicator-card {
        background-color: #ffffff;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin-bottom: 10px;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'watchlist' not in st.session_state:
    st.session_state.watchlist = ['AAPL', 'GOOGL', 'MSFT', 'TSLA']

# Technical Indicator Descriptions
INDICATOR_INFO = {
    'SMA': {
        'name': 'Simple Moving Average',
        'description': 'Average price over a specific period',
        'bullish': 'Price crosses above SMA - potential buy signal',
        'bearish': 'Price crosses below SMA - potential sell signal',
        'best_use': 'Trend identification and support/resistance levels'
    },
    'EMA': {
        'name': 'Exponential Moving Average',
        'description': 'Weighted average giving more importance to recent prices',
        'bullish': 'Price above EMA and EMA trending up',
        'bearish': 'Price below EMA and EMA trending down',
        'best_use': 'More responsive to recent price changes than SMA'
    },
    'RSI': {
        'name': 'Relative Strength Index',
        'description': 'Momentum oscillator (0-100) measuring overbought/oversold',
        'bullish': 'RSI < 30 (oversold) - potential buy signal',
        'bearish': 'RSI > 70 (overbought) - potential sell signal',
        'best_use': 'Identifying reversal points and momentum'
    },
    'MACD': {
        'name': 'Moving Average Convergence Divergence',
        'description': 'Trend-following momentum indicator',
        'bullish': 'MACD crosses above signal line',
        'bearish': 'MACD crosses below signal line',
        'best_use': 'Trend changes and momentum shifts'
    },
    'Bollinger Bands': {
        'name': 'Bollinger Bands',
        'description': 'Volatility bands around a moving average',
        'bullish': 'Price touches lower band (oversold)',
        'bearish': 'Price touches upper band (overbought)',
        'best_use': 'Volatility analysis and mean reversion trading'
    },
    'Volume': {
        'name': 'Volume Analysis',
        'description': 'Number of shares traded',
        'bullish': 'Increasing volume on price rise',
        'bearish': 'Increasing volume on price decline',
        'best_use': 'Confirming price movements and breakouts'
    }
}

def get_stock_data(symbol, period='1y'):
    """Fetch stock data from Yahoo Finance"""
    try:
        stock = yf.Ticker(symbol)
        data = stock.history(period=period)
        info = stock.info
        return data, info
    except:
        return None, None

def calculate_indicators(df):
    """Calculate technical indicators"""
    # Moving Averages
    df['SMA_20'] = ta.trend.sma_indicator(df['Close'], window=20)
    df['SMA_50'] = ta.trend.sma_indicator(df['Close'], window=50)
    df['EMA_12'] = ta.trend.ema_indicator(df['Close'], window=12)
    df['EMA_26'] = ta.trend.ema_indicator(df['Close'], window=26)
    
    # RSI
    df['RSI'] = ta.momentum.rsi(df['Close'], window=14)
    
    # MACD
    macd = ta.trend.MACD(df['Close'])
    df['MACD'] = macd.macd()
    df['MACD_signal'] = macd.macd_signal()
    df['MACD_diff'] = macd.macd_diff()
    
    # Bollinger Bands
    bollinger = ta.volatility.BollingerBands(df['Close'])
    df['BB_upper'] = bollinger.bollinger_hband()
    df['BB_middle'] = bollinger.bollinger_mavg()
    df['BB_lower'] = bollinger.bollinger_lband()
    
    return df

def get_popular_stocks():
    """Get popular stocks based on volume (simplified version)"""
    popular_tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'TSLA', 'META', 'BRK-B', 'JPM', 'V']
    stocks_data = []
    
    for ticker in popular_tickers:
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period='1d')
            info = stock.info
            
            if not hist.empty:
                current_price = hist['Close'].iloc[-1]
                volume = hist['Volume'].iloc[-1]
                
                # Calculate 1-day change
                hist_5d = stock.history(period='5d')
                if len(hist_5d) >= 2:
                    prev_close = hist_5d['Close'].iloc[-2]
                    change_pct = ((current_price - prev_close) / prev_close) * 100
                else:
                    change_pct = 0
                
                stocks_data.append({
                    'Symbol': ticker,
                    'Price': current_price,
                    'Change %': change_pct,
                    'Volume': volume,
                    'Market Cap': info.get('marketCap', 0)
                })
        except:
            continue
    
    df = pd.DataFrame(stocks_data)
    if not df.empty:
        df = df.sort_values('Volume', ascending=False)
    return df

def create_candlestick_chart(df, symbol, indicators):
    """Create interactive candlestick chart with indicators"""
    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        row_heights=[0.5, 0.25, 0.25],
        subplot_titles=(f'{symbol} Price Chart', 'RSI', 'Volume')
    )
    
    # Candlestick chart
    fig.add_trace(
        go.Candlestick(
            x=df.index,
            open=df['Open'],
            high=df['High'],
            low=df['Low'],
            close=df['Close'],
            name='Price'
        ),
        row=1, col=1
    )
    
    # Add selected indicators
    colors = ['blue', 'red', 'green', 'purple', 'orange']
    
    if 'SMA' in indicators:
        fig.add_trace(
            go.Scatter(x=df.index, y=df['SMA_20'], name='SMA 20', line=dict(color='blue', width=1)),
            row=1, col=1
        )
        fig.add_trace(
            go.Scatter(x=df.index, y=df['SMA_50'], name='SMA 50', line=dict(color='red', width=1)),
            row=1, col=1
        )
    
    if 'EMA' in indicators:
        fig.add_trace(
            go.Scatter(x=df.index, y=df['EMA_12'], name='EMA 12', line=dict(color='green', width=1)),
            row=1, col=1
        )
        fig.add_trace(
            go.Scatter(x=df.index, y=df['EMA_26'], name='EMA 26', line=dict(color='purple', width=1)),
            row=1, col=1
        )
    
    if 'Bollinger Bands' in indicators:
        fig.add_trace(
            go.Scatter(x=df.index, y=df['BB_upper'], name='BB Upper', line=dict(color='gray', width=1)),
            row=1, col=1
        )
        fig.add_trace(
            go.Scatter(x=df.index, y=df['BB_middle'], name='BB Middle', line=dict(color='orange', width=1)),
            row=1, col=1
        )
        fig.add_trace(
            go.Scatter(x=df.index, y=df['BB_lower'], name='BB Lower', line=dict(color='gray', width=1)),
            row=1, col=1
        )
    
    # RSI
    if 'RSI' in indicators:
        fig.add_trace(
            go.Scatter(x=df.index, y=df['RSI'], name='RSI', line=dict(color='purple')),
            row=2, col=1
        )
        fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)
    
    # Volume
    colors_volume = ['red' if df['Close'].iloc[i] < df['Open'].iloc[i] else 'green' 
                     for i in range(len(df))]
    fig.add_trace(
        go.Bar(x=df.index, y=df['Volume'], name='Volume', marker_color=colors_volume),
        row=3, col=1
    )
    
    # Update layout
    fig.update_layout(
        height=800,
        showlegend=True,
        xaxis_rangeslider_visible=False,
        hovermode='x unified'
    )
    
    fig.update_xaxes(title_text="Date", row=3, col=1)
    fig.update_yaxes(title_text="Price", row=1, col=1)
    fig.update_yaxes(title_text="RSI", row=2, col=1)
    fig.update_yaxes(title_text="Volume", row=3, col=1)
    
    return fig

def get_signal_interpretation(df):
    """Get trading signal interpretation based on indicators"""
    signals = []
    latest = df.iloc[-1]
    prev = df.iloc[-2]
    
    # RSI Signal
    if 'RSI' in latest:
        rsi_val = latest['RSI']
        if rsi_val < 30:
            signals.append(("🟢 RSI Oversold", f"RSI at {rsi_val:.2f} - Potential buy signal"))
        elif rsi_val > 70:
            signals.append(("🔴 RSI Overbought", f"RSI at {rsi_val:.2f} - Potential sell signal"))
        else:
            signals.append(("🟡 RSI Neutral", f"RSI at {rsi_val:.2f} - No clear signal"))
    
    # Moving Average Signal
    if 'SMA_20' in latest and 'SMA_50' in latest:
        if latest['SMA_20'] > latest['SMA_50'] and prev['SMA_20'] <= prev['SMA_50']:
            signals.append(("🟢 Golden Cross", "SMA 20 crossed above SMA 50 - Bullish signal"))
        elif latest['SMA_20'] < latest['SMA_50'] and prev['SMA_20'] >= prev['SMA_50']:
            signals.append(("🔴 Death Cross", "SMA 20 crossed below SMA 50 - Bearish signal"))
    
    # Price vs MA
    if 'SMA_20' in latest:
        if latest['Close'] > latest['SMA_20']:
            signals.append(("🟢 Price Above SMA", "Trading above 20-day average - Bullish"))
        else:
            signals.append(("🔴 Price Below SMA", "Trading below 20-day average - Bearish"))
    
    # Bollinger Bands
    if 'BB_upper' in latest and 'BB_lower' in latest:
        if latest['Close'] > latest['BB_upper']:
            signals.append(("🔴 Above Upper BB", "Price above upper band - Overbought"))
        elif latest['Close'] < latest['BB_lower']:
            signals.append(("🟢 Below Lower BB", "Price below lower band - Oversold"))
    
    # Volume
    avg_volume = df['Volume'].rolling(window=20).mean().iloc[-1]
    if latest['Volume'] > avg_volume * 1.5:
        signals.append(("📊 High Volume", "Volume 50% above average - Strong interest"))
    
    return signals

# Main App
st.title("📈 Stock Market Dashboard & Analyzer")

# Sidebar
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # Watchlist Management
    st.subheader("📋 Watchlist")
    new_symbol = st.text_input("Add to Watchlist", placeholder="Enter symbol (e.g., AAPL)")
    if st.button("Add Symbol"):
        if new_symbol and new_symbol.upper() not in st.session_state.watchlist:
            st.session_state.watchlist.append(new_symbol.upper())
            st.success(f"Added {new_symbol.upper()} to watchlist")
    
    # Display watchlist with remove option
    if st.session_state.watchlist:
        st.write("Current Watchlist:")
        for symbol in st.session_state.watchlist:
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(f"• {symbol}")
            with col2:
                if st.button("❌", key=f"remove_{symbol}"):
                    st.session_state.watchlist.remove(symbol)
                    st.rerun()
    
    # Analysis Settings
    st.subheader("📊 Analysis Settings")
    selected_symbol = st.selectbox("Select Symbol", st.session_state.watchlist)
    time_period = st.selectbox("Time Period", ['1mo', '3mo', '6mo', '1y', '2y', '5y'])
    
    # Technical Indicators
    st.subheader("📈 Technical Indicators")
    indicators = st.multiselect(
        "Select Indicators",
        ['SMA', 'EMA', 'RSI', 'MACD', 'Bollinger Bands'],
        default=['SMA', 'RSI']
    )

# Main Content Area
tab1, tab2, tab3, tab4 = st.tabs(["📊 Chart Analysis", "🔥 Popular Stocks", "📚 Indicator Guide", "💼 Watchlist Overview"])

with tab1:
    if selected_symbol:
        # Fetch and process data
        data, info = get_stock_data(selected_symbol, time_period)
        
        if data is not None and not data.empty:
            # Calculate indicators
            data = calculate_indicators(data)
            
            # Display company info
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Current Price", f"${data['Close'].iloc[-1]:.2f}")
            with col2:
                change = data['Close'].iloc[-1] - data['Close'].iloc[-2]
                change_pct = (change / data['Close'].iloc[-2]) * 100
                st.metric("Daily Change", f"${change:.2f}", f"{change_pct:.2f}%")
            with col3:
                st.metric("Volume", f"{data['Volume'].iloc[-1]:,.0f}")
            with col4:
                if 'marketCap' in info:
                    st.metric("Market Cap", f"${info['marketCap']/1e9:.2f}B")
            
            # Chart
            st.subheader(f"{selected_symbol} - {info.get('longName', selected_symbol)}")
            fig = create_candlestick_chart(data, selected_symbol, indicators)
            st.plotly_chart(fig, use_container_width=True)
            
            # Trading Signals
            st.subheader("🎯 Trading Signals & Analysis")
            signals = get_signal_interpretation(data)
            
            col1, col2 = st.columns(2)
            with col1:
                st.write("**Current Signals:**")
                for signal, description in signals[:3]:
                    st.write(f"{signal}: {description}")
            
            with col2:
                st.write("**Additional Signals:**")
                for signal, description in signals[3:]:
                    st.write(f"{signal}: {description}")
            
            # Key Statistics
            st.subheader("📊 Key Statistics")
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.write("**52 Week High:**", f"${data['High'].rolling(window=252).max().iloc[-1]:.2f}")
                st.write("**52 Week Low:**", f"${data['Low'].rolling(window=252).min().iloc[-1]:.2f}")
            
            with col2:
                st.write("**Avg Volume (20d):**", f"{data['Volume'].rolling(window=20).mean().iloc[-1]:,.0f}")
                st.write("**Current RSI:**", f"{data['RSI'].iloc[-1]:.2f}" if 'RSI' in data else "N/A")
            
            with col3:
                st.write("**SMA 20:**", f"${data['SMA_20'].iloc[-1]:.2f}" if 'SMA_20' in data else "N/A")
                st.write("**SMA 50:**", f"${data['SMA_50'].iloc[-1]:.2f}" if 'SMA_50' in data else "N/A")
            
            with col4:
                volatility = data['Close'].pct_change().std() * np.sqrt(252) * 100
                st.write("**Volatility:**", f"{volatility:.2f}%")
                st.write("**Beta:**", f"{info.get('beta', 'N/A')}")
        else:
            st.error(f"Unable to fetch data for {selected_symbol}")

with tab2:
    st.subheader("🔥 Most Popular Stocks by Volume")
    
    popular_df = get_popular_stocks()
    if not popular_df.empty:
        # Format the dataframe
        formatted_df = popular_df.copy()
        formatted_df['Price'] = formatted_df['Price'].apply(lambda x: f"${x:.2f}")
        formatted_df['Change %'] = formatted_df['Change %'].apply(lambda x: f"{x:+.2f}%")
        formatted_df['Volume'] = formatted_df['Volume'].apply(lambda x: f"{x:,.0f}")
        formatted_df['Market Cap'] = formatted_df['Market Cap'].apply(lambda x: f"${x/1e9:.2f}B" if x > 0 else "N/A")
        
        # Display with conditional formatting
        st.dataframe(
            formatted_df,
            use_container_width=True,
            hide_index=True
        )
        
        st.info("💡 These are the most actively traded stocks. High volume often indicates significant market interest or news events.")
    else:
        st.warning("Unable to fetch popular stocks data")

with tab3:
    st.subheader("📚 Technical Indicators Guide")
    
    for indicator, info in INDICATOR_INFO.items():
        with st.expander(f"📈 {info['name']} ({indicator})"):
            st.write(f"**Description:** {info['description']}")
            st.write(f"**🟢 Bullish Signal:** {info['bullish']}")
            st.write(f"**🔴 Bearish Signal:** {info['bearish']}")
            st.write(f"**📌 Best Application:** {info['best_use']}")
            
            # Add specific guidance
            if indicator == 'RSI':
                st.info("💡 RSI values: < 30 = Oversold (potential buy), > 70 = Overbought (potential sell), 40-60 = Neutral zone")
            elif indicator == 'SMA':
                st.info("💡 Common periods: 20-day (short-term), 50-day (medium-term), 200-day (long-term). Golden Cross = 50-day crosses above 200-day (bullish)")
            elif indicator == 'MACD':
                st.info("💡 MACD histogram: Positive = bullish momentum, Negative = bearish momentum, Divergence with price = potential reversal")
            elif indicator == 'Bollinger Bands':
                st.info("💡 Band squeeze (narrow bands) = low volatility, potential breakout coming. Wide bands = high volatility")

with tab4:
    st.subheader("💼 Watchlist Overview")
    
    if st.session_state.watchlist:
        watchlist_data = []
        
        for symbol in st.session_state.watchlist:
            try:
                stock = yf.Ticker(symbol)
                hist = stock.history(period='5d')
                
                if not hist.empty:
                    current_price = hist['Close'].iloc[-1]
                    prev_close = hist['Close'].iloc[-2] if len(hist) >= 2 else current_price
                    change = current_price - prev_close
                    change_pct = (change / prev_close) * 100
                    
                    # Calculate RSI
                    hist_month = stock.history(period='1mo')
                    if len(hist_month) >= 14:
                        hist_month = calculate_indicators(hist_month)
                        rsi = hist_month['RSI'].iloc[-1] if 'RSI' in hist_month else None
                    else:
                        rsi = None
                    
                    watchlist_data.append({
                        'Symbol': symbol,
                        'Price': f"${current_price:.2f}",
                        'Change': f"${change:+.2f}",
                        'Change %': f"{change_pct:+.2f}%",
                        'Volume': f"{hist['Volume'].iloc[-1]:,.0f}",
                        'RSI': f"{rsi:.2f}" if rsi else "N/A",
                        'Signal': "🟢 Buy" if rsi and rsi < 30 else "🔴 Sell" if rsi and rsi > 70 else "🟡 Hold"
                    })
            except:
                continue
        
        if watchlist_data:
            df_watchlist = pd.DataFrame(watchlist_data)
            st.dataframe(df_watchlist, use_container_width=True, hide_index=True)
            
            # Summary metrics
            col1, col2, col3 = st.columns(3)
            with col1:
                gainers = sum(1 for item in watchlist_data if '+' in item['Change %'])
                st.metric("Gainers", gainers, f"{gainers/len(watchlist_data)*100:.0f}%")
            with col2:
                losers = len(watchlist_data) - gainers
                st.metric("Losers", losers, f"{losers/len(watchlist_data)*100:.0f}%")
            with col3:
                st.metric("Total Symbols", len(watchlist_data))
        else:
            st.warning("Unable to fetch watchlist data")
    else:
        st.info("Add symbols to your watchlist to see an overview")

# Footer
st.markdown("---")
st.caption("⚠️ Disclaimer: This dashboard is for educational purposes only. Always do your own research before making investment decisions.")
st.caption("Data provided by Yahoo Finance. Prices may be delayed.")
