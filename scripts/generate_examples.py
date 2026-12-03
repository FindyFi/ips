#!/usr/bin/env python3
"""Generate the example Patient Summary credential in examples/sd-jwt-vc/.

Reads the IPS document examples/fhir/ips-bundle.json, builds the claims of
the Patient Summary type from it as the Attestation Rulebook (chapter 2)
specifies, makes the claims selectively disclosable, signs the result with
a fresh ES256 issuer key and writes:

    patient-summary-claims.json       the claims before signing
    patient-summary.sd-jwt            the issued SD-JWT (JWT~disclosure~...~)
    patient-summary-header.json       decoded JWT header
    patient-summary-payload.json      decoded JWT payload (with _sd digests)
    patient-summary-disclosures.json  decoded disclosures
    ../jwt-vc-issuer.json             issuer metadata with the public key

It also updates vct#integrity in ../openid-credential-issuer.json.

The example isn't bound to a holder key (no cnf): the type's bindingType is
"none". Every claim that may be selectively disclosable is.

Run:  python3 scripts/generate_examples.py
Requires: pip install cryptography
"""

import base64
import copy
import hashlib
import json
import secrets
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "examples" / "sd-jwt-vc"
BUNDLE = ROOT / "examples" / "fhir" / "ips-bundle.json"
VCT = "https://ips.digicredential.eu/credentials/1.0.0/PatientSummary.json"
VCT_FILE = ROOT / "credentials" / "1.0.0" / "PatientSummary.json"
ISSUER = "https://ips.hospital.example.com"
KID = "ips-signing-key-1"
IAT = 1795075200  # 2026-11-19T08:00:00Z
EXP = 1952841600  # 2031-11-19T08:00:00Z, five years later
STATUS = {"status_list": {"idx": 731, "uri": f"{ISSUER}/status/1"}}
# Claims that stay visible: needed to validate or process the credential.
ALWAYS_VISIBLE = {"iss", "iat", "nbf", "exp", "vct", "vct#integrity", "cnf", "status"}
COMPOSITION_CLAIMS = ["title", "date", "author", "identifier", "event", "text"]


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def b64url_json(obj) -> str:
    return b64url(json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode())


def compact(obj) -> str:
    """The issuer's serialisation of fullData and subject."""
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False)


def sri(path: Path) -> str:
    return "sha256-" + base64.b64encode(hashlib.sha256(path.read_bytes()).digest()).decode()


def public_jwk(key: ec.EllipticCurvePrivateKey, **extra) -> dict:
    nums = key.public_key().public_numbers()
    return {
        "kty": "EC",
        "crv": "P-256",
        "x": b64url(nums.x.to_bytes(32, "big")),
        "y": b64url(nums.y.to_bytes(32, "big")),
        **extra,
    }


def sign_es256(key: ec.EllipticCurvePrivateKey, data: bytes) -> bytes:
    r, s = decode_dss_signature(key.sign(data, ec.ECDSA(hashes.SHA256())))
    return r.to_bytes(32, "big") + s.to_bytes(32, "big")


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {path.relative_to(ROOT)}")


def references(node):
    """Yield every Reference.reference in a resource."""
    if isinstance(node, dict):
        if isinstance(node.get("reference"), str):
            yield node["reference"]
        for value in node.values():
            yield from references(value)
    elif isinstance(node, list):
        for value in node:
            yield from references(value)


