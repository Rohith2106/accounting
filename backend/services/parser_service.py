"""Text extraction utilities for parsing receipt data."""
import re
import dateparser
from typing import Optional
from datetime import datetime, timedelta


def extract_vendor(text: str) -> Optional[str]:
    """Extract vendor/merchant name from OCR text."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    
    # Skip common headers
    headers = {"receipt", "invoice", "bill to", "ship to", "qty", "description", "unit price", "amount", "total"}
    
    # Look for company indicators
    company_tokens = (" inc", " llc", " ltd", " co.", " corporation", " corp", " company")
    
    # Check first 25 lines for vendor
    for line in lines[:25]:
        lower_line = line.lower()
        if any(h in lower_line for h in headers):
            continue
        if any(tok in lower_line for tok in company_tokens):
            return line
        
        # If line looks like a company name (not all caps, has some letters)
        if len(line) > 3 and not line.isupper() and line.lower() not in headers:
            return line
    
    # Fallback: return first non-header line
    for line in lines[:10]:
        if len(line) > 3 and line.lower() not in headers:
            return line
    
    return None


def extract_date(text: str) -> Optional[str]:
    """Extract date from OCR text with improved pattern matching."""
    # Expanded date patterns
    date_patterns = [
        r"\d{1,2}[\-/]\d{1,2}[\-/]\d{2,4}",  # MM/DD/YYYY or DD/MM/YYYY
        r"\d{4}[\-/]\d{1,2}[\-/]\d{1,2}",   # YYYY/MM/DD
        r"\d{1,2}\s+\w+\s+\d{4}",            # DD Month YYYY
        r"\w+\s+\d{1,2},?\s+\d{4}",         # Month DD, YYYY or Month DD YYYY
        r"\d{1,2}\.\d{1,2}\.\d{2,4}",       # DD.MM.YYYY
        r"\d{4}\.\d{1,2}\.\d{1,2}",        # YYYY.MM.DD
        r"\d{1,2}-\d{1,2}-\d{2,4}",         # DD-MM-YYYY
    ]
    
    dates_found = []
    
    # Look for labeled dates first (invoice date, receipt date, transaction date, etc.)
    labeled_pattern = r"(?i)(invoice\s*date|receipt\s*date|transaction\s*date|date\s*:?\s*|purchase\s*date|order\s*date|sale\s*date)[\s:]*([^\n]{0,50})"
    for match in re.finditer(labeled_pattern, text):
        segment = match.group(2) if match.lastindex else text[match.start():match.end() + 50]
        for pattern in date_patterns:
            date_match = re.search(pattern, segment)
            if date_match:
                dates_found.append((date_match.group(0), segment))
    
    # Look for generic date patterns anywhere in text (but skip "due date", phone numbers, etc.)
    for pattern in date_patterns:
        for match in re.finditer(pattern, text):
            date_str = match.group(0)
            # Get context around the match
            start = max(0, match.start() - 30)
            end = min(len(text), match.end() + 30)
            context = text[start:end].lower()
            
            # Skip if it's a "due date", phone number, or other non-date
            if any(word in context for word in ["due", "phone", "fax", "tel", "extension"]):
                continue
            
            # Skip if looks like a price (has $ before or after)
            price_context = text[max(0, match.start() - 5):match.end() + 5]
            if "$" in price_context:
                continue
            
            # Skip if looks like a time (has : before or after)
            time_context = text[max(0, match.start() - 3):match.end() + 3]
            if ":" in time_context and any(char.isdigit() for char in time_context):
                # Check if it's actually a time (HH:MM format)
                time_match = re.search(r"\d{1,2}:\d{2}", time_context)
                if time_match and abs(time_match.start() - (match.start() - start)) < 5:
                    continue
            
            dates_found.append((date_str, text[start:end]))
    
    # Try to parse dates in order of preference
    now = datetime.now()
    for date_str, context in dates_found:
        try:
            # Try with multiple date orders
            for date_order in ["MDY", "DMY", "YMD"]:
                dt = dateparser.parse(
                    date_str,
                    settings={
                        "PREFER_DAY_OF_MONTH": "first",
                        "PREFER_DATES_FROM": "past",
                        "DATE_ORDER": date_order,
                        "STRICT_PARSING": False,
                    },
                )
                if dt:
                    # Validate it's a reasonable date (not too far in future, not too old)
                    if dt < now and dt > now - timedelta(days=3650):  # Within last 10 years
                        return dt.date().isoformat()
        except Exception:
            continue
    
    # More aggressive fallback: try parsing any line that might contain a date
    lines = text.splitlines()
    for line in lines[:30]:  # Check first 30 lines
        line = line.strip()
        if len(line) < 5:
            continue
        
        # Skip lines that are clearly not dates
        if any(word in line.lower() for word in ["total", "amount", "subtotal", "tax", "discount"]):
            continue
        
        # Try dateparser on the whole line
        try:
            dt = dateparser.parse(
                line,
                settings={
                    "PREFER_DATES_FROM": "past",
                    "STRICT_PARSING": False,
                },
            )
            if dt:
                if dt < now and dt > now - timedelta(days=3650):
                    return dt.date().isoformat()
        except Exception:
            continue
    
    return None


def extract_amount(text: str) -> Optional[float]:
    """Extract total amount/price from OCR text."""
    # Look for dollar amounts with 2 decimal places
    money_patterns = [
        r"\$\s*([\d,]+\.\d{2})",  # $123.45
        r"([\d,]+\.\d{2})",       # 123.45
    ]
    
    amounts = []
    
    # Find all money amounts
    for pattern in money_patterns:
        for match in re.finditer(pattern, text):
            try:
                amount_str = match.group(1) if match.lastindex else match.group(0)
                amount = float(amount_str.replace(",", ""))
                amounts.append(amount)
            except (ValueError, AttributeError):
                continue
    
    # Look for labeled totals
    total_labels = ["total", "amount due", "balance", "subtotal"]
    for label in total_labels:
        pattern = rf"(?i){label}\s*[:\-]?\s*\$?\s*([\d,]+\.?\d*)"
        match = re.search(pattern, text)
        if match:
            try:
                amount = float(match.group(1).replace(",", ""))
                amounts.append(amount)
            except ValueError:
                continue
    
    if amounts:
        # Return the largest amount (likely the total)
        return max(amounts)
    
    return None
