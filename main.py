import argparse
from typing import Any, Dict

import requests
from colorama import Back, Style, init

init(autoreset=True)

QUERY_URL = "https://grep.app/api/search?q="

parser = argparse.ArgumentParser()
subparsers = parser.add_subparsers(dest="command")


def add_output_flags(command_parser: argparse.ArgumentParser) -> None:
    group = command_parser.add_argument_group("Output", "Output verbosity options")
    exclusive_group = group.add_mutually_exclusive_group(required=False)
    exclusive_group.add_argument(
        "--verbose", "-v", help="Print verbose output", action="store_true"
    )
    exclusive_group.add_argument(
        "--quiet", "-q", help="Print minimal output", action="store_true"
    )


COMMAND_SPECS = [
    ("repos", "repositories"),
    ("paths", "paths"),
    ("langs", "languages"),
    ("code", "code snippets"),
    ("data", "get a specific type of information"),
]

ARG_TO_TEXT = {
    "repos": "Repositories",
    "paths": "Paths",
    "langs": "Languages",
    "code": "Code snippets",
    "data": "Data",
}

for command, noun in COMMAND_SPECS:
    command_parser = subparsers.add_parser(command, help=f"Search {noun} for a query")
    add_output_flags(command_parser)
    if command == "data":
        command_parser.add_argument(
            "data_type",
            type=str,
            choices=["repos", "paths", "langs"],
            help="The type of data to retrieve (repos, paths, langs)",
        )
    command_parser.add_argument(
        "query", type=str, help=f"The search query to look for in {noun}"
    )
    command_parser.add_argument(
        "--case-sensitive",
        "-c",
        action="store_true",
        help="Perform a case-sensitive search",
    )
    command_parser.add_argument(
        "--whole-word", "-w", action="store_true", help="Match whole words only"
    )
    command_parser.add_argument(
        "--regex",
        "-r",
        action="store_true",
        help="Treat the query as a regular expression",
    )


def search(
    query: str,
    verbose: bool = False,
    quiet: bool = False,
    case_sensitive: bool = False,
    whole_word: bool = False,
    regex: bool = False,
) -> Dict[str, Any]:
    try:
        if verbose:
            print(f"Searching for '{query}'...")
        params = ""
        if case_sensitive:
            params += "&case=true"
        if whole_word:
            params += "&words=true"
        if regex:
            params += "&regexp=true"
        response = requests.get(QUERY_URL + query + params)
        response.raise_for_status()
        results = response.json()
        return results
    except requests.RequestException as e:
        if not quiet:
            print(f"An error occurred: {e}")
    return {}


args = parser.parse_args()

if args.command in ("repos", "paths", "langs") or (
    args.command == "data" and args.data_type in ("repos", "paths", "langs")
):
    results = search(
        args.query,
        verbose=args.verbose,
        quiet=args.quiet,
        case_sensitive=args.case_sensitive,
        whole_word=args.whole_word,
        regex=args.regex,
    )

    facets = results.get("facets", {})
    type_key = args.command if args.command != "data" else args.data_type
    stuff = facets.get(type_key[:-1], [])
    buckets = stuff.get("buckets", [])

    print(f"{ARG_TO_TEXT[type_key]} matching '{args.query}':")
    for bucket in buckets:
        print(f"- {bucket['val']} ({bucket['count']} occurrences)")
elif args.command == "code":
    results = search(
        args.query,
        verbose=args.verbose,
        quiet=args.quiet,
        case_sensitive=args.case_sensitive,
        whole_word=args.whole_word,
        regex=args.regex,
    )

    hits = results.get("hits", {}).get("hits", [])
    print(f"Code snippets matching '{args.query}':")
    for hit in hits:
        print(f"- {hit['repo']} ({hit['path']})")
        text = (
            hit["content"]["snippet"]
            .replace("<mark>", Back.BLUE + Style.BRIGHT)
            .replace("</mark>", Style.RESET_ALL)
        )
        print(f"  {text}\n")
elif args.command is None:
    parser.print_help()