def build_claims(bundle: dict) -> dict:
    """The claims of the Patient Summary type, from an IPS document."""
    by_url = {e["fullUrl"]: e["resource"] for e in bundle["entry"]}
    composition = bundle["entry"][0]["resource"]
    assert composition["resourceType"] == "Composition"
    patient_url = composition["subject"]["reference"]
    patient = by_url[patient_url]
    author_urls = [a["reference"] for a in composition.get("author", [])]
    left_out = {patient_url, *author_urls}

    claims = {"vct": VCT, "vct#integrity": sri(VCT_FILE), "exp": EXP, "status": STATUS}

    # The patient's name and date of birth, from the official name.
    name = next((n for n in patient.get("name", []) if n.get("use") == "official"),
                patient.get("name", [{}])[0])
    if name.get("given") and name.get("family"):
        given, family = " ".join(name["given"]), name["family"]
        claims.update({"name": f"{given} {family}", "given_name": given, "family_name": family})
    if patient.get("birthDate"):
        claims["birthdate"] = patient["birthDate"]
    claims["subject"] = compact(patient)

    # Composition elements. author is resolved; identifier falls back to the Bundle's.
    for claim in COMPOSITION_CLAIMS:
        if claim == "author":
            if author_urls:
                claims["author"] = [by_url[u] for u in author_urls]
        elif claim == "identifier":
            if composition.get("identifier") or bundle.get("identifier"):
                claims["identifier"] = composition.get("identifier") or bundle["identifier"]
        elif claim in composition:
            claims[claim] = composition[claim]

    # One claim per section: the referenced resources and what they refer to,
    # except the patient and the authors.
    for section in composition.get("section", []):
        code = next(c["code"] for c in section["code"]["coding"] if c["system"] == "http://loinc.org")
        claim = {k: section[k] for k in ("title", "code", "text", "emptyReason") if k in section}
        queue = [e["reference"] for e in section.get("entry", [])]
        included = []
        while queue:
            url = queue.pop(0)
            if url in left_out or url in included or url not in by_url:
                continue
            included.append(url)
            queue.extend(references(by_url[url]))
        if section.get("entry"):
            claim["entry"] = [copy.deepcopy(by_url[u]) for u in included]
        claims[code] = claim

    claims["fullData"] = compact(bundle)
    return claims


def issue(claims: dict, issuer_key: ec.EllipticCurvePrivateKey) -> None:
    payload = {"iss": ISSUER, "iat": IAT}
    payload.update({k: v for k, v in claims.items() if k in ALWAYS_VISIBLE})

    disclosures, decoded = [], []
    for claim, value in claims.items():
        if claim in ALWAYS_VISIBLE:
            continue
        disclosure = [b64url(secrets.token_bytes(16)), claim, value]
        encoded = b64url_json(disclosure)
        disclosures.append(encoded)
        decoded.append({
            "digest": b64url(hashlib.sha256(encoded.encode("ascii")).digest()),
            "disclosure": encoded,
            "contents": disclosure,
        })
    payload["_sd"] = sorted(d["digest"] for d in decoded)
    payload["_sd_alg"] = "sha-256"

    header = {"alg": "ES256", "typ": "dc+sd-jwt", "kid": KID}
    signing_input = f"{b64url_json(header)}.{b64url_json(payload)}"
    jwt = f"{signing_input}.{b64url(sign_es256(issuer_key, signing_input.encode()))}"
    # No Key Binding JWT: SD-JWT ends with "~" after the last disclosure.
    sd_jwt = jwt + "".join(f"~{d}" for d in disclosures) + "~"

    (OUT / "patient-summary.sd-jwt").write_text(sd_jwt + "\n")
    print(f"wrote {(OUT / 'patient-summary.sd-jwt').relative_to(ROOT)}")
    write_json(OUT / "patient-summary-header.json", header)
    write_json(OUT / "patient-summary-payload.json", payload)
    write_json(OUT / "patient-summary-disclosures.json", decoded)


def main():
    claims = build_claims(json.loads(BUNDLE.read_text()))
    write_json(OUT / "patient-summary-claims.json", claims)
    issuer_key = ec.generate_private_key(ec.SECP256R1())
    issue(claims, issuer_key)
    write_json(ROOT / "examples" / "jwt-vc-issuer.json", {
        "issuer": ISSUER,
        "jwks": {"keys": [public_jwk(issuer_key, kid=KID, use="sig", alg="ES256")]},
    })
    metadata_path = ROOT / "examples" / "openid-credential-issuer.json"
    if metadata_path.exists():
        metadata = json.loads(metadata_path.read_text())
        for config in metadata["credential_configurations_supported"].values():
            if config.get("vct") == VCT:
                config["vct#integrity"] = claims["vct#integrity"]
        write_json(metadata_path, metadata)


if __name__ == "__main__":
    main()
