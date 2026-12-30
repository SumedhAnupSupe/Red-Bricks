# Workbook audit addendum — owner-confirmed current export

**Audit date:** 2026-12-31  
**Workbook:** `FY - 25 _ 26 तयार मालाचे उत्पादन वीट भट्टी (Responses).xlsx`  
**Status:** The owner explicitly confirmed this XLSX is the up-to-date downloaded version of the current Google Sheet. This supersedes the earlier mapping document's uncertainty about export currency. It does not replace live API verification or authorize production writes.

## Workbook inventory

The workbook has eight tabs. Dimensions below are XLSX used ranges, not record counts.

| Exact tab | Used range | Formula count | Other structures |
|---|---:|---:|---|
| `Production Summary 25  26` | 991 rows × 31 columns | 269 | Worker balances, production/payment calculations and material/transport calculations |
| `विक्री Fy - 25  26` | 540 × 18 | 0 | Excel table `Form_Responses3`; response tab |
| `तयार मालाचे उत्पादन` | 386 × 17 | 0 | Excel table `Form_Responses`; response tab |
| `आळेवाले पेमेंट` | 350 × 7 | 0 | Excel table `Form_Responses2`; date validation on B2:B346 |
| `Sheet10` | 125 × 5 | 0 | Cell text contains a Google Apps Script-like function |
| `Sheet7` | 1001 × 27 | 6 | Two list validations; B1 contains a pre-existing `#REF!` |
| `Sheet8` | 990 × 21 | 23 | Labels include High, Low and Close; purpose unconfirmed |
| `Ramakant` | 32 × 14 | 17 | Tables `Table1`, `Table2`; date validation |

## Response headers

The three form response tabs have these exact populated header sequences:

- **Production — `तयार मालाचे उत्पादन` A:K:** Timestamp; चलन नंबर; Date; आळेवाले; वीट; एकूण 6" वीट संख्या; 6" पींजरे; एकूण 4" वीट संख्या; 4" पींजरे; वीट भटॄटी नंबर; फोटो टाका.
- **Sales — `विक्री Fy - 25  26` A:L:** Timestamp; चलन नंबर; Date; गाडी नंबर; ग्राहक; वीट कोणत्या साईजची आहे; 6" वीट; 4" वीट; 6" वीट भटॄटी नंबर; 4" वीट भटॄटी नंबर; अजून 4" ची वीट आहे का सोबत ची ?; फोटो टाका.
- **Worker payment — `आळेवाले पेमेंट` A:G:** Timestamp; तारीख; आळेवाले नाव; Column 3; ॲडव्हान्स; आठवड्याचा पगार; पेमेंट  माहिती.

Do not normalize spelling, punctuation, spaces or the payment type header. The app-to-sheet adapter must use explicit positional mappings and tests.

## Formula dependencies observed

- The 269 formulas in `Production Summary 25  26` use SUMIF references to production columns D and F:I and payment columns C, E and F. The summary derives per-worker production totals, cage counts, advance/weekly payment totals and balances. Other columns calculate material and transport amounts.
- `Sheet7` contains a pre-existing #REF! at B1; do not modify it.
- `Sheet8` has 23 formulas; business purpose remains unknown.
- `Ramakant` has 17 formulas and two tables; whether it is manually maintained or linked remains unknown.
- `Sheet10` contains text starting with `function createBrickProductionForm()` and references FormApp/SpreadsheetApp. It is not evidence of an active Apps Script project or trigger. It does not match the three supplied live-form exports and is not the source of truth for form fields.

## Implementation constraints

1. Preserve all eight tabs, three response header sequences, formulas, tables and unrelated data.
2. New app submissions may append only to the three response tabs, after live verification and explicit production authorization.
3. Keep app submission IDs, idempotency keys, Drive metadata and sync state in PostgreSQL; do not add unapproved sheet columns.
4. Do not use this workbook as a write-test target. Tests require a duplicate workbook with synthetic records.
5. Do not infer the purpose of Sheet7, Sheet8 or Ramakant, and do not attempt to repair pre-existing formula errors.
6. Live spreadsheet ID, current protections, hidden columns, Apps Script triggers, Drive permissions and downstream consumers remain to be checked once owner-provisioned access is available.

## Form observations requiring exact preservation

- Production has one brick-size choice per submission (6" or 4") and asks the matching quantity and pinjare fields. The response sheet contains both size pairs.
- Sales has a 6"/4" choice. In the 6" path, a Yes answer to the additional 4" question routes to 4" quantity and kiln; No skips to photo. The fixed response sheet has both sizes and kiln columns.
- Worker payment branches between ॲडव्हान्स and आठवड्याचा पगार. The payment type question is untitled in the PDF export and maps to response column D, whose header is `Column 3`. Payment info is optional.
- Worker payment PDF section captions refer to FY 24:25 although the form title is FY 25:26. Do not silently change this wording in the app without owner confirmation.
