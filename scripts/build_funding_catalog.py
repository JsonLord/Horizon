"""Build structured funding catalog from authored Funding DK (DE missing).md.

Generates data/funding/seed_funding_catalog.json and updates config/funding-sources.json
with reviewed official providers and domains for automated collection and verification.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.research.profiles import safe_url  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SEED_PATH = ROOT / "research/funding-de-eu/Funding DK (DE missing).md"
OUTPUT_CATALOG = ROOT / "data/funding/seed_funding_catalog.json"
SOURCES_PATH = ROOT / "config/funding-sources.json"

#: Reviewed official providers. Every URL below was retrieved successfully during
#: the 2026-11-27 registry audit; ``python -m scripts.build_funding_catalog --check``
#: re-validates the emitted register against the public-URL and official-domain
#: rules. Registration proves no funding terms, deadlines or eligibility.
OFFICIAL_PROVIDERS_REGISTRY = {
    "innovationsfonden-innofounder": {
        "provider": "Innovation Fund Denmark",
        "program": "Innofounder",
        "official_domains": ["danmarksinnovationsfond.dk", "innovationsfonden.dk"],
        "url": "https://danmarksinnovationsfond.dk/en/programmes/innofounder/",
        "country": "DK",
    },
    "innovationsfonden-innobooster": {
        "provider": "Innovation Fund Denmark",
        "program": "Innobooster",
        "official_domains": ["danmarksinnovationsfond.dk", "innovationsfonden.dk"],
        "url": "https://danmarksinnovationsfond.dk/en/programmes/innobooster/",
        "country": "DK",
    },
    "heyfunding-grant": {
        "provider": "Heyfunding",
        "program": "Heyfunding Grant",
        "official_domains": ["heyfunding.dk"],
        "url": "https://www.heyfunding.dk/grant",
        "country": "DK",
    },
    "danmark-mudp": {
        "provider": "MUDP",
        "program": "Miljoeteknologisk Udviklings- og Demonstrationsprogram",
        "official_domains": ["mudp.dk"],
        "url": "https://mudp.dk/",
        "country": "DK",
    },
    "velliv-foreningen": {
        "provider": "Velliv Foreningen",
        "program": "Mental Health and Workplace Wellbeing Grant",
        "official_domains": ["vellivforeningen.dk"],
        "url": "https://www.vellivforeningen.dk/",
        "country": "DK",
    },
    "ufm-euopstart": {
        "provider": "Uddannelses- og Forskningsstyrelsen",
        "program": "EUopSTART",
        "official_domains": ["ufsn.dk", "ufm.dk"],
        "url": "https://ufsn.dk/tilskud-puljer-og-bevillinger/forsknings-og-innovationsomraadet/find-danske-tilskudsprogrammer/euopstart/",
        "country": "DK",
    },
    "otto-moensted-bright-idea": {
        "provider": "Otto Moensted Foundation",
        "program": "The Bright Idea Award",
        "official_domains": ["omfonden.dk"],
        "url": "https://omfonden.dk/ansoegning/",
        "country": "DK",
    },
    "dinero-ivaerksaetterlegat": {
        "provider": "Dinero",
        "program": "Ivaerksaetterlegat",
        "official_domains": ["dinero.dk"],
        "url": "https://dinero.dk/ivaerksaetterlegat/",
        "country": "DK",
    },
    "ffe-mikrolegat": {
        "provider": "Fonden for Entreprenoerskab",
        "program": "Mikrolegat",
        # ffe-ye.dk is deliberately absent: on 2026-11-27 it resolved to an
        # unrelated casino site, so it is not a reviewed official domain.
        "official_domains": ["ffefonden.dk"],
        "url": "https://mikrolegat.ffefonden.dk/",
        "country": "DK",
    },
    "eureka-network-program": {
        "provider": "Eureka Network",
        "program": "Eureka R&D Software & Tech",
        "official_domains": ["eurekanetwork.org"],
        "url": "https://www.eurekanetwork.org/",
        "country": "EU",
    },
    "norlys-vaekstpulje": {
        "provider": "Norlys",
        "program": "Vaekstpulje",
        "official_domains": ["norlys.dk"],
        "url": "https://norlys.dk/om-norlys/vaekstpulje/",
        "country": "DK",
    },
    "eu-eic-accelerator": {
        # Labels follow the already-reviewed record; do not rename a reviewed entity.
        "provider": "EU",
        "program": "EIC-Accelerator",
        "official_domains": ["eic.ec.europa.eu", "ec.europa.eu"],
        "url": "https://eic.ec.europa.eu/eic-funding-opportunities/eic-accelerator_en",
        "country": "EU",
    },
    "bii-venture-lab": {
        "provider": "BioInnovation Institute",
        "program": "BII Venture Lab",
        "official_domains": ["bii.dk"],
        "url": "https://bii.dk/programs/venture-lab/",
        "country": "DK",
    },
    "reaktor-berlin-private": {
        "provider": "Reaktor Berlin",
        "program": "Private Accelerator Program",
        "official_domains": ["reaktor.berlin"],
        "url": "https://reaktor.berlin/private-program/",
        "country": "DE",
    },
    "founder-institute": {
        "provider": "Founder Institute",
        "program": "Founder Institute Accelerator",
        "official_domains": ["fi.co"],
        "url": "https://fi.co/",
        "country": "DE",
    },
    "future4care": {
        "provider": "Future4Care",
        "program": "Future4Care Accelerator",
        "official_domains": ["future4care.com"],
        "url": "https://future4care.com/",
        "country": "DE",
    },
    "startupbootcamp": {
        "provider": "Startupbootcamp",
        "program": "Startupbootcamp Programmes",
        "official_domains": ["startupbootcamp.org"],
        "url": "https://startupbootcamp.org/",
        "country": "DE",
    },
    "g4a-health": {
        "provider": "Bayer G4A",
        "program": "G4A Digital Health Programme",
        "official_domains": ["g4a.health"],
        "url": "https://g4a.health/",
        "country": "DE",
    },
    "unternehmertum-xpreneurs": {
        "provider": "UnternehmerTUM",
        "program": "XPRENEURS Incubator",
        "official_domains": ["unternehmertum.de"],
        "url": "https://www.unternehmertum.de/en",
        "country": "DE",
    },
    "spinlab-accelerator": {
        "provider": "SpinLab",
        "program": "Smart City & eHealth Accelerator",
        "official_domains": ["spinlab.co"],
        "url": "https://www.spinlab.co/",
        "country": "DE",
    },
    "vision-health-pioneers": {
        "provider": "Vision Health Pioneers",
        "program": "Healthcare Incubator Fellowship",
        "official_domains": ["visionhealthpioneers.de"],
        "url": "https://visionhealthpioneers.de/",
        "country": "DE",
    },
    "avant-now-accelerator": {
        "provider": "Avant Now",
        "program": "Avant Now Accelerator",
        "official_domains": ["avant-now.com"],
        "url": "https://www.avant-now.com/",
        "country": "DE",
    },
    "htgf-seed-investment": {
        "provider": "High-Tech Gruenderfonds",
        "program": "HTGF Seed Investment",
        "official_domains": ["htgf.de"],
        "url": "https://www.htgf.de/en/venture-capital-investor-2/",
        "country": "DE",
    },
    "dtcf-deeptech-climate": {
        "provider": "DeepTech & Climate Fonds",
        "program": "DTCF Growth Investment",
        "official_domains": ["dtcf.de"],
        "url": "https://dtcf.de/",
        "country": "DE",
    },
    "exist-gruenderstipendium": {
        "provider": "BMWK",
        "program": "EXIST-Gruenderstipendium",
        "official_domains": ["exist.de"],
        "url": "https://exist.de/",
        "country": "DE",
    },
    "bpw-berlin-brandenburg": {
        "provider": "BPW",
        "program": "Businessplan-Wettbewerb Berlin-Brandenburg",
        "official_domains": ["b-p-w.de"],
        "url": "https://www.b-p-w.de/",
        "country": "DE",
    },
    "weiberwirtschaft": {
        "provider": "WeiberWirtschaft",
        "program": "Gruenderinnenzentrum Berlin",
        "official_domains": ["weiberwirtschaft.de"],
        "url": "https://www.weiberwirtschaft.de/home/",
        "country": "DE",
    },
    "ibb-gruendungsbonus-plus": {
        "provider": "IBB",
        "program": "GruendungsBONUS Plus",
        "official_domains": ["ibb.de", "ibb-business-team.de"],
        "url": "https://www.ibb.de/de/foerderprogramme/gruendungsbonus-plus.html",
        "country": "DE",
    },
    "ibb-pro-fit-fruehphase": {
        "provider": "IBB",
        "program": "Pro FIT Fruehphasenfinanzierung",
        "official_domains": ["ibb.de"],
        "url": "https://www.ibb.de/de/foerderprogramme/pro-fit-fruehphasenfinanzierung.html",
        "country": "DE",
    },
    "berliner-startup-stipendium": {
        "provider": "IBB",
        "program": "Berliner Startup-Stipendium",
        "official_domains": ["ibb.de", "berlin.de"],
        "url": "https://www.ibb.de/de/foerderprogramme/berliner-startup-stipendium.html",
        "country": "DE",
    },
    "ibb-kmu-fonds-mikrokredite": {
        "provider": "IBB",
        "program": "Mikrokredit aus dem KMU-Fonds",
        "official_domains": ["ibb.de"],
        "url": "https://www.ibb.de/de/foerderprogramme/mikrokredit-aus-dem-kmu-fonds.html",
        "country": "DE",
    },
    "ibb-kmu-fonds-gruendung-wachstum": {
        "provider": "IBB",
        "program": "KMU-Fonds Gruendung & Wachstum",
        "official_domains": ["ibb.de"],
        "url": "https://www.ibb.de/de/foerderprogramme/kmu-fonds-gruendung-wachstum.html",
        "country": "DE",
    },
    "ibb-qualifizierung-kulturwirtschaft": {
        "provider": "IBB",
        "program": "Qualifizierung Kulturwirtschaft",
        "official_domains": ["ibb.de"],
        "url": "https://www.ibb.de/de/foerderprogramme/qualifizierung-kulturwirtschaft.html",
        "country": "DE",
    },
    "ibb-berlin-start": {
        "provider": "IBB",
        "program": "Berlin Start",
        "official_domains": ["ibb.de"],
        "url": "https://www.ibb.de/en/foerderprogramme/berlin-start.html",
        "country": "DE",
    },
    "ibb-investitionsbonus": {
        "provider": "IBB Business Team",
        "program": "Berliner InvestitionsBONUS",
        "official_domains": ["ibb-business-team.de"],
        "url": "https://www.ibb-business-team.de/en/berliner-investitionsbonus/",
        "country": "DE",
    },
    "mikromezzanin-deutschland": {
        "provider": "Mikromezzaninfonds Deutschland",
        "program": "Mikromezzaninfonds",
        "official_domains": ["mikromezzaninfonds-deutschland.de"],
        "url": "https://www.mikromezzaninfonds-deutschland.de/",
        "country": "DE",
    },
    "ilb-gruendung-innovativ": {
        "provider": "ILB",
        "program": "Gruendung Innovativ",
        "official_domains": ["ilb.de"],
        "url": "https://www.ilb.de/de/wirtschaft/zuschuesse/gruendung-innovativ-2022/",
        "country": "DE",
    },
    "kfw-erp-startgeld": {
        "provider": "KfW",
        # Labels follow the already-reviewed record; do not rename a reviewed entity.
        "program": "ERP-StartGeld",
        "official_domains": ["kfw.de"],
        "url": "https://www.kfw.de/inlandsfoerderung/Unternehmen/Gr%C3%BCnden-Nachfolgen/F%C3%B6rderprodukte/ERP-Gr%C3%BCnderkredit-Startgeld-(067)/",
        "country": "DE",
    },
    "dbu-green-start-up": {
        "provider": "DBU",
        "program": "Green Start-up",
        "official_domains": ["dbu.de"],
        "url": "https://www.dbu.de/foerderung/green-start-up/",
        "country": "DE",
    },
    "kmu-innovativ-bmbf": {
        "provider": "BMFTR",
        "program": "KMU-innovativ",
        "official_domains": ["bmftr.bund.de", "bmbf.de", "kmu-innovativ.de"],
        "url": "https://www.bmftr.bund.de/DE/Forschung/Gesellschaft/ZukunftDerArbeit/KmuInnovativ/kmuinnovativ_node.html",
        "country": "DE",
    },
}

#: Providers whose records already carry reviewed official evidence. They are
#: emitted first so bounded collection keeps refreshing that baseline instead of
#: appending new entities to the store. Order is part of the contract.
REVIEWED_BASELINE = (
    "eu-eic-accelerator",
    "ibb-gruendungsbonus-plus",
    "kfw-erp-startgeld",
)

#: Seed rows whose free-text name does not contain a registry label. Ordered:
#: the first matching pattern wins, so specific patterns precede generic ones.
NAME_ALIASES = [
    (r"gr(?:ue|ü)ndungsbonus", "ibb-gruendungsbonus-plus"),
    (r"berliner\s*investitionsbonus|investmentbonus", "ibb-investitionsbonus"),
    (r"berliner\s*startup[-\s]?stipendium", "berliner-startup-stipendium"),
    (r"pro\s*fit", "ibb-pro-fit-fruehphase"),
    (r"kmu-?fonds.{0,20}mikrokredit", "ibb-kmu-fonds-mikrokredite"),
    (r"kmu-?fonds", "ibb-kmu-fonds-gruendung-wachstum"),
    (r"qualifizierung\s*kulturwirtschaft", "ibb-qualifizierung-kulturwirtschaft"),
    (r"berlin\s*start", "ibb-berlin-start"),
    (r"kmu-?innovativ", "kmu-innovativ-bmbf"),
    (r"erp.{0,40}startgeld", "kfw-erp-startgeld"),
    (r"gruendung\s*innovativ|gr(?:ue|ü)ndung\s*innovativ", "ilb-gruendung-innovativ"),
    (r"mikromezzanin", "mikromezzanin-deutschland"),
    (r"mikrolegat", "ffe-mikrolegat"),
    (r"g4a", "g4a-health"),
    (r"green\s*start-?up", "dbu-green-start-up"),
    (r"weiberwirtschaft", "weiberwirtschaft"),
    (r"startupbootcamp", "startupbootcamp"),
    (r"spinlab", "spinlab-accelerator"),
    (r"unternehmertum", "unternehmertum-xpreneurs"),
    (r"vision\s*health", "vision-health-pioneers"),
    (r"future4care", "future4care"),
    (r"founder\s*institute", "founder-institute"),
    (r"bioinnovation|\bbii\b", "bii-venture-lab"),
    (r"reaktor", "reaktor-berlin-private"),
    (r"avant", "avant-now-accelerator"),
    (r"htgf|high-?tech\s*gr", "htgf-seed-investment"),
    (r"dtcf|deeptech", "dtcf-deeptech-climate"),
    (r"exist", "exist-gruenderstipendium"),
    (r"businessplan|\bbpw\b", "bpw-berlin-brandenburg"),
    (r"eic\s*accelerator", "eu-eic-accelerator"),
    (r"eureka", "eureka-network-program"),
    (r"euopstart", "ufm-euopstart"),
    (r"innofounder", "innovationsfonden-innofounder"),
    (r"innobooster", "innovationsfonden-innobooster"),
    (r"heyfunding", "heyfunding-grant"),
    (r"\bmudp\b", "danmark-mudp"),
    (r"velliv", "velliv-foreningen"),
    (r"otto\s*m", "otto-moensted-bright-idea"),
    (r"dinero", "dinero-ivaerksaetterlegat"),
    (r"norlys", "norlys-vaekstpulje"),
]

#: Seed rows that had a plausible official URL but no retrievable programme page
#: during the 2026-11-27 audit. They stay in the catalog as nominations with an
#: explicit reason instead of a URL, so nothing is collected on a dead or
#: redirected page.
UNRESOLVED_PROVIDERS = [
    (r"virksomhedsprogrammet", "virksomhedsprogrammet.dk redirects to the national Virksomhedsguiden portal; no programme page"),
    (r"\bgudp\b|gr(?:oe|ø)nt udviklings", "the lbst.dk GUDP programme page returns 404 after the 2026 agency reorganisation"),
    (r"pronti", "ibb-business-team.de/pronti redirects to the IBB Business Team home page; no programme page"),
]


def registry_key(name: str) -> str | None:
    """Map a free-text seed row to a reviewed registry key, or None."""
    folded = name.casefold()
    for pattern, key in NAME_ALIASES:
        if re.search(pattern, folded):
            return key
    for key, meta in OFFICIAL_PROVIDERS_REGISTRY.items():
        if meta["program"].casefold() in folded or folded in meta["program"].casefold():
            return key
    return None


def unresolved_reason(name: str) -> str | None:
    folded = name.casefold()
    for pattern, reason in UNRESOLVED_PROVIDERS:
        if re.search(pattern, folded):
            return reason
    return None


def clean_seed_url(value: str) -> str | None:
    """Return a public HTTPS URL without escapes, query or fragment, else None."""
    candidate = value.replace("\\", "").strip().rstrip(".,;:)")
    candidate = candidate.split("?")[0].split("#")[0]
    if not candidate.startswith("https://"):
        return None
    try:
        safe_url(candidate)
    except ValueError:
        return None
    return candidate


def build_catalog() -> list[dict]:
    content = SEED_PATH.read_text(encoding="utf-8")
    lines = content.splitlines()

    url_re = re.compile(r"https?://[^\s\)\]\"\'\<\>]+")
    items = []
    current_section = "DK Soft Funding"

    for idx, raw_line in enumerate(lines, 1):
        stripped = raw_line.strip()
        if "Soft Funding DK" in stripped:
            current_section = "DK Soft Funding"
        elif "Incubators" in stripped:
            current_section = "Incubators"
        elif "Soft-Funding EU" in stripped:
            current_section = "EU/DE Soft Funding"
        elif "Hard Fund" in stripped:
            current_section = "DE Hard Funding"
        elif "VC" in stripped and "#" in stripped:
            current_section = "VC & Angel"

        if (
            "|" in stripped
            and not stripped.startswith("| :--")
            and not stripped.startswith("| VC")
            and not stripped.startswith("| Name")
            and not stripped.startswith("| VC Fonds")
        ):
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            if not cells or not any(cells):
                continue

            raw_name = cells[0]
            clean_name = re.sub(r"\*+", "", raw_name).strip()
            clean_name = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", clean_name).strip()
            clean_name = (
                clean_name.replace(r"https\://", "https://")
                .replace(r"http\://", "http://")
                .replace(r"\+", "+")
                .replace(r"\!", "!")
            )
            if not clean_name or len(clean_name) < 2 or clean_name.startswith("---"):
                continue

            norm_text = (
                " ".join(cells)
                .replace(r"https\://", "https://")
                .replace(r"http\://", "http://")
                .replace(r"\_", "_")
                .replace(r"\-", "-")
            )
            urls = url_re.findall(norm_text)
            cleaned_urls = []
            for u in urls:
                c = u.rstrip(".,;:)").split("?utm_source")[0].split("?etcc")[0]
                if c not in cleaned_urls:
                    cleaned_urls.append(c)

            deadline = cells[1] if len(cells) > 1 else ""
            fields = cells[2] if len(cells) > 2 else ""
            requirements = cells[3] if len(cells) > 3 else ""
            output_desc = cells[4] if len(cells) > 4 else ""

            matched_key = registry_key(clean_name)
            reg_meta = OFFICIAL_PROVIDERS_REGISTRY.get(matched_key, {})

            # A reviewed registry entry owns the canonical labels and URL. Rows
            # without one keep their seed text and only a cleaned public URL.
            primary_url = reg_meta.get("url") or (clean_seed_url(cleaned_urls[0]) if cleaned_urls else None)
            official_domains = reg_meta.get("official_domains") or (
                [urlsplit(primary_url).hostname] if primary_url else []
            )

            provider = reg_meta.get("provider") or (clean_name.split()[0] if clean_name else "Unknown")
            program = reg_meta.get("program") or clean_name
            slug = matched_key or re.sub(r"[^a-z0-9]+", "-", clean_name.lower()).strip("-")[:40]

            item = {
                "opportunity_id": slug,
                "seed_line": idx,
                "section": current_section,
                "raw_name": clean_name,
                "provider": provider,
                "program": program,
                "official_domains": official_domains,
                "url": primary_url,
                "extracted_urls": cleaned_urls,
                "deadline_hint": deadline[:200],
                "fields_hint": fields[:200],
                "requirements_hint": requirements[:300],
                "output_hint": output_desc[:300],
                "country": reg_meta.get("country", "DK" if "DK" in current_section else "DE"),
            }
            reason = None if matched_key else unresolved_reason(clean_name)
            if reason:
                item["url"] = None
                item["official_domains"] = []
                item["unresolved_reason"] = reason
            items.append(item)

    # One stable ID per reviewed provider: keep the first seed line as the
    # provenance row and record the later lines as additional seed references.
    deduped, seen = [], {}
    for item in items:
        first = seen.get(item["opportunity_id"])
        if first is None:
            item["seed_lines"] = [item["seed_line"]]
            seen[item["opportunity_id"]] = item
            deduped.append(item)
            continue
        first["seed_lines"].append(item["seed_line"])
        for url in item["extracted_urls"]:
            if url not in first["extracted_urls"]:
                first["extracted_urls"].append(url)
    return deduped


def reviewed_sources(catalog):
    """Emit the URL register: one entry per reviewed provider with a live URL.

    Ordering is load-bearing, not cosmetic. The funding profile collects
    ``registry[:max_items]`` and qualification submits a depth of 3, so the
    first entries decide which pages a qualification run reviews. Sources
    already present in the committed register keep their existing position;
    newly reviewed providers are appended in alphabetical order. Sorting the
    whole register alphabetically would put never-reviewed providers first and
    silently change what qualification collects.
    """
    sources = {}
    for item in catalog:
        if not item.get("url"):
            continue
        sources[item["opportunity_id"]] = {
            "opportunity_id": item["opportunity_id"],
            "provider": item["provider"],
            "program": item["program"],
            "official_domains": item["official_domains"],
            "url": item["url"],
        }

    previous = []
    if SOURCES_PATH.exists():
        try:
            previous = [
                s["opportunity_id"]
                for s in json.loads(SOURCES_PATH.read_text(encoding="utf-8")).get("sources", [])
            ]
        except (ValueError, KeyError):
            previous = []

    ordered = [key for key in previous if key in sources]
    ordered += sorted(key for key in sources if key not in set(ordered))
    return [sources[key] for key in ordered]


def validate(sources):
    """Reject a register the collector would refuse or misattribute."""
    problems = []
    if len(sources) > 40:
        problems.append(f"{len(sources)} sources exceeds the collector limit of 40")
    ids = [s["opportunity_id"] for s in sources]
    if len(set(ids)) != len(ids):
        problems.append("duplicate opportunity_id")
    for source in sources:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,95}", source["opportunity_id"]):
            problems.append(f"{source['opportunity_id']}: invalid stable ID")
        if not source["provider"].strip() or not source["program"].strip():
            problems.append(f"{source['opportunity_id']}: empty provider or program label")
        try:
            safe_url(source["url"])
        except ValueError as exc:
            problems.append(f"{source['opportunity_id']}: {exc}")
        for domain in source["official_domains"]:
            if not re.fullmatch(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+", domain):
                problems.append(f"{source['opportunity_id']}: unreviewed domain {domain!r}")
        host = urlsplit(source["url"]).hostname or ""
        if not any(host == d or host.endswith("." + d) for d in source["official_domains"]):
            problems.append(f"{source['opportunity_id']}: {host} is outside its official domains")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate the committed catalog and register without writing")
    args = parser.parse_args()

    catalog = build_catalog()
    sources = reviewed_sources(catalog)
    problems = validate(sources)
    if problems:
        raise SystemExit("Invalid funding register:\n- " + "\n- ".join(problems))

    catalog_text = json.dumps({"schema_version": "1.0", "items": catalog}, indent=2, ensure_ascii=False)
    sources_text = json.dumps({"schema_version": "1.0", "sources": sources}, indent=2, ensure_ascii=False) + "\n"

    if args.check:
        stale = [
            name
            for name, path, expected in (
                ("data/funding/seed_funding_catalog.json", OUTPUT_CATALOG, catalog_text),
                ("config/funding-sources.json", SOURCES_PATH, sources_text),
            )
            if not path.exists() or path.read_text(encoding="utf-8") != expected
        ]
        if stale:
            raise SystemExit("Generated funding files are stale; rerun without --check: " + ", ".join(stale))
        print(f"Funding catalog and register are current: {len(catalog)} catalog rows, {len(sources)} reviewed sources")
        return

    OUTPUT_CATALOG.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_CATALOG.write_text(catalog_text, encoding="utf-8")
    SOURCES_PATH.write_text(sources_text, encoding="utf-8")
    unresolved = sum(1 for item in catalog if item.get("url") is None)
    print(f"Wrote {len(catalog)} catalog rows ({unresolved} without a reviewed URL) to {OUTPUT_CATALOG}")
    print(f"Wrote {len(sources)} reviewed sources to {SOURCES_PATH}")


if __name__ == "__main__":
    main()
