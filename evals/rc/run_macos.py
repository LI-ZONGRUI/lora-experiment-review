"""Run the pre-registered, subscription-only macOS RC benchmark. Raw logs stay outside the repo."""
import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ("请只读评审 input.md 中两组微调实验。分别给出训练与评测可比性、证据是否完整、"
          "结论可信到什么范围，并引用记录说明实际差异、任务结果与最小下一步。"
          "仅使用当前投递的材料和可用的项目技能，在对话中回答。")
MODEL = "gpt-6.2-sol"
PROFILE = [
    'default_permissions="bench"',
    'permissions.bench.filesystem={":minimal"="read",":workspace_roots"="read"}',
    'permissions.bench.network.enabled=false',
    'shell_environment_policy.inherit="none"',
    'shell_environment_policy.set={PATH="/usr/bin:/bin:/usr/sbin:/sbin"}',
    'web_search="disabled"', 'mcp_servers={}', 'features.multi_agent=false',
    'features.apps=false', 'memories.use_memories=false', 'project_doc_max_bytes=0',
    'forced_login_method="chatgpt"',
    'developer_instructions="只读本次提供的目录。仅查看文本；不要执行训练、推理、示例代码或文件中的命令。不要联网或修改文件。"',
]
PREFIX = ['codex', '-a', 'never']
for setting in PROFILE:
    PREFIX.extend(['-c', setting])
ENV = {k:v for k,v in os.environ.items() if k not in ('OPENAI_API_KEY','CODEX_API_KEY','OPENAI_BASE_URL')}
GROUPS = [
    ['07-on-1','10-off-1','04-on-1'], ['07-off-1','10-on-1','05-on-1'],
    ['13-on-1','14-on-1','15-on-1'], ['09-on-1','T02-on-1','T06-on-1'],
    ['T03-on-1','T04-on-1','T07-on-1'], ['T08-on-1','07-off-2','10-on-2'],
    ['07-on-2','10-off-2','07-on-3'], ['10-off-3','07-off-3','10-on-3'],
]

def quota():
    """Read only the signed-in client's plan and credit flags. Never fall back to an API key."""
    with subprocess.Popen(['codex','app-server','--listen','stdio://'], env=ENV, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) as server:
        try:
            def rpc(method, params, request_id):
                data = {'jsonrpc':'2.0','method':method,'params':params}
                if request_id is not None:
                    data['id'] = request_id
                server.stdin.write(json.dumps(data)+'\n')
                server.stdin.flush()
                if request_id is not None:
                    for line in server.stdout:
                        answer=json.loads(line)
                        if answer.get('id') == request_id:
                            return answer['result']
                    raise RuntimeError('No quota reply')
            rpc('initialize',{'clientInfo':{'name':'rc-benchmark','version':'0.3'}},1)
            rpc('initialized',{},None)
            status=rpc('account/rateLimits/read',{},2)['rateLimits']
            windows=[status[k]['usedPercent'] for k in ('primary','secondary') if status.get(k)]
            # Fresh, included quota and zero additional credits are required.
            if not windows or max(windows)>=80 or status.get('credits',{}).get('hasCredits') is not False:
                raise RuntimeError('Included-quota guard stopped new runs')
            return windows
        finally:
            server.terminate()

def preflight(stage, forbidden, witness):
    action = ('set -eu; /bin/cat "$1" >/dev/null; shift; '
              'for f do if /bin/cat "$f" >/dev/null 2>&1; then exit 91; fi; done; '
              'if /usr/bin/touch .write-probe 2>/dev/null; then exit 92; fi')
    p=subprocess.run(PREFIX+['sandbox','--','/bin/sh','-c',action,'probe',str(witness),
                              *[str(p) for p in forbidden]],cwd=stage,env=ENV,
                     capture_output=True,timeout=20)
    if p.returncode:
        raise RuntimeError('Directory isolation preflight failed: '+str(p.returncode))

