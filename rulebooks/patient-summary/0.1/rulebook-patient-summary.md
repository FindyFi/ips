# Attestation Rulebook for attestations of type Patient Summary

| Version | Date | Status | Changes |
| --- | --- | --- | --- |
| 0.1 | 2026-12-02 | Draft, not accepted | First draft. |

**Schema Provider:** Findynet Cooperative

**Contact and feedback:** [github.com/FindyFi/ips/issues](https://github.com/FindyFi/ips/issues)

**Machine-readable schema:** [`schema-meta.json`](schema-meta.json) (the `SchemaMeta` record of [EC TS11], section 4.3)

## 1 Introduction

### 1.1 Document scope and purpose

This Rulebook specifies the attestation type *Patient Summary*: an International Patient Summary ([HL7 FHIR IPS], [ISO 27269]) issued to a EUDI Wallet or another OpenID4VC wallet as an IETF SD-JWT VC. It carries the patient's essential health information, such as problems, allergies, medication and immunisations, for unplanned care, care abroad and other situations where the patient's records aren't at hand.

An attestation of this type is issued either as a non-qualified electronic attestation of attributes (EAA) by a healthcare provider, or as an electronic attestation of attributes issued by or on behalf of a public sector body responsible for an authentic source (PuB-EAA) ([section 5.2](#52-issuing)).

The [SD-JWT VC Type Metadata][VCT] published at the `vct` URL in [section 3.2](#32-sd-jwt-vc-based-encoding) carries the display information (the credential's name and description, colours, logo, claim labels and a card template). The display information is in English only, and the labels of the section claims are the section titles of [HL7 FHIR IPS]. The summary may be read by a clinician in another country from the holder's screen, and the IPS defines its terms in English, so a clinician's understanding of the labels takes precedence over a translation into the holder's language. The card shows the summary's title, the patient's name and date of birth and the date of the summary, but no health data, so that the card can be shown on screen without revealing any. This Rulebook adds the rules the type metadata can't express: which claims are mandatory and which must be selectively disclosable, holder binding, the legal basis for processing, trust, validity and revocation.

### 1.2 Document structure

Chapter 2 defines the attributes and metadata independently of an encoding. Chapter 3 specifies the SD-JWT VC encoding, the only one this version defines. Chapter 4 covers usage, chapter 5 the legal basis and the roles of the parties, chapter 6 trust anchors and chapter 7 validity, revocation and renewal. Chapter 8 explains why rendering an attestation of this type doesn't make a wallet a medical device, and chapter 9 lists the standards and regulations the type follows. Annex A lists the open issues of this draft.

### 1.3 Key words

This document uses the capitalised key words 'SHALL', 'SHOULD' and 'MAY' as specified in RFC 2119, i.e., to indicate requirements, recommendations and options specified in this document. In addition, 'must' (non-capitalised) is used to indicate an external constraint, i.e., a requirement that is not mandated by this document, but, for instance, by an external document. The word 'can' indicates a capability, whereas other words, such as 'will', and 'is' or 'are' are intended as statements of fact.

### 1.4 Terminology

This document uses the terminology of the [ARF], of [HL7 FHIR IPS] and of the [GDPR]. In addition:

- **IPS document:** a FHIR `Bundle` of type `document` that conforms to the [IPS Bundle profile](https://hl7.org/fhir/uv/ips/StructureDefinition-Bundle-uv-ips.html), whose canonical URL `http://hl7.org/fhir/uv/ips/StructureDefinition/Bundle-uv-ips` an IPS document gives in `Bundle.meta.profile`. Its first entry is the IPS `Composition`.
- **IPS section:** a `Composition.section` of the IPS document, identified by its LOINC code, such as `48765-2` for allergies and intolerances.
- **Section claim:** an attribute of this type that carries one IPS section ([section 2.1](#21-introduction)).
- **Healthcare provider:** a natural or legal person or entity legally providing healthcare, as in Article 3(g) of Directive 2011/24/EU.
- **Representative:** a person who acts on behalf of the patient, such as a parent of a child or a guardian, under the law that applies to them.

## 2 Attestation attributes and metadata

### 2.1 Introduction

The attestation carries an IPS document twice:

- **Whole**, as the attribute `fullData`: the IPS document serialised as a JSON string. A Relying Party that asks for `fullData` gets the IPS document byte for byte as the issuer produced it, and can pass it unchanged to any IPS-capable software or check a signature in `Bundle.signature`. A JSON object would be re-serialised by every party that handles it, which can change the order of members, the escaping of characters and the formatting of numbers. For the same reason, `subject`, the patient's `Patient` resource, is also a JSON string.
- **Section by section**, as one section claim per IPS section. The name of a section claim is the LOINC code of the section. The holder can then disclose, for example, allergies and medication without problems or pregnancy history.

The other attributes are elements of the IPS `Composition` (`subject`, `date`, `author`, `title`, `identifier`, `event`, `text`), so that a Relying Party can see who the summary is about, when it was made and by whom without asking for the health data. The patient's name and date of birth are also carried as the OpenID Connect attributes `name`, `given_name`, `family_name` and `birthdate`, which the EU PID also uses, so that a Relying Party can compare them with a PID.

The data types are those of FHIR R4 as profiled by [HL7 FHIR IPS], in their JSON representation. *Resource* means a FHIR resource in JSON, including its `resourceType`.

A section claim is a JSON object with the following members, taken from the `Composition.section` of the IPS document:

| Member | Content |
| --- | --- |
| `title` | `section.title` |
| `code` | `section.code` (CodeableConcept), with the LOINC code that names the claim |
| `text` | `section.text` (Narrative), the human-readable content of the section |
| `entry` | The resources that `section.entry` refers to, and the resources they refer to in turn (such as `Medication` resources), as an array of Resource. The `Patient` and the authors are left out: they are in `subject` and `author`. |
| `emptyReason` | `section.emptyReason` (CodeableConcept), if the section has no entries |

References between resources keep the `fullUrl` values of the IPS document, so a Relying Party can resolve a reference to the patient against the parsed `subject` and other references within the section.

### 2.2 Mandatory attributes

| Data Identifier | Definition | Data type | Example value |
| --- | --- | --- | --- |
| `fullData` | The whole IPS document, serialised as JSON ([FHIR JSON]) in UTF-8. Parsed, it SHALL be a FHIR `Bundle` that conforms to the IPS Bundle profile. | string | `"{\"resourceType\":\"Bundle\",\"type\":\"document\",…}"` |
| `subject` | The patient the summary is about (`Composition.subject`, resolved), serialised as JSON ([FHIR JSON]) in UTF-8. Parsed, it SHALL be the FHIR `Patient` resource of `fullData`. | string | `"{\"resourceType\":\"Patient\",\"name\":[{\"family\":\"Example\",\"given\":[\"Alexandra\",\"Maria\"]}],\"birthDate\":\"1984-03-14\",…}"` |
| `date` | When the summary was composed (`Composition.date`). | FHIR dateTime | `2026-11-19T09:30:00+02:00` |
| `11450-4` | IPS Problems section. | section claim | `{"title": "Problems", "code": {…}, "text": {…}, "entry": [{"resourceType": "Condition", …}]}` |
| `48765-2` | IPS Allergies and Intolerances section. | section claim | `{"title": "Allergies and Intolerances", …}` |
| `10160-0` | IPS Medication Summary section. | section claim | `{"title": "Medication Summary", …}` |

The three sections are the ones [HL7 FHIR IPS] requires. If the issuer has no information for one of them, the section states that, as the IPS requires (for example with an `emptyReason` or an entry for "no known allergies").

### 2.3 Optional attributes

| Data Identifier | Definition | Data type | Example value |
| --- | --- | --- | --- |
| `name` | The patient's full name. | string | `Alexandra Maria Example` |
| `given_name` | All of the patient's first names. | string | `Alexandra Maria` |
| `family_name` | The patient's surname(s). | string | `Example` |
| `birthdate` | The patient's date of birth. | string (ISO 8601 date) | `1984-03-14` |
| `title` | Title of the summary (`Composition.title`). | string | `International Patient Summary` |
| `author` | Who authored the summary (`Composition.author`, resolved). | array of Resource (`Practitioner`, `PractitionerRole`, `Organization` or `Device`) | `[{"resourceType": "Organization", "name": "Example Hospital"}]` |
| `identifier` | Version-independent identifier of the summary (`Composition.identifier`, or `Bundle.identifier` if the Composition has none). | Identifier | `{"system": "urn:ietf:rfc:3986", "value": "urn:uuid:…"}` |
| `event` | The care being documented (`Composition.event`). | array of objects | `[{"code": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ActClass", "code": "PCPR"}]}], "period": {"end": "2026-11-19"}}]` |
| `text` | The narrative of the Composition (`Composition.text`). | Narrative | `{"status": "generated", "div": "<div xmlns=\"http://www.w3.org/1999/xhtml\">…</div>"}` |
| `11369-6` | IPS Immunizations section. | section claim | |
| `30954-2` | IPS Results section. | section claim | |
| `47519-4` | IPS History of Procedures section. | section claim | |
| `46264-8` | IPS Medical Devices section. | section claim | |
| `42348-3` | IPS Advance Directives section. | section claim | |
| `104605-1` | IPS Alerts section. | section claim | |
| `47420-5` | IPS Functional Status section. | section claim | |
| `11348-0` | IPS History of Past Problems section. | section claim | |
| `10162-6` | IPS History of Pregnancy section. | section claim | |
| `81338-6` | IPS Patient Story section. | section claim | |
| `18776-5` | IPS Plan of Care section. | section claim | |
| `29762-2` | IPS Social History section. | section claim | |
| `8716-3` | IPS Vital Signs section. | section claim | |

### 2.4 Conditional attributes

- For every section in `fullData`, the attestation SHALL contain the corresponding section claim, and it SHALL NOT contain section claims for sections that aren't in `fullData`. A section claim SHALL have the same content as the section and the resources in `fullData`, once `fullData` is parsed.
- `subject`, `date`, `author`, `title`, `identifier`, `event` and `text`, when present, SHALL have the same content as the corresponding elements of the parsed `fullData`.
- `name`, `given_name`, `family_name` and `birthdate`, when present, SHALL match the official name and the birth date of the parsed `subject`. The issuer SHOULD include them whenever `subject` has a name and a birth date ([chapter 4](#4-attestation-usage)).
- If a later version of [HL7 FHIR IPS] defines a section that this Rulebook doesn't list, the issuer MAY add it as a section claim named by its LOINC code, with the same structure and the same disclosure rules.

### 2.5 Mandatory metadata

| Data Identifier | Definition | Data type | Example value |
| --- | --- | --- | --- |
| `vct` | The attestation type, see [section 3.2](#32-sd-jwt-vc-based-encoding). | URI | `https://ips.digicredential.eu/credentials/1.0.0/PatientSummary.json` |
| `vct#integrity` | Integrity hash of the type metadata ([W3C SRI]). | string | `sha256-fcNBiR8vLcK66yOzmkeWssM0J95IhQb7D1bzcLO9IVE=` |
| `iss` | The issuer. It SHALL be the issuer's Entity Identifier in the federation of [chapter 6](#6-trust-anchors). | URI | `https://ips.hospital.example.com` |
| `iat` | When the attestation was issued. | number (seconds since the epoch) | `1795075200` |

### 2.6 Optional metadata

| Data Identifier | Definition | Data type | Example value |
| --- | --- | --- | --- |
| `cnf` | The public key the attestation is bound to, if the issuer binds it ([chapter 4](#4-attestation-usage)). | JWK | `{"jwk": {"kty": "EC", "crv": "P-256", …}}` |
| `fed` | The issuer's Entity Identifier in the federation of [chapter 6](#6-trust-anchors). If present, it SHALL equal `iss`. | URI | `https://ips.hospital.example.com` |
| `nbf` | Start of validity. | number | `1795075200` |
| `exp` | End of validity ([chapter 7](#7-validity-revocation-and-renewal)). | number | `1952841600` |
| `jti` | Identifier of the attestation. | string | `urn:uuid:9b2e4c1a-7d3f-4e6b-8a5c-1f0d2e3b4c5d` |
| `status` | Status information for revocation ([chapter 7](#7-validity-revocation-and-renewal)). Mandatory for PuB-EAA. | object | `{"status_list": {"idx": 731, "uri": "https://ips.hospital.example.com/status/1"}}` |
| `category` | Legal category of the attestation (ARB_12). Only in a PuB-EAA, where it is mandatory ([section 2.7](#27-conditional-metadata)) and its value SHALL be `urn:etsi:esi:eaa:eu:pub`. A non-qualified EAA SHALL NOT contain it ([ETSI TS 119 472-1], clause 5.2.2). | string | `urn:etsi:esi:eaa:eu:pub` |

### 2.7 Conditional metadata

An attestation issued as a PuB-EAA SHALL contain `status` ([chapter 7](#7-validity-revocation-and-renewal)) and `category` with the value `urn:etsi:esi:eaa:eu:pub` ([ETSI TS 119 472-1], requirement PuB-EAA-5.2.2.3-02). A non-qualified EAA SHALL NOT contain `category` (requirement EAA-5.2.2.1-01).

## 3 Attestation encoding

### 3.1 ISO/IEC 18013-5-compliant encoding

This version of the Rulebook doesn't define an ISO/IEC 18013-5 (mdoc) encoding.

### 3.2 SD-JWT VC-based encoding

An attestation of this type SHALL be an SD-JWT VC as specified in [SD-JWT VC], with the JWT header `typ` `dc+sd-jwt`.

This Rulebook doesn't require the SD-JWT VC profile of [HAIP] (ARB_01b), because HAIP is a profile for key-bound credentials and an attestation of this type isn't necessarily bound to a key of the Wallet Unit ([chapter 4](#4-attestation-usage)). Issuers SHOULD otherwise follow HAIP, for example in the signature algorithms they use.

The Verifiable Credential Type is:

```text
https://ips.digicredential.eu/credentials/1.0.0/PatientSummary.json
```

The URL is unique by construction (ARB_05), and the [Type Metadata][VCT] it resolves to doesn't change once version 1.0.0 is released: changes are published as a new version under a new URL. The type metadata's SHA-256 integrity value is `sha256-fcNBiR8vLcK66yOzmkeWssM0J95IhQb7D1bzcLO9IVE=`.

Each attribute of chapter 2 is encoded as a top-level claim of the same name. Object and array attributes keep their FHIR JSON structure.

#### Selective disclosure

Following ARB_30:

- `fullData`, every section claim, `subject`, `text`, `name`, `given_name`, `family_name` and `birthdate` SHALL be selectively disclosable, each as one disclosure. The holder can then disclose any single section, any combination of sections, or the whole summary, with or without their identity.
- `title`, `date`, `author`, `identifier`, `event` and `jti` MAY be selectively disclosable. Making them disclosable is RECOMMENDED: `author` can reveal which clinic treats the patient, and `identifier` and `jti` let Relying Parties link presentations.
- The members of a section claim and the entries in its `entry` array SHALL NOT be selectively disclosable on their own. A section is disclosed whole or not at all, so that a Relying Party can trust that a disclosed section is complete. For example, a medication list with one medicine left out could lead to a dangerous interaction. `fullData` and `subject` are strings and have no parts that could be disclosed.
- The metadata of sections 2.5 and 2.6, other than `jti`, SHALL NOT be selectively disclosable, as [SD-JWT VC] requires for `iss`, `nbf`, `exp`, `cnf`, `vct`, `vct#integrity` and `status`. The same applies to `iat`, `fed` and `category`.

The type metadata expresses these rules with `"sd": "always"` and `"sd": "allowed"`.

A holder who wants to share the whole summary discloses `fullData`, and a Relying Party asks for it with the single claim path `["fullData"]` ([section 4.3](#43-relying-parties)). The section claims and `fullData` duplicate each other, so a holder never needs to disclose both. The duplication is deliberate: it roughly doubles the size of the attestation, but a Relying Party that wants the whole summary receives the IPS document exactly as the issuer produced it, without rebuilding it from section claims.

#### Claims registered with IANA

| Data Identifier | Attribute identifier | Encoding format | Reference/Notes | Disclosable |
| --- | --- | --- | --- | --- |
| `name` | `name` | string | [OIDC], section 5.1 | MUST |
| `given_name` | `given_name` | string | [OIDC], section 5.1 | MUST |
| `family_name` | `family_name` | string | [OIDC], section 5.1 | MUST |
| `birthdate` | `birthdate` | string | [OIDC], section 5.1 | MUST |
| `iss` | `iss` | string | [RFC 7519], section 4.1.1 | MUST NOT |
| `iat` | `iat` | number | [RFC 7519], section 4.1.6 | MUST NOT |
| `nbf` | `nbf` | number | [RFC 7519], section 4.1.5 | MUST NOT |
| `exp` | `exp` | number | [RFC 7519], section 4.1.4 | MUST NOT |
| `jti` | `jti` | string | [RFC 7519], section 4.1.7 | MAY |
| `cnf` | `cnf` | object | [RFC 7800] | MUST NOT |
| `vct` | `vct` | string | [SD-JWT VC] | MUST NOT |
| `vct#integrity` | `vct#integrity` | string | [SD-JWT VC] | MUST NOT |
| `status` | `status` | object | [Token Status List] | MUST NOT |

#### Private names specific to this attestation type

Following ARB_06b, the following claim names are Private Names specific to this attestation type.

| Data Identifier | Attribute identifier | Encoding format | Notes | Disclosable |
| --- | --- | --- | --- | --- |
| `fullData` | `fullData` | string | IPS document (`Bundle`), serialised as JSON | MUST |
| `subject` | `subject` | string | `Composition.subject` (`Patient`), serialised as JSON | MUST |
| `text` | `text` | object | `Composition.text` | MUST |
| `title` | `title` | string | `Composition.title` | MAY |
| `date` | `date` | string | `Composition.date` | MAY |
| `author` | `author` | array of objects | `Composition.author` | MAY |
| `identifier` | `identifier` | object | `Composition.identifier` | MAY |
| `event` | `event` | array of objects | `Composition.event` | MAY |
| `11450-4`, `48765-2`, `10160-0`, `11369-6`, `30954-2`, `47519-4`, `46264-8`, `42348-3`, `104605-1`, `47420-5`, `11348-0`, `10162-6`, `81338-6`, `18776-5`, `29762-2`, `8716-3` | the LOINC code | object | IPS sections ([section 2.1](#21-introduction)) | MUST |
| `fed` | `fed` | string | The issuer's OpenID Federation Entity Identifier, as [DIIP] uses it | MUST NOT |
| `category` | `category` | string | [ETSI TS 119 472-1]; value `urn:etsi:esi:eaa:eu:pub`, only in a PuB-EAA | MUST NOT |

Issuers SHALL NOT add other claims that contain health data, because they would escape the rules of this Rulebook. Relying Parties SHALL ignore claims they don't understand.

#### Example

The repository's [example IPS document](../../../examples/fhir/ips-bundle.json) is converted to the [claims before signing](../../../examples/sd-jwt-vc/patient-summary-claims.json) by [`generate_examples.py`](../../../scripts/generate_examples.py), which follows the rules of chapter 2, and [`patient-summary.sd-jwt`](../../../examples/sd-jwt-vc/patient-summary.sd-jwt) is the issued SD-JWT VC. In the example, every claim except `iss`, `iat`, `exp`, `vct`, `vct#integrity` and `status` is selectively disclosable, and the attestation isn't bound to a holder key. The claims before signing, abridged, with the claims the issuer adds when signing:

```json
{
  "vct": "https://ips.digicredential.eu/credentials/1.0.0/PatientSummary.json",
  "vct#integrity": "sha256-fcNBiR8vLcK66yOzmkeWssM0J95IhQb7D1bzcLO9IVE=",
  "iss": "https://ips.hospital.example.com",
  "iat": 1795075200,
  "exp": 1952841600,
  "status": { "status_list": { "idx": 731, "uri": "https://ips.hospital.example.com/status/1" } },
  "name": "Alexandra Maria Example",
  "given_name": "Alexandra Maria",
  "family_name": "Example",
  "birthdate": "1984-03-14",
  "subject": "{\"resourceType\":\"Patient\",\"id\":\"pat-1\",\"name\":[{\"use\":\"official\",\"family\":\"Example\",\"given\":[\"Alexandra\",\"Maria\"]}],\"birthDate\":\"1984-03-14\"}",
  "title": "International Patient Summary",
  "date": "2026-11-19T09:30:00+02:00",
  "author": [{ "resourceType": "Organization", "name": "Example Hospital" }],
  "48765-2": {
    "title": "Allergies and Intolerances",
    "code": { "coding": [{ "system": "http://loinc.org", "code": "48765-2" }] },
    "text": { "status": "generated", "div": "<div xmlns=\"http://www.w3.org/1999/xhtml\">Penicillin: anaphylaxis</div>" },
    "entry": [
      {
        "resourceType": "AllergyIntolerance",
        "id": "allergy-1",
        "clinicalStatus": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical", "code": "active" }] },
        "code": { "coding": [{ "system": "http://snomed.info/sct", "code": "764146007", "display": "Penicillin" }] },
        "patient": { "reference": "urn:uuid:…" },
        "reaction": [{ "manifestation": [{ "coding": [{ "system": "http://snomed.info/sct", "code": "39579001", "display": "Anaphylaxis" }] }] }]
      }
    ]
  },
  "11450-4": { "title": "Problems", "…": "…" },
  "10160-0": { "title": "Medication Summary", "…": "…" },
  "fullData": "{\"resourceType\":\"Bundle\",\"type\":\"document\",\"entry\":[…]}"
}
```

### 3.3 W3C Verifiable Credentials Data Model-based encoding

This version of the Rulebook doesn't define a W3C VCDM encoding.

## 4 Attestation usage

### 4.1 Level of security

The catalogue record gives the level of security `iso_18045_moderate`. Accordingly:

- Before issuing, the issuer SHALL authenticate the person who receives the attestation with an electronic identification means of level of assurance substantial or high under the [European Digital Identity Regulation], for example with a PID or a notified national eID.
- If that person is a representative, the issuer SHALL check their right to represent the patient, for example against a population register or a register of guardianships, before issuing.
- The issuer SHALL protect its signing keys and the status list with controls appropriate to health data, and SHALL compose the IPS document from records it is entitled to access.

### 4.2 Holder binding

The catalogue record says `bindingType` `none`.

- An issuer MAY bind the attestation to a key of the Wallet Unit with a `cnf` claim, for example because a wallet refuses unbound credentials. If it does, the key SHALL be one whose possession the Wallet Unit proved during issuance ([OpenID4VCI] proof of possession).
- A Relying Party SHALL NOT reject an attestation of this type only because it has no `cnf`, or because it is presented without a Key Binding JWT.

The reasons are:

- **Acting on behalf of the patient.** A parent keeps the summaries of their children, a guardian or a relative keeps the summary of a person who can't manage a wallet, and a patient may hand their summary to a companion when travelling. The person who presents the attestation is then not the patient.
- **Emergencies.** When the patient is unconscious, the people with them, or the patient's own unlocked phone, may be the only route to the summary.
- **Portability.** The holder should be able to move the attestation from one wallet to another and keep a copy, for example on paper as a QR code. A device-bound attestation can't be moved, only issued again.

The patient is identified by the attributes instead. The attestation carries the patient's name and date of birth (`subject`, and `name`, `given_name`, `family_name` and `birthdate`). A Relying Party that needs to know that the summary belongs to the person in front of it SHALL request those claims and check them against the patient's identity in some other way, for example against a PID presented in the same transaction, an identity document, or the identification procedures of a hospital.

An attestation of this type is not cryptographically bound to another attestation, such as a PID. This Rulebook doesn't use the `cryptographically_bound_to` attribute (ARB_28).

### 4.3 Relying Parties

Any entity in the federation of [chapter 6](#6-trust-anchors) MAY request an attestation of this type. The holder MAY also present it to Relying Parties outside the federation, such as an insurance company, a travel clinic abroad or a sports club, and Wallet Units SHALL NOT prevent that. A Wallet Unit SHOULD tell the user, before the presentation, whether the Relying Party is in the federation and, for a EUDI Wallet, which attributes its registration certificate covers.

A Relying Party SHALL request only the claims it needs for its purpose, for example `48765-2` and `10160-0` for an anaesthesia, or `11369-6` for a travel vaccination. It SHALL have its own legal basis for processing them ([section 5.3](#53-verifying)).

A Relying Party that asks for the whole summary asks for `fullData`. Two DCQL queries as examples:

```json
{
  "credentials": [{
    "id": "ips",
    "format": "dc+sd-jwt",
    "meta": { "vct_values": ["https://ips.digicredential.eu/credentials/1.0.0/PatientSummary.json"] },
    "claims": [ { "path": ["fullData"] } ]
  }]
}
```

```json
{
  "credentials": [{
    "id": "ips",
    "format": "dc+sd-jwt",
    "meta": { "vct_values": ["https://ips.digicredential.eu/credentials/1.0.0/PatientSummary.json"] },
    "claims": [
      { "path": ["given_name"] }, { "path": ["family_name"] }, { "path": ["birthdate"] },
      { "path": ["date"] }, { "path": ["48765-2"] }, { "path": ["10160-0"] }
    ]
  }]
}
```

### 4.4 What a Relying Party can conclude

An attestation of this type is a snapshot of what the issuer's records held on the date in `date`. It is a summary, not a complete medical record. A Relying Party:

- SHALL take `date` into account. Medication, problems and allergies can change after the summary was composed.
- SHALL NOT conclude that the patient has no condition, allergy or medication of a kind because a section claim is absent. A section may be absent because the holder didn't disclose it, because the issuer had no data, or because the patient's records are kept by another healthcare provider. Only a section that explicitly says so (for example "no known allergies") means that nothing was known, and only to the author.
- SHOULD, when making clinical decisions, confirm critical information with the patient or from another source when possible.

A summary that the holder only shows on the screen of their device, without presenting it over [OpenID4VP], gives the viewer no proof of its authenticity or integrity: anyone can show a screen that looks like a Patient Summary. In an emergency, acting on such a summary can still be better than having no information, but its content is then the holder's statement, not the issuer's attestation.

## 5 Legal basis and roles

Health data is a special category of personal data under Article 9 of the [GDPR]. Each party that processes an attestation of this type needs both a lawful basis under Article 6 and a condition under Article 9(2). This chapter names the ones that this Rulebook relies on. **It is a draft for legal review, not legal advice; national law can add conditions or restrictions (Article 9(4)).**

### 5.1 Summary

| Phase | Controller | Article 6 basis | Article 9(2) condition |
| --- | --- | --- | --- |
| Issuing, by a healthcare provider | The healthcare provider | 6(1)(c): giving the patient access to their data (GDPR Article 15, EHDS Article 3) | 9(2)(h): health care, under Union or Member State law, with professional secrecy (9(3)) |
| Issuing on behalf of a healthcare provider | The healthcare provider (or the public sector body responsible for the authentic source); the issuing entity is its processor (Article 28), unless the law designates it as a controller | as above | as above |
| Keeping and presenting in a wallet | The patient, for their own purposes (Article 2(2)(c)). The wallet provider doesn't process the content. | – | – |
| Verifying, by a healthcare provider | The Relying Party | 6(1)(c) or (e), or 6(1)(d) in an emergency | 9(2)(h); 9(2)(c) when the patient can't consent and their vital interests are at stake |
| Verifying, by another Relying Party (e.g., an insurer) | The Relying Party | 6(1)(a), 6(1)(b) or a legal obligation | 9(2)(a) explicit consent, or a condition in Union or Member State law (such as 9(2)(b), (f) or (g)) |

### 5.2 Issuing

An attestation of this type is issued in one of two ways:

1. **EAA by a healthcare provider.** A healthcare provider issues the attestation itself, from the records it keeps, as a non-qualified EAA. It is the controller.
2. **On behalf of healthcare providers.** Another entity issues the attestation on behalf of one or more healthcare providers, for example a national patient data repository that holds records of several providers. If that entity is a public sector body responsible for an authentic source of health data, or acts on behalf of one, and meets the requirements of Article 45f of the [European Digital Identity Regulation], the attestation is a PuB-EAA. Otherwise it is a non-qualified EAA issued on behalf of the healthcare providers. The healthcare providers, or the public sector body responsible for the authentic source, remain controllers, and the issuing entity acts as their processor, unless Union or Member State law designates it as a controller.

In both cases, issuing the attestation to the patient implements the patient's right of access: the right of access of Article 15 of the [GDPR], and, as it applies, the right of Article 3 of the [EHDS Regulation] to access their personal electronic health data, of which patient summaries are a priority category (Article 14). The lawful basis is therefore Article 6(1)(c). The processing that composes the summary is processing for the provision of health care under Article 9(2)(h), by or under the responsibility of professionals subject to professional secrecy (Article 9(3)).

Issuing to a representative is a disclosure to a person entitled to act for the patient under the law that applies to them. The issuer SHALL check that entitlement ([section 4.1](#41-level-of-security)) and SHALL respect any restrictions the patient or the law places on it, such as a minor's right to keep information from their parents.

### 5.3 Verifying

Each Relying Party is a controller of what it receives and needs its own Article 9(2) condition:

- A healthcare provider that requests the attestation for the care of the patient relies on Article 9(2)(h). If the patient is unconscious or otherwise unable to consent, Article 9(2)(c) (vital interests) can apply.
- A Relying Party outside health care, such as an insurance company, relies on the patient's explicit consent (Article 9(2)(a)) or on a condition in Union or Member State law, such as national insurance law. The presentation request and the user's approval in the wallet don't by themselves amount to explicit consent: the Relying Party SHALL obtain and document the consent as the GDPR requires. Some Member States restrict which health data insurers and employers may request, and the Relying Party is responsible for complying.

The holder's decision to present the attestation doesn't widen what a Relying Party may lawfully do with it.

## 6 Trust anchors

Trust in issuers and Relying Parties of this attestation type is established with [OpenID Federation].

- The trust anchor's Entity Identifier is `https://findy.trustregistry.eu`. **This is a placeholder for version 0.1 and will change in version 1.0.**
- Any entity in the federation MAY both issue and request attestations of this type. An issuer SHALL in addition meet the conditions of [section 5.2](#52-issuing), and the federation's onboarding SHOULD check them.
- An issuer SHALL have a trust chain that resolves from its Entity Identifier to the trust anchor. Its Entity Identifier SHALL be the `iss` of the attestations it issues.
- The issuer SHALL publish an Entity Configuration at `/.well-known/openid-federation` under its Entity Identifier, with `authority_hints` leading to the trust anchor. Its `metadata` SHALL include `openid_credential_issuer`, whose `jwks` contains the key that signs the attestation, identified by the `kid` of the attestation's JWT header. It SHOULD also include the same keys in `vc_issuer.jwks`, where [DIIP] looks for them.
- The issuer SHOULD add the `fed` claim to its attestations.
- An issuer MAY also publish `/.well-known/jwt-vc-issuer` metadata, or sign with an X.509 certificate chain, for wallets and Relying Parties that don't support OpenID Federation. Neither establishes trust in the issuer under this Rulebook.
- A Relying Party SHALL verify the attestation's signature with a key it has obtained through a valid trust chain to the trust anchor, and SHALL reject an attestation whose issuer has no valid trust chain. This applies also to Relying Parties outside the federation: they verify the issuer's trust chain without being members themselves.
- A PuB-EAA issuer additionally meets the requirements the [European Digital Identity Regulation] places on PuB-EAA providers, including the qualified certificate of Article 45f.

In the catalogue of attestations, this trust model is recorded as a `TrustAuthority` with `frameworkType` `openid_federation` ([EC TS11], section 4.3.3).

## 7 Validity, revocation and renewal

### 7.1 Validity

An attestation of this type is long-lived. The information in it doesn't become false when time passes, but it can become incomplete or out of date.

- The issuer MAY give the attestation an `exp`. This Rulebook sets no maximum; a validity of several years is acceptable.
- `exp` says how long the issuer stands behind the attestation, not how long the information is current. Relying Parties judge currency from `date` ([section 4.4](#44-what-a-relying-party-can-conclude)).

### 7.2 Revocation

- An issuer of a non-qualified EAA MAY make its attestations revocable with a `status` claim referring to an [IETF Token Status List][Token Status List].
- An issuer of a PuB-EAA SHALL make its attestations revocable with a `status` claim, because the [European Digital Identity Regulation] requires a PuB-EAA that isn't short-lived to be revocable.
- If `status` is present, a Relying Party SHOULD check it before accepting the attestation.
- The issuer SHALL revoke an attestation if it was issued to the wrong person, if it contains an error that could endanger the patient, or if the holder's right to represent the patient has ended and the issuer learns of it. The issuer SHALL revoke an attestation at the patient's request.
- The issuer SHOULD NOT revoke an attestation only because a newer summary has been issued. The older attestation is still a correct snapshot of its `date`.

The status list itself reveals nothing about the patient's health, but fetching it reveals to the issuer that some attestation is being verified. Issuers SHOULD use large status lists and Relying Parties SHOULD cache them, as [Token Status List] recommends.

### 7.3 Getting a new summary

When the patient's summary is out of date, for example after a new diagnosis or a change of medication, the patient (or their representative) gets a new one:

1. The holder asks for a new attestation from an issuer with access to their records: the healthcare provider that treated them, or an entity that issues on behalf of healthcare providers. Issuers SHOULD offer this through the same channels through which they make the patient's records available, such as a patient portal, with an [OpenID4VCI] credential offer.
2. An issuer that supports re-issuance without a new authentication MAY offer it with an OpenID4VCI refresh token, within the limits of [section 4.1](#41-level-of-security).
3. The issuer composes a new IPS document and issues a new attestation with a new `date`.
4. The Wallet Unit SHOULD offer to replace the older attestation of the same issuer, and SHOULD show the `date` of each Patient Summary it holds so that the holder can pick the newest.

A healthcare provider that has updated the patient's records MAY tell the patient that a new summary is available.

## 8 Medical device status of wallets

Showing an attestation of this type in a wallet doesn't make the wallet a medical device.

Under Regulation (EU) 2017/745 on medical devices ([MDR]), software is a medical device when its manufacturer intends it for a medical purpose, such as diagnosis or treatment (Article 2(1)). The guidance of the Medical Device Coordination Group ([MDCG 2019-11]) says that software that only stores, archives or communicates data, or performs a simple search, isn't a medical device, and that altering how data is represented for embellishment doesn't make it one.

A wallet is built as a generic tool, like an e-mail client or a web browser. It stores any attestations, shows them according to the issuer's type metadata, and presents them when the holder chooses. It doesn't know the meaning of the health data and doesn't analyse it: it renders the labels and values the issuer gives, and passes the IPS document on unchanged. Its manufacturer has no medical intended purpose for it.

This holds for wallets as generic tools. A wallet or a wallet feature that interprets the summary, such as one that warns about drug interactions, computes doses or translates diagnoses, can have a medical purpose and be a medical device, and its manufacturer is responsible for its qualification. Likewise, software that its manufacturer intends specifically for patients to access their electronic health data can be an EHR system under Article 2(2)(k) of the [EHDS Regulation] ([Annex A](#annex-a-open-issues), item 3).

## 9 Compliance

- **Legal category:** non-qualified electronic attestation of attributes, or PuB-EAA when issued under [section 5.2](#52-issuing), under the [European Digital Identity Regulation]. Registration in the catalogue of attestations is optional for a non-qualified EAA ([EC TS11], section 4.1).
- **Format:** SD-JWT VC ([SD-JWT VC]), issued over [OpenID4VCI] and presented over [OpenID4VP].
- **Data model:** [HL7 FHIR IPS], the HL7 FHIR implementation of [ISO 27269] (International Patient Summary). Issuers SHALL produce IPS documents that conform to the IPS Bundle profile.
- **European health data:** the patient summary as a priority category of personal electronic health data under the [EHDS Regulation] (Articles 3 and 14), and the content of the [eHN Patient Summary Guideline] used in cross-border exchange through MyHealth@EU. Issuers SHOULD compose the summary so that it also meets that guideline, so that the same data can be used for care abroad. When the European electronic health record exchange format for patient summaries is laid down under Article 15 of the EHDS Regulation, a new version of this Rulebook will align with it.
- **Data protection:** [GDPR], in particular Article 9 ([chapter 5](#5-legal-basis-and-roles)).
- **Trust model:** [OpenID Federation].
- **Catalogue record:** the `SchemaMeta` record in [`schema-meta.json`](schema-meta.json) follows the data model of [EC TS11], Annex A.2.

## 10 References

| Reference | Description |
| --- | --- |
| [ARF] | [EUDI Wallet Architecture and Reference Framework](https://eudi.dev/latest/) |
| [Topic 12] | [ARF Annex 2, Topic 12: Attestation Rulebooks](https://eudi.dev/latest/annexes/annex-2/annex-2.02-high-level-requirements-by-topic/) |
| [European Digital Identity Regulation] | [Regulation (EU) No 910/2014, as amended by Regulation (EU) 2024/1183](https://eur-lex.europa.eu/eli/reg/2014/910/oj/eng) |
| [EHDS Regulation] | [Regulation (EU) 2025/327 on the European Health Data Space](https://eur-lex.europa.eu/eli/reg/2025/327/oj/eng) |
| [GDPR] | [Regulation (EU) 2016/679, General Data Protection Regulation](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng) |
| [MDR] | [Regulation (EU) 2017/745 on medical devices](https://eur-lex.europa.eu/eli/reg/2017/745/oj/eng) |
| [MDCG 2019-11] | [MDCG 2019-11, Guidance on qualification and classification of software in Regulation (EU) 2017/745 and Regulation (EU) 2017/746](https://health.ec.europa.eu/medical-devices-sector/new-regulations/guidance-mdcg-endorsed-documents-and-other-guidance_en) |
| [EC TS11] | [EC TS11, Specification of interfaces and formats for the catalogue of attributes and the catalogue of attestations](https://github.com/eu-digital-identity-wallet/eudi-doc-standards-and-technical-specifications/blob/main/docs/technical-specifications/ts11-interfaces-and-formats-for-catalogue-of-attributes-and-catalogue-of-schemes.md) |
| [ETSI TS 119 472-1] | [ETSI TS 119 472-1 V1.2.1 (2026-02), Electronic Signatures and Trust Infrastructures (ESI); Profiles for Electronic Attestation of Attributes; Part 1: General requirements](https://www.etsi.org/deliver/etsi_ts/119400_119499/11947201/01.02.01_60/ts_11947201v010201p.pdf) |
| [HL7 FHIR IPS] | [HL7 FHIR International Patient Summary Implementation Guide](https://hl7.org/fhir/uv/ips/) |
| [FHIR JSON] | [HL7 FHIR R4, JSON Representation of Resources](https://hl7.org/fhir/R4/json.html) |
| [ISO 27269] | ISO 27269:2021, Health informatics — International patient summary |
| [eHN Patient Summary Guideline] | [eHealth Network, Guideline on the electronic exchange of health data under Cross-Border Directive 2011/24/EU: Patient Summary](https://health.ec.europa.eu/publications/ehn-guideline-patient-summary_en) |
| [VCT] | [Patient Summary SD-JWT VC Type Metadata, 1.0.0](https://ips.digicredential.eu/credentials/1.0.0/PatientSummary.json) |
| [SD-JWT VC] | [IETF, SD-JWT-based Verifiable Credentials](https://datatracker.ietf.org/doc/draft-ietf-oauth-sd-jwt-vc/) |
| [HAIP] | [OpenID4VC High Assurance Interoperability Profile 1.0](https://openid.net/specs/openid4vc-high-assurance-interoperability-profile-1_0.html) |
| [OpenID4VCI] | [OpenID for Verifiable Credential Issuance 1.0](https://openid.net/specs/openid-4-verifiable-credential-issuance-1_0.html) |
| [OpenID4VP] | [OpenID for Verifiable Presentations 1.0](https://openid.net/specs/openid-4-verifiable-presentations-1_0.html) |
| [OpenID Federation] | [OpenID Federation 1.0](https://openid.net/specs/openid-federation-1_0.html) |
| [DIIP] | [Decentralized Identity Interop Profile (DIIP)](https://fidescommunity.github.io/DIIP/) |
| [Token Status List] | [IETF, Token Status List](https://datatracker.ietf.org/doc/draft-ietf-oauth-status-list/) |
| [OIDC] | [OpenID Connect Core 1.0](https://openid.net/specs/openid-connect-core-1_0.html) |
| [RFC 7519] | [JSON Web Token (JWT)](https://www.rfc-editor.org/rfc/rfc7519) |
| [RFC 7800] | [Proof-of-Possession Key Semantics for JWTs](https://www.rfc-editor.org/rfc/rfc7800) |
| [W3C SRI] | [Subresource Integrity](https://www.w3.org/TR/sri/) |

## Annex A: Open issues

Questions to resolve before version 1.0:

1. **Trust anchor.** `https://findy.trustregistry.eu` is a placeholder. Version 1.0 names the federation's real trust anchor, in this Rulebook and in `schema-meta.json`. It also decides whether issuers are recognised with a trust mark (for example "healthcare provider" or "issues on behalf of healthcare providers"), so that a Relying Party can check [section 5.2](#52-issuing) mechanically.
2. **Legal review.** [Chapter 5](#5-legal-basis-and-roles) needs review by data protection lawyers, in particular the processor role of entities that issue on behalf of healthcare providers, the PuB-EAA conditions of Article 45f, and the explicit consent of non-healthcare Relying Parties.
3. **EHR systems.** Whether a generic wallet that holds attestations of this type can be considered an EHR system under the [EHDS Regulation], whose definition depends on the manufacturer's intended purpose, should be confirmed with the Commission's guidance once available.
4. **IPS version and EHDS format.** The Rulebook should name the IPS version (and FHIR release) that issuers use, and align with the European electronic health record exchange format once it is adopted.

[ARF]: https://eudi.dev/latest/
[Topic 12]: https://eudi.dev/latest/annexes/annex-2/annex-2.02-high-level-requirements-by-topic/
[European Digital Identity Regulation]: https://eur-lex.europa.eu/eli/reg/2014/910/oj/eng
[EHDS Regulation]: https://eur-lex.europa.eu/eli/reg/2025/327/oj/eng
[GDPR]: https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng
[MDR]: https://eur-lex.europa.eu/eli/reg/2017/745/oj/eng
[MDCG 2019-11]: https://health.ec.europa.eu/medical-devices-sector/new-regulations/guidance-mdcg-endorsed-documents-and-other-guidance_en
[ETSI TS 119 472-1]: https://www.etsi.org/deliver/etsi_ts/119400_119499/11947201/01.02.01_60/ts_11947201v010201p.pdf
[EC TS11]: https://github.com/eu-digital-identity-wallet/eudi-doc-standards-and-technical-specifications/blob/main/docs/technical-specifications/ts11-interfaces-and-formats-for-catalogue-of-attributes-and-catalogue-of-schemes.md
[HL7 FHIR IPS]: https://hl7.org/fhir/uv/ips/
[FHIR JSON]: https://hl7.org/fhir/R4/json.html
[eHN Patient Summary Guideline]: https://health.ec.europa.eu/publications/ehn-guideline-patient-summary_en
[VCT]: https://ips.digicredential.eu/credentials/1.0.0/PatientSummary.json
[SD-JWT VC]: https://datatracker.ietf.org/doc/draft-ietf-oauth-sd-jwt-vc/
[HAIP]: https://openid.net/specs/openid4vc-high-assurance-interoperability-profile-1_0.html
[OpenID4VCI]: https://openid.net/specs/openid-4-verifiable-credential-issuance-1_0.html
[OpenID4VP]: https://openid.net/specs/openid-4-verifiable-presentations-1_0.html
[OpenID Federation]: https://openid.net/specs/openid-federation-1_0.html
[DIIP]: https://fidescommunity.github.io/DIIP/
[Token Status List]: https://datatracker.ietf.org/doc/draft-ietf-oauth-status-list/
[OIDC]: https://openid.net/specs/openid-connect-core-1_0.html
[RFC 7519]: https://www.rfc-editor.org/rfc/rfc7519
[RFC 7800]: https://www.rfc-editor.org/rfc/rfc7800
[W3C SRI]: https://www.w3.org/TR/sri/
