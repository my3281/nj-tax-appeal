"""Property type of a MOD-IV Class 2 (residential) or 4C (apartment) record. All types below 4C are Class 2.

  condo          the qualifier is a condo unit (C...)
  1F 2F 3F 4F    NO-OF-DWELLINGS is 1 to 4
  TH             one dwelling whose BUILDING-CLASS-CODE is in the state manual's semi-detached (R-27 to R-30) or
                 row/town house (R-33 to R-39) series, or described as a townhouse. Real Property Appraisal Manual for NJ Assessors, building class chart.
  other          the parent lot of a condo complex; one dwelling in another non-detached class (R-43 up, 26) or described as a condo without a unit qualifier: not covered
  unk            unit count blank, 0 or 5+: not covered
"""
import re


def class_number(code):
    try: return float(str(code).strip())
    except ValueError: return None


def property_type(pclass, qualifier, dwellings, class_code, description):
    if pclass == '4C': return '4C'
    if (qualifier or '').startswith('C'): return 'condo'
    d = (dwellings or '').strip().lstrip('0')
    if d in ('2', '3', '4'): return d + 'F'
    if d != '1': return 'unk'
    c, text = class_number(class_code), (description or '').upper()
    if 'MOTHER' in text: return 'other'                                  # the parent lot of a condo complex, not a home
    if c is not None and (27 <= c < 31 or 33 <= c < 40): return 'TH'
    if (c is not None and c >= 26) or 'CONDO' in text: return 'other'
    if re.search(r'TOWN ?HO?U?SE?|TWNHS', text): return 'TH'
    return '1F'
