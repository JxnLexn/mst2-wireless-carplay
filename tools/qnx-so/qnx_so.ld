/* Linker script matching observed QNX 6.5 shared-library segments:
 * RX LOAD, RW LOAD, DYNAMIC, and ARM_EXIDX, without PHDR or GNU_STACK. */
PHDRS
{
  text    PT_LOAD FILEHDR PHDRS FLAGS(5);
  data    PT_LOAD FLAGS(6);
  dynamic PT_DYNAMIC FLAGS(6);
}
SECTIONS
{
  . = SIZEOF_HEADERS;
  .hash       : { *(.hash) } :text
  .dynsym     : { *(.dynsym) } :text
  .dynstr     : { *(.dynstr) } :text
  .rel.dyn    : { *(.rel.dyn) } :text
  .rel.plt    : { *(.rel.plt) } :text
  .plt        : { *(.plt) } :text
  .text       : { *(.text .text.*) } :text
  .rodata     : { *(.rodata .rodata.*) } :text
  .ARM.exidx  : { *(.ARM.exidx*) } :text
  . = ALIGN(0x1000) + (. & 0xfff);
  .init_array : { KEEP(*(.init_array*)) } :data
  .fini_array : { KEEP(*(.fini_array*)) } :data
  .dynamic    : { *(.dynamic) } :data :dynamic
  .got        : { *(.got) } :data
  .got.plt    : { *(.got.plt) } :data
  .data       : { *(.data .data.*) } :data
  .bss        : { *(.bss .bss.*) *(COMMON) } :data
  /DISCARD/   : { *(.comment) *(.note*) *(.ARM.attributes) }
}
