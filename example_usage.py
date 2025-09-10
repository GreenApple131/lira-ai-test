#!/usr/bin/env python3
"""
Example usage of the Lira AI Document Processing System

This script demonstrates how to use the extractor with OpenAI API
to process real PDF documents according to JSON schemas.
No sample text - only real file processing with OCR capabilities.
"""

import json
import os
import PyPDF2
from pdf2image import convert_from_path
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter
from openai import OpenAI
from extractor import extract, ExtractionError

def enhance_image_for_ocr(image):
    """Enhance image for better OCR results."""
    try:
        # Convert to grayscale
        if image.mode != 'L':
            image = image.convert('L')
        
        # Enhance contrast
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(2.0)
        
        # Enhance sharpness
        enhancer = ImageEnhance.Sharpness(image)
        image = enhancer.enhance(2.0)
        
        # Apply noise reduction filter
        image = image.filter(ImageFilter.MedianFilter(size=3))
        
        return image
    except Exception as e:
        print(f"   ⚠️ Error enhancing image: {e}")
        return image

def detect_document_type(text):
    """Detect document type based on text content."""
    text_lower = text.lower()
    
    # W-2 form indicators
    w2_indicators = [
        'w-2', 'wage and tax statement', 'box 1', 'box 2', 'box 3', 'box 4', 'box 5', 'box 6',
        'employer identification number', 'ein', 'social security wages', 'medicare wages',
        'federal income tax withheld', 'social security tax withheld', 'medicare tax withheld',
        'employee name', 'employer name', 'wages tips', 'compensation', 'tax withheld',
        'social security', 'medicare', 'employer', 'employee', 'ssn', 'social security number'
    ]
    
    # Form 1040 indicators
    form1040_indicators = [
        'form 1040', 'u.s. individual income tax return', 'line 1', 'line 2', 'line 3',
        'adjusted gross income', 'taxable income', 'standard deduction', 'total income',
        'filing status', 'single', 'married', 'head of household', 'qualifying widow',
        'wages salaries tips', 'taxable interest', 'ordinary dividends', 'qualified dividends'
    ]
    
    w2_score = sum(1 for indicator in w2_indicators if indicator in text_lower)
    form1040_score = sum(1 for indicator in form1040_indicators if indicator in text_lower)
    
    print(f"   🔍 Document type detection:")
    print(f"      W-2 indicators: {w2_score}")
    print(f"      Form 1040 indicators: {form1040_score}")
    
    # More flexible detection logic
    if w2_score > 0 and w2_score >= form1040_score:
        return 'w2'
    elif form1040_score > 0 and form1040_score > w2_score:
        return '1040'
    else:
        return 'unknown'

def get_schema_for_type(doc_type):
    """Get appropriate schema file for document type."""
    schema_files = {
        'w2': 'schemas/w2.json',
        '1040': 'schemas/1040.json'
    }
    return schema_files.get(doc_type)

