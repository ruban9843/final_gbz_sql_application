"""SQL query generation using Groq API."""
from groq import Groq
from typing import Optional, Dict, Any
import pandas as pd
from config import Config
from schema_analyzer import SchemaAnalyzer

class QueryGenerator:
	"""Generates SQL queries from natural language using Groq API."""
	
	def __init__(self, schema_analyzer: SchemaAnalyzer):
		self.client = Groq(api_key=Config.GROQ_API_KEY)
		self.schema_analyzer = schema_analyzer
		self.model = "llama-3.3-70b-versatile"  # Fast and capable model
	
	def rewrite_with_context(self, user_query: str, memory_context: str) -> str:
		"""Rewrite a follow-up question into a standalone, explicit request using conversation memory."""
		if not memory_context:
			return user_query
		prompt = f"""You are a helpful assistant. Rewrite the user's question into a standalone, fully-specified query that can be answered with SQL over a company database.

Conversation memory/context:
{memory_context}

User question: {user_query}

Rewrite the question so it is explicit (e.g., replace pronouns like 'he', 'she', 'them', 'last one' with concrete names/dates from context). Return ONLY the rewritten question.
"""
		try:
			resp = self.client.chat.completions.create(
				model=self.model,
				messages=[{"role": "user", "content": prompt}],
				temperature=0.1,
				max_tokens=200,
			)
			rewritten = resp.choices[0].message.content.strip()
			return rewritten or user_query
		except Exception:
			return user_query
	
	def is_database_query(self, user_query: str) -> bool:
		"""Determine if the query is about the database or a general conversation."""
		db_keywords = [
			'employee', 'employees', 'payslip', 'payslips', 'salary', 'salaries',
			'john', 'mary', 'show', 'tell', 'list', 'find', 'search', 'query',
			'database', 'db', 'table', 'tables', 'data', 'information', 'details',
			'who', 'what', 'when', 'where', 'how many', 'count', 'total'
		]
		
		query_lower = user_query.lower()
		
		# Check if query contains database-related keywords
		has_db_keyword = any(keyword in query_lower for keyword in db_keywords)
		
		# Check if it's clearly a general conversation
		conversation_starters = ['hello', 'hi', 'hey', 'thanks', 'thank you', 'bye', 'goodbye']
		is_conversation = any(query_lower.startswith(starter) for starter in conversation_starters)
		
		# Use LLM to determine if it's a database query
		try:
			prompt = f"""Analyze this user query and determine if it's asking about database/company data or just a general conversation.

User query: "{user_query}"

Respond with ONLY "DATABASE" if it's asking about company data, employees, payslips, or anything in the database.
Respond with ONLY "CONVERSATION" if it's a greeting, general chat, or not related to database queries.

Response:"""
			
			response = self.client.chat.completions.create(
				model=self.model,
				messages=[{"role": "user", "content": prompt}],
				temperature=0.1,
				max_tokens=50
			)
			
			result = response.choices[0].message.content.strip().upper()
			return "DATABASE" in result
		except:
			# Fallback: use keyword matching
			return has_db_keyword and not is_conversation
	
	def generate_sql(self, user_query: str, memory_context: str = "") -> Optional[str]:
		"""Generate SQL query from natural language query."""
		# First rewrite with memory context (if any)
		rewritten = self.rewrite_with_context(user_query, memory_context)
		schema_description = self.schema_analyzer.get_schema_description()
		
		system_prompt = """You are a SQL query expert. Your task is to generate SQL Server (MSSQL) queries based on user questions.

CRITICAL RULES:
1. Always use proper SQL Server syntax
2. Use JOINs to connect related tables through foreign keys
3. When a user asks about an entity (like an employee), include related data from foreign key tables
4. ALWAYS use table aliases for ALL columns to avoid duplicate column names
5. Format: TableAlias.ColumnName AS ColumnAlias (e.g., e.FirstName AS EmployeeFirstName, p.BasicSalary AS PayslipBasicSalary)
6. Use meaningful table aliases (e.g., 'e' for employee, 'p' for payslip, 'a' for attendance)
7. Return ONLY the SQL query, no explanations
8. Use SELECT * only when explicitly requested, otherwise specify columns with aliases
9. For names or text searches, use LIKE with wildcards or exact matches as appropriate
10. NEVER select the same column name from multiple tables without aliasing them differently
11. For COMPARISON queries (e.g., "who has higher salary", "compare X and Y"), use WHERE clause with IN or multiple conditions
12. For COMPLEX queries, use appropriate aggregation (SUM, AVG, MAX, MIN, COUNT) when needed
13. For ranking/top queries, use ORDER BY with appropriate sorting and TOP/LIMIT if needed

Examples:
- "tell me john's payslip" → 
  SELECT e.Id AS EmployeeId, e.FirstName, e.LastName, e.BasicSalary AS EmployeeBasicSalary,
         p.Id AS PayslipId, p.BasicSalary AS PayslipBasicSalary, p.GrossPay, p.NetPay, p.PayRun
  FROM TblEmployee e
  INNER JOIN TblPayslip p ON e.Id = p.EmployeeId
  WHERE e.FirstName LIKE '%John%' OR e.LastName LIKE '%John%'

- "who has higher salary john or sarah" →
  SELECT e.Id AS EmployeeId, e.FirstName, e.LastName, e.BasicSalary AS EmployeeBasicSalary
  FROM TblEmployee e
  WHERE e.FirstName IN ('John', 'Sarah') OR e.LastName IN ('John', 'Sarah')
  ORDER BY e.BasicSalary DESC

- "tell about john salary" →
  SELECT e.Id AS EmployeeId, e.FirstName, e.LastName, e.BasicSalary AS EmployeeBasicSalary,
         p.Id AS PayslipId, p.GrossPay, p.NetPay, p.PayRun
  FROM TblEmployee e
  LEFT JOIN TblPayslip p ON e.Id = p.EmployeeId
  WHERE e.FirstName LIKE '%John%' OR e.LastName LIKE '%John%'
  ORDER BY p.PayRun DESC

Generate the SQL query now:"""

		user_prompt = f"""Database Schema:
{schema_description}

Conversation Context (if any):
{memory_context}

User Question (rewritten if needed): {rewritten}

Generate the SQL query to answer this question:"""

		try:
			response = self.client.chat.completions.create(
				model=self.model,
				messages=[
					{"role": "system", "content": system_prompt},
					{"role": "user", "content": user_prompt}
				],
				temperature=0.1,  # Low temperature for consistent SQL generation
				max_tokens=1000
			)
			
			sql_query = response.choices[0].message.content.strip()
			
			# Clean up the SQL query (remove markdown code blocks if any)
			if sql_query.startswith("```sql"):
				sql_query = sql_query[6:]
			if sql_query.startswith("```"):
				sql_query = sql_query[3:]
			if sql_query.endswith("```"):
				sql_query = sql_query[:-3]
			
			return sql_query.strip()
			
		except Exception as e:
			print(f"Error generating SQL: {e}")
			return None
	
	def explain_result(self, query: str, result_df, user_query: str) -> str:
		"""Generate a natural language explanation of the query results."""
		if result_df is None or result_df.empty:
			return "I couldn't find any information matching your request. Could you try rephrasing your question?"
		
		# Create a more readable summary of the data
		result_summary = ""
		if len(result_df) == 1:
			result_summary = "Single record:\n"
			row = result_df.iloc[0]
			for col in result_df.columns:
				val = row[col]
				if pd.notna(val):
					result_summary += f"{col}: {val}\n"
		else:
			result_summary = f"{len(result_df)} records.\n"
			if len(result_df) <= 10:
				# Show key data points
				key_cols = [col for col in result_df.columns if any(keyword in col.lower() for keyword in 
						  ['name', 'first', 'last', 'salary', 'pay', 'amount', 'date', 'time', 'attendance', 'gross', 'net'])]
				if key_cols:
					result_summary += "Key information:\n"
					for idx, row in result_df.head(5).iterrows():
						summary_line = []
						for col in key_cols[:3]:  # Limit to 3 key columns
							if col in row and pd.notna(row[col]):
								summary_line.append(f"{col}={row[col]}")
						if summary_line:
							result_summary += ", ".join(summary_line) + "\n"
		
		prompt = f"""You are an employee assistant chatbot for Greenbotz company. Answer employee questions naturally and conversationally.

User Question: {user_query}

Data retrieved from database:
{result_summary}

Provide a natural, conversational answer as if you're a helpful colleague. 
IMPORTANT RULES:
- NEVER mention "query", "SQL", "database", "result", "found", or technical terms
- Answer directly and naturally (e.g., "John's salary is $4500" not "The query found John's salary is $4500")
- Be friendly and professional
- If comparing multiple items, clearly state who/what has higher/lower values
- Use natural language, not technical jargon
- Keep it concise (2-4 sentences)

Your response:"""

		try:
			response = self.client.chat.completions.create(
				model=self.model,
				messages=[
					{"role": "system", "content": "You are a helpful employee assistant for Greenbotz company. Answer questions naturally and conversationally."},
					{"role": "user", "content": prompt}
				],
				temperature=0.7,  # Higher temperature for more natural responses
				max_tokens=300
			)
			
			return response.choices[0].message.content.strip()
		except Exception as e:
			print(f"Error explaining result: {e}")
			# Fallback to simple explanation
			if len(result_df) == 1:
				return f"I found the information you requested. {len(result_df)} record available."
			else:
				return f"I found {len(result_df)} records matching your request."
	
	def generate_conversation_response(self, user_query: str, chat_history: list = None) -> str:
		"""Generate a conversational response for non-database queries."""
		system_prompt = """You are a helpful and friendly employee assistant chatbot for Greenbotz company. 
You help employees with questions about the company, their colleagues, payroll, attendance, and general inquiries.
Be polite, professional, and concise. If asked about data, guide them to ask specific questions about employees, payslips, or attendance."""
		
		messages = [{"role": "system", "content": system_prompt}]
		
		# Add chat history for context
		if chat_history:
			for question, answer, _, _ in chat_history[-5:]:  # Last 5 exchanges for context
				if answer:
					messages.append({"role": "user", "content": question})
					messages.append({"role": "assistant", "content": answer})
		
		messages.append({"role": "user", "content": user_query})
		
		try:
			response = self.client.chat.completions.create(
				model=self.model,
				messages=messages,
				temperature=0.7,
				max_tokens=300
			)
			
			return response.choices[0].message.content.strip()
		except Exception as e:
			print(f"Error generating conversation response: {e}")
			return "I'm sorry, I'm having trouble responding right now. Please try again."

