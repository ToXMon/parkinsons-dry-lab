import json, subprocess, tempfile, os, re, sys, concurrent.futures, urllib.request

KEY = open('/home/sandbox/.vault/anthropic-api-30a3a7/password').read().strip()
MODEL = 'claude-opus-5-5'
items = [json.loads(l) for l in open('/tmp/mbpp_test.jsonl') if l.strip()]

def prompt(it):
    return ('Write Python 3 code that solves the following task. Return code only.\n\n'
            + it['text'] + '\n\nExample test:\n' + it['test_list'][0])

def extract_code(raw):
    m = re.search(r'```(?:python)?\s*\n(.*?)(?:```|$)', raw, re.I | re.S)
    return (m.group(1) if m else raw).strip()

def call(it):
    body = json.dumps({"model": MODEL, "max_tokens": 512,
        "messages": [{"role":"user","content":prompt(it)}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body,
        headers={"x-api-key":KEY,"anthropic-version":"2023-06-01","content-type":"application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.loads(r.read())
    raw = "".join(b.get("text","") for b in d.get("content",[]))
    usage = d.get("usage",{})
    code = extract_code(raw)
    ok, err = run_tests(it, code)
    return {"task_id": it["task_id"], "prompt": prompt(it), "raw_response": raw,
            "extracted_code": code, "pass": ok,
            "error": err[:300] if err else None,
            "in_tok": usage.get("input_tokens"), "out_tok": usage.get("output_tokens")}

def run_tests(it, code):
    src = it.get("test_setup_code","") + "\n" + code + "\n\n" + "\n".join(it["test_list"]) + "\n"
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "sol.py")
        open(p,"w").write(src.replace("\r\n","\n"))
        cmd = ["bash","-c", f"ulimit -t 5; ulimit -v 196608; exec timeout 8 {sys.executable} {p}"]
        try:
            res = subprocess.run(cmd, cwd=td, timeout=12, capture_output=True, text=True,
                                 env={"PATH":"/usr/bin:/bin"})
            if res.returncode == 0: return True, None
            return False, (res.stderr or res.stdout or f"exit {res.returncode}")
        except subprocess.TimeoutExpired:
            return False, "timeout"

results = []
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
    for r in ex.map(call, items):
        results.append(r)
        print(r["task_id"], "PASS" if r["pass"] else "FAIL", flush=True)

npass = sum(1 for r in results if r["pass"])
inp = sum(r["in_tok"] or 0 for r in results); outp = sum(r["out_tok"] or 0 for r in results)
summary = {"model": MODEL, "date_utc": "2026-12-02", "n": len(results), "pass": npass,
           "pass_at_1": round(npass/len(results),4),
           "input_tokens": inp, "output_tokens": outp,
           "failed_ids": [r["task_id"] for r in results if not r["pass"]],
           "protocol": "no system prompt; user='Write Python 3 code that solves the following task. Return code only.\\n\\n'+text+'\\n\\nExample test:\\n'+test_list[0]; max_tokens 512; provider-default sampling (temperature/top_k deprecated for this model); extraction=```python block else raw; scorer=test_setup_code+code+all test_list asserts, offline subprocess, 5s CPU, 8s wall, 192MB address space",
           "deviations": ["API default sampling vs local greedy decoding"]}
json.dump({"summary":summary,"results":results}, open("/tmp/feval/results2.json","w"), indent=1)
print(json.dumps(summary, indent=1))
