#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Test with real cases provided by user
"""
import re

separator = '\n\n'


def is_alignment(original, translation, separator):
    if translation is None or translation.strip() == '':
        return True
    pattern = re.compile(separator)
    count_original = len(pattern.split(original.strip()))
    count_translation = len(pattern.split(translation.strip()))
    return count_original == count_translation


def find_best_split_point(text, target_pos):
    if target_pos >= len(text):
        return 0
    window = min(100, len(text) // 4)
    start = max(0, target_pos - window)
    end = min(len(text), target_pos + window)

    # Priority 1: Split before numbered references
    numbered_match = re.search(r'\s+(\d+\.\s+[A-Z])', text[start:end])
    if numbered_match:
        return start + numbered_match.start() + 1

    # Priority 2: Split after sentence ending
    best_pos = 0
    best_distance = window + 1
    for match in re.finditer(r'[.!?]\s+', text[start:end]):
        pos = start + match.end()
        distance = abs(pos - target_pos)
        if distance < best_distance:
            best_distance = distance
            best_pos = pos

    if best_pos > 0:
        return best_pos

    # Priority 3: Split at whitespace
    for match in re.finditer(r'\s+', text[start:end]):
        pos = start + match.start()
        distance = abs(pos - target_pos)
        if distance < best_distance:
            best_distance = distance
            best_pos = pos

    return best_pos


def split_at_matches(translation, matches, parts_needed, target_count, separator):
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


def smart_split_translation(original, translation, separator, target_count, current_count):
    parts_needed = target_count - current_count
    if parts_needed <= 0:
        return translation

    # Strategy A0: Split at structural patterns (bullets, tables, etc.)
    structural_patterns = [
        r'(\s+)(\u2022\s)',                     # Bullet: .
        r'(\s+)(\u2013\s)',                     # En-dash
        r'(\s+)(\u2014\s)',                     # Em-dash
        r'(\s+)(\*\s+[A-Z])',                   # Asterisk bullet
        r'(\s+)(-\s+[A-Z])',                    # Hyphen bullet
        r'(\s+)(Table\s+\d+[\.\d]*)',           # Table 8.3
        r'(\s+)(Scenario\s+[A-Z])',             # Scenario A
    ]

    for struct_pattern in structural_patterns:
        matches = list(re.finditer(struct_pattern, translation, re.IGNORECASE))
        if len(matches) >= parts_needed:
            result = split_at_matches(translation, matches, parts_needed, target_count, separator)
            if result:
                return result

    # Strategy A: Split at numbered references
    numbered_pattern = r'(\s+)(\d+\.\s+[A-Z])'
    matches = list(re.finditer(numbered_pattern, translation))

    if len(matches) >= parts_needed:
        result = split_at_matches(translation, matches, parts_needed, target_count, separator)
        if result:
            return result

    # Strategy B: Split at sentence boundaries
    sentence_endings = [
        r'([.!?]+["\']?\s+)',
        r'([.!?]+)',
        r'(\n)',
    ]

    for pattern in sentence_endings:
        potential_parts = re.split(pattern, translation)
        sentences = []
        current = ''
        for i, part in enumerate(potential_parts):
            current += part
            if re.match(pattern, part) or i == len(potential_parts) - 1:
                if current.strip():
                    sentences.append(current.strip())
                current = ''

        if len(sentences) >= target_count:
            parts_per_section = len(sentences) / target_count
            result_parts = []
            current_section = []
            for i, sentence in enumerate(sentences):
                current_section.append(sentence)
                if len(current_section) >= parts_per_section or i == len(sentences) - 1:
                    result_parts.append(' '.join(current_section))
                    current_section = []
                    if len(result_parts) == target_count - 1:
                        if i < len(sentences) - 1:
                            result_parts.append(' '.join(sentences[i + 1:]))
                        break

            if len(result_parts) == target_count:
                return separator.join(result_parts)

    # Strategy C: Proportional split based on original lengths
    original_parts = re.compile(separator).split(original.strip())
    if len(original_parts) == target_count:
        total_orig_len = sum(len(p) for p in original_parts)
        if total_orig_len > 0:
            result_parts = []
            remaining_text = translation
            for i, orig_part in enumerate(original_parts[:-1]):
                proportion = len(orig_part) / total_orig_len
                target_len = int(len(translation) * proportion)
                best_split = find_best_split_point(remaining_text, target_len)
                if best_split > 0:
                    result_parts.append(remaining_text[:best_split].strip())
                    remaining_text = remaining_text[best_split:].strip()
                else:
                    break

            if remaining_text:
                result_parts.append(remaining_text)

            if len(result_parts) == target_count:
                return separator.join(result_parts)

    return translation


def smart_merge_translation(translation_parts, separator, target_count):
    """Merge translation parts to match target count."""
    if len(translation_parts) <= target_count:
        return separator.join(translation_parts)

    merged_parts = []
    i = 0
    while i < len(translation_parts) and len(merged_parts) < target_count:
        if len(merged_parts) == target_count - 1:
            merged_parts.append(' '.join(translation_parts[i:]))
            break
        else:
            remaining_parts = len(translation_parts) - i
            remaining_slots = target_count - len(merged_parts)
            parts_per_slot = remaining_parts / remaining_slots
            merge_count = max(1, int(parts_per_slot))
            merged_parts.append(' '.join(translation_parts[i:i + merge_count]))
            i += merge_count

    return separator.join(merged_parts)


def test_case(name, original, translation):
    print("=" * 70)
    print(f"TEST: {name}")
    print("=" * 70)

    orig_parts = original.split(separator)
    trans_parts = translation.split(separator)
    count_original = len(orig_parts)
    count_translation = len(trans_parts)

    print(f"\nOriginal: {count_original} parts")
    print(f"Translation: {count_translation} parts")
    print(f"Aligned: {is_alignment(original, translation, separator)}")

    if not is_alignment(original, translation, separator):
        # Choose strategy based on part counts
        if count_translation < count_original:
            # Need to split
            result = smart_split_translation(
                original, translation, separator,
                count_original, count_translation)
        else:
            # Need to merge
            result = smart_merge_translation(
                trans_parts, separator, count_original)

        result_parts = result.split(separator)
        print(f"\nAFTER FIX: {len(result_parts)} parts")
        print(f"Aligned: {is_alignment(original, result, separator)}")

        if is_alignment(original, result, separator):
            print("\n[OK] SUCCESS!")
            print("\nResult parts:")
            for i, part in enumerate(result_parts, 1):
                preview = part[:70].replace('\n', ' ')
                print(f"  [{i}] {preview}...")
        else:
            print("\n[!!] Still not aligned")
    else:
        print("\n[OK] Already aligned")

    print()


# Test Case 1: Your example with numbered references
original1 = """12. Dynamics Based on Bem's Self-Perception Theory