def extract_text_from_pdf(pdf_path):
    """Extract text from PDF, handling both text and image-based PDFs."""
    try:
        print(f"🔄 Extracting text from {pdf_path}...")
        
        # Try direct text extraction first
        with open(pdf_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
        
        print(f"   📄 Direct extraction: {len(text)} characters")
        
        # If text is too short, use OCR
        if len(text.strip()) < 100:
            print("   📄 PDF contains images, using OCR...")
            images = convert_from_path(pdf_path)
            text = ""
            
            for i, image in enumerate(images):
                print(f"   🔄 Processing page {i+1}/{len(images)}...")
                
                # Enhance image for better OCR
                enhanced_image = enhance_image_for_ocr(image)
                
                # Try different OCR settings
                page_text = ""
                try:
                    # Standard OCR
                    page_text = pytesseract.image_to_string(enhanced_image, lang='eng')
                    if page_text.strip():
                        print(f"   ✅ Standard OCR: {len(page_text)} characters")
                    else:
                        raise Exception("Empty result")
                except:
                    # Enhanced OCR
                    try:
                        custom_config = r'--oem 3 --psm 6'
                        page_text = pytesseract.image_to_string(enhanced_image, config=custom_config, lang='eng')
                        if page_text.strip():
                            print(f"   ✅ Enhanced OCR: {len(page_text)} characters")
                        else:
                            raise Exception("Empty result")
                    except:
                        # Try different PSM modes
                        for psm in [1, 3, 8, 13]:
                            try:
                                config = f'--oem 3 --psm {psm}'
                                page_text = pytesseract.image_to_string(enhanced_image, config=config, lang='eng')
                                if page_text.strip():
                                    print(f"   ✅ PSM {psm}: {len(page_text)} characters")
                                    break
                            except:
                                continue
                
                if page_text.strip():
                    text += page_text + "\n"
                else:
                    print(f"   ⚠️ Could not extract text from page {i+1}")
        
        return text if text.strip() else None
    except Exception as e:
        print(f"❌ Error extracting text from PDF: {e}")
        return None

def main():
    """Main example function."""
    print("🚀 Lira AI Document Processing System - PDF Processing")
    print("=" * 60)
    
    # Initialize LLM client
    try:
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            print("❌ OPENAI_API_KEY not found in environment variables")
            return
        
        llm = OpenAI(api_key=api_key)
        print("✅ OpenAI client initialized")
    except Exception as e:
        print(f"❌ Failed to initialize OpenAI client: {e}")
        return
    
    # Real PDF Processing
    print("\n📄 Real PDF Processing")
    print("-" * 40)
    
    # Test with real PDF files - system will auto-detect document type
    pdf_files = [
        'docs/w2example.pdf',
        'docs/1040-example.pdf'
    ]
    
    for pdf_path in pdf_files:
        print(f"\n📄 Processing {pdf_path}")
        print("-" * 50)
        
        # Check if file exists
        if not os.path.exists(pdf_path):
            print(f"❌ File not found: {pdf_path}")
            continue
        
        # Extract text from PDF
        text = extract_text_from_pdf(pdf_path)
        if not text:
            print(f"❌ Could not extract text from {pdf_path}")
            continue
        
        print(f"✅ Extracted {len(text)} characters")
        
        # Auto-detect document type
        doc_type = detect_document_type(text)
        print(f"🔍 Detected document type: {doc_type.upper()}")
        
        if doc_type == 'unknown':
            print("❌ Could not determine document type")
            print("💡 Trying fallback detection...")
            
            # Fallback: try to detect based on filename
            if 'w2' in pdf_path.lower():
                doc_type = 'w2'
                print(f"   📁 Detected from filename: {doc_type.upper()}")
            elif '1040' in pdf_path.lower():
                doc_type = '1040'
                print(f"   📁 Detected from filename: {doc_type.upper()}")
            else:
                print("❌ Could not determine document type even with fallback")
                continue
        
        # Get appropriate schema
        schema_file = get_schema_for_type(doc_type)
        if not schema_file:
            print(f"❌ No schema available for document type: {doc_type}")
            continue
        
        # Load schema
        try:
            with open(schema_file, 'r') as f:
                schema = json.load(f)
            print(f"✅ Schema loaded: {schema.get('name', 'Unknown')} from {schema_file}")
        except Exception as e:
            print(f"❌ Failed to load schema: {e}")
            continue
        
        # Extract structured data using the single extract() function
        print("🔄 Extracting structured data...")
        try:
            result = extract(text, schema, llm)
            print("✅ Data extraction successful!")
            print("\n📊 Extracted Data:")
            print(json.dumps(result, indent=2, ensure_ascii=False))
            
            # Calculate success rate
            non_null_fields = sum(1 for v in result.values() if v is not None)
            total_fields = len(schema.get('fields', {}))
            success_rate = (non_null_fields / total_fields) * 100 if total_fields > 0 else 0
            print(f"\n📈 Success Rate: {non_null_fields}/{total_fields} fields ({success_rate:.1f}%)")
            
        except ExtractionError as e:
            print(f"⚠️ Extraction failed: {e}")
            print("💡 This may be due to OCR quality or missing fields")
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
    
    print("\n🎉 PDF Processing completed!")
    print("\n💡 This demonstrates:")
    print("   - Single extract() function for extraction + validation")
    print("   - Real PDF file processing (no sample text)")
    print("   - Automatic document type detection")
    print("   - PDF text extraction with OCR fallback")
    print("   - Image enhancement for better OCR results")
    print("   - Schema-driven data extraction from actual documents")

if __name__ == "__main__":
    main()