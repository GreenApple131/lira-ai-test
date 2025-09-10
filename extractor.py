import json
import re
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class ExtractionError(Exception):
    """Custom exception for extraction and validation errors."""
    pass

class ValidationError(Exception):
    """Custom validation error."""
    pass

def extract(text: str, schema: dict, llm) -> dict:
    """
    Extract structured data from document text using LLM and validate against schema.
    
    This is the single function that handles both extraction and validation as required.
    
    Args:
        text: The document text to extract data from
        schema: JSON schema defining the expected structure
        llm: LLM client instance (e.g., OpenAI client)
        
    Returns:
        dict: Validated extracted data matching the schema
        
    Raises:
        ExtractionError: If extraction or validation fails
    """
    # Validate inputs
    if not text or not text.strip():
        raise ExtractionError("Input text is empty or invalid")
    
    if not schema or "fields" not in schema:
        raise ExtractionError("Invalid schema provided")
    
    if not llm:
        raise ExtractionError("LLM client is required")
    
    # Build extraction prompt
    schema_name = schema.get("name", "Unknown Document")
    fields = schema.get("fields", {})
    
    # Build field descriptions
    field_descriptions = []
    for field_name, field_spec in fields.items():
        required = field_spec.get("required", False)
        field_type = field_spec.get("type", "string")
        description = field_spec.get("description", "")
        pattern = field_spec.get("pattern", "")
        
        field_desc = f"- {field_name} ({field_type})"
        if required:
            field_desc += " [REQUIRED]"
        if description:
            field_desc += f": {description}"
        if pattern:
            field_desc += f" (format: {pattern})"
        
        field_descriptions.append(field_desc)
    
    fields_text = "\n".join(field_descriptions)
    
    prompt = f"""Extract data from the following {schema_name} document text and return it as valid JSON.

        REQUIRED FIELDS:
        {fields_text}

        IMPORTANT RULES:
        1. Return ONLY valid JSON that matches the schema exactly
        2. Use null for missing optional fields
        3. Ensure all required fields are present
        4. Follow the exact data types specified (string, number, integer, boolean, array, object)
        5. For arrays, return an empty array [] if no items found
        6. For numbers, use actual numeric values, not strings
        7. Look for all required fields even if they are in different parts of the document
        8. Extract data based on field names and descriptions provided above

        DOCUMENT TEXT:
        {text}

        Return ONLY the JSON object, no explanations or formatting:
    """
    
    # Attempt extraction with retry mechanism
    for attempt in range(2):  # Maximum 2 attempts
        try:
            # Build stricter prompt for retry attempts
            if attempt > 0:
                prompt = f"""
                CRITICAL: Previous attempt failed. You MUST return valid JSON that matches the schema exactly.
                
                {prompt}
                
                STRICT REQUIREMENTS:
                - Return ONLY valid JSON, no text before or after
                - All required fields must be present
                - Use exact data types: strings in quotes, numbers without quotes
                - If a field is missing, use null (not empty string)
                - No explanations, no markdown, no code blocks
                - Look carefully for all required fields in the document text
                """
            
            # Call LLM API
            response = llm.chat.completions.create(
                model="gpt-4",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a document processing assistant that extracts structured data from financial documents. You must return ONLY valid JSON that matches the provided schema. No explanations, no prose, no markdown formatting - just the JSON object."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0,
                max_tokens=2000
            )
            
            # Extract JSON from response
            json_text = response.choices[0].message.content.strip()
            
            # Clean up the response to extract JSON
            # Remove markdown code blocks if present
            json_text = re.sub(r'```json\s*', '', json_text)
            json_text = re.sub(r'```\s*$', '', json_text)
            json_text = re.sub(r'```\s*', '', json_text)
            
            # Find JSON object boundaries
            start_idx = json_text.find('{')
            if start_idx == -1:
                raise json.JSONDecodeError("No JSON object found in response", json_text, 0)
            
            # Find matching closing brace
            brace_count = 0
            end_idx = start_idx
            for i, char in enumerate(json_text[start_idx:], start_idx):
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        end_idx = i + 1
                        break
            
            if brace_count != 0:
                raise json.JSONDecodeError("Unmatched braces in JSON", json_text, 0)
            
            json_to_parse = json_text[start_idx:end_idx]
            
            # Parse JSON
            extracted_data = json.loads(json_to_parse)
            
            # Validate against schema
            fields_in_schema = schema.get("fields", {})
            
            # Check required fields
            for field_name, field_spec in fields_in_schema.items():
                if field_spec.get("required", False) and field_name not in extracted_data:
                    raise ValidationError(f"Required field '{field_name}' is missing")
            
            # Validate each field
            for field_name, value in extracted_data.items():
                if field_name not in fields_in_schema:
                    continue  # Allow extra fields but warn
                
                field_spec = fields_in_schema[field_name]
                expected_type = field_spec.get("type")
                
                # Handle null values for optional fields
                if value is None:
                    if field_spec.get("required", False):
                        raise ValidationError(f"Field '{field_name}' is required but is null")
                    continue
                
                # Type validation - simplified to only string and number
                if expected_type == "string" and not isinstance(value, str):
                    raise ValidationError(f"Field '{field_name}' must be a string, got {type(value).__name__}")
                elif expected_type == "number" and not isinstance(value, (int, float)):
                    raise ValidationError(f"Field '{field_name}' must be a number, got {type(value).__name__}")
                
                # Basic range validation for numbers
                if expected_type == "number":
                    if "minimum" in field_spec and value < field_spec["minimum"]:
                        raise ValidationError(f"Field '{field_name}' must be >= {field_spec['minimum']}, got {value}")
                    if "maximum" in field_spec and value > field_spec["maximum"]:
                        raise ValidationError(f"Field '{field_name}' must be <= {field_spec['maximum']}, got {value}")
            
            return extracted_data
            
        except (json.JSONDecodeError, ValidationError) as e:
            if attempt == 0:  # First attempt failed, try again with stricter prompt
                print(f"   ⚠️ Attempt {attempt + 1} failed: {str(e)}")
                continue
            else:  # Second attempt also failed
                raise ExtractionError(f"Extraction failed after 2 attempts. Last error: {str(e)}")
        except Exception as e:
            if attempt == 0:  # First attempt failed, try again
                print(f"   ⚠️ Attempt {attempt + 1} failed: {str(e)}")
                continue
            else:  # Second attempt also failed
                raise ExtractionError(f"Unexpected error during extraction after 2 attempts: {str(e)}")
    
    # This should never be reached due to the logic above, but just in case
    raise ExtractionError("Extraction failed after all attempts")

# Example usage
if __name__ == "__main__":
    print("Extractor module loaded successfully")
    print("Use extract(text, schema) to extract data from documents")
    print("Make sure OPENAI_API_KEY is set in your .env file")