1. Compare with Roland Benabou and Jean Tirole, "Identity, Morals and Taboos: Beliefs as Assets," Quarterly Journal of Economics 126 (2011): 805-55, for both this paragraph and the next.

2. Fryer, Roland. "Financial Incentives and Student Achievement: Evidence from Randomized Trials." Quarterly Journal of Economics 126 (2011): 1755-58.

An explanation is provided by Vroom's expectancy theory (see Victor Vroom, Work and Motivation [New York: Wiley, 1964]), the psychological theory of motivation that economists can recognize as agency theory for boundedly rational agents: the theory is that motivation is effective when the individual understands (a) how her actions will lead to results desired by the principal (expectancy), (b) how results desired by the principal will lead to rewards for her (instrumentality), and (c) that she values those rewards (valence). In Fryer's first treatment group, expectancy is lacking: subjects know that raising their grades will lead to paid-for cell-phone bills, which they value. But they are unsure what they can do to raise grades. In the second subject group, expectancy is high: read books, get cell-phone bills paid. The link from reading books to higher grades is understood by the principal, who effectively motivates book reading.

3. Mark R. Lepper, David Greene, and Richard E. Nisbett, "Undermining Children's Intrinsic Interest with Extrinsic Reward: A Test of the 'Overjustification' Hypothesis," Journal of Personality and Social Psychology 28 (1973): 129-37."""

translation1 = """12. Dinamica basada en la teoria de la autopercepcion de Bem

1. Comparese con Roland Benabou y Jean Tirole, "Identidad, moral y tabues: creencias como activos", Quarterly Journal of Economics 126 (2011): 805-55, tanto para este parrafo como para el siguiente.

