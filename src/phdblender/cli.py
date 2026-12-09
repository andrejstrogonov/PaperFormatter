"""Command line interface of PhdBlender.

Commands:
    init-db                 create/fill the SQLite rule base
    show                    print rules, styles and sections of a profile
    generate                generate an article skeleton in Markdown
    convert                 convert article Markdown or txt to Word (.docx)
"""
import argparse
import os
import sys
from pathlib import Path

from . import rules_db
from .generator import generate_skeleton
from .md2docx import convert_markdown
from .gost_rules import GOST_PROFILE_NAMES
from .package_builder import build_package
from .seed_data import PROFILES

DEFAULT_DB = os.environ.get("PHDBLENDER_DB", "data/vak_rules.db")


def _open_db(args):
    db_path = getattr(args, "db", None) or DEFAULT_DB
    existed = Path(db_path).exists()
    conn = rules_db.init_db(db_path)
    if not existed:
        print(f"Rule base created: {db_path}")
    return conn


def cmd_init_db(args):
    conn = rules_db.init_db(args.db, force=args.force)
    for profile in rules_db.profiles(conn):
        n_rules = len(rules_db.get_flat_rules(conn, profile))
        n_styles = len(rules_db.get_styles(conn, profile))
        n_sections = len(rules_db.get_sections(conn, profile))
        print(f"  {profile}: {n_rules} rules, {n_styles} styles, {n_sections} sections")
    conn.close()
    return 0


def cmd_show(args):
    conn = _open_db(args)
    meta = rules_db.get_meta(conn, args.profile)
    for key, value in meta.items():
        print(f"{key}: {value}")
    print()
    for category, values in rules_db.get_rules(conn, args.profile).items():
        print(f"[{category}]")
        for name, value in values.items():
            print(f"  {name} = {value}")
    print()
    print("Styles:")
    for name in rules_db.get_styles(conn, args.profile):
        print(f"  {name}")
    conn.close()
    return 0


def cmd_generate(args):
    conn = _open_db(args)
    markdown = generate_skeleton(conn, profile=args.profile,
                                 author=args.author, title=args.title)
    conn.close()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(markdown, encoding="utf-8")
    print(f"Skeleton written: {out} (profile: {args.profile})")
    return 0


SOURCE_SUFFIXES = (".md", ".txt")


def cmd_convert(args):
    conn = _open_db(args)
    md_path = Path(args.input)
    if md_path.suffix.lower() not in SOURCE_SUFFIXES:
        raise SystemExit(f"Unsupported input format: {md_path.suffix} (expected .md or .txt)")
    md_text = md_path.read_text(encoding="utf-8-sig")
    out = convert_markdown(
        md_text, args.out, conn, profile=args.profile,
        number_sections=not args.no_numbering, base_dir=md_path.parent)
    conn.close()
    print(f"Word document written: {out} (profile: {args.profile})")
    return 0


def cmd_ui(args):
    from .ui import run
    return run()


def cmd_package(args):
    outputs = build_package(
        args.manifest,
        args.out_dir,
        args.db,
        args.standard,
        neo4j_uri=args.neo4j_uri,
        mongo_uri=args.mongo_uri,
        upload=not args.offline,
    )
    for path in outputs:
        print(f"Word document written: {path}")
    print(f"Word package created: {Path(args.out_dir)}")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="phdblender",
        description="Генератор статей ВАК: правила в SQLite, конвертация в Word")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-db", help="создать/пересоздать базу правил")
    p_init.add_argument("--db", default=DEFAULT_DB)
    p_init.add_argument("--force", action="store_true",
                        help="пересоздать базу с нуля")
    p_init.set_defaults(func=cmd_init_db)

    p_show = sub.add_parser("show", help="показать правила профиля")
    p_show.add_argument("--db", default=DEFAULT_DB)
    p_show.add_argument("--profile", default="template",
                        choices=rules_db_seed_profiles())
    p_show.set_defaults(func=cmd_show)

    p_gen = sub.add_parser("generate", help="сгенерировать скелет статьи (Markdown)")
    p_gen.add_argument("--db", default=DEFAULT_DB)
    p_gen.add_argument("--profile", default="template",
                       choices=rules_db_seed_profiles())
    p_gen.add_argument("--author", default=None)
    p_gen.add_argument("--title", default=None)
    p_gen.add_argument("-o", "--out", default="vak_article_skeleton.md")
    p_gen.set_defaults(func=cmd_generate)

    p_conv = sub.add_parser("convert", help="сконвертировать Markdown или txt в Word")
    p_conv.add_argument("--db", default=DEFAULT_DB)
    p_conv.add_argument("--profile", default="template",
                        choices=rules_db_seed_profiles())
    p_conv.add_argument("input")
    p_conv.add_argument("-o", "--out", default=None)
    p_conv.add_argument("--no-numbering", action="store_true",
                        help="не нумеровать разделы")
    p_conv.set_defaults(func=cmd_convert)

    p_package = sub.add_parser(
        "build-package",
        help="загрузить сведения в Neo4j/MongoDB и создать комплект Word по ГОСТ",
    )
    p_package.add_argument("manifest", help="JSON-манифест с Markdown-текстами")
    p_package.add_argument("--db", default=DEFAULT_DB, help="SQLite-база правил")
    p_package.add_argument("--standard", choices=GOST_PROFILE_NAMES, default="gost-thesis")
    p_package.add_argument("--out-dir", default="output/dissertation_package")
    p_package.add_argument("--neo4j-uri", default=None)
    p_package.add_argument("--mongo-uri", default=None)
    p_package.add_argument(
        "--offline", action="store_true",
        help="не подключаться к Neo4j/MongoDB; только создать SQLite-правила и Word-файлы",
    )
    p_package.set_defaults(func=cmd_package)

    p_ui = sub.add_parser("ui", help="открыть редактор статьи с оценкой")
    p_ui.set_defaults(func=cmd_ui)

    return parser


def rules_db_seed_profiles():
    return [*PROFILES, *GOST_PROFILE_NAMES]


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
