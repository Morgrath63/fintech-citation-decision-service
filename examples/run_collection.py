import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.citation_service import InfraiClient, collect_note


def main() -> None:
    bucket = os.environ.get("INFRAI_RESEARCH_BUCKET", "research-notes")
    result = collect_note(InfraiClient(), "fintech payment event citation collection", bucket)
    print(result["decision"], len(result["citations"]), result["id"])


if __name__ == "__main__":
    main()
