"""End-to-end test: drive indic-mcp through a real MCP client over stdio."""
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "demo" / "app"


async def main() -> int:
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "indic_mcp.server"],
        env={"PYTHONPATH": str(ROOT / "src")},
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print(f"tools: {len(tools.tools)}")

            async def call(name, **kwargs):
                res = await session.call_tool(name, kwargs)
                text = res.content[0].text if res.content else ""
                return text

            print("\n--- detect_language ---")
            print(await call("detect_language", text="नमस्ते दुनिया"))

            print("\n--- transliterate ---")
            print(await call("transliterate", text="भारत", direction="romanize"))

            print("\n--- validate_locale (hi) ---")
            out = json.loads(await call(
                "validate_locale",
                base_path=str(DEMO / "locales" / "en.json"),
                target_path=str(DEMO / "locales" / "hi.json"),
            ))
            print("summary:", out["summary"])
            for d in out["diagnostics"]:
                print(f"  {d['severity']:8s} {d['code']:22s} {d['key']}")

            print("\n--- validate_locale (ta) ---")
            out = json.loads(await call(
                "validate_locale",
                base_path=str(DEMO / "locales" / "en.json"),
                target_path=str(DEMO / "locales" / "ta.json"),
            ))
            print("summary:", out["summary"])
            for d in out["diagnostics"]:
                print(f"  {d['severity']:8s} {d['code']:22s} {d['key']}")

            print("\n--- lint_i18n ---")
            out = json.loads(await call("lint_i18n", path=str(DEMO / "src")))
            print("summary:", out["summary"])
            for f in out["findings"]:
                print(f"  {f['severity']:8s} {f['code']:24s} line {f['line']}")

            print("\n--- audit_locales ---")
            out = json.loads(await call("audit_locales", path=str(DEMO)))
            for g in out["groups"]:
                for e in g["locales"]:
                    print(f"  {e.get('locale'):4s} keys={e.get('keys')} missing={e.get('missing_vs_base')}")

            print("\n--- check_consistency (hi) ---")
            out = json.loads(await call(
                "check_consistency",
                base_path=str(DEMO / "locales" / "en.json"),
                target_path=str(DEMO / "locales" / "hi.json"),
            ))
            print("summary:", out["summary"])
            for d in out["diagnostics"]:
                print(f"  {d['severity']:8s} {d['code']:24s} {d['key']}")

            print("\n--- translate (model) ---")
            print(await call("translate", text="Hello, {name}! You have {count} new messages.", target="hi"))

            print("\n--- transcreate (model) ---")
            print(await call("transcreate", text="Get 50% off today only.", target="hi"))

            print("\n--- generate_test_data ---")
            print(await call("generate_test_data", locale="ta", kind="full_name", count=3, seed=7))

            print("\n--- detect_pii ---")
            print(await call(
                "detect_pii",
                text="Aadhaar २३४५ ६७८९ ०१२४, PAN ABCDE1234F, phone +91 98765 43210",
            ))

            print("\n--- redact_pii ---")
            print(await call("redact_pii", text="Call +91 98765 43210 or email a@b.com"))

            print("\n--- format_number ---")
            for style in ("indian", "currency", "spoken"):
                print(f"  {style}: {await call('format_number', value='1234567', style=style)}")

            print("\n--- normalize_text ---")
            print(await call("normalize_text", text="  क़ १२३  ", ascii_digits=True))

            print("\n--- parse_address ---")
            print(await call(
                "parse_address",
                text="Flat 4B, Sunrise Apartments, Near Andheri Station, Mumbai 400058",
            ))

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
