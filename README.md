# StockWise (A personal finance and expense tracker)

**Course:** CPSC 491, Fall 2026  
**Project Advisor:** Dr. Lidia Morrison  
**University:** California State University, Fullerton

## GitHub Repository

[StockWise Source Code](https://github.com/rusmallari/StockWise)

This app allows users to manage their monthly expenses, as well as look into investing in stocks with resources such as the AI chatbot and articles from the NY Times API.
When stocks are searched, the app displays their performance within the last year, historical ROI, and risk assessment.

## Team Members

| Name | GitHub Profile |
|------|----------------|
| Russel Mallari | [@rusmallari](https://github.com/rusmallari) |
| Sahil Modi | [@MOPAR95](https://github.com/MOPAR95) |
| Luis Torres | [@luis-txrres](https://github.com/luis-txrres) |
| Bruce Le | [@bruciethegoosie](https://github.com/bruciethegoosie) |

## Features
- User signup/login (password hashing via Werkzeug)
- Add, edit, delete transactions (name, amount, category, date)
- Default + custom expense categories
- Monthly budget limits per category with over/near-limit alerts
- Transaction history table
- Search, filter, and sort transactions by name, category, date, and amount
- Monthly reports with category breakdowns, a six-month spending trend, and CSV export
- Backend validation for transactions and budget limits
- Spending-by-category pie chart (Chart.js)
- Stock search (ROI, performance over the past year, and risk assessment)
- Experimental stock volatility and future price range predictions
- Stock Movers (Top Gainers, Top Losers, and Most Active)
- Financial article search helps users research stocks and financial topics
- AI chatbot (answers finance-related questions)
- User profile and password management
- Light and dark mode
- Customizable assistant and notification preferences
- CSRF protection for POST requests

## Run it

Before starting, make sure Python 3.10 or newer and Git are installed.

### 1. Download the project

Open PowerShell in the folder where you want to save the project:

```powershell
git clone https://github.com/rusmallari/StockWise.git
cd StockWise
```

If you downloaded the ZIP from GitHub instead, extract it and open PowerShell in the extracted project folder.

### 2. Set up the virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks activation, you can install the dependencies directly using `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and use that Python executable to launch the app.

### 3. Configure the API keys

For grading purposes, a separate `.env` file containing the API keys is provided through Canvas. Place this file in the same folder as `stockwise_app.py`. There is no need to generate new API keys if the provided credentials are being used.

For a separate installation, create a file called `.env` in the same folder as `stockwise_app.py`.

```dotenv
OPENAI_API_KEY=your_openai_api_key
NYT_API_KEY=your_nyt_api_key
OPENAI_MODEL=gpt-4o-mini
```

Replace the placeholders with your own API keys. The OpenAI key is used for the AI chatbot and the NYT key is used for Article Search. The rest of the app can be launched without these keys, but the corresponding features will not work without valid credentials. Stock data is retrieved using yfinance and does not require a separate API key.

Optionally, set `SECRET_KEY` to a private random value in the `.env` file for Flask session security. The app uses a development fallback if it is not set.

API keys can be obtained from:
- OpenAI: https://platform.openai.com/api-keys
- New York Times: https://developer.nytimes.com/

Keep the `.env` file private and do not upload it to GitHub.

### 4. Start the app

```powershell
python stockwise_app.py
```

If you did not activate the virtual environment, run `.\.venv\Scripts\python.exe stockwise_app.py` instead.

Then visit http://127.0.0.1:5000. The SQLite database (`stockwise.db`) is
created automatically on first run.

Create an account or log in to access the dashboard. To stop the server, press Ctrl+C in PowerShell.

## Structure
- `stockwise_app.py`: routes, models (raw SQLite), auth
- `templates/`: Jinja2 templates
- `static/style.css`: styling
- `services/`: stock data, predictions, article search, and AI chatbot
- `tests/`: automated tests
- `requirements.txt`: required Python libraries

## User Settings

Open **User Settings** in the navigation while logged in. Profile Information changes
both the displayed username and the name used to log in; passwords are unchanged.
The appearance, assistant, and notification switches take effect when you select
**Save Changes** at the top, below your signed-in username. Dark Mode is the default (Light Mode off).
Logout is in Account Actions.

Start locally from PowerShell:

```powershell
.\.venv\Scripts\python.exe stockwise_app.py
```

Startup automatically adds `theme`, `assistant_enabled`, and
`notifications_enabled` to the existing SQLite `users` table if missing. This
migration is repeatable and retains accounts, password hashes, transactions, and
categories. Existing and new users default to dark mode with the assistant and
notifications enabled. No new dependencies or manual SQL commands are needed.
Back up `stockwise.db` before applying database changes to an important deployment.

All POST routes now require a session CSRF token. Existing forms include it, and
the chatbot sends it in `X-CSRF-Token`. Logout now requires POST rather than GET.
Pages opened before this update should be refreshed before submitting forms.

Local verification:

1. Log in and open User Settings. Confirm the current username and five sections.
   Open `/settings` while logged out to confirm it redirects to login.
2. Change the username and save. Try a blank name or an already used username;
   confirm the error. Log out and sign in with the updated username and original
   password. Usernames are unique and case-sensitive, matching existing auth.
3. Enable Light Mode and save preferences. Visit Dashboard, Add Transaction,
   Budget Settings, Stocks, Stock Movers, and Articles; confirm light surfaces,
   readable text, themed forms/charts, and navigation. Refresh and log back in to
   confirm persistence. Turn Light Mode off and save to restore Dark Mode.
4. Open the assistant, then disable Enable Stock Assistant and save. Its button
   and panel should disappear. Re-enable and save, then test opening, closing,
   and sending a message. Sending requires the existing AI service configuration.
5. Set a category limit and add spending at or above 80% of it. Confirm dashboard
   warnings appear with notifications enabled and disappear when disabled and
   saved. Budget progress and transactions remain visible. This controls existing
   in-app budget warnings only; no email or push delivery was added.
6. Log in as another user. Confirm the other user's username, theme, assistant,
   and notifications were not changed. Confirm both users retain their finance data.
7. Check the layout and keyboard-operated switches on desktop and mobile widths.

Run the automated suite (temporary test database, mocked external services):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The suite checks legacy migration, defaults, saving and login persistence,
user isolation, username validation, CSRF rejection, chat availability, budget
warnings, transaction operations, and authenticated navigation. The suite also
checks monthly reports, CSV export, transaction input validation, and budget
validation. All 18 tests passed in the December 1, 2026 local test run. Real market,
NYT, and AI responses still depend on the existing services and credentials.

## Video Tutorial

A video tutorial demonstrating how to download, configure, and run StockWise is included separately in the final Canvas submission.

Video file (found in canvas): `StockwiseHowto_bysahil.mp4`
