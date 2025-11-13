"""Main Streamlit application."""
import streamlit as st
import pandas as pd
from db_connection import DatabaseConnection
from schema_analyzer import SchemaAnalyzer
from query_generator import QueryGenerator
from utils import sanitize_dataframe_for_display
from pdf_export import generate_pdf_report, generate_payslip_pdf, generate_attendance_pdf
from memory import MemoryManager

# Page configuration
st.set_page_config(
	page_title="Company Database Chatbot",
	page_icon="💬",
	layout="wide"
)

# Initialize session state
if "db" not in st.session_state:
	st.session_state.db = None
if "schema_analyzer" not in st.session_state:
	st.session_state.schema_analyzer = None
if "query_generator" not in st.session_state:
	st.session_state.query_generator = None
if "chat_history" not in st.session_state:
	st.session_state.chat_history = []
if "memory" not in st.session_state:
	st.session_state.memory = MemoryManager()

def initialize_components():
	"""Initialize database connection and related components."""
	if st.session_state.db is None:
		with st.spinner("Connecting to database..."):
			st.session_state.db = DatabaseConnection()
			if st.session_state.db.connect():
				st.session_state.schema_analyzer = SchemaAnalyzer(st.session_state.db)
				st.session_state.query_generator = QueryGenerator(st.session_state.schema_analyzer)
				st.success("✅ Connected to database!")
				return True
			else:
				st.error("❌ Failed to connect to database. Please check your configuration.")
				return False
	return True

