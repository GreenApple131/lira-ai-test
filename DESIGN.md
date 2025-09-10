# Lira AI Document Processing System Design

## System Overview

A single-function document processing system that extracts structured data from financial documents using OpenAI GPT-4 with automatic schema detection and robust validation.

## Core Architecture

**Single Function Design** - Exactly as required by the assignment:
- One Python function: `extract(text, schema, llm)`
- Handles both extraction and validation
- Works with any JSON schema
- Uses provided LLM client

## System Flow

```
PDF Document → Text Extraction → Type Detection → Schema Selection → LLM Processing → Validation → Result
     ↓              ↓                ↓               ↓                ↓              ↓         ↓
  PDF/Image    OCR/PDF Parse    Auto-detect     Load Schema     OpenAI API    JSON Schema   JSON
```

### Detailed Flow

1. **PDF Processing**: Extract text from PDFs (direct or OCR for images)
2. **Type Detection**: Automatically determine W-2 vs Form 1040
3. **Schema Selection**: Load appropriate JSON schema based on detected type
4. **LLM Processing**: Send text + schema to OpenAI with retry mechanism
5. **Validation**: Validate extracted JSON against the schema
6. **Result**: Return validated structured data

## Document Type Detection

### Automatic Detection
- **Content Analysis**: Analyzes text for keywords and patterns
- **W-2 Indicators**: 'w-2', 'wage and tax statement', 'box 1-6', 'employer', 'employee'
- **Form 1040 Indicators**: 'form 1040', 'individual income tax return', 'line 1-3', 'filing status'
- **Fallback**: Uses filename patterns if content analysis fails

### Detection Logic
```python
if w2_score > 0 and w2_score >= form1040_score:
    return 'w2'
elif form1040_score > 0 and form1040_score > w2_score:
    return '1040'
else:
    return 'unknown'  # Try filename fallback
```

## Schema Design

### Current Schemas
- **W-2 Form**: 7 fields (employee_name, employer_name, wages, taxes, etc.)
- **Form 1040**: 7 fields (taxpayer_name, filing_status, income, taxes, etc.)

### Schema Structure (Simplified)
```json
{
  "name": "Document Type",
  "document_type": "w2|1040",
  "description": "Schema description",
  "fields": {
    "field_name": {
      "type": "string|number",
      "required": true|false,
      "description": "Field description"
    }
  }
}
```

### Schema Simplification
- **Only 2 data types**: `string` and `number` for maximum compatibility
- **No complex validation**: Removed pattern, enum, array validation
- **Universal descriptions**: No Box/Line references for better OCR compatibility
- **Simplified structure**: Removed versioning and complex constraints

## LLM Integration

### Retry Mechanism
1. **First Attempt**: Standard prompt with schema
2. **Second Attempt**: Stricter prompt if first fails
3. **Error Handling**: Detailed error messages for debugging

### Prompt Design
- **Universal**: Works with any JSON schema
- **Dynamic**: Builds field descriptions from schema
- **Strict**: Emphasizes JSON format requirements
- **OCR-aware**: Handles text extraction errors

## Error Handling

### Validation Errors
- **Required Fields**: Missing required fields
- **Type Validation**: Incorrect data types (string/number only)
- **Range Validation**: Number min/max validation (basic)

### Retry Logic
- **JSON Parsing**: Automatic cleanup of LLM responses
- **Validation Failures**: Retry with stricter prompt
- **API Errors**: Graceful handling of OpenAI failures

## File Structure

```
liraai-test/
├── extractor.py           # Single extraction function
├── example_usage.py       # Demo with PDF processing
├── schemas/               # JSON schema definitions
│   ├── w2.json           # W-2 form schema (7 fields)
│   └── 1040.json         # Form 1040 schema (7 fields)
├── docs/                  # Example PDF documents
│   ├── w2example.pdf     # Sample W-2 form
│   └── 1040-example.pdf  # Sample Form 1040
└── requirements.txt       # Python dependencies
```

## Key Features

### Single Function Design
- **One Function**: `extract(text, schema, llm)` handles everything
- **Schema-driven**: Works with any JSON schema
- **LLM-agnostic**: Accepts any LLM client
- **Validation built-in**: No separate validation step needed
- **Simplified validation**: Only string/number types for better OCR compatibility

### PDF Processing
- **Direct Extraction**: Text-based PDFs
- **OCR Fallback**: Image-based PDFs with Tesseract
- **Image Enhancement**: Contrast, sharpness, noise reduction
- **Multiple Strategies**: Different OCR settings for difficult documents

### Automatic Detection
- **Content Analysis**: Keyword-based document type detection
- **Fallback Detection**: Filename-based detection
- **Schema Auto-selection**: Loads appropriate schema automatically

## Security Considerations

- **API Key Protection**: Never log or expose API keys
- **Data Privacy**: No data persistence or logging
- **Input Validation**: All inputs validated and sanitized
- **PDF Security**: Safe handling of documents with OCR

## Performance Considerations

- **Retry Mechanism**: Maximum 2 attempts per extraction
- **OCR Optimization**: Image enhancement for better accuracy
- **Schema Caching**: Load schemas once per session
- **Error Recovery**: Graceful handling of failures

## Future Enhancements

- **Additional Document Types**: Support for more tax forms
- **Schema Versioning**: Backward compatibility for schema changes
- **Batch Processing**: Process multiple documents at once
- **Custom Schemas**: User-defined schema support