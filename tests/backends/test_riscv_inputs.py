"""Static RV32 load-map regressions; patched images are never executed."""
import io
import struct

import pytest
from elftools.elf.elffile import ELFFile

from firmavex.backends.bundled import catalog
from firmavex.backends.inputs import rv32


@pytest.fixture
def image():
    return catalog()[1]


def headers(data):
    elf = ELFFile(io.BytesIO(data))
    return elf, [(elf['e_phoff'] + i * elf['e_phentsize'], segment)
                 for i, segment in enumerate(elf.iter_segments())]


def load_patch(data, **values):
    _, entries = headers(data)
    offset, _ = next((offset, segment) for offset, segment in entries
                     if segment['p_type'] == 'PT_LOAD')
    fields = {'p_offset': 4, 'p_vaddr': 8, 'p_paddr': 12, 'p_filesz': 16,
              'p_memsz': 20, 'p_flags': 24}
    changed = bytearray(data)
    for name, value in values.items():
        struct.pack_into('<I', changed, offset + fields[name], value)
    return bytes(changed)


def test_bundled_image_has_supported_bare_metal_load_map(image):
    assert rv32(image) is None


@pytest.mark.parametrize('physical', [0x100, 0x88000000, 0x80000004],
                         ids=['below-ram', 'past-ram', 'unsupported-translation'])
def test_physical_loading_must_match_supported_virt_ram(image, physical):
    with pytest.raises(ValueError):
        rv32(load_patch(image, p_paddr=physical))


@pytest.mark.parametrize('kind', ['unmapped-ram', 'zero-filled-tail'])
def test_entry_requires_executable_file_backed_bytes(image, kind):
    _, entries = headers(image)
    _, segment = next((offset, segment) for offset, segment in entries
                      if segment['p_type'] == 'PT_LOAD')
    assert segment['p_filesz'] < segment['p_memsz']
    entry = 0x87ffffff if kind == 'unmapped-ram' else segment['p_vaddr'] + segment['p_filesz']
    changed = bytearray(image)
    struct.pack_into('<I', changed, 24, entry)
    with pytest.raises(ValueError):
        rv32(bytes(changed))


def test_entry_requires_an_executable_segment(image):
    with pytest.raises(ValueError):
        rv32(load_patch(image, p_flags=6))


@pytest.mark.parametrize('kind', ['offset-overflow', 'truncated-payload'])
def test_load_file_bytes_must_exist_in_supplied_image(image, kind):
    offset = 0xffffffff if kind == 'offset-overflow' else len(image) - 1
    with pytest.raises(ValueError):
        rv32(load_patch(image, p_offset=offset))


def test_zero_filled_only_image_is_not_an_executable_entry(image):
    with pytest.raises(ValueError):
        rv32(load_patch(image, p_filesz=0))


def test_overlapping_physical_load_segments_are_rejected(image):
    elf, entries = headers(image)
    offset, _ = next((offset, segment) for offset, segment in entries
                     if segment['p_type'] == 'PT_LOAD')
    destination, _ = next((where, segment) for where, segment in entries
                          if segment['p_type'] != 'PT_LOAD')
    changed = bytearray(image)
    changed[destination:destination + elf['e_phentsize']] = image[offset:offset + elf['e_phentsize']]
    with pytest.raises(ValueError):
        rv32(bytes(changed))


@pytest.mark.parametrize('gap', [0, 4096], ids=['adjacent', 'separated'])
def test_disjoint_zero_filled_data_segment_remains_supported(image, gap):
    _, entries = headers(image)
    _, loaded = next((where, segment) for where, segment in entries
                     if segment['p_type'] == 'PT_LOAD')
    destination, _ = next((where, segment) for where, segment in entries
                          if segment['p_type'] != 'PT_LOAD')
    address = loaded['p_vaddr'] + loaded['p_memsz'] + gap
    changed = bytearray(image)
    struct.pack_into('<8I', changed, destination, 1, 0, address, address, 0, 16, 6, 4)
    assert rv32(bytes(changed)) is None
