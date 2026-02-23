from backend.services.export import export_to_pdf, export_to_docx

# Sample conversation
messages = [
    {"role": "user", "content": "What were total sales in Q1?", "timestamp": "2026-02-23T10:00:00"},
    {"role": "assistant", "content": "Total sales in Q1 were $719,000 across all regions.", "timestamp": "2026-02-23T10:00:15"},
    {"role": "user", "content": "Which region performed best?", "timestamp": "2026-02-23T10:01:00"},
    {"role": "assistant", "content": "North region performed best with $360,000 in sales.", "timestamp": "2026-02-23T10:01:20"},
]

print("Exporting to PDF...")
pdf_path = export_to_pdf(messages, "test_session")
print(f"PDF created: {pdf_path}")

print("Exporting to DOCX...")
docx_path = export_to_docx(messages, "test_session")
print(f"DOCX created: {docx_path}")

print("\nStep 13 done!")