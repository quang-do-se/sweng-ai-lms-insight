"""CLI for API/agent demonstrations without a browser."""

from __future__ import annotations

import argparse
import json

from .agent import investigate
from .config import load_environment


def main() -> None:
    parser = argparse.ArgumentParser(description="Read-only Canvas enrollment investigator")
    parser.add_argument("--student-id", default="stu-1001")
    parser.add_argument("--section-id", default="sec-101")
    parser.add_argument("--admin", default="demo-north")
    parser.add_argument("--question", default="Why is the student enrolled?")
    parser.add_argument("--llm", action="store_true", help="LLM narrative; needs API key")
    args = parser.parse_args()
    load_environment()
    response = investigate(args.student_id, args.section_id, args.admin, args.question, use_llm=args.llm)
    print(response["report_markdown"])
    print("\n=== HTTP Tool Trace ===")
    print(json.dumps(response["tool_trace"], indent=2))
    if args.llm:
        print("\n=== LLM Narrative ===")
        print(response["ai_explanation"])


if __name__ == "__main__":
    main()
