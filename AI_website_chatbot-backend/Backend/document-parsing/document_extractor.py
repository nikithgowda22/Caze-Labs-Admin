import os
import logging
from pathlib import Path
from typing import Optional, Union, Dict, Any
import torch

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DocumentExtractor:
    """
    Document extraction class supporting PDF and DOCX files.
    Uses Docling as primary library with PyMuPDF4LLM as fallback.
    Supports both GPU and CPU processing with automatic detection.
    """
    
    def __init__(self, use_gpu: Optional[bool] = None, fallback_enabled: bool = True):
        """
        Initialize DocumentExtractor.
        
        Args:
            use_gpu: Force GPU usage (True), CPU usage (False), or auto-detect (None)
            fallback_enabled: Enable PyMuPDF4LLM fallback if Docling fails
        """
        self.fallback_enabled = fallback_enabled
        self.use_gpu = self._detect_gpu_availability() if use_gpu is None else use_gpu
        
        # Initialize libraries
        self._init_docling()
        if fallback_enabled:
            self._init_pymupdf()
    
    def _detect_gpu_availability(self) -> bool:
        """Detect if GPU is available for processing."""
        try:
            return torch.cuda.is_available() and torch.cuda.device_count() > 0
        except Exception as e:
            logger.warning(f"GPU detection failed: {e}")
            return False
    
    def _init_docling(self):
        """Initialize Docling library with appropriate configuration."""
        try:
            from docling.document_converter import DocumentConverter
            
            # Use simple default configuration
            # Docling will automatically choose the best available backend
            self.docling_converter = DocumentConverter()
            self.docling_available = True
            
            if self.use_gpu:
                logger.info("Docling initialized (GPU preferred if available)")
            else:
                logger.info("Docling initialized with default configuration")
            
        except ImportError as e:
            logger.error(f"Docling not available: {e}")
            self.docling_available = False
        except Exception as e:
            logger.error(f"Failed to initialize Docling: {e}")
            self.docling_available = False
    
    def _init_pymupdf(self):
        """Initialize PyMuPDF4LLM as fallback."""
        try:
            import pymupdf4llm
            self.pymupdf_available = True
            logger.info("PyMuPDF4LLM initialized as fallback")
        except ImportError as e:
            logger.error(f"PyMuPDF4LLM not available: {e}")
            self.pymupdf_available = False
    
    def extract_with_docling(self, file_path: Union[str, Path]) -> Optional[str]:
        """
        Extract text using Docling library.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Extracted markdown content or None if failed
        """
        if not self.docling_available:
            return None
        
        try:
            file_path = Path(file_path)
            logger.info(f"Extracting with Docling: {file_path}")
            
            # Convert document
            result = self.docling_converter.convert(file_path)
            
            # Extract markdown
            markdown_content = result.document.export_to_markdown()
            
            logger.info(f"Successfully extracted {len(markdown_content)} characters with Docling")
            return markdown_content
            
        except Exception as e:
            logger.error(f"Docling extraction failed for {file_path}: {e}")
            return None
    
    def extract_with_pymupdf(self, file_path: Union[str, Path]) -> Optional[str]:
        """
        Extract text using PyMuPDF4LLM as fallback.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Extracted markdown content or None if failed
        """
        if not self.pymupdf_available:
            return None
        
        try:
            import pymupdf4llm
            
            file_path = Path(file_path)
            logger.info(f"Extracting with PyMuPDF4LLM: {file_path}")
            
            # Only works with PDF files
            if file_path.suffix.lower() != '.pdf':
                logger.warning(f"PyMuPDF4LLM only supports PDF files, got: {file_path.suffix}")
                return None
            
            # Extract markdown
            markdown_content = pymupdf4llm.to_markdown(str(file_path))
            
            logger.info(f"Successfully extracted {len(markdown_content)} characters with PyMuPDF4LLM")
            return markdown_content
            
        except Exception as e:
            logger.error(f"PyMuPDF4LLM extraction failed for {file_path}: {e}")
            return None
    
    def extract_docx_with_python_docx(self, file_path: Union[str, Path]) -> Optional[str]:
        """
        Extract text from DOCX files using python-docx.
        
        Args:
            file_path: Path to the DOCX file
            
        Returns:
            Extracted content as markdown or None if failed
        """
        try:
            from docx import Document
            
            file_path = Path(file_path)
            logger.info(f"Extracting DOCX with python-docx: {file_path}")
            
            doc = Document(file_path)
            
            # Extract paragraphs and convert to markdown
            markdown_lines = []
            for paragraph in doc.paragraphs:
                text = paragraph.text.strip()
                if text:
                    # Simple markdown conversion
                    if paragraph.style.name.startswith('Heading'):
                        level = int(paragraph.style.name.split()[-1]) if paragraph.style.name.split()[-1].isdigit() else 1
                        markdown_lines.append(f"{'#' * level} {text}")
                    else:
                        markdown_lines.append(text)
                    markdown_lines.append("")  # Add blank line
            
            markdown_content = "\n".join(markdown_lines)
            logger.info(f"Successfully extracted {len(markdown_content)} characters from DOCX")
            return markdown_content
            
        except ImportError as e:
            logger.error(f"python-docx not available: {e}")
            return None
        except Exception as e:
            logger.error(f"DOCX extraction failed for {file_path}: {e}")
            return None
    
    def extract(self, file_path: Union[str, Path], output_path: Optional[Union[str, Path]] = None) -> Optional[str]:
        """
        Extract text from document and optionally save to markdown file.
        
        Args:
            file_path: Path to the input document
            output_path: Optional path to save markdown output
            
        Returns:
            Extracted markdown content or None if failed
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            return None
        
        # Check supported file types
        supported_extensions = {'.pdf', '.docx'}
        if file_path.suffix.lower() not in supported_extensions:
            logger.error(f"Unsupported file type: {file_path.suffix}. Supported: {supported_extensions}")
            return None
        
        markdown_content = None
        
        # Try Docling first
        if self.docling_available:
            markdown_content = self.extract_with_docling(file_path)
        
        # Fallback to PyMuPDF4LLM for PDFs
        if markdown_content is None and self.fallback_enabled and file_path.suffix.lower() == '.pdf':
            markdown_content = self.extract_with_pymupdf(file_path)
        
        # Fallback to python-docx for DOCX files
        if markdown_content is None and file_path.suffix.lower() == '.docx':
            markdown_content = self.extract_docx_with_python_docx(file_path)
        
        if markdown_content is None:
            logger.error(f"All extraction methods failed for: {file_path}")
            return None
        
        # Save to output file if specified
        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            try:
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(markdown_content)
                logger.info(f"Markdown saved to: {output_path}")
            except Exception as e:
                logger.error(f"Failed to save markdown to {output_path}: {e}")
        
        return markdown_content
    
    def extract_batch(self, input_dir: Union[str, Path], output_dir: Union[str, Path]) -> Dict[str, Any]:
        """
        Extract text from all supported documents in a directory.
        
        Args:
            input_dir: Directory containing input documents
            output_dir: Directory to save markdown outputs
            
        Returns:
            Dictionary with extraction results and statistics
        """
        input_dir = Path(input_dir)
        output_dir = Path(output_dir)
        
        if not input_dir.exists():
            logger.error(f"Input directory not found: {input_dir}")
            return {"success": False, "error": "Input directory not found"}
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        results = {
            "success": True,
            "processed": 0,
            "successful": 0,
            "failed": 0,
            "files": {}
        }
        
        # Find all supported files
        supported_patterns = ['*.pdf', '*.docx']
        files = []
        for pattern in supported_patterns:
            files.extend(input_dir.glob(pattern))
        
        logger.info(f"Found {len(files)} supported files in {input_dir}")
        
        for file_path in files:
            results["processed"] += 1
            
            # Generate output filename
            output_filename = file_path.stem + '.md'
            output_path = output_dir / output_filename
            
            # Extract document
            markdown_content = self.extract(file_path, output_path)
            
            if markdown_content:
                results["successful"] += 1
                results["files"][str(file_path)] = {
                    "status": "success",
                    "output": str(output_path),
                    "size": len(markdown_content)
                }
            else:
                results["failed"] += 1
                results["files"][str(file_path)] = {
                    "status": "failed",
                    "output": None,
                    "size": 0
                }
        
        logger.info(f"Batch processing complete: {results['successful']}/{results['processed']} successful")
        return results


def main():
    """Example usage of DocumentExtractor."""
    # Initialize extractor with auto GPU detection
    extractor = DocumentExtractor()
    
    # Example single file extraction
    # markdown = extractor.extract("sample.pdf", "output.md")
    # if markdown:
    #     print(f"Extracted {len(markdown)} characters")
    
    # Example batch processing
    # results = extractor.extract_batch("input_docs/", "output_markdown/")
    # print(f"Processed {results['processed']} files, {results['successful']} successful")
    
    print("DocumentExtractor initialized successfully!")
    print(f"GPU available: {extractor.use_gpu}")
    print(f"Docling available: {extractor.docling_available}")
    print(f"PyMuPDF fallback: {extractor.pymupdf_available if extractor.fallback_enabled else 'Disabled'}")


if __name__ == "__main__":
    main()
