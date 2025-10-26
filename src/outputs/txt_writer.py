import os


def save_txt(content: str, filepath: str) -> None:
    """
    Save AI-generated content into a .txt file with UTF-8 encoding.
    """
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write("=== AI Generated Document ===\n\n")
        f.write(content.strip())
        f.write("\n\n=== End of Document ===")
