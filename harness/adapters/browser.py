"""Playwright adapter: drives a product's web UI in place of a human operator (DESIGN.md section 4).

Everything product-specific lives in `adapter_args.browser` of the system manifest: start URL,
selectors and text patterns. The mechanics are the same for every product and follow section 5:

  setup (not clocked): open the page in a saved logged-in session, check the session is empty,
                       upload inputs, type the exact prompt and read it back
  clock:               starts at the submit click; a necessary-clarification reply is scripted
  cutoff:              capture the final message, sources and screenshot FIRST, then request cancellation
  capture:             verbatim final message, every source the UI surfaced, artifacts with the time
                       each link was first seen (not the time it was downloaded)

Credentials: this module never sees a password. `cueval browser-login` opens a visible browser so a
person signs in (MFA included), and only the resulting storage state is saved, outside the repo.
There is deliberately no stealth or bot-evasion code. If a product blocks automation, that is a
Phase 0 finding and the product stays operator-run.
"""
from __future__ import annotations

import os
import re
import time
from datetime import timedelta
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

from ..models import Intervention, SystemManifest, Task
from ..util import iso, utcnow
from .base import Adapter, RawResult
from .operator import DEFAULT_REPLY

REQUIRED_SELECTORS = ("prompt_input", "submit", "final_message")
DEFAULTS = {
    "headless": False,          # many products behave differently, or refuse, when headless
    "setup_timeout_s": 45,
    "poll_s": 1.0,
    "settle_s": 6.0,            # not busy and the message unchanged for this long means finished
    "upload_settle_s": 2.0,
    "cancel_wait_s": 10.0,
    "strict_prompt": True,      # a prompt that does not read back byte-exact is an evaluator failure
    "login_timeout_s": 300,     # how long to wait for a person to sign in
    "final_message_mode": "inner_text",  # "copy_button" (needs selectors.copy_button), or "markdown": the answer's
                                         # HTML converted to markdown, so headings, tables and citation links survive
    "pre_steps": [],            # selectors clicked in order before the prompt is typed, e.g. to pick a research mode
    "short_reply_words": 0,     # if the first answer is shorter than this, treat it as a question and send the scripted reply once
    "launch_args": [],          # extra browser flags, e.g. ["--no-sandbox"] in a container
    "viewport": {"width": 1440, "height": 900},
}


def storage_path(system: SystemManifest) -> Path:
    cfg = system.adapter_args.get("browser", {})
    return Path(os.path.expanduser(cfg.get("storage_state") or f"~/.cueval/auth/{system.id}.json"))


def merged(system: SystemManifest) -> dict:
    cfg = {**DEFAULTS, **(system.adapter_args.get("browser") or {})}
    # an optional selector still at its SET_ placeholder is the same as not configured
    cfg["selectors"] = {k: v for k, v in (cfg.get("selectors") or {}).items() if k in REQUIRED_SELECTORS or not _unset(v)}
    return cfg


def _unset(v) -> bool:
    return not v or str(v).startswith("SET_")


