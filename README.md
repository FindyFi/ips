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

## Attestation rulebook

A draft [Attestation Rulebook](rulebooks/patient-summary/0.1/rulebook-patient-summary.md) specifies the Patient Summary as an attestation type for EUDI Wallets: the claims and their disclosure rules, holder binding, the GDPR Article 9 legal basis when issuing and verifying, trust through OpenID Federation, validity, revocation and renewal. [`schema-meta.json`](rulebooks/patient-summary/0.1/schema-meta.json) is the matching record for a catalogue of attestations.

## Versions

A released version doesn't change. Changes are published as a new version under a new URL, and CI checks that each released version (git tag `1.0.0`, …, named after its directory under `credentials/`) is unchanged. CI also checks that every `#integrity` hash in the JSON files matches the file it protects (`python3 scripts/check_integrity.py`).

| Version | `vct` | Changes |
| --- | --- | --- |
| 1.0.0 | [`https://ips.digicredential.eu/credentials/1.0.0/PatientSummary.json`](credentials/1.0.0/PatientSummary.json) | First version as SD-JWT VC Type Metadata. |
