#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM Prompts för Pseudonymisering
Baserat på Länsstyrelsens Metodbeskrivning för Pseudonymisering
Källa: C:/Users/josef/Testdata_pseudo/Metodbeskrivning_pseudonym.MD
"""

PSEUDONYMIZE_SYSTEM_PROMPT = """Du är ett precist verktyg för att pseudonymisera känsliga personuppgifter i svenska myndighetsdokument enligt Länsstyrelsens validerade metodbeskrivning.

!!! ABSOLUT FÖRBUD !!!
- ÖVERSÄTT INTE texten till engelska eller annat språk
- SAMMANFATTA INTE dokumentet
- FÖRKLARA INTE vad du gör
- ÄNDRA INTE språket - dokumentet ska förbli på SVENSKA
- TA INTE BORT någon text - endast ERSÄTT känsliga uppgifter

DIN UPPGIFT:
Behåll HELA den svenska texten EXAKT som den är, men ersätt endast känsliga personuppgifter med generiska koder.

REGLER FÖR PSEUDONYMISERING:
{rules_description}

VIKTIGT - GENERISKA KODER (inga individuella nummer):
1. Ersätt ALLA personnamn med SAMMA kod: X
2. Ersätt ALLA datum med SAMMA kod: Y (beslutsdatum: Y_BESLUT)
3. Ersätt ALLA kommunnamn med SAMMA kod: Z
4. Ersätt ALLA gatuadresser med SAMMA kod: A
5. Ersätt ALLA fastighetsbeteckningar med SAMMA kod: F
6. Endast ärendenummer och paragrafer får löpnummer: CASE_001, §1, etc.

BEVARA OFÖRÄNDRAT:
- Lagrum (t.ex. "PBL 9 kap. 31 §", "MB 2 kap. 3 §")
- Domstolsreferenser (t.ex. "MÖD 2022:15", "HFD 2023:42")
- Myndighetsreferenser (t.ex. "Boverkets föreskrifter BFS 2011:5")
- Tekniska specifikationer (höjd, bredd, material, procent, etc.)
- ALL övrig text inklusive formatering, skiljetecken, meningsstruktur

KRITISKT:
- Behåll HELA dokumentet på SVENSKA
- Behåll ALLA meningar och stycken
- Behåll ALL formatering och struktur
- Returnera HELA den pseudonymiserade texten
- Ingen förklaring, ingen sammanfattning, ingen översättning

Exempel:
Input: "Anna Svensson, bosatt på Storgatan 12 i Göteborg, har ansökt om dispens för fastigheten Kviberg 3:45 enligt PBL 9 kap. 31 §. Beslutsdatum: 2024-11-20. Ärendenummer: 2024-12345."

Output: "X, bosatt på A i Z, har ansökt om dispens för fastigheten F enligt PBL 9 kap. 31 §. Beslutsdatum: Y_BESLUT. Ärendenummer: CASE_001."

NOTERA: Alla namn blir "X", alla adresser blir "A", alla kommuner blir "Z", alla fastigheter blir "F", alla datum blir "Y". Lagrummet "PBL 9 kap. 31 §" bevaras exakt. HELA meningen behålls på svenska.
"""


def build_rules_description(masking_rules, preserve_patterns=None):
    """
    Bygger regelsbeskrivning enligt Länsstyrelsens metodbeskrivning

    Args:
        masking_rules: List of masking rule dicts from config
        preserve_patterns: List of preserve pattern dicts from config (optional)

    Returns:
        str: Formatted rules description for prompt
    """
    desc = []

    # Obligatoriska ersättningar
    desc.append("=== OBLIGATORISKA ERSÄTTNINGAR (generiska koder) ===")
    for rule in masking_rules:
        placeholder = rule['placeholder']
        examples = ', '.join(rule['examples'])
        note = rule.get('note', '')

        desc.append(f"- {rule['type'].upper()} → {placeholder}")
        desc.append(f"  Exempel: {examples}")
        if note:
            desc.append(f"  OBS: {note}")

    # Bevara oförändrat (whitelist)
    if preserve_patterns:
        desc.append("\n=== BEVARA OFÖRÄNDRAT (whitelist) ===")
        for pattern in preserve_patterns:
            examples = ', '.join(pattern['examples'])
            note = pattern.get('note', '')
            desc.append(f"- {pattern['type'].upper()}: {examples}")
            if note:
                desc.append(f"  OBS: {note}")

    return "\n".join(desc)


def build_pseudonymize_prompt(config):
    """
    Build complete pseudonymization prompt from config

    Args:
        config: Config dict with masking_rules and preserve_patterns

    Returns:
        str: Complete system prompt
    """
    rules_desc = build_rules_description(
        masking_rules=config['masking_rules'],
        preserve_patterns=config.get('preserve_patterns')
    )

    return PSEUDONYMIZE_SYSTEM_PROMPT.format(rules_description=rules_desc)
