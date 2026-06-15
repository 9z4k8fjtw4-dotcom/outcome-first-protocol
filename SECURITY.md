# Security Policy

## Scope

This repository contains protocol documentation and specifications. It does not contain executable code. Security concerns relevant to this repository include:

- Privacy implications of the OutcomeLearningRecord schema
- Potential for protocol misuse that could harm users (e.g., goal manipulation)
- Vulnerabilities in any reference implementation code (once available)

## Reporting a Security Concern

Do not report security concerns as public GitHub issues.

To report a security concern, open a private security advisory via GitHub's "Report a vulnerability" feature, or contact the maintainers directly.

Include:
- A description of the concern
- Which document or component is affected
- The potential impact
- Any suggested mitigations

## Privacy Considerations in the Protocol

OFP's OutcomeLearningRecord captures user intent data. Implementors integrating OFP are responsible for:

- Obtaining appropriate consent before storing OLRs
- Implementing data retention and deletion policies
- Encrypting sensitive fields (`raw_input`, `hypothesis_path` text) at rest
- Honoring user requests to delete their OLR history
- Complying with applicable privacy regulations (GDPR, CCPA, etc.)

The OFP protocol specification does not include legal advice. Implementors must seek their own legal guidance.

## Response Timeline

We aim to acknowledge security reports within 48 hours and provide an initial assessment within 7 days.
