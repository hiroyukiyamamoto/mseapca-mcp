"""Append new DiffProf IDs from the official integMET public JSON exports."""

import argparse
from collections import Counter
from datetime import date
import gzip
import hashlib
from html import unescape
import json
import math
from pathlib import Path
import re
from urllib.parse import quote


SOURCE = "integMET"
BASE_URL = "https://integmet.org"
EXPORTS = {"profiles": "diffprof", "studies": "studies", "metabolites": "metabolites"}
RESTRICTED = re.compile(r"kegg|\b[CDGR][0-9]{5}\b|\b(?:hsa|map|ko)[0-9]{5}\b", re.I)
INCHIKEY = re.compile(r"[A-Z]{14}-[A-Z]{10}-[A-Z]")
TAGS = re.compile(r"</?(?:i|em|b|strong|sub|sup|small|span)(?:\s[^<>]*)?>", re.I)


def clean(value):
    if not isinstance(value, str):
        return ""
    value = " ".join(TAGS.sub("", unescape(value)).split())
    return "" if RESTRICTED.search(value) else value


def unique_index(records, field):
    indexed = {record[field]: record for record in records}
    if not indexed or len(indexed) != len(records) or not all(indexed):
        raise ValueError(f"Expected unique, nonempty values for {field}")
    return indexed


def member(hit, metabolites):
    key = clean(hit["metabolite_id"])
    inchikey = key if INCHIKEY.fullmatch(key) else ""
    compound = metabolites.get(inchikey, {})
    chebi_id = clean(hit["chebi_id"]) or clean(compound.get("chebi_id"))
    chebi_id = f"CHEBI:{chebi_id}" if re.fullmatch(r"[0-9]+", chebi_id) else ""
    name = next((label for field in ("synonym_name", "inn_name", "iupac_name")
                 for entry in (hit, compound) if (label := clean(entry.get(field)))), "")
    identifier = chebi_id or inchikey or name
    if not identifier:
        return None
    result = {"id": identifier, "name": name or identifier}
    if chebi_id:
        result["chebi_id"] = chebi_id
    if inchikey:
        result["inchikey"] = inchikey
    ratio = hit["ratio"]
    if hit["direction"] in ("up", "down") and type(ratio) in (int, float) and math.isfinite(ratio):
        result["formula"] = f"Direction:{hit['direction']}, Ratio:{ratio}"
    return result


def profile_record(profile, study, members):
    profile_id = profile["id"]
    study_id = profile["studyId"]
    title = clean(profile["display_title"]) or clean(profile["title"]) or profile_id
    groups = [label for group in profile["comparisonGroups"] if (label := clean(group))]
    comparison = f" ({' vs '.join(groups)})" if len(groups) == 2 else ""
    study_title = clean(study.get("study_title_original"))
    organism = ", ".join(filter(None, map(clean, study.get("ncbi_taxonomy_pubtator_kw") or [])))
    source_url = clean(study.get("source_id"))
    links = [f"{BASE_URL}/diffprof/{quote(profile_id, safe='')}",
             f"{BASE_URL}/study/{quote(study_id, safe='')}"]
    if source_url.startswith(("https://", "http://")) and " " not in source_url:
        links.append(source_url)
    study_label = f"{study_id} - {study_title}" if study_title else study_id
    description = (f"integMET Differential Profile: {title}{comparison}. Study: {study_label}. "
                   f"Catalog members: {len(members)} of {profile['significantFeatures']} reported "
                   f"significant features (from public top hits). {' '.join(links)}")
    return {"id": profile_id, "name": f"[{study_id}] {title}", "source_db": SOURCE,
            "organism": organism or "Not specified", "category": "Differential Profile (Study Comparison)",
            "description": description, "updated_at": date.fromisoformat(profile["dateCreated"][:10]).isoformat(),
            "metabolites": members}


def build(exports, destinations, version):
    packed = {key: path.read_bytes() for key, path in exports.items()}
    profiles = unique_index(json.loads(packed["profiles"]), "id")
    studies = unique_index(json.loads(packed["studies"]), "integmet_study")
    compounds = {m["inchikey"]: m for m in json.loads(packed["metabolites"]) if m["inchikey"]}
    incoming = {}
    for profile_id, profile in sorted(profiles.items()):
        if not clean(profile_id) or not clean(profile["studyId"]):
            raise ValueError("Invalid DiffProf or study ID")
        members = [m for hit in profile["topHits"] if (m := member(hit, compounds))]
        if members:
            incoming[profile_id] = profile_record(profile, studies.get(profile["studyId"], {}), members)

    updates = []
    for destination in destinations:
        catalog = destination / "catalog.json.gz"
        manifest_path = destination / "manifest.json"
        original = catalog.read_bytes()
        manifest = json.loads(manifest_path.read_bytes())
        if hashlib.sha256(original).hexdigest() != manifest["catalog_sha256"]:
            raise ValueError(f"Catalog integrity mismatch: {catalog}")
        existing = unique_index(json.loads(gzip.decompress(original)), "id")
        overlaps = existing.keys() & profiles.keys()
        if any(existing[key]["source_db"] != SOURCE for key in overlaps):
            raise ValueError(f"DiffProf ID collides with another source: {catalog}")
        added = {key: record for key, record in incoming.items() if key not in existing}
        if not added:
            continue
        records = list(existing.values()) + list(added.values())
        payload = gzip.compress(json.dumps(records, ensure_ascii=False, separators=(",", ":")).encode(), mtime=0)
        manifest.update(
            retained_records=len(records),
            source_counts=dict(sorted(Counter(p["source_db"] for p in records).items())),
            catalog_sha256=hashlib.sha256(payload).hexdigest(),
            integmet_diffprof={
                "release": version,
                "inputs": {key: {"url": f"{BASE_URL}/api/{EXPORTS[key]}",
                                 "sha256": hashlib.sha256(content).hexdigest()} for key, content in packed.items()},
                "profiles_reported": len(profiles),
                "profiles_already_present": len(overlaps),
                "profiles_added": len(added),
                "profiles_skipped_no_usable_public_hits": len(profiles.keys() - existing.keys() - incoming.keys()),
                "profiles_added_with_partial_membership": sum(
                    len(p["metabolites"]) < profiles[key]["significantFeatures"] for key, p in added.items()),
                "membership": "Public topHits only; direction and ratio where reported. Missing names use the reported chemical identifier.",
            },
        )
        updates.append((catalog, payload, manifest_path, manifest))

    for catalog, payload, manifest_path, manifest in updates:
        for path, content in ((catalog, payload), (manifest_path, (json.dumps(manifest, indent=2) + "\n").encode())):
            temporary = path.with_suffix(".tmp")
            temporary.write_bytes(content)
            temporary.replace(path)
        print(json.dumps({"catalog": str(catalog), **manifest["integmet_diffprof"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for export in EXPORTS:
        parser.add_argument(f"--{export}", type=Path, required=True)
    parser.add_argument("--release", required=True)
    parser.add_argument("destinations", type=Path, nargs="+")
    args = parser.parse_args()
    build({key: getattr(args, key) for key in EXPORTS}, args.destinations, args.release)
