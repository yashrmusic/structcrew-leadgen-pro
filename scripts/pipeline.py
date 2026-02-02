import os
import subprocess
from pathlib import Path

repo = Path(__file__).resolve().parent.parent
env = os.environ.copy()
env.setdefault('HEADLESS', 'true')

def run(cmd):
    subprocess.run(cmd, cwd=str(repo), check=True, env=env)

def count_images():
    images = (repo / 'data' / 'raw_images')
    if not images.exists():
        return 0
    return len([p for p in images.glob('*.jpg')])

def main():
    before = count_images()
    # Prefer FAST (HTTP) first for speed and headless operation
    run([env.get('PYTHON', 'python'), '1_scraper/instagram_scraper_fast.py'])
    after = count_images()
    # If FAST yielded too few images, fall back to Playwright headless
    if after - before < int(os.getenv('MAX_POSTS', '50')):
        run([env.get('PYTHON', 'python'), '1_scraper/instagram_scraper_pro.py'])
    run([env.get('PYTHON', 'python'), '2_ocr/process_images_pro.py'])
    run([env.get('PYTHON', 'python'), '3_email_extractor/extract_emails_pro.py'])
    run([env.get('PYTHON', 'python'), '4_email_sender/send_campaign_pro.py'])

if __name__ == '__main__':
    main()