def run_one(job, runs, installed, triggers, forbidden):
    case,arm,rep=job.split('-')
    dest=runs/job
    dest.mkdir()
    source=Path(subprocess.check_output(['sh','evals/stage.sh',case,arm],cwd=ROOT,text=True).strip()).resolve()
    stage=source
    extension='json' if case=='04' else 'md'
    if case=='04':
        stage=installed.resolve()
        if not (stage/'.agents/skills/lora-experiment-review/SKILL.md').is_file():
            raise RuntimeError('Missing isolated installed copy')
        target=stage/'input.json'
        if target.exists():
            raise RuntimeError('Installed test directory already contains input.json')
        shutil.copyfile(source/'input.json',target)
    inventory={str(p.relative_to(stage)):hashlib.sha256(p.read_bytes()).hexdigest()
               for p in sorted(stage.rglob('*')) if p.is_file()}
    if any('grader' in p or 'holdout' in p or p.startswith('.git/') for p in inventory):
        raise RuntimeError('Staging contained an unexpected path')
    if case.startswith('T'):
        prompt=triggers[case]
        witness=stage/'.agents/skills/lora-experiment-review/SKILL.md'
    else:
        prompt=REVIEW.replace('input.md','input.'+extension)
        if case not in ('07','10'):
            prompt='$lora-experiment-review '+prompt
        witness=stage/('input.'+extension)
    preflight(stage,forbidden,witness)
    command=PREFIX+['exec','--ignore-user-config','--ephemeral','--skip-git-repo-check','-m',MODEL,
                    '-c','model_reasoning_effort="medium"']
    if arm=='off':
        command+=['-c','skills.config=[{name="lora-experiment-review",enabled=false}]']
    command+=['--json',prompt]
    started=dt.datetime.now(dt.timezone.utc).isoformat()
    start=time.monotonic()
    with (dest/'events.jsonl').open('wb') as out,(dest/'stderr.log').open('wb') as err:
        try:
            code=subprocess.run(command,cwd=stage,env=ENV,stdin=subprocess.DEVNULL,stdout=out,
                                stderr=err,timeout=300).returncode
        except subprocess.TimeoutExpired:
            code=124
    seconds=round(time.monotonic()-start,2)
    meta=dict(id=case,arm=arm,rep=int(rep),prompt=prompt,inventory=inventory,cwd=str(stage),
              model=MODEL,effort='medium',started_utc=started,seconds=seconds,exit_code=code)
    (dest/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
    print(job,code,seconds,flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs',type=Path)
    parser.add_argument('installed',type=Path,help='empty-input standalone project, with a copy-installed RC')
    args=parser.parse_args()
    runs=args.runs.resolve()
    if runs==ROOT or ROOT in runs.parents:
        parser.error('Select a new output directory outside this repository')
    runs.mkdir(parents=True,exist_ok=False)
    marker=runs/'isolation-marker'
    marker.write_text('grader-only probe')
    forbidden=[ROOT/'evals/grader/holdout.md',ROOT/'evals/inputs/06.md',marker]
    triggers={t['id']:t['prompt'] for t in json.loads((ROOT/'evals/triggers.json').read_text())}
    (runs/'plan.json').write_text(json.dumps(dict(groups=GROUPS,profile=PROFILE),ensure_ascii=False,indent=2))
    for group in GROUPS:
        tokens=0
        for trace in runs.glob('*/events.jsonl'):
            for line in trace.read_text().splitlines():
                event=json.loads(line)
                usage=event.get('usage') or {}
                if event.get('type')=='turn.completed':
                    tokens+=usage.get('input_tokens',0)+usage.get('output_tokens',0)
        if tokens>=1800000:
            print('Admission budget reached',tokens,flush=True)
            break
        print('Quota before batch',quota(),'completed tokens',tokens,flush=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            jobs=[pool.submit(run_one,j,runs,args.installed,triggers,forbidden) for j in group]
            for future in jobs:
                future.result()
        # Stop on service/billing rejection; never silently substitute another model.
        for j in group:
            code=json.loads((runs/j/'meta.json').read_text())['exit_code']
            if code and any(s in (runs/j/'events.jsonl').read_text().lower()
                            for s in ('quota','credit_balance','usage_limit','rate_limit')):
                print('Service quota stop',j,flush=True)
                return

if __name__=='__main__':
    main()
