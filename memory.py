"""Conversational memory utilities."""
from __future__ import annotations
from typing import Any, Dict, List, Optional
import re
import pandas as pd

class MemoryManager:
	"""Tracks short-term conversational memory for the session."""
	def __init__(self) -> None:
		self.state: Dict[str, Any] = {
			"recent_entities": [],       # e.g., employee names
			"last_employee_names": [],
			"last_tables": [],          # parsed from SQL
			"last_sql": None,
			"last_columns": [],
		}

	def update_from_sql(self, sql: str) -> None:
		self.state["last_sql"] = sql
		# naive table extraction: words after FROM/JOIN
		tables = re.findall(r"\bFROM\s+([\w\[\]\.]*)|\bJOIN\s+([\w\[\]\.]*)", sql, flags=re.IGNORECASE)
		flat: List[str] = []
		for a, b in tables:
			if a:
				flat.append(a)
			if b:
				flat.append(b)
		self.state["last_tables"] = list(dict.fromkeys([t.split() [0] for t in flat if t]))

	def update_from_dataframe(self, df: Optional[pd.DataFrame]) -> None:
		if df is None or df.empty:
			return
		self.state["last_columns"] = df.columns.tolist()
		# Extract likely employee names
		names: List[str] = []
		first_cols = [c for c in df.columns if c.lower() in ("firstname", "employeefirstname")]
		last_cols = [c for c in df.columns if c.lower() in ("lastname", "employeelastname")]
		if first_cols and last_cols:
			first_col = first_cols[0]
			last_col = last_cols[0]
			for _, row in df.iterrows():
				first = str(row.get(first_col, "")).strip()
				last = str(row.get(last_col, "")).strip()
				if first or last:
					names.append((first + " " + last).strip())
		elif first_cols:
			col = first_cols[0]
			names = [str(v).strip() for v in df[col].dropna().astype(str).head(5).tolist()]
		elif last_cols:
			col = last_cols[0]
			names = [str(v).strip() for v in df[col].dropna().astype(str).head(5).tolist()]
		if names:
			self.state["last_employee_names"] = list(dict.fromkeys(names))[:5]
			self._merge_entities(self.state["last_employee_names"]) 

	def _merge_entities(self, new_entities: List[str]) -> None:
		seen = set(self.state["recent_entities"])
		for e in new_entities:
			if e and e not in seen:
				self.state["recent_entities"].append(e)
				seen.add(e)
		# keep short-term window
		self.state["recent_entities"] = self.state["recent_entities"][-20:]

	def build_context(self) -> str:
		parts: List[str] = []
		if self.state.get("last_employee_names"):
			parts.append(f"Recent employees mentioned: {', '.join(self.state['last_employee_names'])}")
		if self.state.get("last_tables"):
			parts.append(f"Recent tables used: {', '.join(self.state['last_tables'])}")
		if self.state.get("last_columns"):
			sample_cols = ", ".join(self.state["last_columns"][:10])
			parts.append(f"Last result columns: {sample_cols}")
		return "\n".join(parts)
