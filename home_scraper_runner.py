import os
import time
import subprocess
from pathlib import Path

repo = Path(__file__).parent.resolve()
venv = repo / 'venv' / 'Scripts' / 'python.exe'
python = str(venv) if venv.exists() else 'python'

methods = [
    ('playwright_pro', repo / '1_scraper' / 'instagram_scraper_pro.py'),
    ('http_auth', repo / '1_scraper' / 'instagram_scraper_http_auth.py'),
    ('http_fast', repo / '1_scraper' / 'instagram_scraper_fast.py'),
    ('http_simple', repo / '1_scraper' / 'instagram_scraper_simple.py'),
]

def count_images():
    images_dir = repo / 'data' / 'raw_images'
    if not images_dir.exists():
        return 0
    return len([p for p in images_dir.glob('*.jpg')])

def run_method(name, script_path, max_posts):
    env = os.environ.copy()
    env.setdefault('HEADLESS', 'true')
    env['MAX_POSTS'] = str(max_posts)
    start = time.time()
    try:
        before = count_images()
        result = subprocess.run([python, str(script_path)], cwd=str(repo), env=env, capture_output=True, text=True)
        after = count_images()
        duration = time.time() - start
        downloaded = max(after - before, 0)
        out = (result.stdout or '') + '\n' + (result.stderr or '')
        return {
            'name': name,
            'downloaded': downloaded,
            'exit_code': result.returncode,
            'duration_sec': round(duration, 2),
            'stdout_tail': '\n'.join(out.splitlines()[-20:])
        }
    except Exception as e:
        duration = time.time() - start
        return {
            'name': name,
            'downloaded': 0,
            'exit_code': -1,
            'duration_sec': round(duration, 2),
            'error': str(e)
        }

def main():
    max_posts = int(os.getenv('MAX_POSTS', '20'))
    results = []
    for name, script in methods:
        print(f"=== Running {name} (MAX_POSTS={max_posts}) ===")
        res = run_method(name, script, max_posts)
        print(f"Result: {res}")
        results.append(res)
        # Small pause between methods to avoid rate-limits
        time.sleep(2)
    # Summary
    print("\n=== Summary ===")
    for r in results:
        print(f"{r['name']}: downloaded={r['downloaded']} exit={r['exit_code']} time={r['duration_sec']}s")

if __name__ == '__main__':
    main()
