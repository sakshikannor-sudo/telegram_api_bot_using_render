import os
import threading
import telebot
from flask import Flask
from openai import OpenAI

# Fetch tokens from environment variables
BOT_TOKEN = os.environ.get("BOT_TOKEN")
HF_TOKEN = os.environ.get("HF_TOKEN")

if not BOT_TOKEN or not HF_TOKEN:
    raise ValueError("Missing environment variables. Please set BOT_TOKEN and HF_TOKEN.")

# Initialize Flask App (Required for Render to keep the service alive)
app = Flask(__name__)

# Initialize Telegram Bot
bot = telebot.TeleBot(BOT_TOKEN)

# Initialize OpenAI Client pointing to Hugging Face Router
client = OpenAI(
    base_url="https://router.huggingface.co/v1",
    api_key=HF_TOKEN,
)

# Handle all incoming text messages
@bot.message_handler(func=lambda message: True)
def chat_with_ai(message):
    try:
        # Show 'typing...' status in Telegram while waiting for API
        bot.send_chat_action(message.chat.id, 'typing')
        
        # Request completion from DeepSeek via Hugging Face router
        chat_completion = client.chat.completions.create(
            model="deepseek-ai/DeepSeek-R1:novita",
            messages=[
                {
                    "role": "user",
                    "content": message.text,
                }
            ],
        )
        
        # Extract the AI's response
        reply = chat_completion.choices[0].message.content
        
        # Send back to Telegram
        bot.reply_to(message, reply)
        
    except Exception as e:
        print(f"Error: {e}")
        bot.reply_to(message, "Sorry, I encountered an error while processing your request.")

# Dummy route so Render's port health-check passes
@app.route('/')
def home():
    return "Telegram AI Bot is running!"

def run_telegram_bot():
    # infinity_polling keeps the bot running and listening for messages
    bot.infinity_polling()

if __name__ == "__main__":
    # Start the Telegram bot in a separate background thread
    bot_thread = threading.Thread(target=run_telegram_bot, daemon=True)
    bot_thread.start()
    
    # Start the Flask web server on the port provided by Render
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