class BrowserAdapter(Adapter):
    name = "browser"

    # ---------- preflight ----------
    def preflight(self, system: SystemManifest) -> list[str]:
        problems = []
        try:
            import playwright  # noqa: F401
        except ImportError:
            return ["playwright is not installed (pip install playwright && playwright install chromium)"]
        cfg = merged(system)
        if _unset(cfg.get("start_url")):
            problems.append("browser.start_url is not set")
        for k in REQUIRED_SELECTORS:
            if _unset(cfg["selectors"].get(k)):
                problems.append(f"browser.selectors.{k} is not set")
        if cfg["final_message_mode"] == "copy_button" and _unset(cfg["selectors"].get("copy_button")):
            problems.append("final_message_mode is copy_button but selectors.copy_button is not set")
        if not storage_path(system).exists():
            problems.append(f"no saved login at {storage_path(system)}; run `cueval browser-login --system {system.id}`")
        if system.model_routing == "unknown":
            problems.append("model/mode shown by the product is not recorded (model_routing)")
        return problems

    def session_valid(self, system: SystemManifest) -> bool:
        """True if the saved session opens the product with its prompt box visible."""
        from playwright.sync_api import sync_playwright
        cfg = merged(system)
        sp = storage_path(system)
        if not sp.exists():
            return False
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=cfg["headless"], channel=cfg.get("channel"), args=cfg["launch_args"])
            try:
                ctx = browser.new_context(storage_state=str(sp), viewport=cfg["viewport"])
                page = ctx.new_page()
                page.goto(cfg["start_url"], wait_until="domcontentloaded")
                page.wait_for_selector(cfg["selectors"]["prompt_input"], state="visible", timeout=cfg["setup_timeout_s"] * 1000)
                return True
            except Exception:
                return False
            finally:
                browser.close()

    def prepare(self, system: SystemManifest, interactive: bool = True, login_hook=None) -> None:
        """Before the first run: reuse the saved session if it still works, else get the user to sign in."""
        problems = [p for p in self.preflight(system) if "browser-login" not in p and "not verified" not in p]
        if problems:
            raise RuntimeError("browser adapter is not configured:\n  - " + "\n  - ".join(problems))
        if self.session_valid(system):
            return
        if not interactive:
            raise RuntimeError(f"no valid saved login for {system.id}; run `cueval browser-login --system {system.id}` or drop --no-login-prompt")
        print(f"\nNo valid session for {system.display_name}. A browser window will open: sign in with the dedicated eval account "
              f"(complete MFA if asked). The run continues automatically once the product's prompt box appears.")
        login(system, on_page=login_hook, headless=bool(merged(system).get("login_headless", False)))
        if not self.session_valid(system):
            raise RuntimeError("signed in, but the saved session does not open the product; check start_url and selectors.prompt_input")

    def check_live(self, system: SystemManifest) -> list[str]:
        """Open the page with the saved login and report which configured selectors do not match."""
        from playwright.sync_api import sync_playwright
        cfg = merged(system)
        problems = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=cfg["headless"], channel=cfg.get("channel"), args=cfg["launch_args"])
            ctx = browser.new_context(storage_state=str(storage_path(system)) if storage_path(system).exists() else None, viewport=cfg["viewport"])
            page = ctx.new_page()
            page.goto(cfg["start_url"], wait_until="domcontentloaded")
            try:
                page.wait_for_selector(cfg["selectors"]["prompt_input"], timeout=cfg["setup_timeout_s"] * 1000)
            except Exception:
                problems.append("prompt_input not found: the session may have expired or the selector is stale")
            for k in ("prompt_input", "submit", "file_input", "new_session"):
                sel = cfg["selectors"].get(k)
                if sel and not _unset(sel) and page.locator(sel).count() == 0:
                    problems.append(f"selector {k!r} matches nothing: {sel}")
            browser.close()
        return problems

    # ---------- run ----------
    def execute(self, task: Task, system: SystemManifest, workdir: Path, cap_s: int, raw_dir: Path, prompt: str) -> RawResult:
        from playwright.sync_api import sync_playwright
        cfg = merged(system)
        sel = cfg["selectors"]
        raw_dir.mkdir(parents=True, exist_ok=True)
        (raw_dir / "prompt.txt").write_text(prompt)
        t_setup = time.monotonic()
        deviations: list[str] = []
        interventions: list[Intervention] = []
        events: list[dict] = []
        first_seen: dict[str, tuple] = {}  # link key -> (utc, locator index info, href, name)

        def invalid(reason, page=None):
            now = utcnow()
            if page is not None:
                try:
                    page.screenshot(path=str(raw_dir / "setup_failure.png"), full_page=True)
                except Exception:
                    pass
            return RawResult(submit_utc=now, end_utc=now, state="evaluator_invalid", reason=reason, raw_dir=raw_dir,
                             setup_seconds=round(time.monotonic() - t_setup, 2), deviations=deviations)

        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=cfg["headless"], channel=cfg.get("channel"), args=cfg["launch_args"])
            perms = ["clipboard-read", "clipboard-write"] if cfg["final_message_mode"] == "copy_button" else []
            sp = storage_path(system)
            ctx = browser.new_context(storage_state=str(sp) if sp.exists() else None, accept_downloads=True,
                                      viewport=cfg["viewport"], permissions=perms)
            ctx.tracing.start(screenshots=True, snapshots=True)
            page = ctx.new_page()
            try:
                # ---- setup, not on the clock
                page.goto(cfg["start_url"], wait_until="domcontentloaded")
                if sel.get("new_session") and page.locator(sel["new_session"]).count():
                    page.click(sel["new_session"])
                try:
                    page.wait_for_selector(sel["prompt_input"], state="visible", timeout=cfg["setup_timeout_s"] * 1000)
                except Exception:
                    return invalid("prompt input not found: session expired or selector stale (screenshot saved)", page)
                if page.locator(sel["final_message"]).count() != 0:
                    return invalid("session is not empty at the start", page)
                for step in cfg["pre_steps"]:
                    try:
                        page.click(step, timeout=cfg["setup_timeout_s"] * 1000)
                    except Exception:
                        return invalid(f"mode step matched nothing: {step}", page)

                if task.data_sources.files:
                    if _unset(sel.get("file_input")):
                        return invalid("task needs input files but selectors.file_input is not configured", page)
                    paths = [str(workdir / f.name) for f in task.data_sources.files]
                    page.set_input_files(sel["file_input"], paths)
                    if sel.get("upload_done"):
                        try:
                            page.wait_for_selector(sel["upload_done"], state="visible", timeout=cfg["setup_timeout_s"] * 1000)
                        except Exception:
                            return invalid("upload did not complete", page)
                    else:
                        page.wait_for_timeout(int(cfg["upload_settle_s"] * 1000))

                page.fill(sel["prompt_input"], prompt)
                back = self._read_input(page, sel["prompt_input"])
                if back.replace("\r\n", "\n") != prompt.replace("\r\n", "\n"):
                    msg = "prompt did not read back byte-exact after typing"
                    (raw_dir / "prompt_readback.txt").write_text(back)
                    if cfg["strict_prompt"]:
                        return invalid(msg, page)
                    deviations.append(msg)

                # ---- the clock starts at the submit click
                setup_seconds = round(time.monotonic() - t_setup, 2)
                submit_utc = utcnow()
                t0 = time.monotonic()
                self._submit(page, sel)

                state, reason = "completed", ""
                last_text, last_change, settle = "", utcnow(), 0.0
                default_used, sent = False, 0
                deadline_m = t0 + cap_s
                while True:
                    if time.monotonic() >= deadline_m:
                        state, reason = "timed_out", f"still running at the {cap_s}s cap"
                        break
                    text = self._message_text(page, sel)
                    busy = self._is_busy(page, sel, text, last_text)
                    if busy or text != last_text:
                        last_change = utcnow()
                    last_text = text
                    for key, href, name, locator_sel, idx in self._links(page, sel):
                        if key not in first_seen:
                            first_seen[key] = (utcnow(), href, name, locator_sel, idx)
                    if len(events) < 2000:
                        events.append({"t": round(time.monotonic() - t0, 1), "busy": busy, "msg_len": len(text)})
                    hit = self._page_pattern(page, cfg)
                    if hit:
                        state, reason = hit
                        break
                    if sel.get("awaiting_input") and self._visible(page, sel["awaiting_input"]) and not busy:
                        reply = self._scripted_reply(task, text, default_used)
                        if reply is not None:
                            detected = time.monotonic()
                            if reply == DEFAULT_REPLY:
                                default_used = True
                            page.fill(sel["prompt_input"], reply)
                            self._submit(page, sel)
                            sent += 1
                            interventions.append(Intervention(utc=iso(utcnow()), kind="clarification_reply", text=reply,
                                                              delay_s=round(time.monotonic() - detected, 2)))
                            settle = 0.0
                            continue
                    if not busy and text.strip():
                        settle += cfg["poll_s"]
                        if settle >= cfg["settle_s"]:
                            if not default_used and len(text.split()) < cfg["short_reply_words"]:
                                default_used = True  # a short first answer with no "waiting" marker: a clarifying question
                                page.fill(sel["prompt_input"], DEFAULT_REPLY)
                                self._submit(page, sel)
                                interventions.append(Intervention(utc=iso(utcnow()), kind="clarification_reply", text=DEFAULT_REPLY, delay_s=cfg["settle_s"]))
                                settle = 0.0
                                continue
                            break
                    else:
                        settle = 0.0
                    page.wait_for_timeout(int(cfg["poll_s"] * 1000))
                wall = round(time.monotonic() - t0, 1)

                # ---- cutoff: capture first, then request cancellation (section 5, step 5)
                cutoff_utc = utcnow() if state != "completed" else last_change
                final_text = self._final_message(page, sel, cfg)
                try:
                    (raw_dir / "final_message.html").write_text(page.locator(sel["final_message"]).last.evaluate("e => e.outerHTML"))
                except Exception:
                    pass
                page.screenshot(path=str(raw_dir / "cutoff.png"), full_page=True)
                sources_text = self._sources(page, sel)
                for key, href, name, locator_sel, idx in self._links(page, sel):
                    if key not in first_seen:  # appeared between the last poll and the capture
                        first_seen[key] = (utcnow(), href, name, locator_sel, idx)
                usage = {"wall_seconds": wall, "basis": system.tier_plan, "ui": "playwright", "headless": cfg["headless"],
                         "pre_steps": cfg["pre_steps"], "final_message_mode": cfg["final_message_mode"]}
                if state == "timed_out":
                    interventions.append(Intervention(utc=iso(utcnow()), kind="cancel_requested", text="stop at cap"))
                    self._cancel(page, sel, cfg, usage)

                # ---- artifacts: only links first seen before the deadline
                deadline = submit_utc + timedelta(seconds=cap_s)
                arts = []
                dl_dir = raw_dir / "downloads"
                for key, (seen_utc, href, name, locator_sel, idx) in first_seen.items():
                    if seen_utc > deadline:
                        deviations.append(f"artifact link first seen after the cutoff, not graded: {name or href}")
                        continue
                    path = self._download(ctx, page, href, name, locator_sel, idx, dl_dir)
                    if path:
                        arts.append((path, seen_utc))
                    else:
                        deviations.append(f"artifact link could not be downloaded: {name or href}")
            finally:
                try:
                    ctx.tracing.stop(path=str(raw_dir / "trace.zip"))
                except Exception:
                    pass
                ctx.close()
                browser.close()

        return RawResult(
            submit_utc=submit_utc, end_utc=cutoff_utc, state=state, reason=reason,
            final_message=final_text or None, final_message_utc=cutoff_utc if final_text else None,
            artifacts=arts, raw_dir=raw_dir, events=events, interventions=interventions, usage=usage,
            extra_sources_text=sources_text or None, setup_seconds=setup_seconds, deviations=deviations,
        )

    # ---------- page helpers ----------
    @staticmethod
    def _read_input(page, selector: str) -> str:
        loc = page.locator(selector)
        try:
            return loc.input_value(timeout=2000)
        except Exception:
            return loc.inner_text()

    @staticmethod
    def _submit(page, sel):
        if sel["submit"].lower() == "enter":
            page.press(sel["prompt_input"], "Enter")
        else:
            page.click(sel["submit"])

    @staticmethod
    def _visible(page, selector: str) -> bool:
        loc = page.locator(selector)
        return loc.count() > 0 and loc.first.is_visible()

    def _message_text(self, page, sel) -> str:
        loc = page.locator(sel["final_message"])
        return loc.last.inner_text() if loc.count() else ""

    def _is_busy(self, page, sel, text: str, last_text: str) -> bool:
        if sel.get("busy"):
            return self._visible(page, sel["busy"])
        return text != last_text  # no busy indicator configured: text still changing

    @staticmethod
    def _page_pattern(page, cfg):
        pats = [(p, "budget_exhausted") for p in cfg.get("limit_patterns", [])] + [(p, "product_error") for p in cfg.get("error_patterns", [])]
        if not pats:
            return None
        body = page.inner_text("body")
        for p, st in pats:
            if re.search(p, body, re.I):
                return st, f"page matched {p!r}"
        return None

    @staticmethod
    def _scripted_reply(task: Task, text: str, default_used: bool):
        low = text.lower()
        for c in task.clarifications:
            if c.trigger.lower() in low:
                return c.reply
        return None if default_used else DEFAULT_REPLY  # optional preferences: reply once

    def _final_message(self, page, sel, cfg) -> str:
        if cfg["final_message_mode"] == "markdown":
            try:
                from markdownify import markdownify
                # links made absolute in a copy of the answer; buttons and icons are interface, not content
                html = page.locator(sel["final_message"]).last.evaluate(
                    """e => { const c = e.cloneNode(true); const all = [...e.querySelectorAll('a[href]')];
                              c.querySelectorAll('a[href]').forEach((a, i) => a.setAttribute('href', all[i].href));
                              c.querySelectorAll('button, svg, style, script').forEach(x => x.remove()); return c.outerHTML; }""")
                md = markdownify(html, heading_style="ATX", bullets="-").strip()
                if md:
                    return md
            except Exception:
                pass
        if cfg["final_message_mode"] == "copy_button" and sel.get("copy_button"):
            try:
                page.locator(sel["copy_button"]).last.click()
                txt = page.evaluate("navigator.clipboard.readText()")
                if txt:
                    return txt
            except Exception:
                pass
        return self._message_text(page, sel)

    def _sources(self, page, sel) -> str:
        """Scripted, identical for every product: expand the panel, then list every link the UI surfaced."""
        lines = []
        if sel.get("sources_toggle") and page.locator(sel["sources_toggle"]).count():
            if not (sel.get("sources_panel") and self._visible(page, sel["sources_panel"])):
                try:
                    page.locator(sel["sources_toggle"]).first.click()
                    page.wait_for_timeout(300)
                except Exception:
                    pass
        regions = [sel["final_message"]] + ([sel["sources_panel"]] if sel.get("sources_panel") else [])
        for r in regions:
            loc = page.locator(r)
            if not loc.count():
                continue
            scope = loc.last if r == sel["final_message"] else loc.first
            for a in scope.locator("a[href]").all():
                href = a.get_attribute("href") or ""
                if href.startswith("http"):
                    lines.append(f"{(a.inner_text() or '').strip()} {href}")
            if r != sel["final_message"]:
                lines.append(scope.inner_text())
        return "\n".join(lines)

    def _links(self, page, sel):
        out = []
        for s in sel.get("download_links", []) if isinstance(sel.get("download_links"), list) else ([sel["download_links"]] if sel.get("download_links") else []):
            loc = page.locator(s)
            for i in range(loc.count()):
                el = loc.nth(i)
                href = el.get_attribute("href") or ""
                name = (el.get_attribute("download") or el.inner_text() or "").strip()
                out.append((href or f"{s}#{i}:{name}", href, name, s, i))
        return out

    def _cancel(self, page, sel, cfg, usage):
        stop = sel.get("stop")
        if stop and page.locator(stop).count():
            try:
                page.locator(stop).first.click()
            except Exception:
                pass
        end = time.monotonic() + cfg["cancel_wait_s"]
        while time.monotonic() < end:
            if not (sel.get("busy") and self._visible(page, sel["busy"])):
                usage["cancel_effective"] = True
                return
            page.wait_for_timeout(500)
        usage["cancel_effective"] = False
        usage["continued_after_deadline"] = True  # time and cost after the cutoff are recorded separately

    @staticmethod
    def _download(ctx, page, href, name, locator_sel, idx, dl_dir: Path):
        dl_dir.mkdir(parents=True, exist_ok=True)
        try:
            if href and not href.startswith(("javascript:", "#")):
                url = urljoin(page.url, href)
                resp = ctx.request.get(url)
                if resp.ok:
                    fname = name or unquote(Path(urlparse(url).path).name) or f"download{idx}"
                    p = dl_dir / re.sub(r"[^\w.\- ]", "_", fname)
                    p.write_bytes(resp.body())
                    return p
            with page.expect_download(timeout=30_000) as d:
                page.locator(locator_sel).nth(idx).click()
            p = dl_dir / d.value.suggested_filename
            d.value.save_as(str(p))
            return p
        except Exception:
            return None


