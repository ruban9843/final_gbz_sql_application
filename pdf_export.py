"""PDF export utility for generating payslips and attendance reports."""
from io import BytesIO
from datetime import datetime
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_LEFT

def generate_pdf_report(df: pd.DataFrame, title: str = "Report", query: str = "", explanation: str = "") -> BytesIO:
    """
    Generate a PDF report from a DataFrame.
    
    Args:
        df: DataFrame to export
        title: Report title
        query: Original user query
        explanation: AI explanation of the results
        
    Returns:
        BytesIO object containing the PDF
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#1f77b4'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#333333'),
        spaceAfter=12,
        spaceBefore=12
    )
    
    normal_style = styles['Normal']
    normal_style.fontSize = 10
    normal_style.leading = 12
    
    # Title
    elements.append(Paragraph(title, title_style))
    elements.append(Spacer(1, 0.2*inch))
    
    # Report metadata
    metadata = [
        f"<b>Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"<b>Query:</b> {query}" if query else "",
        f"<b>Total Records:</b> {len(df)}"
    ]
    for meta in metadata:
        if meta:
            elements.append(Paragraph(meta, normal_style))
    
    elements.append(Spacer(1, 0.2*inch))
    
    # Explanation if provided
    if explanation:
        elements.append(Paragraph("<b>Summary:</b>", heading_style))
        elements.append(Paragraph(explanation, normal_style))
        elements.append(Spacer(1, 0.2*inch))
    
    # Prepare data for table
    # Convert DataFrame to list of lists
    data = [df.columns.tolist()]  # Header row
    
    # Add data rows (limit to reasonable number for PDF)
    max_rows = 100  # Limit rows to prevent huge PDFs
    for idx, row in df.head(max_rows).iterrows():
        # Convert each cell to string and handle None values
        data.append([str(val) if pd.notna(val) else '' for val in row])
    
    if len(df) > max_rows:
        data.append([f"... and {len(df) - max_rows} more rows", ""] + [""] * (len(df.columns) - 2))
    
    # Create table
    table = Table(data)
    
    # Apply table styles
    table_style = TableStyle([
        # Header row
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('TOPPADDING', (0, 0), (-1, 0), 12),
        
        # Data rows
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F2F2F2')]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ])
    
    table.setStyle(table_style)
    elements.append(table)
    
    # Footer note if rows were truncated
    if len(df) > max_rows:
        elements.append(Spacer(1, 0.1*inch))
        elements.append(Paragraph(
            f"<i>Note: Only first {max_rows} rows are shown. Total records: {len(df)}</i>",
            ParagraphStyle('Note', parent=normal_style, fontSize=8, textColor=colors.grey)
        ))
    
    # Build PDF
    doc.build(elements)
    
    buffer.seek(0)
    return buffer

def generate_payslip_pdf(df: pd.DataFrame, employee_name: str = "") -> BytesIO:
    """Generate a formatted payslip PDF from DataFrame."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
    
    elements = []
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'PayslipTitle',
        parent=styles['Heading1'],
        fontSize=20,
        textColor=colors.HexColor('#1f77b4'),
        spaceAfter=20,
        alignment=TA_CENTER
    )
    
    # Title
    title = f"PAYSLIP{' - ' + employee_name if employee_name else ''}"
    elements.append(Paragraph(title, title_style))
    elements.append(Spacer(1, 0.3*inch))
    
    # Generate table from DataFrame
    data = [df.columns.tolist()]
    for _, row in df.iterrows():
        data.append([str(val) if pd.notna(val) else '' for val in row])
    
    table = Table(data)
    table_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F2F2F2')]),
    ])
    
    table.setStyle(table_style)
    elements.append(table)
    elements.append(Spacer(1, 0.2*inch))
    elements.append(Paragraph(
        f"<i>Generated on: {datetime.now().strftime('%B %d, %Y at %H:%M:%S')}</i>",
        ParagraphStyle('Footer', parent=styles['Normal'], fontSize=9, alignment=TA_CENTER)
    ))
    
    doc.build(elements)
    buffer.seek(0)
    return buffer

def generate_attendance_pdf(df: pd.DataFrame, employee_name: str = "") -> BytesIO:
    """Generate a formatted attendance report PDF from DataFrame."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
    
    elements = []
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'AttendanceTitle',
        parent=styles['Heading1'],
        fontSize=20,
        textColor=colors.HexColor('#1f77b4'),
        spaceAfter=20,
        alignment=TA_CENTER
    )
    
    # Title
    title = f"ATTENDANCE REPORT{' - ' + employee_name if employee_name else ''}"
    elements.append(Paragraph(title, title_style))
    elements.append(Spacer(1, 0.3*inch))
    
    # Generate table from DataFrame
    data = [df.columns.tolist()]
    for _, row in df.iterrows():
        data.append([str(val) if pd.notna(val) else '' for val in row])
    
    table = Table(data)
    table_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F2F2F2')]),
    ])
    
    table.setStyle(table_style)
    elements.append(table)
    elements.append(Spacer(1, 0.2*inch))
    elements.append(Paragraph(
        f"<i>Generated on: {datetime.now().strftime('%B %d, %Y at %H:%M:%S')}</i>",
        ParagraphStyle('Footer', parent=styles['Normal'], fontSize=9, alignment=TA_CENTER)
    ))
    
    doc.build(elements)
    buffer.seek(0)
    return buffer

