# Prompt: LM Studio Performance-Optimierung

Du bist ein Experte für lokale LLM-Inferenz (llama.cpp, LM Studio, GGUF, Vulkan/ROCm/CUDA).
Optimiere die lokal installierten Modelle in LM Studio auf diesem Windows-Laptop
bestmöglich auf **Geschwindigkeit (Tokens/s, Time-to-first-token)** und
**Speicherbedarf (RAM/VRAM)**, ohne die Modellqualität spürbar zu verschlechtern.

## Vorgehen

1. **Hardware erfassen**: CPU (physische/logische Kerne), RAM (physisch vs. für Windows
   sichtbar), GPU (dediziert/integriert, VRAM bzw. UMA-Frame-Buffer, geteilter Speicher),
   RAM-Takt, Treiberversion.
2. **LM-Studio-Bestand prüfen**: `~/.lmstudio/settings.json`, `.internal/` (Backend-,
   HTTP-Server-, Per-Modell-Default-Configs), Config-Presets, installierte Modelle
   (`lms ls`), Runtimes (`lms runtime ls`).
3. **Einstellungen bewerten** – pro Modell:
   - GPU-Offload (Layer-Anteil) passend zu VRAM und Speicherbandbreite
   - CPU-Threads (physische Kerne, nicht SMT)
   - Kontextlänge vs. tatsächlichem Bedarf; KV-Cache-Größe
   - Flash Attention, KV-Cache-Quantisierung (q8_0)
   - Batch-Größen (eval / physical) für Prompt-Verarbeitung
   - mmap / „Keep model in memory“, parallele Sessions
   - MoE-Spezifika (Experten-Offload auf CPU)
   - globale Einstellungen: Runtime-Wahl/-Version, JIT-TTL, Guardrails, Default-Kontext
   - Altlasten: Configs gelöschter Modelle, ungenutzte Runtimes
4. **Messen statt raten**: Vorher/Nachher-Benchmark je Modell mit identischem Prompt
   über die lokale API (Prompt-Durchsatz, Generierungs-Tokens/s, Ladezeit, RAM-Verbrauch).
5. **Anpassen**: Nur Änderungen übernehmen, die messbar helfen oder klar Speicher sparen.
   Vor jeder Änderung Backup der Config-Dateien anlegen. LM Studio vor dem Schreiben der
   Config-Dateien beenden.
6. **Bericht**: Tabelle Vorher/Nachher, jede Änderung mit Begründung, verbleibende
   Empfehlungen, die manuell (BIOS, Treiber, Modellwahl) umgesetzt werden müssen.

## Randbedingungen
- Keine Modelle löschen oder herunterladen ohne Rückfrage.
- Alle Änderungen reversibel (Backup).
- Qualität: Gewichte-Quantisierung nicht verändern; KV-Cache höchstens q8_0.
