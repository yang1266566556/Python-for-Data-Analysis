from pathlib import Path
from collections import Counter
import ast
import hashlib
import importlib.util
import json
import re
import sys
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch
import numpy as np

BASE=Path(__file__).parent/'代码整理_20261113'
PLAN=json.loads((BASE/'plan.json').read_text(encoding='utf-8'))
REPO=Path(PLAN['repo'])
STAGE=BASE/'staged'
MAPPING={1:'q1_initialization.py',2:'q2_constant_baseline.py',3:'q3_default_classifiers.py',4:'q4_standardization_timing.py',5:'q5_parameter_validation.py',7:'q7_class_weight.py',8:'q8_gamma_curves.py'}
checks={}
nb_count=0
for number in MAPPING:
    rel=Path('notebooks')/f'homework{number}.ipynb'
    before=json.loads((REPO/rel).read_text(encoding='utf-8-sig'))
    after=json.loads((STAGE/rel).read_text(encoding='utf-8'))
    assert len(before['cells'])==len(after['cells'])
    assert before['metadata']==after['metadata']
    for i,(old,new) in enumerate(zip(before['cells'],after['cells'])):
        assert {k:v for k,v in old.items() if k!='source'}=={k:v for k,v in new.items() if k!='source'},(number,i,'outputs or metadata changed')
        oldsrc=''.join(old.get('source',[])); newsrc=''.join(new.get('source',[]))
        if 'PROJECT_DIR =' not in oldsrc:assert oldsrc==newsrc,(number,i,'scientific cell changed')
        if new['cell_type']=='code':compile(newsrc,f'homework{number}:cell{i}','exec')
    nb_count+=1
checks['all_7_notebooks_outputs_metadata_and_scientific_cells_preserved']=nb_count==7
for script in (STAGE/'notebooks/imbalanced_classification').glob('*.py'):
    compile(script.read_text(encoding='utf-8'),str(script),'exec')
checks['all_9_python_files_compile']=True

# Compare all non-initialization script cells; only the equivalent SHA helper is allowed there.
for script in MAPPING.values():
    rel=Path('notebooks/imbalanced_classification')/script
    oldparts=re.split(r'^# %%.*$',(REPO/rel).read_text(encoding='utf-8-sig'),flags=re.M)
    newparts=re.split(r'^# %%.*$',(STAGE/rel).read_text(encoding='utf-8'),flags=re.M)
    assert len(oldparts)==len(newparts)
    for old,new in zip(oldparts,newparts):
        if 'PROJECT_DIR =' in old:continue
        old=re.sub(r'hashlib\.sha256\(X\.tobytes\(\) \+ y\.tobytes\(\) \+ train_idx\.tobytes\(\) \+ test_idx\.tobytes\(\)\)\.hexdigest\(\)', 'dataset_sha256(X, y, train_idx, test_idx)',old)
        assert old==new,(script,'non-initialization block changed')
checks['model_and_metric_script_blocks_preserved']=True

spec=importlib.util.spec_from_file_location('cleanup_common',STAGE/'notebooks/imbalanced_classification/common.py')
common=importlib.util.module_from_spec(spec);spec.loader.exec_module(common)
assert common.PROJECT_DIR==STAGE/'notebooks/imbalanced_classification'
source=REPO/'notebooks/imbalanced_classification'
common.SOURCE_DIR=source/'runs/20261020_221259_7f297c'
common.check_environment()
arrays=common.load_fixed_dataset(common.SOURCE_DIR)
assert arrays['X'].shape==(4800,24)
assert len(arrays['train_idx'])==3600 and len(arrays['test_idx'])==1200
expected=json.loads((common.SOURCE_DIR/'results/manifest.json').read_text(encoding='utf-8'))['data_split_sha256']
assert common.dataset_sha256(*(arrays[n] for n in ['X','y','train_idx','test_idx']))==expected
checks['recorded_environment_fixed_data_and_hash_verified']=True
assert all((source/s).is_dir() for s in ['q3_runs/20261021_111602_87b2fd','q4_runs/20261021_122610_cb3b24','q5_runs/20261021_124751_b53362'])
checks['fixed_cross_question_sources_exist']=True

