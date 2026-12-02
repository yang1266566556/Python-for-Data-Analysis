from pathlib import Path
from datetime import datetime
import ast
import hashlib
import json
import re

REPO = Path(r'D:\Python for Data Analysis')
ROOT = REPO / 'notebooks/imbalanced_classification'
WORK = Path(__file__).parent / '代码整理_20261113'
STAGE = WORK / 'staged'
MAPPING = {1:'q1_initialization.py',2:'q2_constant_baseline.py',3:'q3_default_classifiers.py',4:'q4_standardization_timing.py',5:'q5_parameter_validation.py',7:'q7_class_weight.py',8:'q8_gamma_curves.py'}
WORK.mkdir(exist_ok=True)

COMMON = '''"""不平衡分类作业的路径、环境检查与固定数据读取；导入时不创建输出。"""
from pathlib import Path
import hashlib
import json
import sys
from importlib.metadata import version

import numpy as np

PROJECT_DIR = Path(__file__).resolve().parent
# 固定引用已核验的原始实验，避免不同题目误用新生成的批次。
SOURCE_DIR = PROJECT_DIR / "runs/20261020_221259_7f297c"
Q3_SOURCE = PROJECT_DIR / "q3_runs/20261021_111602_87b2fd"
Q4_SOURCE = PROJECT_DIR / "q4_runs/20261021_122610_cb3b24"
Q5_SOURCE = PROJECT_DIR / "q5_runs/20261021_124751_b53362"


def read_json(path):
    """读取原始实验记录，不改动其中的路径、时间或来源字段。"""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def check_environment():
    """检查Python主次版本及原实验记录的数值计算依赖，不限定安装位置。"""
    manifest = read_json(SOURCE_DIR / "results/manifest.json")
    expected_python = tuple(map(int, manifest["python"].split()[0].split(".")[:2]))
    if sys.version_info[:2] != expected_python:
        raise RuntimeError(f"请使用Python {expected_python[0]}.{expected_python[1]}，当前为{sys.version.split()[0]}")
    for package in ("numpy", "pandas", "scikit-learn"):
        actual = version(package)
        expected = manifest["versions"][package]
        if actual != expected:
            raise RuntimeError(f"{package}版本应为{expected}，当前为{actual}；请核对requirements.txt")


def dataset_sha256(X, y, train_idx, test_idx):
    """沿用原作业的数组拼接顺序计算哈希。"""
    return hashlib.sha256(X.tobytes() + y.tobytes() + train_idx.tobytes() + test_idx.tobytes()).hexdigest()


def load_fixed_dataset(source_dir=SOURCE_DIR):
    """读取固定数组和五折索引，关闭NPZ后校验原始数据哈希。"""
    source_dir = Path(source_dir)
    manifest = read_json(source_dir / "results/manifest.json")
    with np.load(source_dir / "data/dataset_and_split.npz", allow_pickle=False) as archive:
        arrays = {name: archive[name].copy() for name in archive.files}
    actual = dataset_sha256(*(arrays[name] for name in ("X", "y", "train_idx", "test_idx")))
    if actual != manifest["data_split_sha256"]:
        raise ValueError("第一题数据或划分与原始记录不一致，请检查输入文件")
    return arrays
'''

def rewrite(source, notebook=False):
    tree = ast.parse(source)
    lines = source.splitlines(keepends=True)
    edits=[]
    bootstrap = '''# 自动定位仓库中的作业目录，支持从仓库根目录或notebooks启动。
_location = Path.cwd()''' if notebook else '''# 脚本入口使用自身路径定位，支持在任意工作目录执行。
_location = Path(__file__).resolve().parent'''
    bootstrap += '''
for _parent in (_location, *_location.parents):
    _notebooks = _parent if _parent.name == "notebooks" else _parent / "notebooks"
    if (_notebooks / "imbalanced_classification" / "common.py").is_file():
        if str(_notebooks) not in sys.path:
            sys.path.insert(0, str(_notebooks))
        break
else:
    raise FileNotFoundError("未找到作业目录，请从仓库根目录或notebooks启动")
'''
    names=['PROJECT_DIR','check_environment']
    if 'SOURCE_DIR =' in source: names += ['SOURCE_DIR','load_fixed_dataset']
    if 'data_hash =' in source:names.append('dataset_sha256')
    for name in ['Q3_SOURCE','Q4_SOURCE']:
        if name+' =' in source:names.append(name)
    if "Q5_DIR = PROJECT_DIR / 'q5_runs/" in source:names.append('Q5_SOURCE')
    if 'def read_json(' in source:names.append('read_json')
    bootstrap += 'from imbalanced_classification.common import (\n    '+', '.join(names)+'\n)\n'
    for node in tree.body:
        fragment=''.join(lines[node.lineno-1:node.end_lineno])
        replacement=None
        if isinstance(node,ast.Assign):
            name=node.targets[0].id if isinstance(node.targets[0],ast.Name) else ''
            if name=='PROJECT_DIR':replacement=bootstrap
            elif name in ['SOURCE_DIR','Q3_SOURCE','Q4_SOURCE','EXPECTED_PYTHON']:replacement=''
            elif name=='Q5_DIR' and 'q5_runs/' in fragment:replacement='Q5_DIR = Q5_SOURCE\n'
            elif name=='data_hash':
                expr = 'X, y, train_idx, test_idx' if 'saved[' not in fragment else 'saved["X"], saved["y"], saved["train_idx"], saved["test_idx"]'
                replacement='data_hash = dataset_sha256('+expr+')\n'
        elif isinstance(node,ast.Assert) and 'sys.executable' in fragment:
            replacement='check_environment()\n'
        elif isinstance(node,ast.With) and 'np.load(SOURCE_DIR' in fragment:
            context=node.items[0].optional_vars.id
            start=node.body[0].lineno-1
            contents=''.join(line[4:] if line.startswith('    ') else line for line in lines[start:node.end_lineno])
            # Q5 originally computes the hash inside the with-block.
            inner_tree=ast.parse(contents)
            inner_lines=contents.splitlines(keepends=True)
            for inner in reversed(inner_tree.body):
                if isinstance(inner,ast.Assign) and isinstance(inner.targets[0],ast.Name) and inner.targets[0].id=='data_hash':
                    inner_lines[inner.lineno-1:inner.end_lineno]=['data_hash = dataset_sha256(saved["X"], saved["y"], saved["train_idx"], saved["test_idx"])\n']
            replacement=f'{context} = load_fixed_dataset(SOURCE_DIR)\n'+''.join(inner_lines)
        elif isinstance(node,ast.FunctionDef) and node.name=='read_json':replacement=''
        if replacement is not None:edits.append((node.lineno-1,node.end_lineno,replacement))
    for start,end,value in reversed(edits):lines[start:end]=[value]
    result=''.join(lines)
    # Recovery is also intended for pasting into a Notebook cell.
    if source.startswith('# 在当前Notebook'):
        result=result.replace('_location = Path(__file__).resolve().parent', '_location = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()')
        result=result.replace('check_environment()\n','',1)
        result=result.replace('RUN_DIR = PROJECT_DIR', 'check_environment()\nRUN_DIR = PROJECT_DIR',1)
    ast.parse(result)
    return result

