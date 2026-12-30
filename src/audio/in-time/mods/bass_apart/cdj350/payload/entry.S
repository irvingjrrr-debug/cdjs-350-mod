! Called from the feeder ISR 0x0C06E118 at 0x0C06E85A; goes on behind the stock
! code that bass_apart_block() stands in for. The ISR has saved pr.
    .section .text
    .align 2
    .global _bass_apart_feed
_bass_apart_feed:
    mov.l   1f, r0
    jsr     @r0
    nop
    mov.l   2f, r12                     ! as the stock code leaves it
    mov.l   3f, r0
    jmp     @r0
    nop
    .align 2
1:  .long   _bass_apart_block
2:  .long   0x0C7E4ED0
3:  .long   0x0C06E8F4
