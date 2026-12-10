#!/usr/bin/env python3
"""Generate theme.css from DESIGN.md: design tokens as CSS variables plus one rule per component state.

Usage:
    build_theme_css.py DESIGN.md theme.css

Output layout:
  1. GENERATED block: `:root` variables for every token group, window-class overrides for the grid,
     `.type-*` classes, and one class per component. A state entry (`button-primary-hover`) becomes a
     selector on its base component (`.button-primary:hover`, `.button-primary.is-hover`), listing
     only the properties that differ from the base.
  2. Everything after the `END GENERATED` marker is hand-written and kept on re-run. Put there what
     DESIGN.md states only in prose (input borders, focus ring, disabled opacity, loading spinner).

Needs PyYAML. Exit 1 if a `{token}` reference does not resolve or a state suffix is unknown.
"""
import re
import sys
from pathlib import Path

import yaml

START = "/* ==== GENERATED from DESIGN.md: do not edit above the END marker ==== */"
END = "/* ==== END GENERATED: hand-written rules below are kept on re-run ==== */"

MEDIUM_MIN = "600px"
EXPANDED_MIN = "840px"

# suffix -> selectors. {b} is the base class. A state entry only overrides what differs from the base.
STATES = {
    "hover": ["{b}:hover:not(:disabled):not([aria-disabled='true'])", "{b}.is-hover"],
    "pressed": ["{b}:active:not(:disabled):not([aria-disabled='true'])", "{b}.is-pressed"],
    "active": ["{b}:active:not(:disabled):not([aria-disabled='true'])", "{b}.is-active"],
    "focus": ["{b}:focus-visible", "{b}:focus-within", "{b}.is-focus"],
    "error": ["{b}[aria-invalid='true']", "{b}.is-error"],
    "disabled": ["{b}:disabled", "{b}[aria-disabled='true']", "{b}.is-disabled"],
    "loading": ["{b}[aria-busy='true']", "{b}.is-loading"],
    "selected": ["{b}[aria-pressed='true']", "{b}[aria-selected='true']", "{b}.is-selected"],
    "current": ["{b}[aria-current]", "{b}.is-current"],
}
# `checkbox` is the checked look and `checkbox-unchecked` the resting one: the base class takes the
# resting entry, and the checked entry becomes a state of it.
INVERTED = {"unchecked": "checked", "unselected": "selected"}
INVERTED_SELECTORS = {
    "checked": ["{b}:checked", "{b}[aria-checked='true']", "{b}.is-checked"],
    "selected": ["{b}:checked", "{b}[aria-selected='true']", "{b}.is-selected"],
}
PROPS = {
    "backgroundColor": "background-color",
    "textColor": "color",
    "rounded": "border-radius",
    "height": "height",
}
REF = re.compile(r"^\{([a-z]+)\.([a-z0-9-]+)\}$")
GROUP_VAR = {"colors": "--color-", "rounded": "--radius-", "typography": "--font-"}


class Resolver:
    def __init__(self, tokens: dict):
        self.tokens = tokens
        self.errors: list[str] = []

    def var(self, ref: str, where: str) -> str:
        m = REF.match(ref)
        if not m:
            return str(ref)
        group, name = m.groups()
        if name not in self.tokens.get(group, {}):
            self.errors.append(f"{where}: {ref} does not resolve")
            return str(ref)
        if group == "spacing":
            return f"var({space_var(name)})"
        return f"var({GROUP_VAR[group]}{name})"


def space_var(name: str) -> str:
    return f"--{name}" if name.startswith(("control-", "icon-")) else f"--space-{name}"


def font_family(value: str, tokens: dict) -> str:
    """Resolve `{typography.x.fontFamily}` and add a generic fallback when the stack has none."""
    m = re.match(r"^\{typography\.([a-z0-9-]+)\.fontFamily\}$", str(value))
    if m:
        value = tokens["typography"][m.group(1)]["fontFamily"]
    value = str(value)
    return value if "," in value else f"{value}, system-ui, sans-serif"


def root_block(tokens: dict) -> list[str]:
    lines = [":root {"]
    for k, v in tokens.get("colors", {}).items():
        lines.append(f"  --color-{k}: {v};")
    for k, v in tokens.get("typography", {}).items():
        family = font_family(v["fontFamily"], tokens)
        lines.append(f"  --font-{k}: {v['fontWeight']} {v['fontSize']}/{v['lineHeight']} {family};")
        lines.append(f"  --tracking-{k}: {v.get('letterSpacing', '0px')};")
    for k, v in tokens.get("spacing", {}).items():
        if not isinstance(v, dict):
            lines.append(f"  {space_var(k)}: {v};" if k not in ("gutter", "margin", "columns") else f"  --{k}: {v};")
    for k, v in tokens.get("rounded", {}).items():
        lines.append(f"  --radius-{k}: {v};")
    for k, m in tokens.get("motion", {}).items():
        lines.append(f"  --motion-{k}-duration: {m['duration']};")
        lines.append(f"  --motion-{k}-delay: {m.get('delay', '0ms')};")
        lines.append(f"  --motion-{k}-easing: {m['timingFunction']};")
    lines.append("}")
    return lines


def window_overrides(tokens: dict) -> list[str]:
    spacing = tokens.get("spacing", {})
    out: list[str] = []
    for name, min_w in (("medium", MEDIUM_MIN), ("expanded", EXPANDED_MIN)):
        o = spacing.get(name)
        if isinstance(o, dict):
            body = "\n".join(f"    --{k}: {v};" for k, v in o.items())
            out += [f"@media (min-width: {min_w}) {{\n  :root {{\n{body}\n  }}\n}}"]
    return out


