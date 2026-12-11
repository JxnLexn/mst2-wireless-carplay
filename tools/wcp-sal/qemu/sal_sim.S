/* QEMU ARM simulator stubs for Phase S tests. */
.syntax unified
    .arm
    .section simtext, "ax"
    .balign 4
    .globl sim_text
sim_text:
    .word 0xe59f3018, 0xe59f2018, 0xe08f3003
    b sim_cps_ctor
    .org 0x152420 - 0x15224c
    .word 0xe1a0c00d, 0xe92dd870, 0xe24cb004
    bl sim_devdisc
    ldm sp, {r4, r5, r6, fp, sp, pc}
    nop
    nop
    nop
    .word 0xeb007d9a
    .org 0x1524f0 - 0x15224c
    .word 0xe1a0c00d, 0xe92dd870, 0xe24cb004
    bl sim_stop
    ldm sp, {r4, r5, r6, fp, sp, pc}
    nop
    nop
    nop
    .word 0xeb007dc0
    .org 0x1526e0 - 0x15224c
    .word 0xe59fc048, 0xe59f3048, 0xe08fc00c
    b sim_cs_ctor
    .org 0x153d9c - 0x15224c
    .word 0xe1a0c00d, 0xe92dd9f0, 0xe24cb004
    bl sim_hmi
    ldm sp, {r4, r5, r6, r7, r8, fp, sp, pc}

    .org 0x187164 - 0x15224c
    .globl sim_A_entry
sim_A_entry:
#ifdef BAD
    .word 0xe1a0c00d, 0xe3a02001, 0xe92dd830
#else
    .word 0xe1a0c00d, 0xe3a02000, 0xe92dd830
#endif
    sub fp, ip, #4
    bl sim_A
    ldm sp, {r4, r5, fp, sp, pc}
    .org 0x1871cc - 0x15224c
    .globl sim_G_entry
sim_G_entry:
    .word 0xe1a0c00d, 0xe92dd8f0, 0xe24cb004
    bl sim_G
    ldm sp, {r4, r5, r6, r7, fp, sp, pc}
    .org 0x187958 - 0x15224c
    .word 0xe1a0c00d, 0xe92dddf0, 0xe59f5154
    sub fp, ip, #4
    bl sim_init
    ldm sp, {r4, r5, r6, r7, r8, sl, fp, sp, pc}
    .org 0x18a348 - 0x15224c
    .globl sim_R_entry
sim_R_entry:
    .word 0xe1a0c00d, 0xe92dd8f0, 0xe59f40bc
    sub fp, ip, #4
    bl sim_R
    ldm sp, {r4, r5, r6, r7, fp, sp, pc}
    .org 0x18c000 - 0x15224c
