import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class MarkdownChunk:
    """Represents a chunk of markdown content."""
    content: str
    title: str
    url: Optional[str]
    chunk_type: str  # 'page', 'section', 'subsection', 'navigation', 'footer'
    level: int  # Header level (1-6) or 0 for non-header chunks
    metadata: Dict[str, Any]
    start_line: int
    end_line: int

@dataclass
class ChunkingResult:
    """Result of the markdown chunking process."""
    chunks: List[MarkdownChunk]
    total_chunks: int
    pages_processed: int
    metadata: Dict[str, Any]

class MarkdownChunker:
    """
    Structured chunker for website markdown content.
    Optimized for crawled website data with multiple pages and sections.
    """
    
    def __init__(self, 
                 max_chunk_size: int = 5000,
                 preserve_navigation: bool = False,
                 preserve_footer: bool = False,
                 min_section_size: int = 50):
        """
        Initialize the Markdown Chunker.
        
        Args:
            max_chunk_size: Maximum characters per chunk
            preserve_navigation: Keep navigation menus as separate chunks
            preserve_footer: Keep footer content as separate chunks
            min_section_size: Minimum size for a section to be its own chunk
        """
        self.max_chunk_size = max_chunk_size
        self.preserve_navigation = preserve_navigation
        self.preserve_footer = preserve_footer
        self.min_section_size = min_section_size
        
        logger.info(f"MarkdownChunker initialized with max_size: {max_chunk_size}")
    
    def _extract_pages(self, content: str) -> List[Tuple[str, str, int, int]]:
        """
        Extract individual pages from the crawled markdown.
        
        Args:
            content: Full markdown content
            
        Returns:
            List of (url, page_content, start_line, end_line) tuples
        """
        pages = []
        lines = content.split('\n')
        current_page = []
        current_url = None
        start_line = 0
        
        for i, line in enumerate(lines):
            # Check for page separator or new URL
            if line.startswith('# https://') or line == '---':
                # Save previous page if exists
                if current_page and current_url:
                    page_content = '\n'.join(current_page)
                    pages.append((current_url, page_content, start_line, i-1))
                
                # Start new page
                if line.startswith('# https://'):
                    current_url = line[2:].strip()  # Remove '# '
                    current_page = [line]
                    start_line = i
                else:
                    current_page = []
                    current_url = None
            else:
                if current_url:  # Only add to page if we have a URL
                    current_page.append(line)
        
        # Add final page
        if current_page and current_url:
            page_content = '\n'.join(current_page)
            pages.append((current_url, page_content, start_line, len(lines)-1))
        
        logger.info(f"Extracted {len(pages)} pages from markdown")
        return pages
    
    def _identify_content_sections(self, content: str) -> List[Dict[str, Any]]:
        """
        Identify different sections within a page with improved chunking logic.
        
        Args:
            content: Page content
            
        Returns:
            List of section dictionaries
        """
        sections = []
        lines = content.split('\n')
        current_section = []
        current_title = "Page Content"
        current_level = 0
        section_type = "content"
        start_line = 0
        
        # Skip navigation and header content
        content_started = False
        
        for i, line in enumerate(lines):
            line_stripped = line.strip()
            
            # Skip initial navigation/menu content
            if not content_started:
                if (line_stripped.startswith('*') or 
                    line_stripped.startswith('[') or 
                    line_stripped.startswith('[![') or
                    line_stripped.startswith('##') or
                    line_stripped == '' or
                    'cazelabs.com' in line_stripped):
                    continue
                else:
                    content_started = True
            
            # Check for headers
            header_match = re.match(r'^(#{1,6})\s+(.+)', line_stripped)
            if header_match and content_started:
                # Save previous section if it has substantial content
                if current_section:
                    section_content = '\n'.join(current_section).strip()
                    if len(section_content) > self.min_section_size:
                        sections.append({
                            'title': current_title,
                            'content': section_content,
                            'level': current_level,
                            'type': section_type,
                            'start_line': start_line,
                            'end_line': i-1
                        })
                
                # Start new section
                current_level = len(header_match.group(1))
                current_title = header_match.group(2).strip()
                current_section = [line]
                section_type = self._classify_section_type(current_title, current_level)
                start_line = i
                
            elif content_started:
                current_section.append(line)
        
        # Add final section if it has substantial content
        if current_section:
            section_content = '\n'.join(current_section).strip()
            if len(section_content) > self.min_section_size:
                sections.append({
                    'title': current_title,
                    'content': section_content,
                    'level': current_level,
                    'type': section_type,
                    'start_line': start_line,
                    'end_line': len(lines)-1
                })
        
        return sections
    
    def _classify_section_type(self, title: str, level: int) -> str:
        """
        Classify the type of section based on title and level.
        
        Args:
            title: Section title
            level: Header level
            
        Returns:
            Section type string
        """
        title_lower = title.lower()
        
        # Navigation indicators
        nav_keywords = ['home', 'products', 'solutions', 'menu', 'navigation']
        if any(keyword in title_lower for keyword in nav_keywords) or level == 0:
            return 'navigation'
        
        # Footer indicators
        footer_keywords = ['contact', 'copyright', 'terms', 'privacy', 'about us']
        if any(keyword in title_lower for keyword in footer_keywords):
            return 'footer'
        
        # Product/service sections
        product_keywords = ['sense', 'ai', 'solution', 'product', 'service']
        if any(keyword in title_lower for keyword in product_keywords):
            return 'product'
        
        # Company info
        company_keywords = ['team', 'advisory', 'board', 'founder', 'about', 'core']
        if any(keyword in title_lower for keyword in company_keywords):
            return 'company'
        
        # Features/benefits
        feature_keywords = ['feature', 'benefit', 'advantage', 'capability']
        if any(keyword in title_lower for keyword in feature_keywords):
            return 'features'
        
        # Default
        return 'content'
    
    def _should_skip_section(self, section: Dict[str, Any]) -> bool:
        """
        Determine if a section should be skipped based on configuration.
        
        Args:
            section: Section dictionary
            
        Returns:
            True if section should be skipped
        """
        section_type = section['type']
        content = section['content']
        content_length = len(content)
        
        # Skip navigation if not preserving
        if section_type == 'navigation' and not self.preserve_navigation:
            return True
        
        # Skip footer if not preserving
        if section_type == 'footer' and not self.preserve_footer:
            return True
        
        # Skip very small sections (likely noise)
        if content_length < self.min_section_size:
            return True
        
        # Skip sections that are mostly links, images, or navigation
        lines = [line.strip() for line in content.split('\n') if line.strip()]
        if not lines:
            return True
            
        # Count different types of content
        link_lines = sum(1 for line in lines if line.startswith('[') or line.startswith('!['))
        menu_lines = sum(1 for line in lines if line.startswith('*') and 'cazelabs.com' in line)
        empty_lines = sum(1 for line in lines if not line or line.isspace())
        
        # Skip if mostly links/navigation
        if len(lines) > 0 and (link_lines + menu_lines) / len(lines) > 0.7:
            return True
        
        # Skip sections with mostly repetitive navigation content
        if 'Products & Solutions' in content and 'Contact Us' in content and content_length < 500:
            return True
            
        # Skip copyright/footer sections
        if 'Copyright' in content or 'All rights reserved' in content:
            return True
        
        return False
    
    def _create_chunk_from_section(self, section: Dict[str, Any], url: str, page_start_line: int) -> MarkdownChunk:
        """
        Create a MarkdownChunk from a section.
        
        Args:
            section: Section dictionary
            url: Page URL
            page_start_line: Starting line number of the page
            
        Returns:
            MarkdownChunk object
        """
        content = section['content']
        
        # Extract metadata
        word_count = len(content.split())
        has_links = '[' in content and '](' in content
        has_images = '![' in content
        has_lists = bool(re.search(r'^\s*[-*+]\s', content, re.MULTILINE))
        has_code = '```' in content or '`' in content
        
        return MarkdownChunk(
            content=content,
            title=section['title'],
            url=url,
            chunk_type=section['type'],
            level=section['level'],
            metadata={
                'word_count': word_count,
                'character_count': len(content),
                'has_links': has_links,
                'has_images': has_images,
                'has_lists': has_lists,
                'has_code': has_code,
                'line_count': len(content.split('\n'))
            },
            start_line=page_start_line + section['start_line'],
            end_line=page_start_line + section['end_line']
        )
    
    def _split_large_section(self, section: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Split a large section into smaller, meaningful parts.
        
        Args:
            section: Large section to split
            
        Returns:
            List of smaller sections
        """
        content = section['content']
        if len(content) <= self.max_chunk_size:
            return [section]
        
        # Try to split by subsections first (### or ####)
        subsection_splits = re.split(r'\n(#{3,6}\s+.+)\n', content)
        if len(subsection_splits) > 1:
            split_sections = []
            current_content = subsection_splits[0].strip()
            
            for i in range(1, len(subsection_splits), 2):
                if i + 1 < len(subsection_splits):
                    subsection_header = subsection_splits[i]
                    subsection_content = subsection_splits[i + 1]
                    
                    full_subsection = f"{subsection_header}\n{subsection_content}".strip()
                    
                    if len(full_subsection) <= self.max_chunk_size:
                        split_sections.append({
                            'title': subsection_header.strip('#').strip(),
                            'content': full_subsection,
                            'level': section['level'] + 1,
                            'type': section['type'],
                            'start_line': section['start_line'],
                            'end_line': section['end_line']
                        })
                    else:
                        # Further split this subsection
                        further_splits = self._split_by_paragraphs(full_subsection, subsection_header.strip('#').strip(), section)
                        split_sections.extend(further_splits)
            
            # Add initial content if substantial
            if current_content and len(current_content) > self.min_section_size:
                split_sections.insert(0, {
                    'title': section['title'],
                    'content': current_content,
                    'level': section['level'],
                    'type': section['type'],
                    'start_line': section['start_line'],
                    'end_line': section['end_line']
                })
            
            return split_sections if split_sections else [section]
        
        # Fallback to paragraph splitting
        return self._split_by_paragraphs(content, section['title'], section)
    
    def _split_by_paragraphs(self, content: str, title: str, section: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Split content by paragraphs when no subsections are available."""
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
        split_sections = []
        current_content = ""
        part_num = 1
        
        for paragraph in paragraphs:
            if len(current_content) + len(paragraph) + 2 > self.max_chunk_size and current_content:
                split_sections.append({
                    'title': f"{title} (Part {part_num})" if part_num > 1 else title,
                    'content': current_content.strip(),
                    'level': section['level'],
                    'type': section['type'],
                    'start_line': section['start_line'],
                    'end_line': section['end_line']
                })
                current_content = paragraph
                part_num += 1
            else:
                current_content += "\n\n" + paragraph if current_content else paragraph
        
        # Add remaining content
        if current_content.strip():
            split_sections.append({
                'title': f"{title} (Part {part_num})" if part_num > 1 else title,
                'content': current_content.strip(),
                'level': section['level'],
                'type': section['type'],
                'start_line': section['start_line'],
                'end_line': section['end_line']
            })
        
        return split_sections
    
    def chunk_markdown(self, content: str) -> ChunkingResult:
        """
        Chunk the markdown content into structured pieces.
        
        Args:
            content: Full markdown content from crawler
            
        Returns:
            ChunkingResult with structured chunks
        """
        logger.info("Starting markdown chunking process")
        
        # Extract individual pages
        pages = self._extract_pages(content)
        
        all_chunks = []
        pages_processed = 0
        
        for url, page_content, page_start_line, page_end_line in pages:
            logger.info(f"Processing page: {url}")
            
            # Identify sections within the page
            sections = self._identify_content_sections(page_content)
            
            for section in sections:
                # Skip sections based on configuration
                if self._should_skip_section(section):
                    continue
                
                # Split large sections
                if len(section['content']) > self.max_chunk_size:
                    split_sections = self._split_large_section(section)
                    for split_section in split_sections:
                        chunk = self._create_chunk_from_section(split_section, url, page_start_line)
                        all_chunks.append(chunk)
                else:
                    chunk = self._create_chunk_from_section(section, url, page_start_line)
                    all_chunks.append(chunk)
            
            pages_processed += 1
        
        # Calculate statistics
        total_chars = sum(len(chunk.content) for chunk in all_chunks)
        chunk_types = {}
        for chunk in all_chunks:
            chunk_types[chunk.chunk_type] = chunk_types.get(chunk.chunk_type, 0) + 1
        
        result = ChunkingResult(
            chunks=all_chunks,
            total_chunks=len(all_chunks),
            pages_processed=pages_processed,
            metadata={
                'total_characters': total_chars,
                'average_chunk_size': total_chars // len(all_chunks) if all_chunks else 0,
                'chunk_types': chunk_types,
                'pages_found': len(pages),
                'chunk_size_range': {
                    'min': min(len(c.content) for c in all_chunks) if all_chunks else 0,
                    'max': max(len(c.content) for c in all_chunks) if all_chunks else 0
                }
            }
        )
        
        logger.info(f"Markdown chunking completed: {len(all_chunks)} chunks from {pages_processed} pages")
        return result
    
    def chunk_file(self, file_path: str, output_dir: Optional[str] = None) -> ChunkingResult:
        """
        Chunk a markdown file and optionally save chunks.
        
        Args:
            file_path: Path to markdown file
            output_dir: Optional directory to save chunks
            
        Returns:
            ChunkingResult
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Read markdown content
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Perform chunking
        result = self.chunk_markdown(content)
        
        # Save chunks if output directory specified
        if output_dir:
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            for i, chunk in enumerate(result.chunks):
                # Create safe filename
                safe_title = re.sub(r'[^\w\s-]', '', chunk.title).strip()
                safe_title = re.sub(r'[-\s]+', '-', safe_title)
                chunk_filename = f"{i+1:03d}_{safe_title[:50]}.md"
                chunk_path = output_path / chunk_filename
                
                with open(chunk_path, 'w', encoding='utf-8') as f:
                    f.write(f"# {chunk.title}\n\n")
                    f.write(f"**URL:** {chunk.url}\n")
                    f.write(f"**Type:** {chunk.chunk_type}\n")
                    f.write(f"**Level:** {chunk.level}\n")
                    f.write(f"**Characters:** {chunk.metadata['character_count']}\n")
                    f.write(f"**Words:** {chunk.metadata['word_count']}\n\n")
                    f.write("---\n\n")
                    f.write(chunk.content)
                
                logger.info(f"Saved chunk {i+1}: {chunk_filename}")
        
        return result
    
    def get_summary(self, result: ChunkingResult) -> Dict[str, Any]:
        """
        Get a summary of chunking results.
        
        Args:
            result: ChunkingResult to summarize
            
        Returns:
            Summary dictionary
        """
        if not result.chunks:
            return {"error": "No chunks found"}
        
        return {
            "total_chunks": result.total_chunks,
            "pages_processed": result.pages_processed,
            "total_characters": result.metadata['total_characters'],
            "average_chunk_size": result.metadata['average_chunk_size'],
            "chunk_types": result.metadata['chunk_types'],
            "size_range": result.metadata['chunk_size_range'],
            "top_pages": list(set(chunk.url for chunk in result.chunks[:10]))
        }


def main():
    """Example usage of MarkdownChunker with optimized settings."""
    print("📄 MarkdownChunker - Optimized Chunking\n")
    
    # Initialize chunker with better parameters for meaningful chunks
    chunker = MarkdownChunker(
        max_chunk_size=2000,        # Smaller chunks for better semantic coherence
        preserve_navigation=False,   # Skip repetitive navigation
        preserve_footer=False,       # Skip footer content
        min_section_size=200        # Larger minimum to avoid tiny chunks
    )
    
    # Test with crawler markdown file
    try:
        result = chunker.chunk_file("D:/AI_website_chatbot/Backend/crawler/markdown.md", "website_chunks")
        
        print("✅ Optimized chunking successful!")
        summary = chunker.get_summary(result)
        
        print("\n📊 Summary:")
        for key, value in summary.items():
            print(f"   {key}: {value}")
        
        print(f"\n📄 Sample chunks (showing meaningful content):")
        
        # Show chunks with substantial content
        meaningful_chunks = [chunk for chunk in result.chunks if len(chunk.content) > 300]
        
        for i, chunk in enumerate(meaningful_chunks[:5]):
            print(f"\n--- Meaningful Chunk {i+1} ---")
            print(f"Title: {chunk.title}")
            print(f"URL: {chunk.url}")
            print(f"Type: {chunk.chunk_type}")
            print(f"Size: {len(chunk.content)} chars")
            print(f"Words: {chunk.metadata['word_count']}")
            print(f"Preview: {chunk.content[:200]}...")
            
        print(f"\n🎯 Quality Metrics:")
        print(f"   Total chunks: {len(result.chunks)}")
        print(f"   Meaningful chunks (>300 chars): {len(meaningful_chunks)}")
        print(f"   Average meaningful chunk size: {sum(len(c.content) for c in meaningful_chunks) // len(meaningful_chunks) if meaningful_chunks else 0} chars")
            
    except FileNotFoundError:
        print("❌ Crawler markdown file not found")
        print("Run the crawler first to generate markdown.md")


if __name__ == "__main__":
    main()
