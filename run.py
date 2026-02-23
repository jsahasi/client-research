#!/usr/bin/env python3
"""ON24 Client Research Agent — CLI entry point.

Usage:
    python run.py "Snowflake" --domain snowflake.com --industry "Cloud Data Platform"
    python run.py "HubSpot" --products "Marketing Hub,Sales Hub,Service Hub"
    python run.py "Salesforce" --events events.json --output ./output
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Produce an ON24 Client Intelligence Brief as JSON.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "company_name",
        help="Company name to research (required)",
    )
    parser.add_argument(
        "--domain",
        default="",
        help="Company website domain (e.g., snowflake.com). Auto-detected if omitted.",
    )
    parser.add_argument(
        "--industry",
        default="",
        help='Industry classification (e.g., "Cloud Data Platform"). Auto-detected if omitted.',
    )
    parser.add_argument(
        "--geos",
        default="",
        help='Comma-separated target geographies (e.g., "NA,EMEA")',
    )
    parser.add_argument(
        "--products",
        default="",
        help='Comma-separated known products (e.g., "Product A,Product B")',
    )
    parser.add_argument(
        "--events",
        default="",
        help="Path to a JSON file containing an array of known events/webinars",
    )
    parser.add_argument(
        "--constraints",
        default="",
        help='Research constraints (e.g., "only last 12 months")',
    )
    parser.add_argument(
        "--output",
        default="./output",
        help="Output directory for the JSON brief (default: ./output)",
    )

    args = parser.parse_args()

    # Load .env for ANTHROPIC_API_KEY
    load_dotenv()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(
            "Error: ANTHROPIC_API_KEY not set. "
            "Set it in .env or as an environment variable.",
            file=sys.stderr,
        )
        sys.exit(1)

    # Parse optional inputs
    target_geos = [g.strip() for g in args.geos.split(",") if g.strip()] if args.geos else []
    known_products = [p.strip() for p in args.products.split(",") if p.strip()] if args.products else []

    events_list: list[dict] | None = None
    if args.events:
        events_path = Path(args.events)
        if events_path.exists():
            with open(events_path) as f:
                events_list = json.load(f)
            print(f"  Loaded {len(events_list)} events from {events_path}", file=sys.stderr)
        else:
            print(f"  Warning: Events file {events_path} not found, skipping.", file=sys.stderr)

    # Import here to allow --help without dependencies
    from client_research.orchestrator import Orchestrator

    # Run the pipeline
    orchestrator = Orchestrator(
        company_name=args.company_name,
        domain=args.domain,
        industry=args.industry,
        target_geos=target_geos,
        known_products=known_products,
        events_list=events_list,
        constraints=args.constraints,
    )

    brief = orchestrator.run()

    # Write output
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    safe_name = args.company_name.lower().replace(" ", "_").replace("/", "_")
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    # JSON
    json_path = output_dir / f"{safe_name}_{timestamp}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        f.write(brief.to_json(indent=2))

    # HTML
    from client_research.html_renderer import render
    html_path = output_dir / f"{safe_name}_{timestamp}.html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(render(brief))

    print(f"\n  JSON written to: {json_path}", file=sys.stderr)
    print(f"  HTML written to: {html_path}", file=sys.stderr)
    print(f"  JSON size: {json_path.stat().st_size:,} bytes", file=sys.stderr)
    print(f"  HTML size: {html_path.stat().st_size:,} bytes", file=sys.stderr)


if __name__ == "__main__":
    main()
