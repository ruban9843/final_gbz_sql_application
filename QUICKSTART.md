# Quick Start Guide

## Step 1: Install uv
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Step 2: Create .env file
Copy this template and fill in your values:

```bash
cat > .env << EOF
DB_SERVER=localhost
DB_DATABASE=YourDatabaseName
DB_USER=YourUsername
DB_PASSWORD=YourPassword
DB_DRIVER=ODBC Driver 17 for SQL Server
GROQ_API_KEY=your_groq_api_key_here
EOF
```

## Step 3: Install dependencies
```bash
uv sync
```

## Step 4: Run the app
```bash
uv run streamlit run app.py
```

## Step 5: Open your browser
Navigate to http://localhost:8501 and start asking questions!

## Example Questions to Try
- "Show me all employees"
- "Tell me John's payslip"
- "What employees do we have?"
- "Show employees with their payslip information"

