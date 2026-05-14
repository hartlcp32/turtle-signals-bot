#!/usr/bin/env python3
"""
Telegram Bot for Turtle Trading Signals
Sends TQQQ and UCO trading signals to subscribers
"""

import os
import json
import asyncio
import logging
from datetime import datetime, time
from typing import List, Dict

from telegram import Bot, Update
from telegram.ext import Application, CommandHandler, ContextTypes
import schedule
import pytz

from turtle_signals import TurtleSignalGenerator


class TurtleTradingBot:
    def __init__(self, token: str, config_file='config/bot_config.json'):
        """Initialize the Telegram bot"""
        self.token = token
        self.bot = Bot(token)
        self.config = self.load_config(config_file)
        self.subscribers = self.load_subscribers()
        self.signal_generator = TurtleSignalGenerator()
        self.setup_logging()

    def load_config(self, config_file: str) -> dict:
        """Load bot configuration"""
        if os.path.exists(config_file):
            with open(config_file, 'r') as f:
                return json.load(f)
        else:
            # Default configuration
            return {
                'check_times': ['09:35', '15:50'],  # Check at market open and near close
                'timezone': 'America/New_York',
                'send_daily_summary': True,
                'summary_time': '16:00'
            }

    def load_subscribers(self) -> List[str]:
        """Load subscriber chat IDs"""
        subscribers_file = 'config/subscribers.json'
        if os.path.exists(subscribers_file):
            with open(subscribers_file, 'r') as f:
                data = json.load(f)
                return data.get('chat_ids', [])
        else:
            return []

    def save_subscribers(self):
        """Save subscriber chat IDs"""
        with open('config/subscribers.json', 'w') as f:
            json.dump({'chat_ids': self.subscribers}, f, indent=2)

    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('logs/telegram_bot.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        chat_id = str(update.effective_chat.id)

        if chat_id not in self.subscribers:
            self.subscribers.append(chat_id)
            self.save_subscribers()
            await update.message.reply_text(
                "🐢 Welcome to Turtle Trading Signals Bot!\n\n"
                "You're now subscribed to receive trading signals for:\n"
                "• TQQQ (3x Leveraged NASDAQ)\n"
                "• UCO (2x Leveraged Oil)\n\n"
                "Signals are based on the Turtle Trading system:\n"
                "• Entry: 20-day breakout\n"
                "• Exit: 10-day opposite extreme\n\n"
                "Commands:\n"
                "/status - Current positions and signals\n"
                "/history - Recent trades\n"
                "/performance - Performance metrics\n"
                "/stop - Unsubscribe from signals\n\n"
                "⚠️ Disclaimer: Not financial advice. Trade at your own risk."
            )
        else:
            await update.message.reply_text(
                "You're already subscribed! Use /status to check current signals."
            )

    async def stop_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stop command"""
        chat_id = str(update.effective_chat.id)

        if chat_id in self.subscribers:
            self.subscribers.remove(chat_id)
            self.save_subscribers()
            await update.message.reply_text(
                "You've been unsubscribed from trading signals. "
                "Use /start to subscribe again."
            )
        else:
            await update.message.reply_text("You're not currently subscribed.")

    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command"""
        chat_id = str(update.effective_chat.id)

        if chat_id not in self.subscribers:
            await update.message.reply_text("Please use /start to subscribe first.")
            return

        # Generate current status for all tickers
        signals = self.signal_generator.check_all_signals()

        message = "📊 CURRENT STATUS\n" + "="*30 + "\n\n"

        for signal in signals:
            message += signal['message'] + "\n\n"

        # Add portfolio summary
        positions = self.signal_generator.positions
        total_value = positions['cash']

        message += "="*30 + "\n"
        message += f"💰 Cash: ${positions['cash']:,.2f}\n"

        # Calculate total portfolio value
        for ticker in self.signal_generator.config['tickers']:
            if positions[ticker]['position']:
                data = self.signal_generator.fetch_data(ticker)
                if data is not None:
                    current_price = data['Close'].iloc[-1]
                    position_value = positions[ticker]['shares'] * current_price
                    total_value += position_value

        initial_capital = self.signal_generator.config['initial_capital']
        total_return = ((total_value - initial_capital) / initial_capital) * 100

        message += f"📈 Total Value: ${total_value:,.2f}\n"
        message += f"🎯 Return: {total_return:+.1f}%"

        await update.message.reply_text(message)

    async def history_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /history command - show recent trades"""
        chat_id = str(update.effective_chat.id)

        if chat_id not in self.subscribers:
            await update.message.reply_text("Please use /start to subscribe first.")
            return

        # Load trade history
        history_file = 'logs/trade_history.json'
        if os.path.exists(history_file):
            with open(history_file, 'r') as f:
                trades = json.load(f)

            if trades:
                message = "📜 RECENT TRADES\n" + "="*30 + "\n\n"

                # Show last 10 trades
                for trade in trades[-10:]:
                    date = trade.get('timestamp', 'Unknown')[:10]
                    ticker = trade.get('ticker', 'Unknown')
                    action = trade.get('action', 'Unknown')
                    price = trade.get('price', 0)

                    if action == 'SELL' and 'profit_loss_pct' in trade:
                        pl = trade['profit_loss_pct']
                        message += f"{date}: {action} {ticker} @ ${price:.2f} ({pl:+.1f}%)\n"
                    else:
                        message += f"{date}: {action} {ticker} @ ${price:.2f}\n"

                await update.message.reply_text(message)
            else:
                await update.message.reply_text("No trade history available yet.")
        else:
            await update.message.reply_text("No trade history available yet.")

    async def performance_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /performance command - show performance metrics"""
        chat_id = str(update.effective_chat.id)

        if chat_id not in self.subscribers:
            await update.message.reply_text("Please use /start to subscribe first.")
            return

        # Calculate performance metrics
        history_file = 'logs/trade_history.json'
        if os.path.exists(history_file):
            with open(history_file, 'r') as f:
                trades = json.load(f)

            # Calculate metrics
            sell_trades = [t for t in trades if t.get('action') == 'SELL']

            if sell_trades:
                winning_trades = [t for t in sell_trades if t.get('profit_loss', 0) > 0]
                losing_trades = [t for t in sell_trades if t.get('profit_loss', 0) < 0]

                total_profit = sum(t.get('profit_loss', 0) for t in sell_trades)
                win_rate = len(winning_trades) / len(sell_trades) * 100 if sell_trades else 0

                message = "📊 PERFORMANCE METRICS\n" + "="*30 + "\n\n"
                message += f"Total Trades: {len(sell_trades)}\n"
                message += f"Winners: {len(winning_trades)}\n"
                message += f"Losers: {len(losing_trades)}\n"
                message += f"Win Rate: {win_rate:.1f}%\n"
                message += f"Total P/L: ${total_profit:,.2f}\n"

                if winning_trades:
                    avg_win = sum(t.get('profit_loss', 0) for t in winning_trades) / len(winning_trades)
                    message += f"Avg Win: ${avg_win:,.2f}\n"

                if losing_trades:
                    avg_loss = sum(t.get('profit_loss', 0) for t in losing_trades) / len(losing_trades)
                    message += f"Avg Loss: ${avg_loss:,.2f}\n"

                await update.message.reply_text(message)
            else:
                await update.message.reply_text("No completed trades yet.")
        else:
            await update.message.reply_text("No performance data available yet.")

    async def check_and_send_signals(self):
        """Check for signals and send to subscribers"""
        self.logger.info("Checking for trading signals...")

        signals = self.signal_generator.check_all_signals()

        # Save any trades to history
        history_file = 'logs/trade_history.json'
        history = []

        if os.path.exists(history_file):
            with open(history_file, 'r') as f:
                history = json.load(f)

        # Process signals
        for signal in signals:
            if signal['action'] in ['BUY', 'SELL']:
                # This is a trading signal
                history.append(signal)

                # Send to all subscribers
                for chat_id in self.subscribers:
                    try:
                        message = f"🚨 TRADING SIGNAL 🚨\n\n{signal['message']}"
                        await self.bot.send_message(
                            chat_id=chat_id,
                            text=message
                        )
                        self.logger.info(f"Sent {signal['action']} signal for {signal['ticker']} to {chat_id}")
                    except Exception as e:
                        self.logger.error(f"Error sending to {chat_id}: {e}")

        # Save updated history
        with open(history_file, 'w') as f:
            json.dump(history, f, indent=2)

    async def send_daily_summary(self):
        """Send daily summary to all subscribers"""
        self.logger.info("Sending daily summary...")

        # Generate summary
        signals = self.signal_generator.check_all_signals()

        message = "📊 DAILY SUMMARY\n"
        message += f"{datetime.now().strftime('%Y-%m-%d %H:%M')} EST\n"
        message += "="*30 + "\n\n"

        for signal in signals:
            ticker = signal['ticker']
            price = signal['price']

            if self.signal_generator.positions[ticker]['position']:
                shares = self.signal_generator.positions[ticker]['shares']
                entry = self.signal_generator.positions[ticker]['entry_price']
                pl_pct = ((price - entry) / entry) * 100
                message += f"{ticker}: ${price:.2f} (Position: {pl_pct:+.1f}%)\n"
            else:
                message += f"{ticker}: ${price:.2f} (No position)\n"

        # Portfolio summary
        positions = self.signal_generator.positions
        total_value = positions['cash']

        for ticker in self.signal_generator.config['tickers']:
            if positions[ticker]['position']:
                data = self.signal_generator.fetch_data(ticker)
                if data is not None:
                    current_price = data['Close'].iloc[-1]
                    position_value = positions[ticker]['shares'] * current_price
                    total_value += position_value

        initial_capital = self.signal_generator.config['initial_capital']
        total_return = ((total_value - initial_capital) / initial_capital) * 100

        message += "\n" + "="*30 + "\n"
        message += f"Portfolio Value: ${total_value:,.2f}\n"
        message += f"Total Return: {total_return:+.1f}%"

        # Send to all subscribers
        for chat_id in self.subscribers:
            try:
                await self.bot.send_message(chat_id=chat_id, text=message)
            except Exception as e:
                self.logger.error(f"Error sending summary to {chat_id}: {e}")

    async def run_scheduled_checks(self):
        """Run scheduled signal checks"""
        while True:
            schedule.run_pending()
            await asyncio.sleep(60)  # Check every minute

def main():
    """Main function to run the bot"""
    # Load bot token
    token_file = 'config/.env'
    if os.path.exists(token_file):
        with open(token_file, 'r') as f:
            for line in f:
                if line.startswith('TELEGRAM_BOT_TOKEN='):
                    token = line.split('=')[1].strip()
                    break
    else:
        token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not token:
            print("Please set TELEGRAM_BOT_TOKEN in config/.env or environment")
            return

    # Create bot instance
    bot = TurtleTradingBot(token)

    # Create application
    app = Application.builder().token(token).build()

    # Add command handlers
    app.add_handler(CommandHandler("start", bot.start_command))
    app.add_handler(CommandHandler("stop", bot.stop_command))
    app.add_handler(CommandHandler("status", bot.status_command))
    app.add_handler(CommandHandler("history", bot.history_command))
    app.add_handler(CommandHandler("performance", bot.performance_command))

    # Schedule regular checks
    for check_time in bot.config['check_times']:
        schedule.every().day.at(check_time).do(
            lambda: asyncio.create_task(bot.check_and_send_signals())
        )

    if bot.config['send_daily_summary']:
        schedule.every().day.at(bot.config['summary_time']).do(
            lambda: asyncio.create_task(bot.send_daily_summary())
        )

    print(f"🐢 Turtle Trading Bot started!")
    print(f"Subscribers: {len(bot.subscribers)}")
    print(f"Check times: {', '.join(bot.config['check_times'])} EST")

    # Run the bot
    app.run_polling()

if __name__ == "__main__":
    main()