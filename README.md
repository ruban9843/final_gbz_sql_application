# MSSQL Company Database Chatbot

A chatbot interface to query your company's MSSQL database using natural language. The system understands foreign key relationships and can retrieve related data across tables (e.g., employee information along with their payslips).

## Features

- 🔗 **Database Connection**: Connect to local MSSQL database
- 🤖 **Natural Language Queries**: Ask questions in plain English
- 🔑 **Foreign Key Awareness**: Automatically handles relationships between tables (e.g., TblEmployee → TblPayslip)
- 💬 **Streamlit UI**: Beautiful and intuitive chat interface
- 🚀 **Groq API**: Fast LLM-powered SQL generation
- 📊 **Table Results**: View query results in formatted tables

## Prerequisites

- Python 3.10 or higher
- [uv](https://github.com/astral-sh/uv) package manager
- MSSQL Server (local or accessible)
- ODBC Driver for SQL Server (install from Microsoft)
- Groq API key (get one at https://console.groq.com/)

## Installation

1. **Install uv** (if not already installed):
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. **Install dependencies**:
   ```bash
   uv sync
   ```

3. **Configure environment**:
   Create a `.env` file in the project root:
   ```env
   DB_SERVER=localhost
   DB_DATABASE=YourDatabaseName
   DB_USER=YourUsername
   DB_PASSWORD=YourPassword
   DB_DRIVER=ODBC Driver 17 for SQL Server
   GROQ_API_KEY=your_groq_api_key_here
   ```

## Usage

1. **Start the Streamlit app**:
   ```bash
   uv run streamlit run app.py
   ```

2. **Open your browser** to the URL shown (typically http://localhost:8501)

3. **Ask questions** like:
   - "Tell me John's payslip"
   - "Show me all employees and their payslips"
   - "What is the salary information for employees?"
   - "List employees in the IT department"

## Project Structure

```
.
├── app.py                 # Main Streamlit application
├── config.py              # Configuration management
├── db_connection.py       # Database connection and queries
├── schema_analyzer.py     # Database schema analysis
├── query_generator.py     # SQL query generation using Groq
├── pyproject.toml         # Project dependencies (uv)
├── .env                   # Environment variables (create this)
└── README.md              # This file
```

## How It Works

1. **Schema Analysis**: On startup, the system analyzes your database schema including:
   - All tables and columns
   - Foreign key relationships
   - Table relationships

2. **Query Understanding**: When you ask a question:
   - The Groq LLM receives your question + database schema
   - It generates an appropriate SQL query with JOINs for related tables
   - The query handles foreign key relationships automatically

3. **Execution & Display**:
   - The SQL query is executed against your MSSQL database
   - Results are displayed in a formatted table
   - A natural language explanation is provided

## Example Queries

- **Simple**: "Show me all employees"
- **With Foreign Keys**: "Tell me John's payslip" (automatically joins TblEmployee with TblPayslip)
- **Complex**: "Show me employees with their payslips and total salary"

## Architecture Decision: No Agents Needed

For this use case, we're using a **direct LLM approach** rather than agent frameworks like CrewAI because:

✅ **Simpler**: Single-step process (question → SQL → results)  
✅ **Faster**: No multi-agent coordination overhead  
✅ **Sufficient**: Groq's LLM can handle SQL generation directly  
✅ **Easier to Debug**: Clear flow from input to output  
✅ **Cost-Effective**: Fewer API calls  

**When to consider CrewAI/agents:**
- Multi-step workflows requiring different specialists
- Complex reasoning chains
- Need for tool usage (web search, file operations, etc.)
- Multi-agent collaboration scenarios

For database querying, the direct approach is more efficient!

## Troubleshooting

### Database Connection Issues
- Ensure ODBC Driver is installed: `odbcinst -j` (Linux) or check Windows ODBC Data Sources
- Verify connection string in `.env`
- Check firewall settings if connecting to remote server

### SQL Generation Issues
- Rephrase your question more clearly
- Check the generated SQL in the expandable section
- Ensure table/column names match your actual database

### Groq API Issues
- Verify your API key is correct
- Check API quota/rate limits
- Try a different Groq model if needed (edit `query_generator.py`)

## License

MIT

