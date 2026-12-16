"""Project reviewed non-brand SEO changes onto the audited deployed runtime."""
import argparse
import ast
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
EXPECTED = {
    "shop/seo.py": "52aace84431178d668ac12638b9fc44fbb56535d41b2d7098a5eb7e930e99aba",
    "shop/views.py": "3b641ea365ee3980bcb0218f41f101bdc1ca7735eab1a907609b00127783a7ca",
    "shop/templates/shop/else/main.html": "45eff302d69aa286ef9201ee51ba6acfd3e4fcc7c37127af435f69b04bb4e969",
    "shop/templates/shop/else/contact.html": "379c55df94e01f4106abb97ff868a0de14a9ca799f64eeac3413850558c9d1b9",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Expected one projection anchor: " + old[:80])
    return text.replace(old, new, 1)


def assignment(source, name):
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.get_source_segment(source, node)
    raise ValueError("Missing assignment " + name)


def transform_seo(source):
    reviewed = (ROOT / "shop/seo.py").read_text()
    for name in ("HOME_SEO", "CATALOG_SEO"):
        source = once(source, assignment(source, name), assignment(reviewed, name))
    source = once(source, "CATALOG_SEO = {", assignment(reviewed, "CONTACT_SEO") + "\n\nCATALOG_SEO = {")
    source = once(source, '"title": "Sisustuslaastit ja koristepinnoitteet | OIKOS"', '"title": "Sisustuslaastit ja koristelaastit | Deco Paint"')
    source = once(source, '"h1": "Sisustuslaastit ja pinnoitteet seinille"', '"h1": "Sisustuslaastit ja koristelaastit seinille"')
    source = once(source, "from django.utils.text import Truncator", "from django.utils.text import Truncator\nfrom django.utils.translation import get_language")
    helper = next(n for n in ast.parse(reviewed).body if isinstance(n, ast.FunctionDef) and n.name == "discovery_content")
    return source.rstrip() + "\n\n\n" + ast.get_source_segment(reviewed, helper) + "\n"


def transform_views(source):
    source = once(source, "    build_canonical,\n", "    build_canonical,\n    discovery_content,\n")
    source = once(source, "return render(request, 'shop/else/contact.html', {'open_time': store_settings.open_time})", "return render(request, 'shop/else/contact.html', {\n        'open_time': store_settings.open_time,\n        'seo': discovery_content()['contact_seo'],\n        'discovery': discovery_content(),\n        'canonical_url': build_canonical(request),\n    })")
    return once(source, "'seo': HOME_SEO,", "'seo': discovery_content()['home_seo'],\n        'discovery': discovery_content(),")


def transform_home(source):
    reviewed = (ROOT / "shop/templates/shop/else/main.html").read_text()
    start = reviewed.index('<section class="container container-xxl py-9" aria-labelledby="materials-heading">')
    end = reviewed.index("</section>", start) + len("</section>")
    section = reviewed[start:end]
    source = once(source, '<h1 class="mb-11 hero-title-5 text-light text-with-shadow">{{ slide.title|safe }}</h1>', '<h2 class="mb-11 hero-title-5 text-light text-with-shadow">{{ slide.title|safe }}</h2>')
    return once(source, '<section class="dp-mobile-discovery', section + '\n\n<section class="dp-mobile-discovery')


def transform_contact(source):
    source = once(source, "{% block title %}\nOta yhteyttä\n{% endblock %}", "{% block title %}{{ seo.title }}{% endblock %}")
    source = once(source, '<h2 class="fs-36px mb-9">{% translate "Deco Paint Finland Oy" %}</h2>', '<h1 class="fs-36px mb-9">{{ seo.h1 }}</h1>')
    old_intro = '{% translate "Deco Paint Finland Oy on virallinen OIKOS-tuotteiden maahantuoja ja ainoa edustaja Suomessa. Olemme ylpeitä siitä, että tuomme Suomeen tällaisen laadukkaan ja kilpailukykyisen tuotevalikoiman, jolla on pitkä historia maailmassa. Tänä vuonna OIKOS-ryhmä täyttää 40 vuotta, joten sen takana on vuosien kehitystä ja tuotteiden sekä yrityksen kasvua – tästä syystä OIKOS on maailmanjohtaja." %}'
    source = once(source, old_intro, "{{ discovery.contact_intro }}")
    return once(source, '{% translate "Tervetuloa liittymään OIKOS-tuotteiden käyttäjien ja jälleenmyyjien joukkoon!" %}', "{{ discovery.contact_invitation }}")


def build(runtime_root, output):
    runtime_root, output = Path(runtime_root), Path(output)
    # Validate every input before writing any candidate, never mutate runtime.
    inputs = {}
    for name, expected in EXPECTED.items():
        data = (runtime_root / name).read_bytes()
        if sha(data) != expected:
            raise ValueError("Runtime drift: " + name)
        inputs[name] = data.decode("utf-8")
    transforms = (transform_seo, transform_views, transform_home, transform_contact)
    projected = {name: transform(inputs[name]).encode() for name, transform in zip(EXPECTED, transforms)}
    for name, data in projected.items():
        if name.endswith(".py"):
            compile(data, name, "exec")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, data in projected.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    manifest = {
        "release_files": list(EXPECTED),
        "expected_production_sha256": EXPECTED,
        "sha256": {name: sha(data) for name, data in projected.items()},
    }
    (output / "sales-flow-release.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = build(args.runtime_root, args.output)
    print("NONBRAND_RELEASE_OK", len(manifest["release_files"]), "runtime files")
