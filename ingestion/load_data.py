import csv
from pathlib import Path


def load_csv_dataset(file_path):
    """
    Load the CSV knowledge base file.

    Expected CSV columns:
    id,title,content

    Returns:
        A list of dictionaries, where each dictionary represents one document.
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {file_path}")

    documents = []

    with file_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        required_columns = {"id", "title", "content"}
        existing_columns = set(reader.fieldnames or [])

        missing_columns = required_columns - existing_columns
        if missing_columns:
            raise ValueError(f"Missing required columns in CSV: {missing_columns}")

        for row in reader:
            doc_id = str(row["id"]).strip()
            title = row["title"].strip()
            content = row["content"].strip()

            if not doc_id or not title or not content:
                continue

            documents.append(
                {
                    "id": doc_id,
                    "title": title,
                    "content": content,
                }
            )

    if not documents:
        raise ValueError("Dataset loaded successfully, but it contains no valid documents.")

    return documents