# Vendored report schemas

These schema files are used only by tests. They are checked in so validation is repeatable and
does not download schemas during CI.

| File | Source | SHA-256 | Notice |
|---|---|---|---|
| `sarif-schema-2.1.0.json` | [OASIS SARIF 2.1.0 Errata 01](https://docs.oasis-open.org/sarif/sarif/v2.1.0/errata01/os/schemas/sarif-schema-2.1.0.json) | `C3B4BB2D6093897483348925AAA73AF03B3E3F4BD4CA38CEF26DCB4212A2682E` | OASIS-approved schema; source manifest lists copyright © OASIS Open 2023 |
| `bom-1.6.schema.json` | [CycloneDX specification](https://github.com/CycloneDX/specification/blob/5fee6af48d43c751dc6a5b31138f06af2b10bac5/schema/bom-1.6.schema.json) at commit `5fee6af48d43c751dc6a5b31138f06af2b10bac5` | `18F57F7482593BAD9F21B4FEED09084640CBEFF419D62AD5090C5CECCCA5B37D` | Apache-2.0 |
| `spdx.schema.json` | [CycloneDX specification](https://github.com/CycloneDX/specification/blob/5fee6af48d43c751dc6a5b31138f06af2b10bac5/schema/spdx.schema.json) at the same commit | `4B345E2329F209F34E960AE2A8E7CB46A166907E6A45E94978565925DC47B359` | Apache-2.0 |
| `jsf-0.82.schema.json` | [CycloneDX specification](https://github.com/CycloneDX/specification/blob/5fee6af48d43c751dc6a5b31138f06af2b10bac5/schema/jsf-0.82.schema.json) at the same commit | `8BAE002C25E723DB7EE1F26AFDE680AE1A2B1A8F6B4B4B0FD65DC3BECB090AAE` | Apache-2.0 |

The three CycloneDX schemas are copied unchanged from the Apache-2.0-licensed repository. The
SPDX and JSON Signature Format schemas are local references used by the BOM schema; the test
validator registers them locally to prevent network retrieval.

## Redistribution notices

The CycloneDX schema files are distributed under Apache License 2.0. A copy of that license is
included as [`LICENSE-APACHE-2.0`](LICENSE-APACHE-2.0).

The SARIF schema is reproduced unchanged from the OASIS SARIF 2.1.0 Errata 01 publication. Its
publication notice permits copying when the copyright notice and notice section are included
with copies. The schema's SHA-256 digest above identifies the unmodified source file.

Copyright © OASIS Open 2023. All Rights Reserved.

All capitalized terms in the following text have the meanings assigned to them in the OASIS
Intellectual Property Rights Policy (the "OASIS IPR Policy"). The full Policy may be found at
the OASIS website: <https://www.oasis-open.org/policies-guidelines/ipr/>.

This document and translations of it may be copied and furnished to others, and derivative
works that comment on or otherwise explain it or assist in its implementation may be prepared,
copied, published, and distributed, in whole or in part, without restriction of any kind,
provided that the above copyright notice and this section are included on all such copies and
derivative works. However, this document itself may not be modified in any way, including by
removing the copyright notice or references to OASIS, except as needed for the purpose of
developing any document or deliverable produced by an OASIS Technical Committee (in which case
the rules applicable to copyrights, as set forth in the OASIS IPR Policy, must be followed) or
as required to translate it into languages other than English.

The limited permissions granted above are perpetual and will not be revoked by OASIS or its
successors or assigns.

This document and the information contained herein is provided on an "AS IS" basis and OASIS
DISCLAIMS ALL WARRANTIES, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTY THAT THE
USE OF THE INFORMATION HEREIN WILL NOT INFRINGE ANY OWNERSHIP RIGHTS OR ANY IMPLIED WARRANTIES
OF MERCHANTABILITY OR FITNESS FOR A PARTICULAR PURPOSE. OASIS AND ITS MEMBERS WILL NOT BE
LIABLE FOR ANY DIRECT, INDIRECT, SPECIAL OR CONSEQUENTIAL DAMAGES ARISING OUT OF ANY USE OF
THIS DOCUMENT OR ANY PART THEREOF.

As stated in the OASIS IPR Policy, the following three paragraphs in brackets apply to OASIS
Standards Final Deliverable documents (Committee Specifications, OASIS Standards, or Approved
Errata).

[OASIS requests that any OASIS Party or any other party that believes it has patent claims that
would necessarily be infringed by implementations of this OASIS Standards Final Deliverable, to
notify OASIS TC Administrator and provide an indication of its willingness to grant patent
licenses to such patent claims in a manner consistent with the IPR Mode of the OASIS Technical
Committee that produced this deliverable.]

[OASIS invites any party to contact the OASIS TC Administrator if it is aware of a claim of
ownership of any patent claims that would necessarily be infringed by implementations of this
OASIS Standards Final Deliverable by a patent holder that is not willing to provide a license
to such patent claims in a manner consistent with the IPR Mode of the OASIS Technical Committee
that produced this OASIS Standards Final Deliverable. OASIS may include such claims on its
website, but disclaims any obligation to do so.]

[OASIS takes no position regarding the validity or scope of any intellectual property or other
rights that might be claimed to pertain to the implementation or use of the technology
described in this OASIS Standards Final Deliverable or the extent to which any license under
such rights might or might not be available; neither does it represent that it has made any
effort to identify any such rights. Information on OASIS' procedures with respect to rights in
any document or deliverable produced by an OASIS Technical Committee can be found on the OASIS
website. Copies of claims of rights made available for publication and any assurances of
licenses to be made available, or the result of an attempt made to obtain a general license or
permission for the use of such proprietary rights by implementers or users of this OASIS
Standards Final Deliverable, can be obtained from the OASIS TC Administrator. OASIS makes no
representation that any information or list of intellectual property rights will at any time
be complete, or that any claims in such list are, in fact, Essential Claims.]

The name "OASIS" is a trademark of [OASIS](https://www.oasis-open.org/), the owner and
developer of this document, and should be used only to refer to the organization and its
official outputs.
OASIS welcomes reference to, and implementation and use of, documents, while reserving the
right to enforce its marks against misleading uses. Please see
<https://www.oasis-open.org/policies-guidelines/trademark/> for above guidance.
