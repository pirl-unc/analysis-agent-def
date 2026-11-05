#!/usr/bin/env python3
import argparse
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator


def main():
    parser = argparse.ArgumentParser(description="Validate YAML against a JSON-Schema-compatible YAML schema.")
    parser.add_argument("schema")
    parser.add_argument("document")
    args = parser.parse_args()

    schema_path = Path(args.schema)
    document_path = Path(args.document)

    schema = yaml.safe_load(schema_path.read_text())
    document = yaml.safe_load(document_path.read_text())

    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(document), key=lambda error: list(error.absolute_path))

    if errors:
        for error in errors:
            location = ".".join(str(part) for part in error.absolute_path) or "<root>"
            print(f"FAIL {location}: {error.message}")
        raise SystemExit(1)

    print(f"PASS {document_path} validates against {schema_path}")


if __name__ == "__main__":
    main()
