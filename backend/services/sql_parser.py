import logging
import re
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List, Optional

# Setup logger
logger = logging.getLogger(__name__)

UPLOADS_FOLDER = "data/uploads"

# Extended keywords — covers sales, inventory, grocery data
ANALYTICAL_KEYWORDS = [
    "total", "sum", "average", "avg", "count", "maximum", "minimum",
    "max", "min", "top", "bottom", "highest", "lowest", "best", "worst",
    "by region", "by product", "by month", "by category", "by sales",
    "group by", "breakdown", "compare", "ranking", "rank",
    "how many", "how much", "price", "quantity", "stock", "inventory",
    "revenue", "profit", "cost", "sales amount", "units", "rows",
    "show me", "list", "give me", "first", "last", "all",
    "grocery", "item", "product", "category", "supplier", "expiry",
    "expensive", "cheapest", "most", "least", "popular",
]


def is_analytical_query(question: str) -> bool:
    """Detect if a question needs SQL-style data analysis."""
    question_lower = question.lower()
    for keyword in ANALYTICAL_KEYWORDS:
        if keyword in question_lower:
            logger.info(f"Analytical query detected — keyword: '{keyword}'")
            return True
    return False


def load_dataframes() -> Dict[str, pd.DataFrame]:
    """Load all CSV and Excel files from uploads folder into DataFrames."""
    dataframes = {}
    uploads = Path(UPLOADS_FOLDER)

    if not uploads.exists():
        return dataframes

    for file in uploads.iterdir():
        try:
            if file.suffix.lower() == ".csv":
                df = pd.read_csv(file, encoding="utf-8", encoding_errors="replace")
                dataframes[file.name] = df
                logger.info(f"Loaded CSV: {file.name} — {len(df)} rows")

            elif file.suffix.lower() in {".xlsx", ".xls"}:
                df = pd.read_excel(file)
                dataframes[file.name] = df
                logger.info(f"Loaded Excel: {file.name} — {len(df)} rows")

        except Exception as e:
            logger.error(f"Error loading {file.name}: {e}")

    return dataframes


def get_numeric_columns(df: pd.DataFrame) -> List[str]:
    """Get all numeric columns from a DataFrame."""
    return df.select_dtypes(include=["number"]).columns.tolist()


def get_text_columns(df: pd.DataFrame) -> List[str]:
    """Get all text columns from a DataFrame."""
    return df.select_dtypes(include=["object"]).columns.tolist()


def is_value_column(col: str) -> bool:
    """
    Check if a column is a value/amount column.
    Covers sales, inventory, grocery and general business data.
    """
    keywords = [
        "sale", "revenue", "amount", "profit", "cost", "price",
        "quantity", "stock", "unit", "inventory", "total", "value",
        "weight", "count", "number", "qty", "volume", "margin",
    ]
    return any(k in col.lower() for k in keywords)