# Resolve notebook bootstrap from both documented start directories without running experiments.
for cwd in [REPO,REPO/'notebooks']:
    for number in MAPPING:
        nb=json.loads((STAGE/f'notebooks/homework{number}.ipynb').read_text(encoding='utf-8'))
        init=next(''.join(c['source']) for c in nb['cells'] if '自动定位仓库' in ''.join(c.get('source',[])))
        bootstrap=init[init.index('_location ='):init.index('from imbalanced_classification.common')]
        # Substitute the staged path for the file-existence probe until installation.
        bootstrap=bootstrap.replace('(_notebooks / "imbalanced_classification" / "common.py").is_file()', '(_notebooks / "imbalanced_classification").is_dir()')
        class TestPath:
            @staticmethod
            def cwd():return cwd
        env={'Path':TestPath,'sys':sys}
        exec(bootstrap,env)
        assert env['_notebooks']==REPO/'notebooks'
checks['notebook_bootstrap_locates_both_documented_working_directories']=True

# Execute initialization only, preventing directory creation and stopping before any training cells.
# The staged common module points to the original read-only inputs during this check.
common.PROJECT_DIR=source
common.Q3_SOURCE=source/'q3_runs/20261021_111602_87b2fd'
common.Q4_SOURCE=source/'q4_runs/20261021_122610_cb3b24'
common.Q5_SOURCE=source/'q5_runs/20261021_124751_b53362'
sys.modules['imbalanced_classification.common']=common
for number in MAPPING:
    states=[]
    for base in [REPO,STAGE]:
        nb=json.loads((base/f'notebooks/homework{number}.ipynb').read_text(encoding='utf-8-sig'))
        initializer=next(''.join(c['source']) for c in nb['cells'] if 'PROJECT_DIR =' in ''.join(c.get('source',[])) or '自动定位仓库' in ''.join(c.get('source',[])))
        # Probe uses original directory until common.py is installed.
        initializer=initializer.replace('(_notebooks / "imbalanced_classification" / "common.py").is_file()', '(_notebooks / "imbalanced_classification").is_dir()')
        namespace={}
        with patch('pathlib.Path.cwd',return_value=REPO),patch('pathlib.Path.mkdir'),redirect_stdout(StringIO()):
            exec(compile(initializer,f'homework{number}:initialization','exec'),namespace)
        states.append(namespace)
    old,new=states
    for name in ['X','y','train_idx','test_idx','X_train','X_test','y_train','y_test','LABELS','train_sample_ids']:
        if name in old:assert np.array_equal(old[name],new[name]),(number,name)
    for name in ['MODEL_SEED','REPEATS','ORDER_SEED','THREAD_LIMIT','gamma_values','base_params','data_hash']:
        if name in old:assert old[name]==new[name],(number,name)
    if 'folds' in old:
        assert all(np.array_equal(a,c) and np.array_equal(b,d) for (a,b),(c,d) in zip(old['folds'],new['folds']))
checks['all_7_initializers_run_with_directory_writes_blocked_and_inputs_match']=True

# Scan candidate files for credential patterns without printing any matching values.
patterns=[r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',r'\b(?:ghp|github_pat|glpat|gitee_pat)[_-][A-Za-z0-9_-]{18,}',r'(?i)(?:password|passwd|access_token|api_key)\s*[=:]\s*[\"\'][^\"\']{8,}[\"\']']
suspects=[]
for rel in PLAN['modified']+PLAN['new']:
    path=STAGE/rel
    assert path.is_file(),rel
    content=path.read_text(encoding='utf-8')
    if any(re.search(pattern,content) for pattern in patterns):suspects.append(rel)
checks['no_credential_pattern_matches_in_19_candidates']=not suspects
report={'checks':checks,'changed_existing':15,'added':4,'original_data_hash':expected,'secret_pattern_match_files':suspects,'limits':['未安装依赖或重建环境','未训练模型或完整运行Notebook','未复现R绘图','凭证扫描为模式检查，不等同于完整安全审计','Notebook已有输出的本机路径和原始来源字段保留']}
(BASE/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
assert all(checks.values()),report
print(json.dumps(report,ensure_ascii=False,indent=2))
