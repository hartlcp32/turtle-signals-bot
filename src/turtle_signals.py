#!/usr/bin/env python3
"""
Turtle Trading Signal Generator for TQQQ and UCO
Sends buy/sell signals via Telegram
"""

import yfinance as yf
import pandas as pd
import numpy as np
import json
import os
from datetime import datetime, timedelta
import logging
from typing import Dict, Optional, Tuple

class TurtleSignalGenerator:
    def __init__(self, config_file='config/config.json'):
        """Initialize the signal generator"""
        self.config = self.load_config(config_file)
        self.positions = self.load_positions()
        self.setup_logging()

    def load_config(self, config_file: str) -> dict:
        """Load configuration from JSON file"""
        if os.path.exists(config_file):
            with open(config_file, 'r') as f:
                return json.load(f)
        else:
            # Default configuration
            return {
                'tickers': ['TQQQ', 'UCO'],
                'entry_days': 20,
                'exit_days': 10,
                'position_size_pct': 0.95,
                'initial_capital': 100000,
                'data_lookback_days': 60
            }

    def load_positions(self) -> dict:
        """Load current positions from file"""
        positions_file = 'config/positions.json'
        if os.path.exists(positions_file):
            with open(positions_file, 'r') as f:
                return json.load(f)
        else:
            return {
                'TQQQ': {
                    'position': False,
                    'shares': 0,
                    'entry_price': 0,
                    'entry_date': None
                },
                'UCO': {
                    'position': False,
                    'shares': 0,
                    'entry_price': 0,
                    'entry_date': None
                },
                'cash': self.config.get('initial_capital', 100000)
            }

    def save_positions(self):
        """Save current positions to file"""
        with open('config/positions.json', 'w') as f:
            json.dump(self.positions, f, indent=2, default=str)

    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('logs/turtle_signals.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

    def fetch_data(self, ticker: str) -> pd.DataFrame:
        """Fetch historical data for a ticker"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=self.config['data_lookback_days'])

        try:
            data = yf.download(
                ticker,
                start=start_date,
                end=end_date,
                progress=False
            )
            return data
        except Exception as e:
            self.logger.error(f"Error fetching data for {ticker}: {e}")
            return None

    def calculate_signals(self, data: pd.DataFrame) -> Dict[str, float]:
        """Calculate Turtle Trading signals"""
        if data is None or len(data) < self.config['entry_days']:
            return None

        # Calculate indicators
        entry_days = self.config['entry_days']
        exit_days = self.config['exit_days']

        data['High_Entry'] = data['High'].rolling(window=entry_days).max()
        data['Low_Entry'] = data['Low'].rolling(window=entry_days).min()
        data['High_Exit'] = data['High'].rolling(window=exit_days).max()
        data['Low_Exit'] = data['Low'].rolling(window=exit_days).min()

        # Get current and previous values
        current_close = float(data['Close'].iloc[-1])
        prev_high_entry = float(data['High_Entry'].iloc[-2]) if len(data) > 1 and pd.notna(data['High_Entry'].iloc[-2]) else None
        prev_low_entry = float(data['Low_Entry'].iloc[-2]) if len(data) > 1 and pd.notna(data['Low_Entry'].iloc[-2]) else None
        prev_high_exit = float(data['High_Exit'].iloc[-2]) if len(data) > 1 and pd.notna(data['High_Exit'].iloc[-2]) else None
        prev_low_exit = float(data['Low_Exit'].iloc[-2]) if len(data) > 1 and pd.notna(data['Low_Exit'].iloc[-2]) else None

        return {
            'current_close': current_close,
            'high_entry': prev_high_entry,
            'low_entry': prev_low_entry,
            'high_exit': prev_high_exit,
            'low_exit': prev_low_exit
        }

    def check_entry_signal(self, ticker: str, signals: Dict[str, float]) -> Optional[str]:
        """Check for entry signals"""
        if signals is None:
            return None

        current_close = signals['current_close']
        high_entry = signals['high_entry']
        low_entry = signals['low_entry']

        # Check if we already have a position
        if self.positions[ticker]['position']:
            return None

        # Check for long entry signal
        if high_entry is not None and current_close > high_entry:
            return 'BUY'

        return None

    def check_exit_signal(self, ticker: str, signals: Dict[str, float]) -> Optional[str]:
        """Check for exit signals"""
        if signals is None:
            return None

        # Check if we have a position to exit
        if not self.positions[ticker]['position']:
            return None

        current_close = signals['current_close']
        low_exit = signals['low_exit']

        # Check for exit signal
        if low_exit is not None and current_close < low_exit:
            return 'SELL'

        return None

    def calculate_position_size(self, ticker: str, price: float) -> int:
        """Calculate position size based on available capital"""
        available_cash = self.positions['cash']
        position_value = available_cash * self.config['position_size_pct']
        shares = int(position_value / price)
        return shares

    def generate_signal(self, ticker: str) -> Optional[Dict]:
        """Generate trading signal for a ticker"""
        self.logger.info(f"Checking signals for {ticker}")

        # Fetch data
        data = self.fetch_data(ticker)
        if data is None:
            return None

        # Calculate signals
        signals = self.calculate_signals(data)
        if signals is None:
            return None

        # Check for exit signal first
        exit_signal = self.check_exit_signal(ticker, signals)
        if exit_signal:
            return self.create_exit_signal(ticker, signals)

        # Check for entry signal
        entry_signal = self.check_entry_signal(ticker, signals)
        if entry_signal:
            return self.create_entry_signal(ticker, signals)

        # No signal, return status
        return self.create_status_update(ticker, signals)

    def create_entry_signal(self, ticker: str, signals: Dict[str, float]) -> Dict:
        """Create entry signal message"""
        current_price = signals['current_close']
        shares = self.calculate_position_size(ticker, current_price)

        if shares == 0:
            return None

        position_value = shares * current_price

        # Update positions
        self.positions[ticker] = {
            'position': True,
            'shares': shares,
            'entry_price': current_price,
            'entry_date': datetime.now().isoformat()
        }
        self.positions['cash'] -= position_value
        self.save_positions()

        return {
            'ticker': ticker,
            'action': 'BUY',
            'shares': shares,
            'price': current_price,
            'value': position_value,
            'signal_strength': 'STRONG',
            'message': f"🚀 BUY SIGNAL: {ticker}\n"
                      f"Price: ${current_price:.2f}\n"
                      f"Shares: {shares}\n"
                      f"Value: ${position_value:,.2f}\n"
                      f"Signal: 20-day breakout",
            'timestamp': datetime.now().isoformat()
        }

    def create_exit_signal(self, ticker: str, signals: Dict[str, float]) -> Dict:
        """Create exit signal message"""
        current_price = signals['current_close']
        position = self.positions[ticker]
        shares = position['shares']
        entry_price = position['entry_price']

        exit_value = shares * current_price
        profit_loss = (current_price - entry_price) * shares
        profit_loss_pct = ((current_price - entry_price) / entry_price) * 100

        # Update positions
        self.positions[ticker] = {
            'position': False,
            'shares': 0,
            'entry_price': 0,
            'entry_date': None
        }
        self.positions['cash'] += exit_value
        self.save_positions()

        return {
            'ticker': ticker,
            'action': 'SELL',
            'shares': shares,
            'price': current_price,
            'value': exit_value,
            'profit_loss': profit_loss,
            'profit_loss_pct': profit_loss_pct,
            'signal_strength': 'STRONG',
            'message': f"🔔 SELL SIGNAL: {ticker}\n"
                      f"Price: ${current_price:.2f}\n"
                      f"Shares: {shares}\n"
                      f"P/L: ${profit_loss:,.2f} ({profit_loss_pct:+.1f}%)\n"
                      f"Signal: 10-day exit",
            'timestamp': datetime.now().isoformat()
        }

    def create_status_update(self, ticker: str, signals: Dict[str, float]) -> Dict:
        """Create status update message"""
        current_price = signals['current_close']
        high_entry = signals['high_entry']
        low_exit = signals['low_exit']

        position = self.positions[ticker]

        if position['position']:
            # Calculate current P/L
            shares = position['shares']
            entry_price = position['entry_price']
            current_value = shares * current_price
            profit_loss = (current_price - entry_price) * shares
            profit_loss_pct = ((current_price - entry_price) / entry_price) * 100

            status = f"Position: {shares} shares @ ${entry_price:.2f}\n" \
                    f"Current P/L: ${profit_loss:,.2f} ({profit_loss_pct:+.1f}%)"
        else:
            # Calculate distance to signals
            distance_to_buy = ((high_entry - current_price) / current_price) * 100
            status = f"No position\n" \
                    f"Distance to buy signal: {distance_to_buy:+.1f}%"

        return {
            'ticker': ticker,
            'action': 'STATUS',
            'price': current_price,
            'high_entry': high_entry,
            'low_exit': low_exit,
            'message': f"📊 {ticker} Status\n"
                      f"Price: ${current_price:.2f}\n"
                      f"20-day high: ${high_entry:.2f}\n"
                      f"10-day low: ${low_exit:.2f}\n"
                      f"{status}",
            'timestamp': datetime.now().isoformat()
        }

    def check_all_signals(self) -> list:
        """Check signals for all configured tickers"""
        signals = []

        for ticker in self.config['tickers']:
            signal = self.generate_signal(ticker)
            if signal:
                signals.append(signal)
                self.logger.info(f"{ticker}: {signal['action']}")

        return signals

def main():
    """Main function for testing"""
    generator = TurtleSignalGenerator()
    signals = generator.check_all_signals()

    for signal in signals:
        print("\n" + "="*50)
        print(signal['message'])

    print("\n" + "="*50)
    print(f"Current cash: ${generator.positions['cash']:,.2f}")

    # Calculate total portfolio value
    total_value = generator.positions['cash']
    for ticker in generator.config['tickers']:
        if generator.positions[ticker]['position']:
            data = generator.fetch_data(ticker)
            if data is not None:
                current_price = float(data['Close'].iloc[-1])
                position_value = generator.positions[ticker]['shares'] * current_price
                total_value += position_value

    print(f"Total portfolio value: ${total_value:,.2f}")
    initial_capital = generator.config['initial_capital']
    total_return = ((total_value - initial_capital) / initial_capital) * 100
    print(f"Total return: {total_return:+.1f}%")

if __name__ == "__main__":
    main()