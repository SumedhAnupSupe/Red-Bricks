# Red Bricks — Google Forms and Sheets Discovery Map (M0)

**Status:** Audited against supplied PDF/HTML form exports and the owner-confirmed current XLSX download. Not approved for production writes.  
**Audit date:** 2026-12-31.

## Evidence received

- PDF and HTML exports for production, sales and worker-payment Google Forms.
- XLSX workbook named `FY - 25 _ 26 तयार मालाचे उत्पादन वीट भट्टी (Responses).xlsx`.
- The owner confirmed this XLSX is the up-to-date downloaded version of the current Google Sheet. It is the working schema snapshot; the spreadsheet ID, live access, protections, triggers and post-export changes still require live verification.

## Form 1 — Production (तयार मालाचे उत्पादन)

Observed questions, in order:

| Question | Required | Observed behaviour / options |
|---|---:|---|
| चलन नंबर | Yes | Text/number semantics need confirmation |
| Date | Yes | Date question |
| आळे वाले | Yes | Single-select: छगन, देवीदास, भाऊराव, भास्कर, विष्णू, शिवराम, रमाकांत, छत्रपाल, वसंत |
| वीट | No marker shown | Single-select 6-inch or 4-inch; branches to matching size fields |
| एकूण 6-inch वीट संख्या | Yes in 6-inch branch | Numeric meaning/units to confirm |
| 6-inch पींजरे | Yes in 6-inch branch | Numeric meaning/units to confirm |
| एकूण 4-inch वीट संख्या | Yes in 4-inch branch | Numeric meaning/units to confirm |
| 4-inch पींजरे | Yes in 4-inch branch | Numeric meaning/units to confirm |
| वीट भट्टी नंबर | Yes | Single-select: करणी, भिजलेला माल, माचन, 6"-1, 6"-2, 4"-3, 4"-4, 6"-5, 6"-6, 4"-7, 4"-8, 4"-9, 6"-10, 6"-11 |
| फोटो टाका | Yes | File upload |

The PDF shows one size selected per submission. Confirm whether the live form still behaves this way.

## Form 2 — Sales (विक्री)

| Question | Required | Observed behaviour / options |
|---|---:|---|
| चलन नंबर | Yes | Text/number semantics need confirmation |
| Date | Yes | Date question |
| गाडी नंबर | Yes | Single-select: MH - 04 - CP - 8938; MH - 15 - DK - 4361 |
| ग्राहक | Yes | Single-select; historical options listed below |
| वीट कोणत्या साईजची आहे | Yes | Single-select 6-inch or 4-inch |
| 6-inch वीट | Yes in 6-inch branch | Numeric quantity |
| 6-inch वीट भट्टी नंबर | Yes in 6-inch branch | Single-select: भोर, वीजय कं काळ ची वीट, बाहेरची वीट, 6"-1, 6"-2, 6"-5, 6"-6, 6"-10 |
| अजून 4-inch ची वीट आहे का सोबत ची? | Conditional | Yes continues to 4-inch branch; No skips to photograph |
| 4-inch वीट | Yes when 4-inch branch applies | Numeric quantity |
| 4-inch वीट भट्टी नंबर | Yes when 4-inch branch applies | Single-select: भोर, विजय कं काळ, बाहेरची वीट, 4"-3, 4"-4, 4"-7, 4"-8, 4"-9 |
| फोटो टाका | Yes | File upload |

Observed historical customer choices: रोख विक़ी, जी . एम .नागरे, बी . एम . काळे, अतुल आकाडकर, शिरसाठ कं न्स्ट्र शन, प्रथमेश कु लकर्णी, मनोज तोशनीवाल, ACCORD Builders, गोमाशे, सागर बोडके & अभीशेक मूंडे, वास्तू ग़ूप, अनिके त जाधव, अमरीश पटणी, पराग पाटील, अमोल महाले, राहूल जोशी, शिवाजी मांगले, चिंन्मय देशपांडे, मोहित उफाडे, किरण हिरे, संजय सायंकार.

These choices are evidence of the old form only. They must not be imported as the authoritative customer master without owner review.

## Form 3 — Worker payment (आळे वाले पेमेंट)

