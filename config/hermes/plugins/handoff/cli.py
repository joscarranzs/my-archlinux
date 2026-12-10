"""``hermes rotate`` — the out-of-session half of the handoff plugin."""

from __future__ import annotations


def setup(parser) -> None:
    parser.add_argument("name", nargs="?", help="title for the new session")
    parser.add_argument("--no-delete", action="store_true", help="keep the old session")
    parser.add_argument("--no-exec", action="store_true",
                        help="print the resume command instead of opening it")
    parser.set_defaults(func=run)


def run(args) -> int:
    from . import rotate_cli  # late: the package imports this module at load time

    return rotate_cli(args)
