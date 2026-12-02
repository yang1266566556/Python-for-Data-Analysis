"""Apply only the user-approved 19-file cleanup, after checking source hashes."""
from pathlib import Path
from shutil import copy2
from datetime import datetime
from hashlib import sha256
import json

base=Path(__file__).parent/'代码整理_20261113'
plan=json.loads((base/'plan.json').read_text(encoding='utf-8'))
validation=json.loads((base/'validation.json').read_text(encoding='utf-8'))
assert all(validation['checks'].values())
assert validation['checks'].get('all_7_initializers_run_with_directory_writes_blocked_and_inputs_match')
repo=Path(plan['repo']).resolve()
allowed=plan['modified']+plan['new']
assert len(allowed)==19 and len(set(allowed))==19
for relative,expected in plan['protected_hashes'].items():
    assert sha256((repo/relative).read_bytes()).hexdigest()==expected,f'文件在检查后改变，已停止：{relative}'
for relative in plan['new']:
    assert not (repo/relative).exists(),f'新增目标已存在，已停止：{relative}'
for relative in allowed:
    target=(repo/relative).resolve()
    assert target.is_relative_to(repo/'notebooks')
    assert (base/'staged'/relative).is_file()
backup=base/('原文件备份_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
for relative in plan['modified']:
    dest=backup/relative;dest.parent.mkdir(parents=True,exist_ok=True)
    copy2(repo/relative,dest)
for relative in allowed:
    copy2(base/'staged'/relative,repo/relative)
for relative,expected in plan['protected_hashes'].items():
    if relative not in plan['modified']:
        assert sha256((repo/relative).read_bytes()).hexdigest()==expected,f'范围外文件变化：{relative}'
for relative in allowed:
    assert sha256((repo/relative).read_bytes()).digest()==sha256((base/'staged'/relative).read_bytes()).digest()
(base/'applied.json').write_text(json.dumps({'backup':str(backup),'files':allowed,'outside_scope_hashes_unchanged':True},ensure_ascii=False,indent=2),encoding='utf-8')
print('已写入确认的19个文件（修改15个，新增4个），范围外文件哈希未变；未执行Git暂存、提交或推送。')