def stage(relative, data):
    path=STAGE/relative;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)

old_hashes={}
modified=[]
for number,script in MAPPING.items():
    relative=Path('notebooks')/f'homework{number}.ipynb'
    original=(REPO/relative).read_bytes();old_hashes[str(relative)]=hashlib.sha256(original).hexdigest()
    nb=json.loads(original.decode('utf-8-sig'))
    for cell in nb['cells']:
        source=''.join(cell.get('source',[]))
        if cell['cell_type']=='code' and 'PROJECT_DIR =' in source:
            cell['source']=rewrite(source,notebook=True).splitlines(keepends=True)
    stage(relative,(json.dumps(nb,ensure_ascii=False,indent=1)+'\n').encode('utf-8'))
    modified.append(str(relative))
    relative=Path('notebooks/imbalanced_classification')/script
    original=(REPO/relative).read_bytes();old_hashes[str(relative)]=hashlib.sha256(original).hexdigest()
    stage(relative,rewrite(original.decode('utf-8-sig')).encode('utf-8'));modified.append(str(relative))
relative=Path('notebooks/imbalanced_classification/q1_export_recovery.py')
original=(REPO/relative).read_bytes();old_hashes[str(relative)]=hashlib.sha256(original).hexdigest()
stage(relative,rewrite(original.decode('utf-8-sig')).encode('utf-8'));modified.append(str(relative))
stage('notebooks/imbalanced_classification/common.py',COMMON.encode('utf-8'))

requirements='''# 原始Q1 manifest记录（2026-10-20），当前环境亦已只读核对。
# Python 3.12.13；代码检查Python 3.12及下列三个数值计算库的记录版本。
numpy==2.5.0
pandas==3.0.3
scikit-learn==1.9.0
ipykernel==7.2.0

# 以下为整理时（2026-11-13）从pda312实测的补充版本，非原始完整环境锁文件。
scipy==1.18.0
ipython==9.14.0
threadpoolctl==3.5.0
notebook==7.5.6
'''
stage('notebooks/imbalanced_classification/requirements.txt',requirements.encode('utf-8'))
ignore='''# 本作业的本地缓存与辅助校验产物；不会移除已被Git跟踪的文件。
__pycache__/
*.py[cod]
.ipynb_checkpoints/
*.log
/assistant_validation/

# 默认忽略以后新生成的实验批次；保留现有批次作为复现输入和历史证据。
'''
for group in ['runs','q2_runs','q3_runs','q4_runs','q5_runs','q7_runs','q8_runs']:
    ignore+=f'/{group}/*\n'
    for entry in sorted((ROOT/group).iterdir()):
        if entry.is_dir():ignore+=f'!/{group}/{entry.name}/\n'
stage('notebooks/imbalanced_classification/.gitignore',ignore.encode('utf-8'))

protected={}
for f in ROOT.rglob('*'):
    if f.is_file() and '.git' not in f.parts:protected[str(f.relative_to(REPO))]=hashlib.sha256(f.read_bytes()).hexdigest()
for f in (REPO/'notebooks').glob('*.ipynb'):protected[str(f.relative_to(REPO))]=hashlib.sha256(f.read_bytes()).hexdigest()
for name in ['README.md','.gitignore','environment.yml','start-jupyter.ps1','start-jupyter.bat']:
    f=REPO/name
    if f.exists():protected[name]=hashlib.sha256(f.read_bytes()).hexdigest()
plan={'repo':str(REPO),'modified':modified,'new':['notebooks/imbalanced_classification/'+n for n in ['common.py','README.md','requirements.txt','.gitignore']],'original_hashes':old_hashes,'protected_hashes':protected}
(WORK/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
print('已生成暂存候选：15个现有文件，3个新文件；README将随后补充。未修改原仓库。')