def run_analytical_query(question: str) -> Dict[str, Any]:
    """
    Run SQL-style analysis on uploaded data files.
    Returns structured results with a human-readable summary.
    """
    question_lower = question.lower()
    dataframes = load_dataframes()

    if not dataframes:
        return {
            "success": False,
            "message": "No CSV or Excel files found. Please upload data files first.",
            "data": None,
        }

    results = []

    for file_name, df in dataframes.items():
        numeric_cols = get_numeric_columns(df)
        text_cols = get_text_columns(df)

        if not numeric_cols and not text_cols:
            continue

        file_result = {"file": file_name, "analyses": []}

        # --- ROW COUNT ---
        if any(k in question_lower for k in ["how many rows", "count rows", "total rows", "all rows"]):
            file_result["analyses"].append({
                "type": "count",
                "value": len(df),
                "summary": f"Total rows in {file_name}: {len(df):,}",
            })

        # --- SHOW FIRST N ROWS ---
        first_match = re.search(r"first\s+(\d+)\s+rows?", question_lower)
        if first_match or "first 10" in question_lower or "show me" in question_lower:
            n = int(first_match.group(1)) if first_match else 10
            preview = df.head(n).to_string(index=False)
            file_result["analyses"].append({
                "type": "preview",
                "value": preview,
                "summary": f"First {n} rows from {file_name}:\n{preview}",
            })

        # --- TOTAL / SUM ---
        if any(k in question_lower for k in ["total", "sum"]):
            for col in numeric_cols:
                if is_value_column(col):
                    total = df[col].sum()
                    file_result["analyses"].append({
                        "type": "total",
                        "column": col,
                        "value": round(total, 2),
                        "summary": f"Total {col}: {total:,.2f}",
                    })

        # --- AVERAGE ---
        if any(k in question_lower for k in ["average", "avg", "mean"]):
            for col in numeric_cols:
                if is_value_column(col):
                    avg = df[col].mean()
                    file_result["analyses"].append({
                        "type": "average",
                        "column": col,
                        "value": round(avg, 2),
                        "summary": f"Average {col}: {avg:,.2f}",
                    })

        # --- TOP N ---
        top_match = re.search(r"top\s+(\d+)", question_lower)
        if top_match:
            n = int(top_match.group(1))
            for col in numeric_cols:
                if is_value_column(col):
                    top_rows = df.nlargest(n, col)
                    label_col = text_cols[0] if text_cols else df.columns[0]
                    top_list = top_rows[[label_col, col]].to_dict("records")
                    file_result["analyses"].append({
                        "type": f"top_{n}",
                        "column": col,
                        "value": top_list,
                        "summary": f"Top {n} by {col}:\n" + "\n".join(
                            f"  {i+1}. {r[label_col]}: {r[col]:,.2f}"
                            for i, r in enumerate(top_list)
                        ),
                    })

        # --- BOTTOM N / CHEAPEST ---
        bottom_match = re.search(r"bottom\s+(\d+)", question_lower)
        if bottom_match or any(k in question_lower for k in ["cheapest", "lowest", "least"]):
            n = int(bottom_match.group(1)) if bottom_match else 5
            for col in numeric_cols:
                if is_value_column(col):
                    bottom_rows = df.nsmallest(n, col)
                    label_col = text_cols[0] if text_cols else df.columns[0]
                    bottom_list = bottom_rows[[label_col, col]].to_dict("records")
                    file_result["analyses"].append({
                        "type": f"bottom_{n}",
                        "column": col,
                        "value": bottom_list,
                        "summary": f"Bottom {n} by {col}:\n" + "\n".join(
                            f"  {i+1}. {r[label_col]}: {r[col]:,.2f}"
                            for i, r in enumerate(bottom_list)
                        ),
                    })

        # --- GROUP BY ---
        if any(k in question_lower for k in [
            "by region", "by product", "by category", "by month",
            "breakdown", "group", "by supplier", "by item", "by type"
        ]):
            for text_col in text_cols:
                for num_col in numeric_cols:
                    if is_value_column(num_col):
                        grouped = df.groupby(text_col)[num_col].sum().reset_index()
                        grouped = grouped.sort_values(num_col, ascending=False)
                        group_list = grouped.head(10).to_dict("records")
                        file_result["analyses"].append({
                            "type": "group_by",
                            "group_column": text_col,
                            "value_column": num_col,
                            "value": group_list,
                            "summary": f"{num_col} by {text_col}:\n" + "\n".join(
                                f"  {r[text_col]}: {r[num_col]:,.2f}"
                                for r in group_list
                            ),
                        })
                        break

        # --- MAXIMUM ---
        if any(k in question_lower for k in ["maximum", "highest", "most expensive", "max", "most"]):
            for col in numeric_cols:
                if is_value_column(col):
                    max_val = df[col].max()
                    max_row = df[df[col] == max_val].iloc[0]
                    label_col = text_cols[0] if text_cols else df.columns[0]
                    file_result["analyses"].append({
                        "type": "maximum",
                        "column": col,
                        "value": round(max_val, 2),
                        "summary": f"Highest {col}: {max_val:,.2f} ({max_row[label_col] if label_col in max_row else ''})",
                    })

        # --- MINIMUM ---
        if any(k in question_lower for k in ["minimum", "lowest price", "cheapest", "min", "least expensive"]):
            for col in numeric_cols:
                if is_value_column(col):
                    min_val = df[col].min()
                    min_row = df[df[col] == min_val].iloc[0]
                    label_col = text_cols[0] if text_cols else df.columns[0]
                    file_result["analyses"].append({
                        "type": "minimum",
                        "column": col,
                        "value": round(min_val, 2),
                        "summary": f"Lowest {col}: {min_val:,.2f} ({min_row[label_col] if label_col in min_row else ''})",
                    })

        # --- COLUMN NAMES (what data do you have) ---
        if any(k in question_lower for k in ["what columns", "what data", "what fields", "structure"]):
            file_result["analyses"].append({
                "type": "columns",
                "value": df.columns.tolist(),
                "summary": f"Columns in {file_name}:\n" + "\n".join(
                    f"  • {col} ({df[col].dtype})" for col in df.columns
                ),
            })

        if file_result["analyses"]:
            results.append(file_result)

    if not results:
        return {
            "success": False,
            "message": "Could not find relevant data for this query. Try asking about totals, averages, or top products.",
            "data": None,
        }

    # Build human readable summary
    summary_lines = []
    for r in results:
        summary_lines.append(f"📊 From {r['file']}:")
        for analysis in r["analyses"]:
            summary_lines.append(f"{analysis['summary']}")

    return {
        "success": True,
        "message": "\n".join(summary_lines),
        "data": results,
    }