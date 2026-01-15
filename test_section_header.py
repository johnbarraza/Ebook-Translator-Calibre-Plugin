# -*- coding: utf-8 -*-
"""Test case for section header splitting (Axiomatizando... case)"""
import re
import sys

# Ensure UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')

def _split_at_matches(translation, matches, parts_needed, target_count, separator):
    """Split translation at match positions."""
    result_parts = []
    last_end = 0
    splits_made = 0
    
    for match in matches:
        if splits_made >= parts_needed:
            break
        split_pos = match.start() + len(match.group(1))
        if split_pos > last_end:
            part = translation[last_end:split_pos].strip()
            if part:
                result_parts.append(part)
                splits_made += 1
            last_end = split_pos
    
    remaining = translation[last_end:].strip()
    if remaining:
        result_parts.append(remaining)
    
    if len(result_parts) == target_count:
        return separator.join(result_parts)
    return None


# Your test case - translation with merged section header
translation = """Para separar empiricamente estos dos aspectos, esta seccion ofrece un modelo de eleccion que distingue la representacion de preferencias del agente de las creencias sobre causalidad. Axiomatizando esta representacion de preferencias
Para ello, emplearemos una forma especifica de utilidad esperada.
U{{id_00000}}(x) = xU{{id_00001^n}}(C{{id_00002}} | x)u(C{{id_00003}}),
como representacion de la evaluacion global de A de sus opciones, donde {{id_00004^n}} es la n-esima consecuencia (esperada) (como puede ser su rendimiento en una tarea), Pi (C{{id_00005}} | x) es la creencia de A sobre las probabilidades de las consecuencias, dado que la opcion es x, y u(C{{id_00006}}) es la utilidad de A de la consecuencia C{{id_00007}}
Los primitivos son opciones, consecuencias, y apuestas f = (x,pi), donde x = (x{{id_00008}},..., x{{id_00009}}) es una lista ordenada de opciones y pi selecciona aleatoriamente un elemento x{{id_00010}} de x."""

separator = '\n\n'
target_count = 6

# Patterns to try
structural_patterns = [
    # Section headers: Gerund-style titles (Spanish)
    r'(\s+)(Axiomatizando\s+[a-z]+)',       
    r'(\s+)([A-Z][a-z]+ando\s+(?:esta|este|el|la|los|las)\s)',  
    r'(\s+)([A-Z][a-z]+endo\s+(?:esta|este|el|la|los|las)\s)',  
    r'(\s+)([A-Z][a-z]+iendo\s+(?:esta|este|el|la|los|las)\s)', 
]

# Current parts
current_parts = re.compile(separator).split(translation.strip())
print("=" * 60)
print("TEST: Section Header Splitting (Axiomatizando case)")
print("=" * 60)
print(f"Current parts: {len(current_parts)}")
print(f"Target parts: {target_count}")
print(f"Parts needed: {target_count - len(current_parts)}")
print()

# Try each pattern
for pattern in structural_patterns:
    matches = list(re.finditer(pattern, translation, re.IGNORECASE))
    if matches:
        print(f"Pattern: {pattern}")
        print(f"  Matches found: {len(matches)}")
        for m in matches:
            matched_text = m.group().replace('\n', '\\n')[:50]
            print(f"    Match: '{matched_text}' at pos {m.start()}")
        
        parts_needed = target_count - len(current_parts)
        if len(matches) >= parts_needed:
            result = _split_at_matches(translation, matches, parts_needed, target_count, separator)
            if result:
                new_parts = re.compile(separator).split(result.strip())
                print(f"\n  SUCCESS! After split: {len(new_parts)} parts")
                for i, p in enumerate(new_parts):
                    preview = p[:60].replace('\n', ' ') + '...' if len(p) > 60 else p.replace('\n', ' ')
                    print(f"    [{i+1}] {preview}")
                break
        print()

print()
print("TEST COMPLETE")
