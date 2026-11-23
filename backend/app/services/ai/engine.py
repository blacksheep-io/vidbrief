"""
VidBrief - AI Intelligence Engine
Hierarchical summarization with configurable LLM providers.
"""
import json
import logging
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from ..extraction.base import TranscriptSegment

logger = logging.getLogger(__name__)


class ReadingDepth(str, Enum):
    QUICK_BRIEF = "quick_brief"
    SMART_NOTES = "smart_notes"
    DETAILED_NOTES = "detailed_notes"


@dataclass
class DocumentSection:
    """A section of the generated document."""
    title: str
    content: str
    subsections: list['DocumentSection'] = field(default_factory=list)
    timestamps: list[tuple[float, float]] = field(default_factory=list)
    section_type: str = "content"  # content, takeaway, definition, example


@dataclass
class GeneratedDocument:
    """The final AI-generated document."""
    title: str
    summary: str
    sections: list[DocumentSection] = field(default_factory=list)
    key_takeaways: list[str] = field(default_factory=list)
    topics: list[dict] = field(default_factory=list)
    definitions: list[dict] = field(default_factory=list)
    reading_depth: ReadingDepth = ReadingDepth.SMART_NOTES
    source_language: str = "en"
    output_language: str = "en"
    total_tokens_used: int = 0
    metadata: dict = field(default_factory=dict)


