#!/usr/bin/env python3
"""
EdgeParse CLI Runner Script
Usage:
    python parse.py <path_to_pdf> [--format markdown|json|text|html] [--pages 1-5] [--cluster] [--out output.md]
"""
import sys
import argparse
import edgeparse

def main():
    if sys.stdout.encoding.lower() != 'utf-8':
        try:
            sys.stdout.reconfigure(encoding='utf-8')
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="EdgeParse high-performance PDF extractor")
    parser.add_argument("pdf_path", help="Path to PDF file")
    parser.add_argument("-f", "--format", default="markdown", choices=["markdown", "json", "text", "html"], help="Output format (default: markdown)")
    parser.add_argument("-p", "--pages", default=None, help="Page range (e.g. 1-5 or 1,3,7-10)")
    parser.add_argument("-c", "--cluster", action="store_true", help="Enable spatial clustering for borderless tables")
    parser.add_argument("-o", "--out", default=None, help="Save output to file")

    args = parser.parse_args()
    table_method = "cluster" if args.cluster else "default"

    try:
        content = edgeparse.convert(
            args.pdf_path,
            format=args.format,
            pages=args.pages,
            table_method=table_method
        )
    except Exception as e:
        print(f"Error extracting PDF: {e}", file=sys.stderr)
        sys.exit(1)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Successfully extracted {args.pdf_path} -> {args.out}")
    else:
        print(content)

if __name__ == "__main__":
    main()