def main():
	"""Main application function."""
	st.title("🏢 Greenbotz Employee Assistant")
	st.markdown("Ask me anything about employees, payslips, attendance, or company data!")
	
	# Sidebar for configuration
	with st.sidebar:
		st.header("Configuration")
		st.info("Make sure your .env file is configured with:")
		st.code("""
DB_SERVER=localhost
DB_DATABASE=YourDatabase
DB_USER=YourUsername
DB_PASSWORD=YourPassword
GROQ_API_KEY=your_api_key
		""")
		
		if st.button("🔄 Reconnect Database"):
			st.session_state.db = None
			st.session_state.schema_analyzer = None
			st.session_state.query_generator = None
			st.session_state.memory = MemoryManager()
			st.rerun()
		
		# Show schema info
		if st.session_state.schema_analyzer:
			with st.expander("📊 Database Schema"):
				schema = st.session_state.schema_analyzer.analyze_schema()
				tables = list(schema["tables"].keys())
				st.write(f"**Tables:** {len(tables)}")
				for table in tables:
					col_count = len(schema["tables"][table]["columns"])
					fk_count = len(schema["foreign_keys"][table]["references"])
					ref_count = len(schema["foreign_keys"][table]["referenced_by"])
					st.write(f"- {table} ({col_count} columns, {fk_count} FKs out, {ref_count} refs in)")
	
	# Initialize components
	if not initialize_components():
		st.stop()
	
	# Chat interface
	st.header("💬 Ask a Question")
	
	# Display chat history
	for i, (question, answer, df, sql) in enumerate(st.session_state.chat_history):
		with st.chat_message("user"):
			st.write(f"**Q:** {question}")
		
		with st.chat_message("assistant"):
			st.write(f"**A:** {answer}")
			if sql:
				with st.expander("🔍 View SQL Query"):
					st.code(sql, language="sql")
			if df is not None and not df.empty:
				st.dataframe(df, use_container_width=True)
				
				# PDF Export Button
				query_lower = question.lower()
				is_payslip = 'payslip' in query_lower
				is_attendance = 'attendance' in query_lower or 'attend' in query_lower
				
				# Determine employee name if available
				employee_name = ""
				if 'EmployeeFirstName' in df.columns and 'EmployeeLastName' in df.columns:
					first_row = df.iloc[0]
					employee_name = f"{first_row.get('EmployeeFirstName', '')} {first_row.get('EmployeeLastName', '')}".strip()
				elif 'FirstName' in df.columns and 'LastName' in df.columns:
					first_row = df.iloc[0]
					employee_name = f"{first_row.get('FirstName', '')} {first_row.get('LastName', '')}".strip()
				
				# PDF Export Button
				if is_payslip:
					pdf_buffer = generate_payslip_pdf(df, employee_name)
					st.download_button(
						label="📄 Download Payslip PDF",
						data=pdf_buffer,
						file_name=f"payslip_{employee_name.replace(' ', '_')}_{pd.Timestamp.now().strftime('%Y%m%d')}.pdf",
						mime="application/pdf",
						key=f"payslip_pdf_{i}"
					)
				elif is_attendance:
					pdf_buffer = generate_attendance_pdf(df, employee_name)
					st.download_button(
						label="📄 Download Attendance PDF",
						data=pdf_buffer,
						file_name=f"attendance_{employee_name.replace(' ', '_')}_{pd.Timestamp.now().strftime('%Y%m%d')}.pdf",
						mime="application/pdf",
						key=f"attendance_pdf_{i}"
					)
				else:
					pdf_buffer = generate_pdf_report(df, title="Database Report", query=question, explanation=answer)
					st.download_button(
						label="📄 Download Report PDF",
						data=pdf_buffer,
						file_name=f"report_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.pdf",
						mime="application/pdf",
						key=f"report_pdf_{i}"
					)
		
		st.divider()
	
	# Query input
	user_query = st.chat_input("Ask about employees, payslips, or just chat...")
	
	if user_query:
		# Add user message to history
		st.session_state.chat_history.append((user_query, None, None, None))
		
		# Determine if it's a database query or conversation
		with st.spinner("Analyzing your query..."):
			is_db_query = st.session_state.query_generator.is_database_query(user_query)
		
		if is_db_query:
			# Build conversational memory context
			memory_context = st.session_state.memory.build_context()
			# Process database query with context-aware rewrite
			with st.spinner("Generating SQL query..."):
				sql_query = st.session_state.query_generator.generate_sql(user_query, memory_context)
			
			if sql_query:
				with st.spinner("Executing query..."):
					result_df = st.session_state.db.execute_query(sql_query)
				
				if result_df is not None:
					# Fix duplicate columns
					result_df = sanitize_dataframe_for_display(result_df)
					# Update memory from SQL + DataFrame
					st.session_state.memory.update_from_sql(sql_query)
					st.session_state.memory.update_from_dataframe(result_df)
					
					# Generate explanation
					with st.spinner("Generating answer..."):
						explanation = st.session_state.query_generator.explain_result(
							sql_query, result_df, user_query
						)
					
					# Update chat history
					st.session_state.chat_history[-1] = (user_query, explanation, result_df, sql_query)
					
					# Display results
					with st.chat_message("user"):
						st.write(f"**Q:** {user_query}")
					
					with st.chat_message("assistant"):
						st.write(f"**A:** {explanation}")
						with st.expander("🔍 View SQL Query"):
							st.code(sql_query, language="sql")
						if result_df is not None and not result_df.empty:
							st.dataframe(result_df, use_container_width=True)
							
							# PDF Export Button
							query_lower = user_query.lower()
							is_payslip = 'payslip' in query_lower
							is_attendance = 'attendance' in query_lower or 'attend' in query_lower
							
							# Determine employee name if available
							employee_name = ""
							if 'EmployeeFirstName' in result_df.columns and 'EmployeeLastName' in result_df.columns:
								first_row = result_df.iloc[0]
								employee_name = f"{first_row.get('EmployeeFirstName', '')} {first_row.get('EmployeeLastName', '')}".strip()
							elif 'FirstName' in result_df.columns and 'LastName' in result_df.columns:
								first_row = result_df.iloc[0]
								employee_name = f"{first_row.get('FirstName', '')} {first_row.get('LastName', '')}".strip()
							
							# Create download button
							if is_payslip:
								pdf_buffer = generate_payslip_pdf(result_df, employee_name)
								st.download_button(
									label="📄 Download Payslip PDF",
									data=pdf_buffer,
									file_name=f"payslip_{employee_name.replace(' ', '_') if employee_name else 'report'}_{pd.Timestamp.now().strftime('%Y%m%d')}.pdf",
									mime="application/pdf",
									key="payslip_pdf_current"
								)
							elif is_attendance:
								pdf_buffer = generate_attendance_pdf(result_df, employee_name)
								st.download_button(
									label="📄 Download Attendance PDF",
									data=pdf_buffer,
									file_name=f"attendance_{employee_name.replace(' ', '_') if employee_name else 'report'}_{pd.Timestamp.now().strftime('%Y%m%d')}.pdf",
									mime="application/pdf",
									key="attendance_pdf_current"
								)
							else:
								pdf_buffer = generate_pdf_report(result_df, title="Database Report", query=user_query, explanation=explanation)
								st.download_button(
									label="📄 Download Report PDF",
									data=pdf_buffer,
									file_name=f"report_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.pdf",
									mime="application/pdf",
									key="report_pdf_current"
								)
						else:
							st.info("Query executed successfully but returned no results.")
				else:
					error_msg = "Error executing the query. Please check the SQL syntax or try rephrasing your question."
					st.session_state.chat_history[-1] = (user_query, error_msg, None, sql_query)
					st.error(error_msg)
					with st.expander("🔍 View SQL Query"):
						st.code(sql_query, language="sql")
			else:
				error_msg = "Could not generate SQL query. Please try rephrasing your question."
				st.session_state.chat_history[-1] = (user_query, error_msg, None, None)
				st.error(error_msg)
		else:
			# Handle normal conversation
			with st.spinner("Thinking..."):
				conversation_response = st.session_state.query_generator.generate_conversation_response(
					user_query, st.session_state.chat_history[:-1]  # Exclude current query
				)
			
			# Update chat history
			st.session_state.chat_history[-1] = (user_query, conversation_response, None, None)
			
			# Display conversation
			with st.chat_message("user"):
				st.write(f"**Q:** {user_query}")
			
			with st.chat_message("assistant"):
				st.write(f"**A:** {conversation_response}")
		
		st.rerun()

if __name__ == "__main__":
	main()

