#!/usr/bin/env python3
"""
Example usage of DocumentExtractor for PDF and DOCX processing.
"""

import os
from pathlib import Path
from document_extractor import DocumentExtractor

def test_single_file():
    """Test single file extraction."""
    print("=== Single File Extraction Test ===")
    
    # Initialize extractor
    extractor = DocumentExtractor(use_gpu=None, fallback_enabled=True)
    
    # Print configuration
    print(f"GPU Available: {extractor.use_gpu}")
    print(f"Docling Available: {extractor.docling_available}")
    print(f"PyMuPDF Fallback: {extractor.pymupdf_available}")
    print()
    
    # Test with a sample file (you'll need to provide actual files)
    test_files = [
        r"D:\AI_website_chatbot\Backend\document-parsing\test\ADD.pdf"
    ]
    
    for test_file in test_files:
        if Path(test_file).exists():
            print(f"Processing: {test_file}")
            
            # Extract to markdown
            output_file = f"{Path(test_file).stem}.md"
            markdown_content = extractor.extract(test_file, output_file)
            
            if markdown_content:
                print(f"✅ Success: Extracted {len(markdown_content)} characters")
                print(f"📄 Output saved to: {output_file}")
            else:
                print(f"❌ Failed to extract: {test_file}")
            print()
        else:
            print(f"⚠️  File not found: {test_file}")

def test_batch_processing():
    """Test batch processing of multiple files."""
    print("=== Batch Processing Test ===")
    
    # Create test directories
    input_dir = Path("test_documents")
    output_dir = Path("extracted_markdown")
    
    if not input_dir.exists():
        print(f"⚠️  Input directory not found: {input_dir}")
        print("Create the directory and add some PDF/DOCX files to test batch processing")
        return
    
    # Initialize extractor
    extractor = DocumentExtractor()
    
    # Process all files in directory
    results = extractor.extract_batch(input_dir, output_dir)
    
    print(f"📊 Batch Processing Results:")
    print(f"   Total files processed: {results['processed']}")
    print(f"   Successful extractions: {results['successful']}")
    print(f"   Failed extractions: {results['failed']}")
    print()
    
    # Show individual file results
    for file_path, result in results['files'].items():
        status_icon = "✅" if result['status'] == 'success' else "❌"
        print(f"{status_icon} {Path(file_path).name}: {result['status']}")
        if result['output']:
            print(f"   → {result['output']} ({result['size']} chars)")

def test_gpu_detection():
    """Test GPU detection and configuration."""
    print("=== GPU Detection Test ===")
    
    # Test auto-detection
    extractor_auto = DocumentExtractor(use_gpu=None)
    print(f"Auto-detected GPU: {extractor_auto.use_gpu}")
    
    # Force CPU
    extractor_cpu = DocumentExtractor(use_gpu=False)
    print(f"Forced CPU: {extractor_cpu.use_gpu}")
    
    # Force GPU (if available)
    try:
        extractor_gpu = DocumentExtractor(use_gpu=True)
        print(f"Forced GPU: {extractor_gpu.use_gpu}")
    except Exception as e:
        print(f"GPU forced but failed: {e}")

def create_sample_structure():
    """Create sample directory structure for testing."""
    print("=== Creating Sample Structure ===")
    
    # Create directories
    dirs = [
        "test_documents",
        "extracted_markdown"
    ]
    
    for dir_path in dirs:
        Path(dir_path).mkdir(exist_ok=True)
        print(f"📁 Created directory: {dir_path}")
    
    # Create a simple README
    readme_content = """# Document Extraction Testing

## Setup
1. Place your PDF and DOCX files in the `test_documents/` directory
2. Run the example script to test extraction
3. Check the `extracted_markdown/` directory for results

## Supported Formats
- PDF files (.pdf)
- Microsoft Word documents (.docx)

## Features
- GPU acceleration (when available)
- Fallback processing methods
- Batch processing support
"""
    
    with open("README_testing.md", "w", encoding="utf-8") as f:
        f.write(readme_content)
    
    print("📄 Created README_testing.md")

def main():
    """Main function to run all tests."""
    print("🚀 DocumentExtractor Example Usage\n")
    
    # Create sample structure
    create_sample_structure()
    print()
    
    # Test GPU detection
    test_gpu_detection()
    print()
    
    # Test single file extraction
    test_single_file()
    print()
    
    # Test batch processing
    test_batch_processing()
    
    print("✨ Example usage complete!")
    print("\n💡 Tips:")
    print("- Add PDF/DOCX files to 'test_documents/' directory to test extraction")
    print("- Check 'extracted_markdown/' for output files")
    print("- Use DocumentExtractor in your own code for document processing")

if __name__ == "__main__":
    main()