def type_classes(tokens: dict) -> list[str]:
    return [
        f".type-{k} {{ font: var(--font-{k}); letter-spacing: var(--tracking-{k}); }}"
        for k in tokens.get("typography", {})
    ]


def declarations(spec: dict, res: Resolver, where: str, base: dict | None = None) -> list[str]:
    """CSS declarations for a component entry; with `base`, only those that differ."""
    out: list[str] = []
    has_height = "height" in spec or (base is not None and "height" in base)
    for key, value in spec.items():
        if base is not None and base.get(key) == value:
            continue
        v = res.var(str(value), where)
        if key in PROPS:
            out.append(f"{PROPS[key]}: {v};")
        elif key == "typography":
            name = REF.match(str(value)).group(2) if REF.match(str(value)) else ""
            out += [f"font: {v};", f"letter-spacing: var(--tracking-{name});"]
        elif key == "padding":
            out.append(f"padding: 0 {v};" if has_height else f"padding: {v};")
        elif key == "size":
            out += [f"width: {v};", f"height: {v};"]
        else:
            res.errors.append(f"{where}: unknown property {key}")
    return out


def rule(selectors: list[str], decls: list[str]) -> str:
    sel = ",\n".join(selectors)
    body = "\n".join(f"  {d}" for d in decls)
    return f"{sel} {{\n{body}\n}}"


def split_name(name: str, components: dict) -> tuple[str, str] | None:
    """('button-primary', 'hover') for 'button-primary-hover' when the base entry exists."""
    base, _, suffix = name.rpartition("-")
    if not base or not suffix:
        return None
    if base in components:
        return base, suffix
    if f"{base}-default" in components:  # `input-default` is the base of `input-hover`, ...
        return f"{base}-default", suffix
    return None


def is_variant(base: str, suffix: str, components: dict) -> bool:
    """`badge-error` is a colour variant, not a state: `error` is a state only on a component that has other states."""
    if suffix != "error":
        return False
    others = {split_name(n, components)[1] for n in components if split_name(n, components) and split_name(n, components)[0] == base}
    return not (others & (set(STATES) - {"error"}))


def css_class(name: str) -> str:
    return name[: -len("-default")] if name.endswith("-default") else name


def component_rules(components: dict, res: Resolver) -> list[str]:
    inverted_bases = {
        split_name(n, components)[0]: (split_name(n, components)[1])
        for n in components
        if split_name(n, components) and split_name(n, components)[1] in INVERTED
    }
    rules: list[str] = []
    stateful: set[str] = set()
    for name, spec in components.items():
        parts = split_name(name, components)
        if parts is None:  # a base component (possibly the checked look of an inverted pair)
            if name in inverted_bases:
                continue  # emitted together with its resting entry below
            rules.append(rule([f".{css_class(name)}"], declarations(spec, res, name)))
            continue
        base, suffix = parts
        if suffix in INVERTED:
            rest = components[name]  # resting look is the base class
            rules.append(rule([f".{css_class(base)}"], declarations(rest, res, name)))
            on = INVERTED[suffix]
            sels = [s.format(b=f".{css_class(base)}") for s in INVERTED_SELECTORS[on]]
            rules.append(rule(sels, declarations(components[base], res, base, base=rest)))
            stateful.add(base)
        elif suffix in STATES and not is_variant(base, suffix, components):
            sels = [s.format(b=f".{css_class(base)}") for s in STATES[suffix]]
            diff = declarations(spec, res, name, base=components[base])
            rules.append(rule(sels, diff or ["/* same as base */"]))
            stateful.add(base)
        else:  # `dialog-scrim`: shares a prefix with `dialog` but is its own component
            rules.append(rule([f".{css_class(name)}"], declarations(spec, res, name)))
    if stateful:
        sel = ",\n".join(f".{css_class(b)}" for b in sorted(stateful))
        trans = (
            "transition: background-color var(--motion-state-change-duration) var(--motion-state-change-easing),\n"
            "    color var(--motion-state-change-duration) var(--motion-state-change-easing),\n"
            "    border-color var(--motion-state-change-duration) var(--motion-state-change-easing);"
        )
        rules.append(f"{sel} {{\n  {trans}\n}}")
        rules.append(
            f"@media (prefers-reduced-motion: reduce) {{\n  {sel.replace(chr(10), chr(10) + '  ')} {{ transition: none; }}\n}}"
        )
    return rules


def build(tokens: dict) -> tuple[str, list[str]]:
    res = Resolver(tokens)
    blocks = (
        ["/* Tokens */"]
        + root_block(tokens)
        + window_overrides(tokens)
        + ["/* Typography */"]
        + type_classes(tokens)
        + ["/* Components: one rule per state listed in DESIGN.md */"]
        + component_rules(tokens.get("components", {}), res)
    )
    return "\n".join(blocks) + "\n", res.errors


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    m = re.match(r"---\n(.*?)\n---\n", src.read_text(encoding="utf-8"), re.S)
    if not m:
        sys.exit(f"{src}: no YAML front matter")
    generated, errors = build(yaml.safe_load(m.group(1)))
    kept = ""
    if dst.exists():
        old = dst.read_text(encoding="utf-8")
        if END in old:
            kept = old.split(END, 1)[1]
    if not kept.strip():
        kept = "\n\n/* Prose-only details from the Components section go here (input border, focus ring, disabled opacity, loading spinner). */\n"
    dst.write_text(f"{START}\n{generated}{END}{kept}", encoding="utf-8")
    print(f"wrote {dst}")
    for e in errors:
        print(f"ERROR {e}", file=sys.stderr)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
