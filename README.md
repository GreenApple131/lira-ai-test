# Lira AI Document Processing System

A single Python function that extracts structured data from financial documents using OpenAI GPT-4.

## Features

- **One function**: `extract(text, schema, llm)` handles everything
- **Auto-detection**: Automatically determines schemas
- **PDF support**: Works with both text and image-based PDFs
- **Schema-driven**: Works with any JSON schema
- **Simplified validation**: Only string/number types for better OCR compatibility

## Files

- `extractor.py` - Main function
- `example_usage.py` - Demo script
- `schemas/` - JSON schemas for pdf exmples
- `docs/` - Example PDF files

## Setup

1. Create and activate virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Add your LLM API key to `.env`:
   ```
   OPENAI_API_KEY=your-key-here
   ```

## Usage

Run the demo:
```bash
python example_usage.py
```



This processes the PDF files in `docs/` folder and shows:
- Automatic document type detection
- PDF text extraction with OCR
- Data extraction using the single function

**Note:** This file is mandatory because before passing PDF text for processing, it first needs to be extracted. Often PDFs may contain not text, but only scanned document images, so simple text reading won't work. In such cases, OCR (Optical Character Recognition) is used to get text from the image. After this processing, the text can already be passed to the function for further extraction of structured data.

## How it works

1. **PDF Processing**: Extracts text from PDFs (with OCR for images)
2. **Type Detection**: Automatically determines schema
3. **Schema Selection**: Loads the appropriate JSON schema
4. **Data Extraction**: Uses OpenAI to extract structured data
5. **Validation**: Validates the extracted data against the schema (simplified to string/number only)

## Schema Design

The system uses simplified JSON schemas with only two data types:
- **string**: For text fields (names, descriptions)
- **number**: For numeric fields (amounts, values)

This approach maximizes compatibility with OCR-extracted text and improves extraction success rates.

## EXTRACTOR

### `extract(text: str, schema: dict, llm) -> dict`

The main function that extracts and validates data.

**Parameters:**
- `text` - Document text to process
- `schema` - JSON schema defining expected structure  
- `llm` - OpenAI client instance

**Returns:** Validated extracted data as dictionary