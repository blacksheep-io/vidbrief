"""Tests for the AI summarization engine using a fake LLM provider."""

from __future__ import annotations

import json

from app.services.ai.engine import AIEngine, LLMProvider, ReadingDepth
from app.services.extraction.base import TranscriptSegment


class FakeLLM(LLMProvider):
    """LLM stub returning canned responses; records the calls it received."""

    def __init__(self):
        super().__init__("openai", "fake-key", "fake-model")
        self.calls: list[dict] = []

    def complete(self, messages, temperature=0.3, max_tokens=4096) -> str:
        prompt = messages[-1]["content"] if messages else ""
        self.calls.append({"prompt": prompt, "temperature": temperature})

        if "TRANSCRIPT SEGMENT:" in prompt:
            # Chunk analysis: return JSON
            return json.dumps(
                {
                    "main_topics": ["Topic A"],
                    "content": "Chunk content about Topic A.",
                    "definitions": [{"term": "Widget", "definition": "A small gadget."}],
                    "key_points": ["Key point one"],
                    "examples": ["Example one"],
                }
            )
        if "CHUNK ANALYSES TO SYNTHESIZE:" in prompt:
            # Synthesis: return markdown
            return (
                "Executive summary paragraph.\n\n"
                "## Main Topic\n\nCombined body text.\n\n"
                "### Subtopic\n\nSub detail.\n\n"
                "## Key Takeaways\n\nTakeaway one."
            )
        return "{}"


def _sample_segments() -> list[TranscriptSegment]:
    words = " ".join(f"word{i}" for i in range(1200))
    return [
        TranscriptSegment(0.0, 30.0, words[: len(words) // 2]),
        TranscriptSegment(30.0, 60.0, words[len(words) // 2 :]),
    ]


# ── Normalization ─────────────────────────────────────────────────────────
def test_normalize_transcript():
    engine = AIEngine(FakeLLM())
    text = "Um hello   [Music]  world [Applause]  ah"
    normalized = engine._normalize_transcript(text)
    assert normalized == "hello world"


# ── Chunking ──────────────────────────────────────────────────────────────
def test_chunk_text_splits_and_sizes():
    engine = AIEngine(FakeLLM(), chunk_size=100, chunk_overlap=10)
    text = " ".join(f"w{i}" for i in range(250))
    chunks = engine._chunk_text(text, [])
    # 250 words, step 90 → chunks at 0, 90, 180 → 3 chunks
    assert len(chunks) == 3
    assert chunks[0]["index"] == 0
    assert all(len(c["text"].split()) <= 100 for c in chunks)


def test_chunk_text_single_small_text():
    engine = AIEngine(FakeLLM(), chunk_size=4000, chunk_overlap=200)
    chunks = engine._chunk_text("short text", [])
    assert len(chunks) == 1
    assert chunks[0]["text"] == "short text"


# ── Depth instructions ────────────────────────────────────────────────────
def test_depth_instructions_all_depths():
    engine = AIEngine(FakeLLM())
    for depth in ReadingDepth:
        instructions = engine._get_depth_instructions(depth)
        assert instructions.strip()


# ── Chunk analysis JSON fallback ──────────────────────────────────────────
def test_analyze_chunk_parses_json_and_adds_timestamp():
    engine = AIEngine(FakeLLM())
    chunk = {"text": "some transcript text", "start_time": 65.0, "end_time": 125.0}
    analysis = engine._analyze_chunk(
        chunk, 0, 1, ReadingDepth.SMART_NOTES, "en", "en",
        include_timestamps=True, preserve_examples=True, extract_definitions=True,
    )
    assert analysis["main_topics"] == ["Topic A"]
    assert analysis["definitions"][0]["term"] == "Widget"
    assert analysis["timestamp"] == {"start": 65.0, "end": 125.0}


def test_analyze_chunk_falls_back_on_invalid_json():
    class BrokenLLM(FakeLLM):
        def complete(self, messages, temperature=0.3, max_tokens=4096):
            return "not json at all {"

    engine = AIEngine(BrokenLLM())
    analysis = engine._analyze_chunk(
        {"text": "x", "start_time": 0, "end_time": 1}, 0, 1,
        ReadingDepth.QUICK_BRIEF, "en", "en", True, True, True,
    )
    assert "content" in analysis
    assert analysis["main_topics"] == []


# ── End-to-end processing ─────────────────────────────────────────────────
def test_process_end_to_end():
    llm = FakeLLM()
    engine = AIEngine(llm, chunk_size=100, chunk_overlap=10)
    document = engine.process(
        _sample_segments(),
        " ".join(f"w{i}" for i in range(1200)),
        reading_depth=ReadingDepth.SMART_NOTES,
        output_language="en",
        title="Test Video",
    )

    assert document.title == "Test Video"
    assert document.reading_depth == ReadingDepth.SMART_NOTES
    assert document.summary.startswith("Executive summary")
    assert document.sections, "expected parsed sections"
    assert document.sections[0].title == "Main Topic"
    assert document.sections[0].subsections[0].title == "Subtopic"
    assert document.key_takeaways, "expected takeaways"
    assert document.topics, "expected topics"
    assert document.definitions[0]["term"] == "Widget"
    # Every chunk + synthesis produced LLM calls
    assert llm.calls
    assert len([c for c in llm.calls if "TRANSCRIPT SEGMENT:" in c["prompt"]]) >= 1
    assert any("CHUNK ANALYSES" in c["prompt"] for c in llm.calls)


def test_process_bengali_language_instruction():
    llm = FakeLLM()
    engine = AIEngine(llm, chunk_size=4000, chunk_overlap=200)
    document = engine.process(
        _sample_segments(),
        "some transcript",
        output_language="bn",
        title="Test",
    )
    assert document.output_language == "bn"
    synthesis_call = [c for c in llm.calls if "CHUNK ANALYSES" in c["prompt"]][-1]
    assert "Bengali" in synthesis_call["prompt"]


# ── Markdown section parsing ──────────────────────────────────────────────
def test_parse_markdown_sections():
    engine = AIEngine(FakeLLM())
    markdown = (
        "Preamble text\n\n"
        "## Section One\n\nBody one\n\n"
        "### Sub A\n\nSub body\n\n"
        "## Section Two\n\nBody two\n"
    )
    sections = engine._parse_markdown_sections(markdown)
    assert [s.title for s in sections] == ["Section One", "Section Two"]
    assert sections[0].subsections[0].title == "Sub A"
    assert "Body one" in sections[0].content
    assert "Sub body" in sections[0].subsections[0].content