2. Fryer, Roland. "Incentivos financieros y rendimiento estudiantil: evidencia de ensayos aleatorios". Quarterly Journal of Economics 126 (2011): 1755-58.

La teoria de las expectativas de Vroom (vease Victor Vroom, Trabajo y Motivacion [Nueva York: Wiley, 1964]) ofrece una explicacion, la teoria psicologica de la motivacion que los economistas pueden reconocer como teoria de la agencia para agentes con racionalidad limitada: la teoria sostiene que la motivacion es eficaz cuando el individuo comprende (a) como sus acciones conduciran a los resultados deseados por el director (expectativa), (b) como los resultados deseados por el director le generaran recompensas (instrumentalidad), y (c) que valora dichas recompensas (valencia). En el primer grupo de tratamiento de Fryer, la expectativa es escasa: los sujetos saben que subir sus calificaciones les permitira pagar las facturas del telefono movil, algo que valoran. Pero no estan seguros de que pueden hacer para mejorarlas. En el segundo grupo, la expectativa es alta: leer libros, pagar las facturas del telefono movil. El director comprende la relacion entre la lectura de libros y las mejores calificaciones, motivando eficazmente la lectura de libros. 3. Mark R. Lepper, David Greene y Richard E. Nisbett, "Socavar el interes intrinseco de los ninos con recompensa extrinseca: una prueba de la hipotesis de la 'sobrejustificacion'", Journal of Personality and Social Psychology 28 (1973): 129-37."""


# Test Case 2: Bullet points case
original2 = """La justificacion de esta heroica convencion de modelado es el tipico juego de palabras economico: comenzar con un ejemplo simple y razonablemente intuitivo y luego extrapolarlo a lo grande.

Cualquier otra opcion seria arbitraria, y con elecciones de modelado arbitrarias, no se podria confiar en las conclusiones.

Aunque no represente con precision como se comportan las personas, es una buena aproximacion al comportamiento real.

Puede que no sea un buen modelo, pero es el mejor que tenemos, y podemos seguir sus implicaciones y ver adonde nos llevan.

Sin embargo, existen otras opciones de modelado sistematico que se podrian tomar."""

translation2 = """La justificacion de esta heroica convencion de modelado es el tipico juego de palabras economico: comenzar con un ejemplo simple y razonablemente intuitivo y luego extrapolarlo a lo grande. \u2022 Cualquier otra opcion seria arbitraria, y con elecciones de modelado arbitrarias, no se podria confiar en las conclusiones. \u2022 Aunque no represente con precision como se comportan las personas, es una buena aproximacion al comportamiento real. \u2022 Puede que no sea un buen modelo, pero es el mejor que tenemos, y podemos seguir sus implicaciones y ver adonde nos llevan. Sin embargo, existen otras opciones de modelado sistematico que se podrian tomar."""


# Test Case 3: More translation parts than original (need merge)
original3 = """To separate empirically internalization of the welfare of another from the anticipation of future reciprocal benefits, one must find examples of A doing personally costly "favors" for B in a setting where A's actions will never be observed by any party.

Axiomatizing This Representation of Preferences

When I do this, I will employ the representation

U(x) = u(x) + k*u(x)

as representing A's overall preferences for social state x. How can we put this sort of parameterization on a sound axiomatic basis?

The primitives are a set of social states X and two individuals, Alice and Bob."""

translation3 = """Para separar empiricamente la internalizacion del bienestar ajeno de la anticipacion de beneficios reciprocos futuros, es necesario encontrar ejemplos de A haciendo "favores" personalmente costosos a B en un contexto donde las acciones de A nunca seran observadas por ninguna parte.

Axiomatizando esta representacion de preferencias

Para ello, empleare la representacion

U(x)

= u(x) + k*u(x)

como representacion de las preferencias generales de A por el estado social x.

Como podemos fundamentar este tipo de parametrizacion sobre una base axiomatica solida?

Los primitivos son un conjunto de estados sociales X y dos individuos, Alicia y Bob."""


if __name__ == '__main__':
    test_case("Numbered References Case", original1, translation1)
    test_case("Bullet Points Case", original2, translation2)
    test_case("Too Many Parts (Merge)", original3, translation3)
