# summarize_text.py
# Skill: Produce a structured summary of text content.
# Does NOT call Claude — pure local logic only.


def run(input_data):
    """
    Summarize text content with key metrics and extracted info.

    Args:
        input_data: dict with keys:
            - original_filename: str
            - original_content: str
            - execution_steps: list[str]

    Returns:
        dict with summary results
    """
    filename = input_data.get("original_filename", "unknown")
    content = input_data.get("original_content", "")
    steps = input_data.get("execution_steps", [])

    lines = content.strip().splitlines()
    words = content.split()
    sentences = [s.strip() for s in content.replace("\n", " ").split(".") if s.strip()]

    # Extract key lines (non-empty, stripped)
    key_lines = [line.strip() for line in lines if line.strip()][:10]

    return {
        "skill": "summarize_text",
        "filename": filename,
        "total_lines": len(lines),
        "total_words": len(words),
        "total_sentences": len(sentences),
        "key_lines": key_lines,
        "first_sentence": sentences[0] + "." if sentences else "[empty]",
        "steps_executed": steps,
    }
