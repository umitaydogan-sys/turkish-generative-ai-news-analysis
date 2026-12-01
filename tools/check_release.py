"""Check archived release hashes, Python syntax and essential study counts offline."""
from pathlib import Path
import ast,csv,hashlib,json,sys

ROOT=Path(__file__).resolve().parents[1]
def rows(path):
    with (ROOT/path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def require(condition,message):
    if not condition:raise ValueError(message)
def main():
    manifest=json.loads((ROOT/'release_manifest.json').read_text(encoding='utf8'))
    for item in manifest['files']:
        p=ROOT/item['path']
        require(p.is_file(),f'Missing: {item["path"]}')
        require(hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256'],f'Hash mismatch: {item["path"]}')
    for p in list((ROOT/'scripts').glob('*.py'))+list((ROOT/'tools').glob('*.py')):
        ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
    raw=rows('snapshot/data_raw/news_records_discovered.csv')
    clean=rows('snapshot/data_clean/news_corpus_clean.csv')
    sample=rows('snapshot/data_clean/frame_coded_dataset.csv')
    topics=rows('reference/results/topic_model_results.csv')
    stability=rows('reference/results/topic_stability.csv')[0]
    require(len(raw)==3539,'Raw row count mismatch')
    require(sum(r['inclusion_status']=='included' for r in clean)==1913,'Included count mismatch')
    require(len(sample)==900,'Weak-label sample count mismatch')
    require({s:sum(r['split']==s for r in sample) for s in ['train','validation','test']}=={'train':630,'validation':135,'test':135},'Split mismatch')
    require(sum(int(r['topic_id'])>=0 for r in topics)==19,'Topic count mismatch')
    require(next(int(r['document_count']) for r in topics if r['topic_id']=='-1')==226,'Outlier count mismatch')
    require(int(stability['shared_non_outlier_records'])==1664,'Shared subset mismatch')
    require(abs(float(stability['adjusted_rand_index_shared_non_outliers'])-0.9628177042006061)<1e-12,'ARI mismatch')
    for folder in ['data_raw','data_clean','data_sample']:
        for p in (ROOT/'snapshot'/folder).glob('*.csv'):
            for row in rows(p.relative_to(ROOT)):
                for k in ['raw_text','fulltext','body','article_body']:
                    require(not row.get(k,''),f'Unexpected article body in {p.name}')
    print(f'PASS: {len(manifest["files"])} file checksums; Python syntax; 3,539 raw rows; 1,913 included headlines; 900 weak labels; 19 topics; 226 outliers; ARI subset 1,664.')
    print('No network request, model refit, live retrieval or human frame annotation was performed by this check.')

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,KeyError,StopIteration) as exc:
        print(f'FAIL: {exc}',file=sys.stderr);sys.exit(1)
