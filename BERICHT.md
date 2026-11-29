# LM Studio – Optimierungsbericht (29.11.2026)

**Hardware:** Ryzen 9 6900HX (8C/16T), Radeon 680M (iGPU, 8 GB UMA-Carve-out), 32 GB DDR5-5600
(23,7 GB für Windows sichtbar). Runtime: llama.cpp Vulkan 2.83.0.
Messung: 1 300-Token-Prompt, 200 Token Ausgabe, Mittel aus 2 Läufen, Prompt-Cache umgangen.
Tuning-Messungen im Akkubetrieb, Windows-Energiemodus „Beste Energieeffizienz“.

| Modell | Einstellung | Prompt tok/s | Ausgabe tok/s | RAM frei danach |
|---|---|---|---|---|
| Qwen3-Coder 30B-A3B | vorher | 91 | 13,1 | 4,3 GB |
| | **nachher** | **175 (+92 %)** | **22,7 (+73 %)** | **6,0 GB** |
| gpt-oss-20b | vorher | 183 | 19,1 | 10,9 GB |
| | **nachher** | **~216 (+18 %)** | 18,7–19,0 | 10,7 GB |
| Gemma 4 E4B | unverändert (schon optimal) | 213 | 15,1 | 13,5 GB |

## Abschlusstest am Netzteil (Energiemodus „Beste Leistung“)

| Modell | Prompt tok/s | Ausgabe tok/s |
|---|---|---|
| Qwen3-Coder 30B-A3B | 240 | 25,2 |
| gpt-oss-20b | 321 | 21,2 |
| Gemma 4 E4B | 299 | 18,9 |

Gegenüber Akku/Energieeffizienz: +37–48 % Prompt-Verarbeitung, +10–25 % Ausgabe.

## Änderungen
- **Qwen3-Coder:** physische Batch-Größe 128 → 512; KV-Cache q8_0 (K+V); KV-Cache auf GPU.
- **gpt-oss-20b:** physische Batch-Größe 256 → 512.
- **Gemma 4 E4B:** keine (Batch 128/512/1024, 32k-Kontext und CPU-only getestet, keine Variante war besser).

## Getestet und verworfen
- gpt-oss KV q8_0: 0,6 GB weniger, aber −10 % Ausgabe und −15 % Prompt.
- Qwen3-Coder KV f16 auf der GPU: Laden scheitert (zu wenig Speicher).
- Batch 1024: bei allen Modellen langsamer oder kein Vorteil.
- Gemma CPU-only: −27 % Ausgabe-Tempo, doppelter RAM-Verbrauch.

## Aufgeräumt
- Alte Runtimes entfernt: CUDA 2.67.0, CPU 2.67.0/2.82.0, Vulkan 2.67.0/2.80.1/2.81.0.
  Behalten: Vulkan 2.83.0 (aktiv), Vulkan 2.82.0 (Rückfall), CPU 2.83.0.
- Configs nicht mehr installierter Modelle entfernt.

## Hinweise
- UMA-Carve-out im BIOS bei 8 GB lassen: LM Studio berechnet den GPU-Offload anhand des dedizierten VRAM.
- Für längere Sitzungen mit lokalen Modellen am Netzteil und mit „Beste Leistung“ arbeiten.
