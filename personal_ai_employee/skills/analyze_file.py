# analyze_file.py
# Skill: Analyze a file's content and return structured metadata.
# Does NOT call Claude — pure local logic only.

import os
from pathlib import Path


def run(input_data):
    """
    Analyze a file and return structured metadata.

    Args:
        input_data: dict with keys:
            - original_filename: str
            - original_content: str
            - execution_steps: list[str]

    Returns:
        dict with analysis results
    """
    filename = input_data.get("original_filename", "unknown")
    content = input_data.get("original_content", "")
    steps = input_data.get("execution_steps", [])

    ext = Path(filename).suffix.lower()
    lines = content.splitlines()
    word_count = len(content.split())
    char_count = len(content)

    # Detect file type category
    type_map = {
        ".txt": "plain_text",
        ".md": "markdown",
        ".py": "python_script",
        ".js": "javascript",
        ".json": "json_data",
        ".csv": "spreadsheet",
        ".html": "web_page",
        ".xml": "xml_data",
    }
    file_type = type_map.get(ext, "unknown")

    return {
        "skill": "analyze_file",
        "filename": filename,
        "file_type": file_type,
        "extension": ext,
        "line_count": len(lines),
        "word_count": word_count,
        "char_count": char_count,
        "is_empty": char_count == 0,
        "preview": content[:200] if content else "[empty]",
        "steps_executed": steps,
    }
