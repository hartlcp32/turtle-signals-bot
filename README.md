# 🐢 Turtle Trading Signals Bot

Automated trading signal generator for **TQQQ** and **UCO** using the Turtle Trading system, with Telegram notifications.

## 📊 Strategy Overview

This bot implements the simplified Turtle Trading rules:
- **Entry Signal**: Buy when price breaks above 20-day high
- **Exit Signal**: Sell when price falls below 10-day low
- **Position Sizing**: 95% of available capital per position
- **Tickers**: TQQQ (3x NASDAQ), UCO (2x Oil)

### Historical Performance (2020-2024)
- **TQQQ**: +278.7% (Turtle) vs +270.9% (Buy & Hold)
- **UCO**: +166.7% (Turtle) vs -78.9% (Buy & Hold)

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/turtle-signals-bot.git
cd turtle-signals-bot
```

### 2. Install Dependencies
```bash
pip3 install -r requirements.txt
```

### 3. Create Telegram Bot
1. Open Telegram and search for [@BotFather](https://t.me/botfather)
2. Send `/newbot` and follow instructions
3. Save your bot token

### 4. Configure the Bot
```bash
# Copy the example environment file
cp config/.env.example config/.env

# Edit config/.env and add your bot token
echo "TELEGRAM_BOT_TOKEN=your_bot_token_here" > config/.env
```

### 5. Test Signal Generation
```bash
# Test the signal generator
python3 src/turtle_signals.py
```

### 6. Run the Telegram Bot
```bash
python3 src/telegram_bot.py
```

## 📱 Telegram Commands

- `/start` - Subscribe to trading signals
- `/status` - View current positions and signals
- `/history` - Show recent trades
- `/performance` - Display performance metrics
- `/stop` - Unsubscribe from signals

## ⚙️ Configuration

### Signal Parameters (`config/config.json`)
```json
{
  "tickers": ["TQQQ", "UCO"],
  "entry_days": 20,        // Days for entry breakout
  "exit_days": 10,         // Days for exit signal
  "position_size_pct": 0.95,  // Position size as % of capital
  "initial_capital": 100000   // Starting capital
}
```

### Bot Settings (`config/bot_config.json`)
```json
{
  "check_times": ["09:35", "15:50"],  // Check times (EST)
  "send_daily_summary": true,
  "summary_time": "16:00"
}
```

## 📂 Project Structure
```
turtle-signals-bot/
├── src/
│   ├── turtle_signals.py    # Signal generation logic
│   └── telegram_bot.py      # Telegram bot interface
├── config/
│   ├── config.json          # Trading parameters
│   ├── bot_config.json      # Bot settings
│   ├── positions.json       # Current positions (auto-generated)
│   ├── subscribers.json     # Bot subscribers (auto-generated)
│   └── .env                 # Bot token (create from .env.example)
├── logs/
│   ├── turtle_signals.log   # Signal generation logs
│   ├── telegram_bot.log     # Bot activity logs
│   └── trade_history.json   # Trade history
├── requirements.txt
└── README.md
```

## 🔧 Advanced Usage

### Running as a Service

**Using screen (recommended for VPS):**
```bash
screen -S turtle-bot
python3 src/telegram_bot.py
# Press Ctrl+A, then D to detach
# Use 'screen -r turtle-bot' to reattach
```

**Using systemd (Linux):**
```bash
# Create service file
sudo nano /etc/systemd/system/turtle-bot.service

# Add content:
[Unit]
Description=Turtle Trading Bot
After=network.target

[Service]
Type=simple
User=yourusername
WorkingDirectory=/path/to/turtle-signals-bot
ExecStart=/usr/bin/python3 /path/to/turtle-signals-bot/src/telegram_bot.py
Restart=always

[Install]
WantedBy=multi-user.target

# Enable and start
sudo systemctl enable turtle-bot
sudo systemctl start turtle-bot
```

### Backtesting

Run historical backtests:
```bash
# Create a backtest script using the signal generator
python3 << EOF
from src.turtle_signals import TurtleSignalGenerator
import yfinance as yf

# Backtest code here...
EOF
```

## 📊 Signal Examples

**Buy Signal:**
```
🚀 BUY SIGNAL: TQQQ
Price: $45.23
Shares: 2,100
Value: $94,983.00
Signal: 20-day breakout
```

**Sell Signal:**
```
🔔 SELL SIGNAL: TQQQ
Price: $48.15
Shares: 2,100
P/L: $6,132.00 (+6.5%)
Signal: 10-day exit
```

## ⚠️ Important Disclaimers

- **NOT FINANCIAL ADVICE** - Use at your own risk
- Leveraged ETFs (TQQQ, UCO) are extremely volatile
- Past performance doesn't guarantee future results
- Consider transaction costs and taxes
- Only invest what you can afford to lose

## 🔍 Monitoring

Check bot status:
```bash
# View logs
tail -f logs/telegram_bot.log

# Check positions
cat config/positions.json

# View trade history
cat logs/trade_history.json | jq '.'
```

## 🐛 Troubleshooting

**Bot not receiving messages:**
- Ensure you've started the bot with `/start`
- Check bot token is correct
- Verify network connectivity

**No signals generated:**
- Markets may be closed
- Check if positions are already open
- Review logs for errors

**Data fetch errors:**
- Verify internet connection
- Check if yfinance is working: `yfinance.download('TQQQ')`

## 📈 Performance Tracking

The bot automatically tracks:
- Entry/exit prices
- Position sizes
- Profit/loss per trade
- Win rate
- Total return

View metrics with `/performance` command.

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📄 License

MIT License - See LICENSE file for details

## 🆘 Support

For issues or questions:
- Open an issue on GitHub
- Check existing issues for solutions
- Review logs in the `logs/` directory

---

**Remember:** This bot is for educational purposes. Always do your own research and never invest more than you can afford to lose. Leveraged ETFs carry significant risk.