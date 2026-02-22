import pdfplumber
import PyPDF2
from typing import Dict, Any, List
import re

class DocumentParser:
    """
    Universal Document Parser for Indian financial documents
    Handles PDFs, extracts text, tables, and structured data
    """
    
    def __init__(self):
        self.supported_formats = ['.pdf', '.docx']
    
    def parse_pdf(self, file_path: str) -> Dict[str, Any]:
        """Parse PDF and extract text and tables"""
        result = {
            'text': '',
            'tables': [],
            'metadata': {},
            'page_count': 0
        }
        
        try:
            # Extract text using PyPDF2
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                result['page_count'] = len(pdf_reader.pages)
                result['metadata'] = pdf_reader.metadata or {}
                
                text_content = []
                for page in pdf_reader.pages:
                    text_content.append(page.extract_text())
                result['text'] = '\n'.join(text_content)
            
            # Extract tables using pdfplumber
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    tables = page.extract_tables()
                    if tables:
                        result['tables'].extend(tables)
        
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def extract_financial_data(self, text: str) -> Dict[str, Any]:
        """Extract financial metrics from text using regex patterns"""
        financial_data = {}
        
        # Common patterns for Indian financial documents
        patterns = {
            'revenue': r'(?:revenue|turnover|sales)[\s:]+₹?\s*([\d,]+(?:\.\d+)?)\s*(?:cr|crore|lakh)?',
            'profit': r'(?:net profit|profit after tax|pat)[\s:]+₹?\s*([\d,]+(?:\.\d+)?)\s*(?:cr|crore|lakh)?',
            'ebitda': r'ebitda[\s:]+₹?\s*([\d,]+(?:\.\d+)?)\s*(?:cr|crore|lakh)?',
            'debt': r'(?:total debt|borrowings)[\s:]+₹?\s*([\d,]+(?:\.\d+)?)\s*(?:cr|crore|lakh)?',
            'net_worth': r'(?:net worth|shareholders equity)[\s:]+₹?\s*([\d,]+(?:\.\d+)?)\s*(?:cr|crore|lakh)?',
        }
        
        for key, pattern in patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value_str = match.group(1).replace(',', '')
                try:
                    financial_data[key] = float(value_str)
                except:
                    pass
        
        return financial_data
    
    def extract_gst_data(self, text: str) -> Dict[str, Any]:
        """Extract GST-specific data from documents"""
        gst_data = {}
        
        # GSTIN pattern
        gstin_pattern = r'\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}[Z]{1}[A-Z\d]{1}'
        gstin_match = re.search(gstin_pattern, text)
        if gstin_match:
            gst_data['gstin'] = gstin_match.group(0)
        
        # Extract GSTR values
        gstr_patterns = {
            'gstr1': r'gstr[-\s]?1[\s:]+₹?\s*([\d,]+(?:\.\d+)?)',
            'gstr3b': r'gstr[-\s]?3b[\s:]+₹?\s*([\d,]+(?:\.\d+)?)',
            'gstr2a': r'gstr[-\s]?2a[\s:]+₹?\s*([\d,]+(?:\.\d+)?)',
        }
        
        for key, pattern in gstr_patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value_str = match.group(1).replace(',', '')
                try:
                    gst_data[key] = float(value_str)
                except:
                    pass
        
        return gst_data
    
    def extract_company_info(self, text: str) -> Dict[str, Any]:
        """Extract company identification information"""
        company_info = {}
        
        # CIN pattern
        cin_pattern = r'[UL]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6}'
        cin_match = re.search(cin_pattern, text)
        if cin_match:
            company_info['cin'] = cin_match.group(0)
        
        # PAN pattern
        pan_pattern = r'[A-Z]{5}\d{4}[A-Z]{1}'
        pan_match = re.search(pan_pattern, text)
        if pan_match:
            company_info['pan'] = pan_match.group(0)
        
        # Company name (usually in first few lines)
        lines = text.split('\n')[:10]
        for line in lines:
            if 'private limited' in line.lower() or 'pvt ltd' in line.lower() or 'limited' in line.lower():
                company_info['company_name'] = line.strip()
                break
        
        return company_info
    
    def parse_bank_statement(self, file_path: str) -> Dict[str, Any]:
        """Parse bank statement and extract transaction data"""
        parsed_data = self.parse_pdf(file_path)
        
        bank_data = {
            'total_receipts': 0.0,
            'total_payments': 0.0,
            'transactions': [],
            'average_balance': 0.0
        }
        
        # Extract from tables if available
        if parsed_data.get('tables'):
            for table in parsed_data['tables']:
                # Look for credit/debit columns
                for row in table:
                    if row and len(row) >= 3:
                        try:
                            # Assuming format: Date | Description | Debit | Credit | Balance
                            if row[2] and str(row[2]).replace(',', '').replace('.', '').isdigit():
                                bank_data['total_payments'] += float(str(row[2]).replace(',', ''))
                            if row[3] and str(row[3]).replace(',', '').replace('.', '').isdigit():
                                bank_data['total_receipts'] += float(str(row[3]).replace(',', ''))
                        except:
                            continue
        
        return bank_data
