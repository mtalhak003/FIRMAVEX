"""Shared static input restrictions; these never establish runtime behavior."""
import io
import re
from elftools.elf.elffile import ELFFile


def rv32(data):
    elf = ELFFile(io.BytesIO(data))
    if (
        elf.elfclass != 32
        or not elf.little_endian
        or elf["e_machine"] != "EM_RISCV"
        or elf["e_type"] != "ET_EXEC"
    ):
        raise ValueError(
            "Expected static ELF32 little-endian RISC-V executable"
        )
    segments = [s for s in elf.iter_segments() if s["p_type"] == "PT_LOAD"]
    if not segments or not 0x80000000 <= elf["e_entry"] < 0x88000000:
        raise ValueError("ELF entry outside virt RAM")
    if any(
        s["p_vaddr"] < 0x80000000
        or s["p_vaddr"] + s["p_memsz"] > 0x88000000
        or s["p_paddr"] != s["p_vaddr"]
        or s["p_filesz"] > s["p_memsz"]
        for s in segments
    ):
        # QEMU's bare-metal ELF loader uses physical addresses. This profile
        # does not install page tables or support virtual/physical translation.
        raise ValueError("ELF physical load segments outside supported memory map")
    if any(s["p_filesz"] and s["p_offset"] + s["p_filesz"] > len(data)
           for s in segments):
        raise ValueError("ELF load data outside supplied file bytes")
    mapped = sorted((s["p_paddr"], s["p_paddr"] + s["p_memsz"])
                    for s in segments if s["p_memsz"])
    if any(end > following for (_, end), (following, _) in zip(mapped, mapped[1:])):
        raise ValueError("Overlapping ELF physical load segments are unsupported")
    if not any(s["p_flags"] & 1 and s["p_vaddr"] <= elf["e_entry"]
               < s["p_vaddr"] + s["p_filesz"] for s in segments):
        raise ValueError("ELF entry requires executable file-backed load bytes")
    symbols = elf.get_section_by_name(".symtab")
    for name in (
        "input_a",
        "input_b",
        "failure_flag",
        "input_ready",
        "benchmark_complete",
    ):
        found = symbols.get_symbol_by_name(name) if symbols else None
        if not found or len(found) != 1 or found[0]["st_shndx"] == "SHN_UNDEF":
            raise ValueError(f"Required symbol missing/ambiguous: {name}")


def verilog(text):
    # A single self-contained testbench is the supported initial boundary.
    tasks = re.findall(r"\$([A-Za-z_][A-Za-z0-9_]*)", text)
    if set(tasks) - {"display", "finish", "dumpfile", "dumpvars", "time"}:
        raise ValueError("Unsupported simulator system task")
    dumps = re.findall(r"\$dumpfile\s*\((.*?)\)", text, re.S)
    if any(value.strip() != '"waveform.vcd"' for value in dumps):
        raise ValueError("Waveform output must be the owned waveform.vcd")
    if re.search(r"`\s*include|\$\s*(system|fopen|readmemh|readmemb)\b", text):
        raise ValueError(
            "External file/system operations are unsupported in this profile"
        )
