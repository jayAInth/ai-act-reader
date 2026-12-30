"""Command line: aiact search | show | ask | demo | index | serve | mcp | fetch | build."""

from __future__ import annotations

import argparse
import sys

from . import service
from .agent import Agent, as_text
from .corpus import LANGS, NotFound
from .llm import ChatModel, LLMError, NotConfigured
from .search import IndexMissing, build_index, default_embedder, searcher

NOTE = "Not legal advice. Check the authentic text on EUR-Lex."


def _search(args: argparse.Namespace) -> None:
    found = service.run_search(args.query, args.lang, args.limit, args.mode)
    print(f"{found.mode} search, text as of {found.text_version}")
    if found.mode == "keyword" and args.mode is None:
        print("(run `aiact index` once to also match everyday wording)")
    if not found.results:
        print("Nothing found.")
    for n, result in enumerate(found.results, start=1):
        title = f" - {result.title}" if result.title else ""
        print(f"\n{n}. {result.citation}{title}  [{result.provision_id}]")
        for passage in result.passages[:1]:
            text = " ".join(passage.text.split())
            print(f"   {passage.citation}: {text[:300]}{'...' if len(text) > 300 else ''}")


def _show(args: argparse.Namespace) -> None:
    found = service.get_provision(args.reference, args.lang or "en")
    print(found.text)
    amended = ", changed by Regulation (EU) 2026/1744" if found.amended else ""
    print(f"\nText as of {found.text_version}{amended}. Source: {found.source}")


def _ask(args: argparse.Namespace) -> None:
    try:
        model = ChatModel.from_env()
    except NotConfigured as error:
        print(f"{error}\n\nNo answer was generated. These passages match best:\n", file=sys.stderr)
        _search(argparse.Namespace(query=args.question, lang=args.lang, limit=3, mode=None))
        raise SystemExit(2) from None
    answer = Agent(model).answer(args.question, args.lang)
    if args.json:
        print(answer.model_dump_json(indent=2))
        return
    if args.steps:
        print("\n".join(f"> {step}" for step in answer.steps), end="\n\n")
    print(as_text(answer))
    print(f"\n{answer.model}, {answer.model_calls} model calls. {NOTE}")


def _demo(args: argparse.Namespace) -> None:
    recorded = service.recordings()
    print(f"RECORDED on {recorded.date} with {recorded.model}. This is not a live answer.\n")
    if args.number is None:
        for n, answer in enumerate(recorded.answers, start=1):
            print(f"{n:3}. {answer.question}")
        print("\nShow one with: aiact demo NUMBER")
        return
    if not 1 <= args.number <= len(recorded.answers):
        raise NotFound(f"there are recorded answers 1 to {len(recorded.answers)}")
    answer = recorded.answers[args.number - 1]
    print(f"{answer.question}\n")
    print("\n".join(f"> {step}" for step in answer.steps), end="\n\n")
    print(as_text(answer))
    print(f"\n{NOTE}")


def _index(args: argparse.Namespace) -> None:
    print("Loading the embedding model (about 118 MB on the first run)...")
    for lang in LANGS:
        print(f"{lang}: {build_index(lang, default_embedder())}")
    searcher.cache_clear()


def _serve(args: argparse.Namespace) -> None:
    import uvicorn

    uvicorn.run("aiact.api:app", host=args.host, port=args.port)


def _mcp(args: argparse.Namespace) -> None:
    from .mcp_server import server

    server.run()


def _fetch(args: argparse.Namespace) -> None:
    from .build import fetch

    fetch(args.update_hashes)


def _build(args: argparse.Namespace) -> None:
    from .build import build

    print(build())


def _web(args: argparse.Namespace) -> None:
    from .web_export import export

    export()


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="aiact", description=__doc__, epilog=NOTE)
    sub = top.add_subparsers(required=True, metavar="COMMAND")

    search = sub.add_parser("search", help="search the Act (no model needed)")
    search.add_argument("query")
    search.add_argument("--lang", choices=LANGS)
    search.add_argument("--mode", choices=("hybrid", "keyword", "semantic"))
    search.add_argument("-n", "--limit", type=int, default=5)
    search.set_defaults(run=_search)

    show = sub.add_parser("show", help="print one article, recital or annex")
    show.add_argument("reference", help="art-6, 'Article 6', anx-III, rec-53")
    show.add_argument("--lang", choices=LANGS)
    show.set_defaults(run=_show)

    ask = sub.add_parser("ask", help="answer a question with checked citations (needs a model)")
    ask.add_argument("question")
    ask.add_argument("--lang", choices=LANGS)
    ask.add_argument("--steps", action="store_true", help="show what the agent did")
    ask.add_argument("--json", action="store_true")
    ask.set_defaults(run=_ask)

    demo = sub.add_parser("demo", help="show recorded answers (no model needed)")
    demo.add_argument("number", type=int, nargs="?")
    demo.set_defaults(run=_demo)

    index = sub.add_parser("index", help="build the vector index for hybrid search")
    index.set_defaults(run=_index)

    serve = sub.add_parser("serve", help="start the HTTP API")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.set_defaults(run=_serve)

    sub.add_parser("mcp", help="start the MCP server on stdio").set_defaults(run=_mcp)

    fetch = sub.add_parser("fetch", help="download the official texts (maintainers)")
    fetch.add_argument("--update-hashes", action="store_true")
    fetch.set_defaults(run=_fetch)
    sub.add_parser("build", help="rebuild the corpus from them").set_defaults(run=_build)
    sub.add_parser("web-data", help="write the website's data files").set_defaults(run=_web)
    return top


def main(argv: list[str] | None = None) -> None:
    args = parser().parse_args(argv)
    try:
        args.run(args)
    except (LLMError, IndexMissing, NotFound, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