class LLMProvider:
    """Abstract LLM provider for configurable AI backends."""
    
    def __init__(self, provider: str, api_key: str, model: str):
        self.provider = provider
        self.api_key = api_key
        self.model = model
        self._client = None
        self.total_tokens = 0
    
    def _get_client(self):
        if self._client is None:
            if self.provider == "openai":
                from openai import OpenAI
                self._client = OpenAI(api_key=self.api_key)
            elif self.provider == "google":
                from google import genai
                self._client = genai.Client(api_key=self.api_key)
            elif self.provider == "anthropic":
                import anthropic
                self._client = anthropic.Anthropic(api_key=self.api_key)
            else:
                raise ValueError(f"Unsupported LLM provider: {self.provider}")
        return self._client
    
    def complete(self, messages: list[dict], temperature: float = 0.3, max_tokens: int = 4096) -> str:
        """Send a completion request to the LLM."""
        client = self._get_client()
        
        if self.provider == "openai":
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            self.total_tokens += response.usage.total_tokens if response.usage else 0
            return response.choices[0].message.content or ""
        
        elif self.provider == "google":
            # Combine messages into a prompt
            prompt = "\n\n".join(
                f"{'System' if m['role'] == 'system' else 'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}"
                for m in messages
            )
            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
                config={
                    "temperature": temperature,
                    "max_output_tokens": max_tokens,
                }
            )
            return response.text or ""

        elif self.provider == "anthropic":
            system_content = next((m["content"] for m in messages if m["role"] == "system"), None)
            user_messages = [
                {"role": m["role"], "content": m["content"]}
                for m in messages
                if m["role"] != "system"
            ]
            response = client.messages.create(
                model=self.model,
                system=system_content if system_content else "",
                messages=user_messages,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            if response.usage:
                self.total_tokens += response.usage.input_tokens + response.usage.output_tokens
            return response.content[0].text if response.content else ""

        return ""


class AIEngine:
    """
    VidBrief AI Intelligence Engine.
    Implements hierarchical summarization with chunking.
    """
    
    def __init__(self, llm: LLMProvider, chunk_size: int = 4000, chunk_overlap: int = 200):
        self.llm = llm
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def process(
        self,
        segments: list[TranscriptSegment],
        full_text: str,
        reading_depth: ReadingDepth = ReadingDepth.SMART_NOTES,
        source_language: str = "en",
        output_language: str = "en",
        include_timestamps: bool = True,
        preserve_examples: bool = True,
        extract_definitions: bool = True,
        include_takeaways: bool = True,
        title: str = "",
    ) -> GeneratedDocument:
        """Process transcript into structured document."""
        
        logger.info(f"AI processing: depth={reading_depth}, lang={output_language}")
        
        # Step 1: Normalize transcript
        normalized = self._normalize_transcript(full_text)
        
        # Step 2: Chunk the transcript
        chunks = self._chunk_text(normalized, segments)
        logger.info(f"Split into {len(chunks)} chunks")
        
        # Step 3: Analyze each chunk
        chunk_analyses = []
        for i, chunk in enumerate(chunks):
            logger.info(f"Analyzing chunk {i+1}/{len(chunks)}")
            analysis = self._analyze_chunk(
                chunk, i, len(chunks),
                reading_depth, source_language, output_language,
                include_timestamps, preserve_examples, extract_definitions,
            )
            chunk_analyses.append(analysis)
        
        # Step 4: Synthesize into final document
        logger.info("Synthesizing final document")
        document = self._synthesize_document(
            chunk_analyses, reading_depth,
            output_language, include_takeaways, title,
        )
        
        document.total_tokens_used = self.llm.total_tokens
        document.reading_depth = reading_depth
        document.source_language = source_language
        document.output_language = output_language
        
        return document
    
    def _normalize_transcript(self, text: str) -> str:
        """Clean and normalize transcript text."""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove common filler words/artifacts
        text = re.sub(r'\b(um|uh|hmm|ah|er)\b', '', text, flags=re.IGNORECASE)
        # Remove [Music], [Applause] etc.
        text = re.sub(r'\[(?:Music|Applause|Laughter|Inaudible)\]', '', text, flags=re.IGNORECASE)
        # Clean up extra spaces
        text = re.sub(r'\s+', ' ', text).strip()
        return text
    
    def _chunk_text(
        self, text: str, segments: list[TranscriptSegment]
    ) -> list[dict]:
        """Split text into manageable chunks with timestamps."""
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), self.chunk_size - self.chunk_overlap):
            chunk_words = words[i:i + self.chunk_size]
            chunk_text = ' '.join(chunk_words)
            
            # Find approximate timestamps for this chunk
            start_time = 0.0
            end_time = 0.0
            if segments:
                # Estimate position in the full text
                char_start = len(' '.join(words[:i]))
                char_end = char_start + len(chunk_text)
                total_chars = len(text)
                
                if total_chars > 0:
                    start_ratio = char_start / total_chars
                    end_ratio = min(char_end / total_chars, 1.0)
                    
                    total_duration = segments[-1].end_time if segments else 0
                    start_time = start_ratio * total_duration
                    end_time = end_ratio * total_duration
            
            chunks.append({
                'text': chunk_text,
                'start_time': start_time,
                'end_time': end_time,
                'index': len(chunks),
            })
        
        return chunks if chunks else [{'text': text, 'start_time': 0, 'end_time': 0, 'index': 0}]
    
    def _get_depth_instructions(self, depth: ReadingDepth) -> str:
        """Get LLM instructions for the given reading depth."""
        if depth == ReadingDepth.QUICK_BRIEF:
            return """Create a BRIEF summary (1-2 pages equivalent).
Focus ONLY on:
- The central topic and main thesis
- 3-5 key arguments or main points
- Final conclusions
- Essential takeaways
Be concise but preserve important nuances."""
        
        elif depth == ReadingDepth.SMART_NOTES:
            return """Create SMART NOTES (3-6 pages equivalent).
Include:
- Topic-wise organized explanations
- Important details and supporting points
- Key examples that illustrate concepts
- Definitions of important terms
- Main arguments with their reasoning
- Conclusions and implications
- Relevant timestamps where helpful
Balance thoroughness with readability."""
        
        else:  # DETAILED_NOTES
            return """Create DETAILED NOTES (comprehensive coverage).
Include:
- Thorough topic coverage with full explanations
- Supporting details and nuances
- Technical terminology with explanations
- All significant examples
- Important caveats and edge cases
- Detailed conclusions and implications
- Relationships between topics
Preserve important information even if the notes are longer."""
    
    def _analyze_chunk(
        self, chunk: dict, chunk_index: int, total_chunks: int,
        depth: ReadingDepth, source_lang: str, output_lang: str,
        include_timestamps: bool, preserve_examples: bool,
        extract_definitions: bool,
    ) -> dict:
        """Analyze a single chunk of transcript."""
        
        lang_instruction = ""
        if output_lang == "bn":
            lang_instruction = "Write your analysis in Bengali (বাংলা). Keep widely-used English technical terms in English."
        elif output_lang == "en":
            lang_instruction = "Write your analysis in English."
        else:
            lang_instruction = "Write your analysis in the same language as the source content."
        
        timestamp_note = ""
        if include_timestamps and chunk.get('start_time', 0) > 0:
            start_min = int(chunk['start_time'] // 60)
            start_sec = int(chunk['start_time'] % 60)
            end_min = int(chunk['end_time'] // 60)
            end_sec = int(chunk['end_time'] % 60)
            timestamp_note = f"\nThis content is from approximately {start_min}:{start_sec:02d} to {end_min}:{end_sec:02d}."
        
        extra_instructions = []
        if preserve_examples:
            extra_instructions.append("- Preserve important examples that illustrate key concepts")
        if extract_definitions:
            extra_instructions.append("- Extract and clearly mark definitions of important terms")
        
        extra_text = "\n".join(extra_instructions) if extra_instructions else ""
        
        depth_instructions = self._get_depth_instructions(depth)
        
        prompt = f"""You are an expert content analyst for VidBrief, an AI-powered knowledge extraction tool.

Analyze the following transcript segment (chunk {chunk_index + 1} of {total_chunks}).{timestamp_note}

{depth_instructions}

{lang_instruction}

Additional requirements:
{extra_text}

IMPORTANT RULES:
- Only include information explicitly stated in the transcript
- Do not invent quotes, statistics, or claims
- If something is unclear, note the uncertainty
- Preserve the speaker's intended meaning

Respond in JSON format:
{{
    "main_topics": ["topic1", "topic2"],
    "content": "Organized content following the depth instructions",
    "definitions": [{{"term": "...", "definition": "..."}}],
    "key_points": ["point1", "point2"],
    "examples": ["example1", "example2"]
}}

TRANSCRIPT SEGMENT:
{chunk['text'][:8000]}"""

        messages = [
            {"role": "system", "content": "You are an expert content analyst. Always respond in valid JSON."},
            {"role": "user", "content": prompt},
        ]
        
        try:
            response = self.llm.complete(messages, temperature=0.2, max_tokens=4096)
            # Try to parse JSON from response
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                analysis = json.loads(json_match.group())
            else:
                analysis = {
                    "main_topics": [],
                    "content": response,
                    "definitions": [],
                    "key_points": [],
                    "examples": [],
                }
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f"Failed to parse chunk analysis: {e}")
            analysis = {
                "main_topics": [],
                "content": response if 'response' in dir() else "Analysis failed",
                "definitions": [],
                "key_points": [],
                "examples": [],
            }
        
        analysis['timestamp'] = {
            'start': chunk.get('start_time', 0),
            'end': chunk.get('end_time', 0),
        }
        
        return analysis
    
    def _synthesize_document(
        self, chunk_analyses: list[dict],
        depth: ReadingDepth, output_lang: str,
        include_takeaways: bool, title: str,
    ) -> GeneratedDocument:
        """Synthesize chunk analyses into a coherent final document."""
        
        # Collect all data from chunks
        all_topics = []
        all_content = []
        all_definitions = []
        all_key_points = []
        all_examples = []
        
        for analysis in chunk_analyses:
            all_topics.extend(analysis.get('main_topics', []))
            all_content.append(analysis.get('content', ''))
            all_definitions.extend(analysis.get('definitions', []))
            all_key_points.extend(analysis.get('key_points', []))
            all_examples.extend(analysis.get('examples', []))
        
        # Deduplicate topics
        unique_topics = list(dict.fromkeys(all_topics))
        
        # Deduplicate definitions
        seen_terms = set()
        unique_definitions = []
        for d in all_definitions:
            term = d.get('term', '').lower()
            if term and term not in seen_terms:
                seen_terms.add(term)
                unique_definitions.append(d)
        
        # Create synthesis prompt
        combined_content = "\n\n---\n\n".join(all_content)
        
        lang_instruction = ""
        if output_lang == "bn":
            lang_instruction = "Write the final document in Bengali (বাংলা). Keep widely-used English technical terms in English."
        elif output_lang == "en":
            lang_instruction = "Write the final document in English."
        
        depth_desc = {
            ReadingDepth.QUICK_BRIEF: "a brief 1-2 page summary",
            ReadingDepth.SMART_NOTES: "well-organized smart notes (3-6 pages)",
            ReadingDepth.DETAILED_NOTES: "comprehensive detailed notes",
        }
        
        takeaway_instruction = ""
        if include_takeaways:
            takeaway_instruction = "Include a 'Key Takeaways' section with 5-10 actionable takeaways."
        
        synthesis_prompt = f"""You are creating the final document for VidBrief.

Combine the following chunk analyses into {depth_desc.get(depth, 'organized notes')}.

Title: {title or 'Untitled Content'}

{lang_instruction}

Topics covered: {', '.join(unique_topics[:20])}

Requirements:
1. Create a coherent, well-structured document
2. Organize by topics, not by chunk order
3. Remove redundancy between chunks
4. Maintain a professional, editorial tone
5. Use clear headings and subheadings
6. {takeaway_instruction}
7. Do NOT invent information not present in the analyses

Format your response as a well-structured document with Markdown headings.
Use ## for main sections and ### for subsections.

CHUNK ANALYSES TO SYNTHESIZE:
{combined_content[:12000]}"""
        
        messages = [
            {"role": "system", "content": "You are an expert document editor creating polished reading material."},
            {"role": "user", "content": synthesis_prompt},
        ]
        
        try:
            final_content = self.llm.complete(messages, temperature=0.3, max_tokens=8192)
        except Exception as e:
            logger.error(f"Synthesis failed: {e}")
            final_content = combined_content
        
        # Parse sections from the markdown response
        sections = self._parse_markdown_sections(final_content)
        
        # Generate key takeaways if not already in the document
        takeaways = all_key_points[:10] if all_key_points else []
        
        # Create topic list
        topics = [{"name": t, "mentioned_count": all_topics.count(t)} 
                  for t in unique_topics[:15]]
        topics.sort(key=lambda x: x['mentioned_count'], reverse=True)
        
        # Build summary (first paragraph or generated)
        summary = final_content[:500].split('\n\n')[0] if final_content else ""
        
        return GeneratedDocument(
            title=title or "Untitled Content",
            summary=summary,
            sections=sections,
            key_takeaways=takeaways,
            topics=topics,
            definitions=unique_definitions,
        )
    
    def _parse_markdown_sections(self, markdown: str) -> list[DocumentSection]:
        """Parse markdown into DocumentSection objects."""
        sections = []
        current_section = None
        current_subsection = None
        
        for line in markdown.split('\n'):
            if line.startswith('## '):
                if current_section:
                    # Close the open subsection before closing its section,
                    # otherwise subsections at section boundaries are lost.
                    if current_subsection:
                        current_section.subsections.append(current_subsection)
                        current_subsection = None
                    sections.append(current_section)
                current_section = DocumentSection(
                    title=line[3:].strip(),
                    content="",
                )
                current_subsection = None
            elif line.startswith('### ') and current_section:
                if current_subsection:
                    current_section.subsections.append(current_subsection)
                current_subsection = DocumentSection(
                    title=line[4:].strip(),
                    content="",
                )
            elif current_subsection:
                current_subsection.content += line + '\n'
            elif current_section:
                current_section.content += line + '\n'
            # Lines before any section header go to summary
        
        # Don't forget the last sections
        if current_subsection and current_section:
            current_section.subsections.append(current_subsection)
        if current_section:
            sections.append(current_section)
        
        # Clean up content
        for section in sections:
            section.content = section.content.strip()
            for sub in section.subsections:
                sub.content = sub.content.strip()
        
        return sections
