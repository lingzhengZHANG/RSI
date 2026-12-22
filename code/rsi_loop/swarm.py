"""RSI swarm 编排器（纯标准库）。

职责：
1. doctor   —— 探测 qoder / workbuddy / trae 三家 CLI 是否已安装、是否已登录，并按「折扣力度」排序；
2. generate —— 把每个 badcase 任务并行派发给当前最优 provider（失败自动降级到下一家，最后兜底 local）；
3. 记录     —— 每次派发的 provider / 耗时 / 是否降级写入 run_logs/dispatch.jsonl。

用法：
    python3 swarm.py doctor
    python3 swarm.py generate
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from local_synth import build_tasks, synthesize
from validate import validate_report_v2

ROOT = Path(__file__).resolve().parent
PROVIDERS_PATH = ROOT / "providers.json"


# ---------------------------------------------------------------- providers

def load_config(path=PROVIDERS_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _expand(argv, workdir=None):
    out = []
    home = str(Path.home())
    for a in argv:
        a = a.replace("{root}", str(ROOT)).replace("{home}", home)
        if workdir is not None:
            a = a.replace("{workdir}", str(workdir))
        out.append(a)
    return out


def _run_cmd(argv, timeout=20, stdin_text=None, cwd=None):
    try:
        p = subprocess.run(
            argv, input=stdin_text, capture_output=True, text=True,
            timeout=timeout, cwd=cwd, env=os.environ.copy(),
        )
        return p.returncode, (p.stdout or ""), (p.stderr or "")
    except FileNotFoundError:
        return 127, "", "command not found"
    except subprocess.TimeoutExpired:
        return 124, "", f"timeout after {timeout}s"
    except Exception as e:  # noqa: BLE001
        return 1, "", str(e)


def plan_metrics(provider):
    """从 pricing.plans 里取折扣力度最大的一档。"""
    pricing = provider.get("pricing") or {}
    plans = pricing.get("plans") or []
    best = None
    for p in plans:
        lst, eff, credits = float(p["list_price"]), float(p["effective_price"]), float(p["credits"])
        item = {
            "name": p.get("name", ""),
            "list_price": lst,
            "effective_price": eff,
            "credits": credits,
            "scope": p.get("scope", ""),
            "discount_depth": round(1 - eff / lst, 4),
            "unit_cost": round(eff / credits, 5),
            "source": p.get("source", ""),
        }
        if best is None or item["discount_depth"] > best["discount_depth"] or (
            item["discount_depth"] == best["discount_depth"] and item["unit_cost"] < best["unit_cost"]
        ):
            best = item
    return best or {"discount_depth": -1, "unit_cost": 1e9, "name": "-", "scope": "-"}


def probe_provider(provider, timeout=20):
    """返回探测结果：installed / auth(ok|needs_login|unknown) / detail / metrics。"""
    name = provider["name"]
    metrics = plan_metrics(provider)
    if provider.get("kind") == "builtin" or provider.get("always_available"):
        return {"name": name, "label": provider.get("label", name), "installed": True,
                "auth": "ok", "runnable": True, "detail": "内置兜底", "metrics": metrics}

    argv = _expand(provider.get("version_argv") or [])
    head = argv[0] if argv else ""
    if not argv or (shutil.which(head) is None and not Path(head).exists()):
        return {"name": name, "label": provider.get("label", name), "installed": False,
                "auth": "unknown", "runnable": False,
                "detail": f"未安装（{head or '?'} 不在 PATH）", "metrics": metrics}

    rc, out, err = _run_cmd(argv, timeout=timeout)
    if rc != 0:
        return {"name": name, "label": provider.get("label", name), "installed": False,
                "auth": "unknown", "runnable": False, "detail": f"版本探测失败: {(err or out).strip()[:120]}",
                "metrics": metrics}

    version = (out or err).strip().splitlines()[0][:60] if (out or err).strip() else "?"
    auth = "unknown"
    detail = f"version={version}"
    auth_argv = provider.get("auth_argv")
    if auth_argv:
        rc2, out2, err2 = _run_cmd(_expand(auth_argv), timeout=timeout)
        text = (out2 or "") + "\n" + (err2 or "")
        ok_re = provider.get("auth_ok_regex")
        need_re = provider.get("auth_needs_login_regex")
        if ok_re and re.search(ok_re, text):
            auth = "ok"
            detail = f"version={version} · 已登录"
        elif need_re and re.search(need_re, text, re.I):
            auth = "needs_login"
            detail = f"version={version} · 未登录"
        else:
            detail = f"version={version} · 登录态未知"
    runnable = auth != "needs_login"
    return {"name": name, "label": provider.get("label", name), "installed": True,
            "auth": auth, "runnable": runnable, "detail": detail, "metrics": metrics}


def probe_all(config):
    """探测全部 provider 并按「折扣力度大 → 每积分便宜 → local 兜底」排序。"""
    results = [probe_provider(p) for p in config["providers"]]
    by_name = {p["name"]: p for p in config["providers"]}

    def sort_key(r):
        is_builtin = by_name[r["name"]].get("kind") == "builtin"
        if is_builtin:
            return (1, 0, 0, 0)                      # builtin 永远排最后
        return (0 if r["runnable"] else 1,
                -r["metrics"]["discount_depth"],
                r["metrics"]["unit_cost"],
                r["name"])

    results.sort(key=sort_key)
    for r in results:
        r["provider"] = by_name[r["name"]]
    return results


# ---------------------------------------------------------------- output parsing

def _envelope_text(obj):
    if obj is None:
        return ""
    if isinstance(obj, str):
        return obj
    if isinstance(obj, dict):
        for k in ("result", "content", "text", "message", "output", "answer", "response", "final"):
            if k in obj:
                t = _envelope_text(obj[k])
                if t:
                    return t
        return json.dumps(obj, ensure_ascii=False)
    if isinstance(obj, list):
        return "\n".join(t for t in (_envelope_text(x) for x in obj) if t)
    return str(obj)


def _looks_like_report(d):
    return isinstance(d, dict) and d.get("trace_id") and d.get("failed_stage") and "evidence" in d


def extract_report(text):
    """从模型输出里提取 report v2 JSON（容忍 ```json 围栏、前后说明文字）。"""
    if not text:
        return None
    text = text.strip()
    try:
        d = json.loads(text)
        if _looks_like_report(d):
            return d
    except Exception:  # noqa: BLE001
        pass
    for m in re.finditer(r"```(?:json)?\s*(.*?)```", text, re.S):
        block = m.group(1).strip()
        try:
            d = json.loads(block)
            if _looks_like_report(d):
                return d
        except Exception:  # noqa: BLE001
            continue
    dec = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch != "{":
            continue
        try:
            d, _ = dec.raw_decode(text[i:])
        except Exception:  # noqa: BLE001
            continue
        if _looks_like_report(d):
            return d
        inner = _envelope_text(d)
        if inner and inner != text[i:]:
            try:
                d2 = json.loads(inner)
                if _looks_like_report(d2):
                    return d2
            except Exception:  # noqa: BLE001
                got = extract_report(inner)
                if got:
                    return got
    return None


def decode_provider_output(provider, stdout):
    mode = (provider.get("run") or {}).get("output", "text")
    if mode == "json_envelope":
        try:
            env = json.loads(stdout.strip())
        except Exception:  # noqa: BLE001
            return stdout
        if _looks_like_report(env):
            return json.dumps(env, ensure_ascii=False)
        return _envelope_text(env)
    if mode == "jsonl":
        parts = []
        for line in stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:  # noqa: BLE001
                continue
            if _looks_like_report(obj):
                return json.dumps(obj, ensure_ascii=False)
            t = _envelope_text(obj)
            if t:
                parts.append(t)
        return "\n".join(parts) if parts else stdout
    return stdout


# ---------------------------------------------------------------- prompt + run

PROMPT_TEMPLATE = ROOT / "prompts" / "report_v2_task.md"


def build_prompt(task):
    tpl = PROMPT_TEMPLATE.read_text(encoding="utf-8")
    brief = json.dumps(task["brief"], ensure_ascii=False, indent=2)
    return tpl.replace("{{TASK_BRIEF}}", brief)


def run_cli_provider(provider, prompt, workdir, timeout=180):
    run_cfg = provider["run"]
    argv = _expand(run_cfg["argv"], workdir=workdir)
    stdin_text = prompt if run_cfg.get("stdin") == "prompt" else None
    if run_cfg.get("stdin") != "prompt":
        argv = argv + [prompt]
    t0 = time.time()
    rc, out, err = _run_cmd(argv, timeout=timeout, stdin_text=stdin_text, cwd=workdir)
    duration = round(time.time() - t0, 2)
    if rc != 0:
        return None, f"exit={rc} {(err or out).strip()[:200]}", duration
    text = decode_provider_output(provider, out)
    report = extract_report(text)
    if report is None:
        return None, f"输出里解析不到 report JSON: {text[:160]!r}", duration
    errs = validate_report_v2(report)
    if errs:
        return None, "校验失败: " + "; ".join(errs[:3]), duration
    return report, "", duration


# ---------------------------------------------------------------- dispatch

def _safe_name(name):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", name)


def generate_all(config, output_dir, log_path, force_local=False, max_workers=None, verbose=True):
    """并行派发全部任务；返回 (results, log_rows, probes)。"""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    probes = probe_all(config)
    if force_local:
        ranked = [p for p in probes if p["name"] == "local"]
    else:
        ranked = sorted([p for p in probes if p["runnable"]],
                        key=lambda r: 1 if r["provider"].get("kind") == "builtin" else 0)

    tasks = build_tasks()
    selection = config.get("selection") or {}
    timeout = int(selection.get("task_timeout_sec", 180))
    lock = threading.Lock()
    log_rows = []
    results = {}
    work_root = ROOT / "run_logs" / "work"
    work_root.mkdir(parents=True, exist_ok=True)

    if max_workers is None:
        ext = [r for r in ranked if r["provider"].get("kind") != "builtin"]
        cap = sum(int(selection.get("max_parallel_per_provider", 2)) for _ in ext)
        max_workers = max(1, min(len(tasks), cap + 2))

    def work(task):
        tid = task["task_id"]
        prompt = build_prompt(task)
        attempts = []
        chosen_provider = "local"
        report = None
        for probe in ranked:
            prov = probe["provider"]
            name = prov["name"]
            if prov.get("kind") == "builtin":
                t0 = time.time()
                report = synthesize(task)
                dur = round(time.time() - t0, 3)
                errs = validate_report_v2(report)
                if errs:
                    attempts.append({"provider": name, "ok": False, "error": "; ".join(errs[:3]), "duration_sec": dur})
                    report = None
                    continue
                attempts.append({"provider": name, "ok": True, "error": "", "duration_sec": dur})
                chosen_provider = "local"
                break
            workdir = work_root / f"{_safe_name(tid)}__{name}"
            workdir.mkdir(parents=True, exist_ok=True)
            rep, err, dur = run_cli_provider(prov, prompt, workdir, timeout=timeout)
            attempts.append({"provider": name, "ok": rep is not None, "error": err, "duration_sec": dur})
            if rep is not None:
                rep["produced_by"] = {"provider": name, "model": (prov.get("run") or {}).get("model", "default")}
                report = rep
                chosen_provider = name
                break
        if report is None:
            raise RuntimeError(f"task {tid}: 所有 provider 都失败")
        out_path = output_dir / f"{tid}.json"
        out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        row = {
            "task_id": tid, "trace_id": task["trace_id"], "provider": chosen_provider,
            "attempts": attempts, "output": str(out_path),
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }
        with lock:
            log_rows.append(row)
            if verbose:
                chain = " -> ".join(f"{a['provider']}{'✓' if a['ok'] else '✗'}" for a in attempts)
                print(f"  [{tid}] 派发链: {chain}  => 产出: {chosen_provider}")
        return tid, report, row

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(work, t) for t in tasks]
        for fut in as_completed(futures):
            tid, report, row = fut.result()
            results[tid] = report

    log_rows.sort(key=lambda r: r["task_id"])
    with log_path.open("w", encoding="utf-8") as f:
        for row in log_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return results, log_rows, probes


# ---------------------------------------------------------------- CLI

def print_doctor(probes):
    print("provider    installed  auth         折扣力度   每积分成本   说明")
    print("----------  ---------  -----------  ---------  -----------  ----------------------------------------")
    for r in probes:
        m = r["metrics"]
        dd = "-" if m["discount_depth"] < 0 else f"{m['discount_depth']*100:.1f}%"
        uc = "-" if m["unit_cost"] > 1e8 else f"{m['unit_cost']:.5f}"
        print(f"{r['name']:<10}  {'yes' if r['installed'] else 'no':<9}  {r['auth']:<11}  {dd:<9}  {uc:<11}  {r['detail']}")
    print()
    print("选路顺序（仅 runnable）：")
    for i, r in enumerate([x for x in probes if x["runnable"]], 1):
        prov = r["provider"]
        m = r["metrics"]
        if prov.get("kind") == "builtin":
            print(f"  {i}. {r['name']} — 内置兜底（不消耗外部额度）")
            continue
        extra = f"  | {m['name']}（{m['scope']}）"
        print(f"  {i}. {r['name']} — 折扣 {m['discount_depth']*100:.1f}%，{m.get('unit_cost', '-')} 元/积分{extra}")
        hint = prov.get("login_hint")
        if r["auth"] != "ok" and hint and prov.get("kind") == "cli":
            print(f"     未登录，登录命令: {hint}")
    for r in probes:
        if not r["runnable"] and r["provider"].get("kind") == "cli":
            print(f"  (跳过) {r['name']}: {r['detail']}")
            hint = r["provider"].get("login_hint")
            if hint:
                print(f"     启用命令: {hint}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="swarm")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")
    g = sub.add_parser("generate")
    g.add_argument("--out", default=str(ROOT / "ideal_reports"))
    g.add_argument("--log", default=str(ROOT / "run_logs" / "dispatch.jsonl"))
    g.add_argument("--local", action="store_true", help="强制使用内置 local worker")
    args = ap.parse_args(argv)

    cfg = load_config()
    if args.cmd == "doctor":
        print_doctor(probe_all(cfg))
        return 0
    if args.cmd == "generate":
        probes = probe_all(cfg)
        print("[swarm] provider 探测结果：")
        print_doctor(probes)
        print("[swarm] 开始并行派发任务 ...")
        results, rows, _ = generate_all(cfg, args.out, args.log, force_local=args.local)
        from collections import Counter
        c = Counter(r["provider"] for r in rows)
        print(f"[swarm] 完成 {len(results)} 个任务，产出方统计: {dict(c)}")
        print(f"[swarm] 派发日志: {args.log}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())