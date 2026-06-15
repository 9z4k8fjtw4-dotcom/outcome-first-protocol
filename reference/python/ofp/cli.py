"""OFP command-line interface."""

import argparse
import sys
import pathlib


def main():
    parser = argparse.ArgumentParser(
        prog="ofp",
        description="Outcome First Protocol — reference implementation CLI",
    )
    sub = parser.add_subparsers(dest="command", metavar="command")

    # ofp conformance run <dir>
    conformance_p = sub.add_parser("conformance", help="Run or validate OFP conformance")
    conf_sub = conformance_p.add_subparsers(dest="conformance_command", metavar="subcommand")

    run_p = conf_sub.add_parser("run", help="Run all conformance fixtures in a directory")
    run_p.add_argument("path", help="Directory containing tc-*.json fixtures")

    val_p = conf_sub.add_parser("validate", help="Validate a recorded event log JSON file")
    val_p.add_argument("file", help="Path to JSON event log")

    # ofp demo
    demo_p = sub.add_parser("demo", help="Run a demo session with fake backends")
    demo_p.add_argument(
        "--input", default="I want to start a brand",
        help="User message to start the demo session"
    )

    args = parser.parse_args()

    if args.command == "conformance":
        from ofp.conformance import run_directory, validate_file
        if args.conformance_command == "run":
            ok = run_directory(pathlib.Path(args.path))
            sys.exit(0 if ok else 1)
        elif args.conformance_command == "validate":
            ok = validate_file(pathlib.Path(args.file))
            sys.exit(0 if ok else 1)
        else:
            conformance_p.print_help()
            sys.exit(1)

    elif args.command == "demo":
        from ofp.demo import run_demo
        run_demo(args.input)

    else:
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
