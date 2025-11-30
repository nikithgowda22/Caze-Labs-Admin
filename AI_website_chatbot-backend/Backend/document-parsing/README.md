# Document Parsing Module

This module provides document extraction capabilities for PDF and DOCX files, converting them to markdown format for use in AI/RAG pipelines.

## Features

- **Multi-format Support**: PDF and DOCX files
- **GPU Acceleration**: Automatic GPU detection and utilization when available
- **Fallback Mechanisms**: Multiple extraction libraries for reliability
- **Batch Processing**: Process entire directories of documents
- **Markdown Output**: Clean markdown format suitable for AI processing

## Libraries Used

### Primary: Docling
- Advanced document understanding and layout analysis
- GPU acceleration support
- OCR and table structure recognition
- High-quality markdown conversion

### Fallback: PyMuPDF4LLM
- Fast PDF processing optimized for LLM workflows
- Reliable text extraction
- CPU-only processing

### DOCX Support: python-docx
- Native Microsoft Word document processing
- Preserves document structure and formatting

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers (if needed by Docling)
python -m playwright install
```

## Quick Start

```python
from document_extractor import DocumentExtractor

# Initialize with auto GPU detection
extractor = DocumentExtractor()

# Extract single file
markdown_content = extractor.extract("document.pdf", "output.md")

# Batch process directory
results = extractor.extract_batch("input_docs/", "output_markdown/")
```

## Usage Examples

### Single File Extraction

```python
from document_extractor import DocumentExtractor

# Initialize extractor
extractor = DocumentExtractor(use_gpu=True, fallback_enabled=True)

# Extract PDF to markdown
markdown = extractor.extract("report.pdf", "report.md")
if markdown:
    print(f"Extracted {len(markdown)} characters")
```

### Batch Processing

```python
# Process all PDFs and DOCX files in a directory
results = extractor.extract_batch(
    input_dir="documents/", 
    output_dir="markdown_output/"
)

print(f"Processed: {results['successful']}/{results['processed']} files")
```

### GPU Configuration

```python
# Auto-detect GPU (recommended)
extractor = DocumentExtractor(use_gpu=None)

# Force CPU usage
extractor = DocumentExtractor(use_gpu=False)

# Force GPU usage (will fail if not available)
extractor = DocumentExtractor(use_gpu=True)
```

## Configuration Options

### DocumentExtractor Parameters

- `use_gpu` (bool, optional): Force GPU usage (True), CPU usage (False), or auto-detect (None)
- `fallback_enabled` (bool): Enable PyMuPDF4LLM fallback if Docling fails (default: True)

### Processing Features

- **OCR Support**: Automatic text recognition for scanned documents
- **Table Extraction**: Preserves table structure in markdown
- **Layout Analysis**: Maintains document hierarchy and formatting
- **Error Handling**: Graceful fallback between extraction methods

## Output Format

The extracted content is returned as clean markdown with:

- Proper heading hierarchy (`#`, `##`, `###`)
- Preserved text formatting
- Table structures (when detected)
- Clean paragraph separation
- UTF-8 encoding

## Performance Considerations

### GPU Acceleration
- Significantly faster processing with compatible GPUs
- Automatic fallback to CPU if GPU unavailable
- Memory-efficient processing for large documents

### Batch Processing
- Parallel processing capabilities
- Progress tracking and error reporting
- Configurable output directory structure

## Error Handling

The extractor implements multiple fallback mechanisms:

1. **Primary**: Docling with GPU acceleration
2. **Fallback 1**: Docling with CPU processing
3. **Fallback 2**: PyMuPDF4LLM (PDF only)
4. **Fallback 3**: python-docx (DOCX only)

## Integration with RAG Pipeline

This module is designed to integrate seamlessly with the broader AI chatbot pipeline:

```
Documents (PDF/DOCX) 
    ↓
Document Parsing (this module)
    ↓
Chunking Module
    ↓
Embedding Module
    ↓
Storage Module
    ↓
AI Chatbot
```

## File Structure

```
document-parsing/
├── document_extractor.py    # Main extraction class
├── requirements.txt         # Dependencies
├── example_usage.py        # Usage examples
└── README.md              # This file
```

## Dependencies

- `docling`: Primary document processing
- `torch`: GPU acceleration support
- `pymupdf4llm`: PDF fallback processing
- `python-docx`: DOCX processing
- `pypdfium2`: PDF backend support
- `transformers`: AI model support
- `accelerate`: GPU acceleration utilities

## Testing

Run the example script to test functionality:

```bash
python example_usage.py
```

This will:
- Test GPU detection
- Demonstrate single file extraction
- Show batch processing capabilities
- Create sample directory structure

## Troubleshooting

### Common Issues

1. **GPU Not Detected**: Ensure CUDA is installed and torch can access GPU
2. **Docling Import Error**: Install with `pip install docling`
3. **Memory Issues**: Use CPU mode for very large documents
4. **DOCX Extraction Fails**: Ensure python-docx is installed

### Performance Tips

- Use GPU acceleration for large batch processing
- Enable fallback mechanisms for reliability
- Process files in smaller batches if memory constrained
- Use appropriate file formats (PDF preferred over scanned images)

## License

This module is part of the AI Website Chatbot project and follows the same licensing terms.