| Question | Required | Observed behaviour / options |
|---|---:|---|
| तारीख | Yes | Date |
| आळे वाले नाव | Yes | Single-select: छगन, देवीदास, भाऊराव, भास्कर, विष्णू, शिवराम, रमाकांत, छत्रपाल, भटकर वसंत, अनुप सुपे डिपार्टमेंट |
| Payment type | Yes | ॲडव्हान्स or आठवड्याचा पगार |
| ॲडव्हान्स | Yes in advance branch | Amount; currency/unit semantics need confirmation |
| आठवड्याचा पगार | Yes in weekly branch | Amount; currency/unit semantics need confirmation |
| पेमेंट माहिती | No | Free text |

The PDF section labels mention FY 24:25 while the form title says FY 25:26. Confirm whether this is stale wording or intentional.

## Workbook tabs observed

The supplied XLSX contains eight worksheets:

1. `Production Summary 25  26`
2. `विक्री Fy - 25  26`
3. `तयार मालाचे उत्पादन`
4. `आळेवाले पेमेंट`
5. `Sheet10`
6. `Sheet7`
7. `Sheet8`
8. `Ramakant`

### Response tab headers observed in the export

**विक्री Fy - 25  26** (A:L):
1. Timestamp
2. चलन नंबर
3. Date
4. गाडी नंबर
5. ग्राहक
6. वीट कोणत्या साईजची आहे
7. 6-inch वीट
8. 4-inch वीट
9. 6-inch वीट भट्टी नंबर
10. 4-inch वीट भट्टी नंबर
11. अजून 4-inch ची वीट आहे का सोबत ची?
12. फोटो टाका

**तयार मालाचे उत्पादन** (A:K):
1. Timestamp
2. चलन नंबर
3. Date
4. आळेवाले
5. वीट
6. एकूण 6-inch वीट संख्या
7. 6-inch पींजरे
8. एकूण 4-inch वीट संख्या
9. 4-inch पींजरे
10. वीट भट्टी नंबर
11. फोटो टाका

**आळेवाले पेमेंट** (A:G):
1. Timestamp
2. तारीख
3. आळेवाले नाव
4. Column 3
5. ॲडव्हान्स
6. आठवड्याचा पगार
7. पेमेंट माहिती

The payment tab's `Column 3` is the payment-type field in the exported data. Do not rename it without owner approval.

## Workbook dependencies and risks observed

- `Production Summary 25  26` contains formulas referencing production and payment response tabs, including SUMIF-based calculations.
- `Sheet10` contains Google Apps Script source text. It must be reviewed before any migration or replacement.
- `Sheet7`, `Sheet8` and `Ramakant` contain additional data/formulas. Their business purpose and downstream dependencies are not established.
- The production/sales/payment response tabs contain historical rows and Drive photo URLs. These are real operational records; do not copy them into tests or expose them in logs.
- The exported workbook includes formula/error cells (including a visible #REF! in Sheet7). Treat these as pre-existing workbook state, not defects introduced by the app.

## Mapping policy

- Preserve tab names, existing headers, column order, formulas and unrelated tabs.
- Write only to the three verified response tabs after live-workbook confirmation and owner approval.
- Do not append new financial columns or change existing headers.
- Store application-generated submission IDs and sync metadata in PostgreSQL unless a separately approved mapping exists.
- For corrections, do not choose row-update versus correction-row strategy until the live workbook is checked and the owner approves.
- Use an owner-provided workbook copy for all write/integration tests.
- Keep photo references in the existing photo column; never make the entire Drive folder public.

## Unresolved verification checklist

- [ ] Live spreadsheet URL and spreadsheet ID.
- [ ] Confirmation the supplied XLSX is current and complete.
- [ ] Exact live tab names, headers, order and hidden columns.
- [ ] Formulas, named ranges, protections, filters, Apps Script triggers and downstream reports.
- [ ] Current Google Form destination tabs and whether forms remain active.
- [ ] Drive folder ownership and upload/share permissions.
- [ ] Whether timestamp should be generated by backend or preserve a Google Forms-compatible timestamp.
- [ ] Exact numeric types, units, blank/null behaviour and accepted zero values.
- [ ] Customer master/rates source and initial import approval.
- [ ] Approved correction strategy.
- [ ] Test workbook copy and non-production Google credentials.

## Safe integration test plan

1. Owner creates or identifies a duplicate workbook with representative but non-sensitive test rows.
2. Verify tab names and headers against this document.
3. Use a dedicated test service identity with access only to the test workbook and test photo folder.
4. Append one synthetic record per form; verify exact column placement and formulas.
5. Retry each same idempotency key; verify no duplicate rows.
6. Simulate Sheets outage and recovery; verify durable pending/failed/synced state.
7. Verify unrelated tabs and formulas are unchanged.
8. Do not point integration tests at the production workbook.
