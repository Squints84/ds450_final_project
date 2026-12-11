# DS450 Final Project

A starter interactive web application built with [Plotly Dash](https://dash.plotly.com/).

## Project Structure

```text
.
├── app.py             # Main Dash application and callbacks
├── assets/
│   └── style.css      # Custom styles automatically loaded by Dash
├── requirements.txt   # Python dependencies
├── .gitignore
└── README.md
```

## Getting Started

1. Create and activate a virtual environment:

   **Windows (PowerShell):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS / Linux:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Run the app:

   ```bash
   python app.py
   ```

4. Open `http://127.0.0.1:8050` in your browser.
