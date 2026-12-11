 ; Tiny 8 - two-player paddle demo
; Left paddle: hold W (up) / S (down)
; Right paddle: hold I (up) / K (down)
; Both paddles are 1 pixel wide and 2 pixels tall.
; 16x16 monochrome framebuffer: $C0-$DF.
; Assemble at $00.
; $E0 = left paddle row, $E1 = right paddle row
; $E2 = movement direction ($FF = up, $01 = down)

; Start both paddles in the middle of the screen.
LDA #7
STA $E0
STA $E1
LDA #$80
STA $CE
STA $D0
LDA #$01
STA $CF
STA $D1

loop:
    ; Read the key once. B keeps the key while A is used for comparisons.
    LDM $FE
    TAB
    LDA #$77
    SUB
    JEQ left_up
    LDA #$73
    SUB
    JEQ left_down
    LDA #$69
    SUB
    JEQ right_up
    LDA #$6B
    SUB
    JEQ right_down
    JMP loop

left_up:
    LDM $E0
    JEQ loop
    LDA #$FF
    STA $E2
    JMP left_config

left_down:
    LDM $E0
    LDB #14
    SUB
    JEQ loop
    LDA #1
    STA $E2
left_config:
    ; Configure the shared movement routine for the left paddle.
    LDA #$E0
    STA $90
    STA $A4
    STA $AA
    LDA #$C0
    STA $94
    STA $AE
    LDA #$80
    STA $B8
    JMP delay

right_up:
    LDM $E1
    JEQ loop
    LDA #$FF
    STA $E2
    JMP right_config

right_down:
    LDM $E1
    LDB #14
    SUB
    JEQ loop
    LDA #1
    STA $E2
right_config:
    ; Configure the shared movement routine for the right paddle.
    LDA #$E1
    STA $90
    STA $A4
    STA $AA
    LDA #$C1
    STA $94
    STA $AE
    LDA #$01
    STA $B8

; The old paddle stays visible during this delay.
delay:
    LDA #$7F
    STA $E3
delay_outer:
    LDA #$FF
delay_inner:
    LDB #1
    SUB
    JNE delay_inner
    LDM $E3
    LDB #1
    SUB
    STA $E3
    JNE delay_outer

update_paddle:
    ; Clear the old position.
y_load: LDM $E0 ; operand patched to $E0 or $E1
    TAB
    ADD
clear_base: ; operand patched to $C0 or $C1
    LDB #$C0
    ADD
    STA $A0
    LDB #2
    ADD
    STA $A2
    LDA #0
clear_top: STA $C0
clear_bottom: STA $C2

    ; Move the selected paddle by -1 or +1 row.
y_update: LDM $E0
    TAB
    LDM $E2
    ADD
y_store: ; operand patched to $E0 or $E1
    STA $E0

    ; Draw the new position using the new row still in A.
    TAB
    ADD
draw_base: ; operand patched to $C0 or $C1
    LDB #$C0
    ADD
    STA $BA
    LDB #2
    ADD
    STA $BC
draw_mask: ; operand patched to $80 or $01
    LDA #$80
draw_top: STA $C0
draw_bottom: STA $C2
    JMP loop
