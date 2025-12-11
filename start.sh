#!/bin/bash
# Startup script for Termux

echo "=================================="
echo "🤖 OTP BOT STARTUP SCRIPT"
echo "=================================="

# Check if Python is installed
if ! command -v python &> /dev/null; then
    echo "❌ Python tidak terinstall!"
    echo "Install dengan: pkg install python"
    exit 1
fi

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "❌ File .env tidak ditemukan!"
    echo "Buat file .env dengan template:"
    echo "BOT_TOKEN=7516736749:AAFVBlyO27w3HXP2r67hS6KXx50KZ11h4cw"
    echo "API_KEY=5a15b3bc6f1223f59ff3ec0254b411b2"
    exit 1
fi

# Install dependencies if needed
echo "📦 Checking dependencies..."
pip install python-telegram-bot requests python-dotenv --quiet

# Create nohup log directory
mkdir -p logs

# Kill existing bot process
echo "🔪 Killing existing bot process..."
pkill -f "python bot.py" 2>/dev/null

# Start bot with nohup
echo "🚀 Starting bot..."
nohup python bot.py > logs/bot.log 2>&1 &

# Show process info
sleep 2
echo ""
echo "✅ Bot started successfully!"
echo ""
echo "📊 Monitoring:"
echo "• Logs: tail -f logs/bot.log"
echo "• Process: ps aux | grep bot.py"
echo "• Stop bot: ./stop.sh"
echo ""
echo "📱 Test bot: https://t.me/$(python -c "import os; from dotenv import load_dotenv; load_dotenv(); print(os.getenv('7516736749:AAFVBlyO27w3HXP2r67hS6KXx50KZ11h4cw', '').split(':')[0])")_bot"