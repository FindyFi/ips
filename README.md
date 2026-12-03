# International Patient Summary as a digital credential

This repository publishes SD-JWT VC Type Metadata for issuing an [International Patient Summary](https://hl7.org/fhir/uv/ips/) (HL7 FHIR IPS, ISO 27269) as an [IETF SD-JWT VC](https://datatracker.ietf.org/doc/draft-ietf-oauth-sd-jwt-vc/) (`dc+sd-jwt`) to EUDI and other OpenID4VC wallets:

```text
https://ips.digicredential.eu/credentials/1.0.0/PatientSummary.json
```

Wallets fetch the type metadata from that URL. It gives the credential's name and description, colours, a logo, claim labels and an [SVG card template](#card-template). They are in English only, and the claim labels are the IPS section titles, so that a clinician in any country can read them on the holder's screen. The file is [`credentials/1.0.0/PatientSummary.json`](credentials/1.0.0/PatientSummary.json).

## Claims

| Claim | Content | Selectively disclosable |
| --- | --- | --- |
| `fullData` | The whole IPS document (FHIR `Bundle`) as a JSON string, so it arrives byte for byte as issued, mandatory | always |
| `11450-4`, `48765-2`, `10160-0`, … | One claim per IPS section, named by the section's LOINC code: the section's title, code, narrative and the resources of its entries. Problems, allergies and medication are mandatory. | always, each section as a whole |
| `subject` | The FHIR `Patient` resource as a JSON string, mandatory | always |
| `name`, `given_name`, `family_name`, `birthdate` | The patient's name and date of birth, as in OpenID Connect and the EU PID | always |
| `date` | When the summary was composed, mandatory | allowed |
| `title`, `author`, `identifier`, `event`, `text` | Elements of the IPS `Composition` | allowed (`text`: always) |

A holder can share the whole summary (`fullData`) or any combination of sections. A verifier that wants everything asks for the claim path `["fullData"]`.

## Card template

Wallets that support SVG templates show the summary as a card drawn from [`templates/svg/PatientSummary_1.0.0.svg`](templates/svg/PatientSummary_1.0.0.svg). The card shows no health data, so it can be shown on screen without revealing any. It has no fixed text, so one file serves every language. The wallet fills in these claims:

| Placeholder | Claim |
| --- | --- |
| <code>&#123;&#123;title&#125;&#125;</code> | `title` |
| <code>&#123;&#123;given_name&#125;&#125;</code> <code>&#123;&#123;family_name&#125;&#125;</code> | `given_name`, `family_name` |
| <code>&#123;&#123;birthdate&#125;&#125;</code> | `birthdate` |
| <code>&#123;&#123;date&#125;&#125;</code> | `date` (only the date part is shown) |

Long titles and names wrap onto two lines in wallets that render HTML inside SVG (`foreignObject`). Other wallets show each on one line, cut off at the edge of the card. The IPS logo is embedded in the template, because SD-JWT VC allows placeholders only in text, and wallets may not load external images.

## Example credential

All of the example files are in [`examples/`](examples/). The patient is fictional.

1. [`examples/fhir/ips-bundle.json`](examples/fhir/ips-bundle.json) is an IPS document from Example Hospital: problems (hypertension), allergies (penicillin, anaphylaxis), medication (amlodipine) and immunizations (influenza).
2. [`patient-summary-claims.json`](examples/sd-jwt-vc/patient-summary-claims.json) is the credential's claims before signing, built from the IPS document as the [rulebook](#attestation-rulebook) specifies: one claim per section, `subject` and `fullData` as JSON strings, and the patient's name and date of birth.
3. [`patient-summary.sd-jwt`](examples/sd-jwt-vc/patient-summary.sd-jwt) is the issued credential. Its JWT header ([`patient-summary-header.json`](examples/sd-jwt-vc/patient-summary-header.json)) names the issuer's key, and its payload ([`patient-summary-payload.json`](examples/sd-jwt-vc/patient-summary-payload.json)) keeps `iss`, `iat`, `exp`, `vct`, `vct#integrity` and `status` visible. Every other claim is a disclosure ([`patient-summary-disclosures.json`](examples/sd-jwt-vc/patient-summary-disclosures.json)), so the holder can share any section, any combination of sections, or `fullData`. You can paste it into [sdjwt.info](https://www.sdjwt.info/) to decode it.

The credential isn't bound to a holder key (no `cnf`), so that a parent, a guardian or a companion can present it on the patient's behalf.

Wallets and verifiers find the issuer's signing key at `https://ips.hospital.example.com/.well-known/jwt-vc-issuer` ([`jwt-vc-issuer.json`](examples/jwt-vc-issuer.json)). The rulebook requires issuers to be in an [OpenID Federation](https://openid.net/specs/openid-federation-1_0.html), which publishes the same key. The issuer advertises the credential in its OpenID4VCI metadata ([`openid-credential-issuer.json`](examples/openid-credential-issuer.json)) with a `dc+sd-jwt` configuration that names the `vct` and pins it with `vct#integrity`. The configuration has no `cryptographic_binding_methods_supported`, because the credential isn't key-bound.

## Requesting a patient summary

Verifiers ask for the credential over [OpenID4VP](https://openid.net/specs/openid-4-verifiable-presentations-1_0.html) with a [DCQL](https://openid.net/specs/openid-4-verifiable-presentations-1_0.html#name-digital-credentials-query-l) query. To get the whole IPS document, ask for `fullData` only ([`dcql-query.json`](examples/dcql-query.json)):

```json
{
  "credentials": [
    {
      "id": "ips",
      "format": "dc+sd-jwt",
      "meta": {
        "vct_values": ["https://ips.digicredential.eu/credentials/1.0.0/PatientSummary.json"]
      },
      "claims": [{ "path": ["fullData"] }]
    }
  ]
}
```

To get only what you need, ask for the sections by their LOINC codes. [`dcql-query-sections.json`](examples/dcql-query-sections.json) asks for the patient's name and date of birth, the date of the summary, allergies (`48765-2`) and medication (`10160-0`).

## Regenerating the examples

`scripts/generate_examples.py` builds the claims from `examples/fhir/ips-bundle.json`, signs them with a new ES256 key and rewrites the other example files. It needs `pip install cryptography`.

```sh
python3 scripts/generate_examples.py
```

## Attestation rulebook

A draft [Attestation Rulebook](rulebooks/patient-summary/0.1/rulebook-patient-summary.md) specifies the Patient Summary as an attestation type for EUDI Wallets: the claims and their disclosure rules, holder binding, the GDPR Article 9 legal basis when issuing and verifying, trust through OpenID Federation, validity, revocation and renewal. [`schema-meta.json`](rulebooks/patient-summary/0.1/schema-meta.json) is the matching record for a catalogue of attestations.

## Versions

A released version doesn't change. Changes are published as a new version under a new URL, and CI checks that each released version (git tag `1.0.0`, …, named after its directory under `credentials/`) is unchanged. CI also checks that every `#integrity` hash in the JSON files matches the file it protects (`python3 scripts/check_integrity.py`).

| Version | `vct` | Changes |
| --- | --- | --- |
| 1.0.0 | [`https://ips.digicredential.eu/credentials/1.0.0/PatientSummary.json`](credentials/1.0.0/PatientSummary.json) | First version as SD-JWT VC Type Metadata. |
