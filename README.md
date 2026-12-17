# ESTU Cafeteria Bot

An automated Telegram bot that tracks and delivers daily Eskişehir Technical University (ESTU) cafeteria menus via GitHub Actions.

## Features

- Tracks daily cafeteria menu items (`menu_database.json`)
- Sends formatted menu notifications to Telegram users/groups
- Automated scheduled execution via GitHub Actions

## Tech Stack

- Python
- Telegram Bot API
- GitHub Actions

## Setup

1. Clone the repository and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Set the required environment variables (or GitHub Secrets):
   - `TELEGRAM_TOKEN`: Your Telegram Bot API token
   - `TELEGRAM_CHAT_ID`: Target chat ID(s), comma-separated
3. Run the script:
   ```bash
   python estuYemekBot.py
   ```