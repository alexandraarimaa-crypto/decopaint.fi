"""Validate the audited projection in a private, synthetic server-side staging tree.

No production settings, databases, media, credentials or integration workers are
copied. The existing public staging app is left untouched.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from build_nonbrand_release import build, EXPECTED


ROOT = Path(__file__).resolve().parent.parent
APPS = ("shop", "cart", "order", "users", "pk_paytrail", "pk_postnord", "google_shopping", "blog", "mail", "b2b", "services", "courses", "locale")
RUNTIME_TESTS = [
    "shop.tests_seo.SeoMetadataTests",
    "shop.tests_seo.SeoTemplateContractTests",
    "shop.tests_seo.NonbrandRuntimeProjectionTests",
] + ["shop.tests_seo.SeoViewSmokeTests." + name for name in (
    "test_homepage_has_visible_nonbrand_heading_and_material_links",
    "test_homepage_new_copy_is_translated_on_swedish_and_english_pages",
    "test_contact_get_renders_local_store_metadata_without_sending_mail",
    "test_contact_new_copy_is_translated",
    "test_catalog_and_p0_category_pages_render",
    "test_virtual_exterior_category_renders_from_verified_tag",
    "test_duplicate_tag_urls_redirect_to_canonical_categories",
)]


def copy_code(source, target):
    for path in source.rglob("*"):
        relative = path.relative_to(source)
        if path.is_symlink() or not path.is_file():
            continue
        if any(part in {"static", "__pycache__", "media", ".git", "node_modules"} for part in relative.parts):
            continue
        if path.suffix not in {".py", ".html", ".po", ".mo"}:
            continue
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)


RENDER = r'''
import json, re, shutil
from pathlib import Path
from unittest.mock import patch
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.test import Client
from django.utils import translation
from shop.models import Category, Slider, StoreSettings
from shop.seo import discovery_content
root = Path.cwd()
assert settings.DATABASES['default']['ENGINE'] == 'django.db.backends.sqlite3'
assert Path(settings.DATABASES['default']['NAME']).resolve().parent == root
assert not settings.MERCHANT_SYNC_ENABLED and not settings.ANALYTICS_ENABLED
assert settings.EMAIL_BACKEND == 'django.core.mail.backends.locmem.EmailBackend'
call_command('migrate', interactive=False, verbosity=0)
connection.close()
shutil.copy2(settings.DATABASES['default']['NAME'], root / 'before-synthetic-fixtures.sqlite3')
StoreSettings.objects.create()
slugs = ('sisustusmaali','sisustuslaasti','kalkkimaali','koristemaali','efektimaali','kalkkipinnoite')
for slug in slugs:
    Category.objects.create(slug=slug, name=slug)
slide = Slider.objects.create(title='OIKOS-maalit ja koristepinnoitteet', active=True, order=1)
Slider.objects.filter(pk=slide.pk).update(image='slider_images/oikos-corte-interna-2020_lg_tMqGfUs_I0Ar3IF_bSOItg3_vyCYWuR_ub1boFh_Wsi3p_631QBXR.webp')
previews = root / 'qa-previews'
previews.mkdir(mode=0o700)
results = []
for language in ('fi','sv','en'):
    with translation.override(language):
        copy = discovery_content()
        for label, url in (('home','/'),('contact','/contact/')):
            response = Client().get(url, secure=True)
            assert response.status_code == 200, (language, url, response.status_code)
            html = response.content.decode()
            assert len(re.findall(r'<h1(?:\s|>)', html)) == 1, (language, url, 'H1')
            assert copy[label + '_seo']['h1'] in html
            assert copy[label + '_seo']['title'] in html
            assert 'rel="canonical"' in html
            if label == 'home':
                for slug in slugs:
                    assert '/catalog/' + slug + '/' in html
                assert 'oikos-ottocento-lounge-mobile-780x1200.webp' in html
            else:
                assert 'csrfmiddlewaretoken' in html and 'id="showroom"' in html
            html = html.replace('content="index,follow"', 'content="noindex,nofollow"')
            (previews / (label + '-' + language + '.html')).write_text(html)
            results.append([language, label, 200])
    assert not getattr(__import__('django.core.mail', fromlist=['outbox']), 'outbox', [])
(root / 'qa-results.json').write_text(json.dumps(results, indent=2))
print('SERVER_RUNTIME_RENDER_OK', len(results), 'localized pages; no email')
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    runtime = args.runtime_root.resolve()
    output = args.output.resolve()
    if output == runtime or runtime in output.parents:
        raise ValueError("Staging must be outside the live project")
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    candidate = output / "projection"
    build(runtime, candidate)
    project = output / "project"
    project.mkdir(mode=0o700)
    for name in APPS:
        if (runtime / name).is_dir():
            copy_code(runtime / name, project / name)
    for name in ("config", "scripts", "search-data"):
        shutil.copytree(ROOT / name, project / name, ignore=shutil.ignore_patterns("__pycache__", "settings.py", "*.sqlite3"))
    shutil.copy2(ROOT / "manage.py", project / "manage.py")
    shutil.copy2(ROOT / "shop/tests_seo.py", project / "shop/tests_seo.py")
    for name in EXPECTED:
        shutil.copy2(candidate / name, project / name)
    safe = (ROOT / "config/test_settings.py").read_text()
    safe += '\nSTATIC_URL = "https://decopaint.fi/static/"\nMEDIA_URL = "https://decopaint.fi/media/"\n'
    for name in ("config/test_settings.py", "config/settings.py"):
        (project / name).write_text(safe)
    env = dict(os.environ, DJANGO_SETTINGS_MODULE="config.test_settings")
    log = output / "qa.log"
    with log.open("x") as stream:
        for command in (
            [sys.executable, "manage.py", "test", *RUNTIME_TESTS, "--settings=config.test_settings"],
            [sys.executable, "-c", RENDER],
        ):
            result = subprocess.run(command, cwd=project, env=env, stdout=stream, stderr=subprocess.STDOUT)
            if result.returncode:
                stream.flush()
                print(log.read_text()[-12000:])
                raise SystemExit(result.returncode)
    archive = output / "qa-previews.zip"
    with archive.open("xb") as stream, zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as zipped:
        for path in (project / "qa-previews").glob("*.html"):
            zipped.write(path, path.name)
    archive.chmod(0o600)
    print(log.read_text()[-2000:])
    print("PRIVATE_STAGING_OK", output, "PREVIEWS", archive)


if __name__ == "__main__":
    main()
