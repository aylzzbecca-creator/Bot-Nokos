import os
import logging
from datetime import datetime, timedelta
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, JobQueue
)

# Load config
load_dotenv()
BOT_TOKEN = os.getenv('BOT_TOKEN')
DEVELOPER_ID = int(os.getenv('DEVELOPER_ID'))

# Import modules
from database import Database
from api_client import JasaOTPClient

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Global instances
db = Database()
api = JasaOTPClient()

# ==================== COMMAND HANDLERS ====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user = update.effective_user
    db.add_user(user.id, user.username, user.full_name)
    
    welcome_text = f"""
👋 *Halo {user.first_name}!*

Saya adalah *OTP Service Bot* 🤖
Dapatkan nomor OTP sementara untuk berbagai layanan.

📋 *Fitur Utama:*
• Beli nomor WhatsApp/Telegram/Facebook
• Auto-check OTP setiap 10 detik
• Auto-cancel jika timeout
• Riwayat transaksi
• Cek saldo

🔧 *Perintah yang tersedia:*
/start - Memulai bot
/order - Pesan nomor baru
/balance - Cek saldo
/history - Riwayat pesanan
/help - Bantuan

💡 *Tips:* Order akan otomatis dibatalkan setelah 5 menit jika tidak ada OTP.
    """
    
    keyboard = [
        [InlineKeyboardButton("🛒 Beli Nomor", callback_data="order")],
        [InlineKeyboardButton("💰 Cek Saldo", callback_data="balance")],
        [InlineKeyboardButton("📜 Riwayat", callback_data="history")],
        [InlineKeyboardButton("📞 Support", url="https://t.me/Aylamanjah")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        welcome_text,
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

async def order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /order command"""
    # Get countries from API
    countries_data = api.get_countries()
    
    if not countries_data.get('success'):
        await update.message.reply_text("❌ Gagal mengambil daftar negara. Coba lagi nanti.")
        return
    
    # Create country selection keyboard
    keyboard = []
    for country in countries_data.get('data', []):
        btn = InlineKeyboardButton(
            f"🇮🇩 {country['nama_negara'].title()}",
            callback_data=f"country_{country['id_negara']}"
        )
        keyboard.append([btn])
    
    keyboard.append([InlineKeyboardButton("🔙 Kembali", callback_data="main_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "📍 *Pilih Negara:*",
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /balance command"""
    user_id = update.effective_user.id
    user_data = db.get_user(user_id)
    
    # Check API balance
    api_balance = api.check_balance()
    
    if api_balance.get('success'):
        api_saldo = api_balance['data']['saldo']
        balance_text = f"""
💳 *Saldo Anda:*

👤 Saldo User: Rp {user_data[3]:,}
🌐 Saldo API: Rp {api_saldo:,}
📊 Total Order: {user_data[4]}x

📌 *Cara Topup:*
• Transfer ke: 1234-5678-9012 (BCA)
• Kirim bukti ke @Aylamanjah
• Saldo akan ditambahkan dalam 5 menit
        """
    else:
        balance_text = "❌ Gagal mengambil data saldo API."
    
    await update.message.reply_text(balance_text, parse_mode='Markdown')

async def history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /history command"""
    user_id = update.effective_user.id
    orders = db.get_user_orders(user_id, 5)
    
    if not orders:
        await update.message.reply_text("📭 Belum ada riwayat pesanan.")
        return
    
    history_text = "📜 *Riwayat 5 Pesanan Terakhir:*\n\n"
    for order in orders:
        status_icon = "✅" if order[6] == 'completed' else "❌" if order[6] == 'cancelled' else "⏳"
        history_text += f"""
{status_icon} *Order #{order[2]}*
📞 {order[3]}
🛠 {order[5].upper()}
💰 Rp {order[8]:,}
🕐 {order[9][:16]}
"""
    
    await update.message.reply_text(history_text, parse_mode='Markdown')

# ==================== CALLBACK HANDLERS ====================

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle button callbacks"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == "main_menu":
        await start(update, context)
    
    elif data.startswith("country_"):
        country_id = int(data.split("_")[1])
        context.user_data['selected_country'] = country_id
        
        # Get services for this country
        services_data = api.get_services(country_id)
        
        keyboard = []
        if '6' in services_data:  # Assuming country_id 6 = Indonesia
            for service_code, service_info in services_data['6'].items():
                btn = InlineKeyboardButton(
                    f"{service_info['layanan'].title()} - Rp {service_info['harga']:,}",
                    callback_data=f"service_{service_code}_{service_info['harga']}"
                )
                keyboard.append([btn])
        
        keyboard.append([InlineKeyboardButton("🔙 Kembali", callback_data="order")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            "🎯 *Pilih Layanan:*",
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
    
    elif data.startswith("service_"):
        _, service_code, price = data.split("_")
        country_id = context.user_data.get('selected_country', 6)
        
        # Create order
        await query.edit_message_text("⏳ *Mencari nomor...*", parse_mode='Markdown')
        
        order_result = api.create_order(country_id, service_code)
        
        if order_result.get('success'):
            order_data = order_result['data']
            
            # Save to database
            db_order_data = {
                'order_id': order_data['order_id'],
                'number': order_data['number'],
                'country_id': country_id,
                'service': service_code,
                'price': int(price),
                'expired_at': (datetime.now() + timedelta(minutes=5)).strftime('%Y-%m-%d %H:%M:%S')
            }
            
            db.add_order(query.from_user.id, db_order_data)
            
            # Schedule OTP checking
            context.job_queue.run_repeating(
                check_otp_job,
                interval=10,
                first=5,
                data={'order_id': order_data['order_id'], 'user_id': query.from_user.id}
            )
            
            success_text = f"""
✅ *Order Berhasil!*

📱 *Nomor:* `{order_data['number']}`
🆔 *Order ID:* `{order_data['order_id']}`
🛠 *Layanan:* {service_code.upper()}
💰 *Harga:* Rp {price:,}
⏳ *Timeout:* 5 menit

📨 *Tunggu SMS/WhatsApp masuk...*
🔄 *Auto-check OTP aktif (setiap 10 detik)*

⚠️ *Jangan bagikan nomor ini ke orang lain!*
            """
            
            await query.edit_message_text(success_text, parse_mode='Markdown')
        
        else:
            await query.edit_message_text(
                f"❌ *Gagal membuat order:*\n`{order_result.get('message', 'Unknown error')}`",
                parse_mode='Markdown'
            )
    
    elif data == "balance":
        await balance(update, context)
    
    elif data == "history":
        await history(update, context)

# ==================== JOB HANDLERS ====================

async def check_otp_job(context: ContextTypes.DEFAULT_TYPE):
    """Job to check OTP periodically"""
    job_data = context.job.data
    order_id = job_data['order_id']
    user_id = job_data['user_id']
    
    # Check OTP from API
    otp_result = api.check_otp(order_id)
    
    if otp_result.get('success') and otp_result.get('data'):
        # OTP received
        otp_code = otp_result['data'].get('otp')  # Adjust based on actual API response
        
        # Update database
        db.update_order_otp(order_id, otp_code)
        
        # Send OTP to user
        await context.bot.send_message(
            chat_id=user_id,
            text=f"✅ *OTP DITERIMA!*\n\n🔢 *Kode:* `{otp_code}`\n\n⚠️ *Jangan bagikan kode ini!*",
            parse_mode='Markdown'
        )
        
        # Cancel the job
        context.job.schedule_removal()
        
        # Auto cancel order after OTP received
        api.cancel_order(order_id)

# ==================== ERROR HANDLER ====================

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Log errors"""
    logger.error(f"Update {update} caused error {context.error}")
    
    # Notify developer
    error_msg = f"⚠️ *Bot Error:*\n`{context.error}`"
    await context.bot.send_message(
        chat_id=DEVELOPER_ID,
        text=error_msg,
        parse_mode='Markdown'
    )

# ==================== MAIN FUNCTION ====================

def main():
    """Start the bot"""
    # Create Application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("order", order))
    application.add_handler(CommandHandler("balance", balance))
    application.add_handler(CommandHandler("history", history))
    application.add_handler(CommandHandler("help", start))
    
    # Callback query handler
    application.add_handler(CallbackQueryHandler(button_handler))
    
    # Error handler
    application.add_error_handler(error_handler)
    
    # Start bot
    print("🤖 Bot sedang berjalan...")
    print(f"👨‍💻 Developer: @Aylamanjah")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()