def login(system: SystemManifest, wait=input, on_page=None, headless: bool = False) -> Path:
    """Open a browser so a person signs in (MFA included), then save only the storage state.

    Done as soon as the product's prompt box is visible. If no prompt_input selector is configured,
    waits for the person to press Enter. The password is typed by the person into the product's own
    page and is never read, logged or stored by this code.
    """
    from playwright.sync_api import sync_playwright
    cfg = merged(system)
    sp = storage_path(system)
    sp.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=headless, channel=cfg.get("channel"), args=cfg["launch_args"])
        try:
            ctx = browser.new_context(viewport=cfg["viewport"])
            page = ctx.new_page()
            page.goto(cfg["start_url"])
            if on_page:  # test hook that stands in for the person
                on_page(page)
            sel = cfg["selectors"].get("prompt_input")
            if sel and not _unset(sel):
                try:
                    page.wait_for_selector(sel, state="visible", timeout=cfg["login_timeout_s"] * 1000)
                except Exception:
                    raise RuntimeError(f"timed out after {cfg['login_timeout_s']}s waiting for sign-in (prompt box never appeared)") from None
            else:
                wait(f"Sign in to {system.display_name} with the dedicated eval account, then press Enter here... ")
            ctx.storage_state(path=str(sp))
        finally:
            browser.close()
    sp.chmod(0o600)
    return sp
