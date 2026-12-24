<p align="center">
  <img width="240" height="240" alt="Family Advent Calendar Bot" src="https://github.com/user-attachments/assets/7fa0e65e-844d-47c1-a226-e3590a1caac3" />
</p>

# Preview Images

<details>
  <summary>📸 <b>Screenshot 1</b></summary>
  <br>
  <p align="center">
    <img width="320" height="160" alt="Screenshot 1" src="https://github.com/user-attachments/assets/03a0c87a-7ae9-458e-b16f-85a87b05d06c" />
  </p>
</details>

<details>
  <summary>📸 <b>Screenshot 2</b></summary>
  <br>
  <p align="center">
    <img width="355" height="200" alt="Screenshot 2" src="https://github.com/user-attachments/assets/b947e368-b7bf-4e9d-beb8-694c3c1ce2e9" />
  </p>
</details>

# Technologies

<a href="https://python.org">
  <img width="50" height="50" alt="Python" src="https://github.com/user-attachments/assets/10ac2ced-e0db-4b3b-8cfb-a903498ed380" />
</a>
&nbsp;&nbsp;&nbsp;
<a href="https://telegram.org">
  <img width="50" height="50" alt="Telegram Bot API" src="https://github.com/user-attachments/assets/a9bbb76a-6f95-455e-946f-2c4e72a017a4" />
</a>
&nbsp;&nbsp;&nbsp;
<a href="https://json.org">
  <img width="50" height="50" alt="JSON" src="https://github.com/user-attachments/assets/156d74ae-83f5-4b92-a509-f4e666021c61" />
</a>

# Project Architecture

```text
Bot-advent-calendar-for-family/
├── bot.py          # Main bot logic, command handlers, and daily task scheduling
├── tasks.json      # Database of daily advent calendar tasks and descriptions
└── README.md       # Project documentation and preview
```

### How It Works
* **`bot.py`** — Handles connection to the Telegram API, processes user commands, and delivers daily tasks.
* **`tasks.json`** — Stores the list of advent calendar tasks in a structured format for easy editing and customization.

# How to Run

1. **Clone the repository:**
   ```bash
   git clone https://github.com
   cd Bot-advent-calendar-for-family
   ```

2. **Install the required library** (e.g., `aiogram` or `pyTelegramBotAPI`):
   ```bash
   pip install pyTelegramBotAPI
   ```

3. **Configure your bot token:**
   * Create a new bot via [@BotFather](https://t.me) on Telegram and copy your API token.
   * Open `bot.py` and paste your token into the configuration variable.

4. **Start the bot:**
   ```bash
   python bot.py
   ```
