! Runs right after the boot guard's early.c, before any other code of MAIN:
! interrupts off, on the boot program's stack. Without an order from the RAM
! test it goes on to the routine that was called here before.
    .section .text.start, "ax"
    .align 2
    .global _start
_start:
    sts.l   pr, @-r15
    movml.l r7, @-r15
    mov.l   1f, r0
    jsr     @r0
    nop
    movml.l @r15+, r7
    lds.l   @r15+, pr
    mov.l   2f, r0
    jmp     @r0
    nop
    .align 2
1:  .long   _start_test
2:  .long   NEXT

! Copied to on-chip memory and called there, because it overwrites this code.
! r4 from, r5 to (both past the cache), r6 words, r7 words to clear;
! on the stack: 0 the routine that empties both caches, 4 stack, 8 entry.
    .align 2
    .global _swap, _swap_end
_swap:
    mov.l   @(0,r15), r8
    mov.l   @(4,r15), r9
    mov.l   @(8,r15), r10
    jsr     @r8                 ! forget what the boot program left in the cache
    nop
1:  mov.l   @r4+, r0
    mov.l   r0, @r5
    dt      r6
    bf/s    1b
    add     #4, r5
    mov     #0, r0
    tst     r7, r7
    bt      3f
2:  mov.l   r0, @r5
    dt      r7
    bf/s    2b
    add     #4, r5
3:  jsr     @r8
    nop
    mov     r9, r15
    jmp     @r10
    nop
    .align 2
_swap_end:
