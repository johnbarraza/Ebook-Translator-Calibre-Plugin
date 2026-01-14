#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Test with real case provided by user
"""

original = """Stiglitz's three parameters are α, β, and γ. Taking γ first, I'll assume that Stiglitz's best alternative to Kreps provides him with a net $7,000 of utility. He prefers Kreps to this alternative if Kreps will appear: α = $10,000. But it is very embarrassing to him if Kreps fails to show: β = $20,000. Hence, with H = P = 0, Stiglitz's expected utility of dealing with Kreps is

0.95 × $10,000 − 0.05 × $20,000 = $8,500;

Kreps is better than Stiglitz's next best alternative, if Stiglitz chooses H = P = 0.

Now, just to check, suppose that imposing a penalty and honorarium doesn't change Kreps's intrinsic motivation B. Stiglitz chooses the socially efficient values H + P = $30,000, and Kreps chooses θ {{id_00000}}—the cutoff effort level for appearing—to be B + H + P = $50,000. This gives a probability of 1 − e{{id_00001}}{{id_00002}}{{id_00003}} = 0.99944. To determine the payoffs of the two parties, we must fix how H and P are set so that H + P = α + β. First, suppose we set P = β + γ = $27,000, so Kreps's honorarium is $3,000. This gives Stiglitz a for-certain payoff of $7,000 (of course), and it gives Kreps an expected payoff of $6,327.57. Note that the sum of their expected payoffs is $13,327.57 versus a sum-of-payoffs of $12,157 if H = P = 0.

To get Stiglitz to his original expected payoff of $8,500, we must set H = $1,500 and P = $28,500. This gives Stiglitz a for-sure payoff of $8,500 and lowers Kreps's expected payoff to $4,827.57, better than with H = P = 0. (Of course, the sum of these expected payoffs is the same $13,327.57.)"""

translation = """Los tres parámetros de Stiglitz son α, β y γ. Considerando γ primero, asumiré que la mejor alternativa de Stiglitz a Kreps le proporciona una utilidad neta de $7,000. Prefiere Kreps a esta alternativa si Kreps aparece: α = $10,000. Pero le resultaría muy embarazoso si Kreps no apareciera: β = $20,000. Por lo tanto, con H = P = 0, la utilidad esperada de Stiglitz al tratar con Kreps es:

0.95 × $10,000 − 0.05 × $20,000 = $8,500; Kreps es mejor que la segunda mejor alternativa de Stiglitz, si Stiglitz elige H = P = 0.

Ahora, a modo de comprobación, supongamos que imponer una multa y honorarios no altera la motivación intrínseca de Kreps, B. Stiglitz elige los valores socialmente eficientes H + P = 30.000 $, y Kreps elige θ {{id_00000}} (el nivel de esfuerzo límite para aparecer) como B + H + P = 50.000 $. Esto da una probabilidad de 1 − e{{id_00001}}{{id_00002}}{{id_00003}} = 0,99944. Para determinar los pagos de ambas partes, debemos determinar cómo se establecen H y P de modo que H + P = α + β. Primero, supongamos que fijamos P = β + γ = $27,000, por lo que el honorario de Kreps es de $3,000. Esto le da a Stiglitz una ganancia segura de $7,000 (por supuesto), y a Kreps una ganancia esperada de $6,327.57. Nótese que la suma de sus ganancias esperadas es $13,327.57, frente a una suma de ganancias de $12,157 si H = P = 0.

Para que Stiglitz alcance su ganancia esperada original de $8,500, debemos fijar H = $1,500 y P = $28,500. Esto le da a Stiglitz una ganancia segura de $8,500 y reduce la ganancia esperada de Kreps a $4,827.57, mejor que con H = P = 0. (Por supuesto, la suma de estas ganancias esperadas es la misma: $13,327.57)."""

separator = '\n\n'

print("="*70)
print("REAL CASE ANALYSIS")
print("="*70)

original_parts = original.split(separator)
translation_parts = translation.split(separator)

print(f"\nOriginal parts: {len(original_parts)}")
for i, part in enumerate(original_parts, 1):
    print(f"  [{i}] {part[:80]}...")

print(f"\nTranslation parts: {len(translation_parts)}")
for i, part in enumerate(translation_parts, 1):
    print(f"  [{i}] {part[:80]}...")

print(f"\nProblem: {len(original_parts)} original vs {len(translation_parts)} translation")
print("\nAnalysis:")
print("  - Original paragraph 2: Short formula")
print("  - Original paragraph 3: Short sentence")
print("  - Translation merged paragraphs 2 and 3 into one")
print("\nSolution: Need to split the merged translation paragraph")
