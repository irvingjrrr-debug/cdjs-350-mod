! First code of MAIN: entered through the literal at 0x0C000010 with interrupts
! off, on the boot program's stack. Goes on to the routine that literal named.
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
1:  .long   _early
2:  .long   NEXT
