; dot-product microkernel test
; Вход: A=база активаций (0xC0=x, 0xD0=h), B=банк возврата,
; C=адрес возврата, D=scratch-банк (2).
; Результат после возврата: B=acc_lo, C=acc_hi (signed 16 bit).
jmp main

enter_dot:
  st d, 0x3F
  st a, abase_s
  st b, retbank_s
  st c, retaddr_s
  jmp dot

dot:
  ldi a, 0
  st a, acc_lo_s
  st a, acc_hi_s
  ldi d, 0
dot_loop:
  ld a, abase_s
  add a, d
  mov b, a
  ld a, b
  st a, xb_s
  ldi c, 0xE0
  add c, d
  ld a, c
  st a, wb_s

  ld a, wb_s
  ldi b, 0x08
  and b, a
  ldi c, 0x07
  and c, a
  st b, sgn_s
  st c, wmag_s

  ld a, xb_s
  ldi b, 0x08
  and b, a
  ldi c, 0x07
  and c, a

  ld a, sgn_s
  xor b, a

  jmp dot_after_ports
port_pad db 0,0,0,0,0,0
dot_after_ports:
  st b, sgn_s
  ld b, wmag_s
  mov a, c
  shl a
  shl a
  shl a
  or a, b

  ldi b, 0x80
  add b, a
  ld a, b

  ld b, sgn_s
  test b
  jz dot_pos

  ld b, acc_lo_s
  sub b, a
  st b, acc_lo_s
  ld b, acc_hi_s
  ldi c, 0
  sbb b, c
  st b, acc_hi_s
  jmp dot_next

dot_pos:
  ld b, acc_lo_s
  add b, a
  st b, acc_lo_s
  ld b, acc_hi_s
  ldi c, 0
  adc b, c
  st b, acc_hi_s

dot_next:
  inc d
  ldi a, 16
  cmp d, a
  jnz dot_loop

  ld a, retbank_s
  ld d, retaddr_s
  ld b, acc_lo_s
  ld c, acc_hi_s
  st a, 0x3F
  jmp d
.bank 1
main:
  ldi a, 5
  st a, 0x3E
  ldi a, 0xD0
  ldi b, 1
  ldi c, after_dot
  ldi d, 2
  jmp enter_dot

after_dot:
  st b, 0x3A
  st c, 0x3B
  ldi a, 0x2E
  st a, 0x3C
  hlt
.bank 2
  dot_test_bank2_0 db 0,0,0,0,0,0,0,0,0,1,2,3,4,5,6,7,0,2,4,6,8,10,12,14,0,3,6,9,12,15,18,21
  dot_test_bank2_1 db 0,4,8,12,16,20,24,28,0,5,10,15,20,25,30,35,0,6,12,18,24,30,36,42,0,7,14,21,28,35,42,49
  dot_test_bank2_2 db 9,2,3,12,5,6,15,1,2,11,4,5,14,7,1,10,12,7,6,11,6,15,8,4,9,7,6,14,6,0,10,7
  dot_test_bank2_3 db 1,7,7,11,2,14,12,3,1,1,3,9,7,13,2,6
  xb_s db 0
  wb_s db 0
  wmag_s db 0
  sgn_s db 0
  acc_lo_s db 0
  acc_hi_s db 0
  abase_s db 0
  retbank_s db 0
  retaddr_s db 0
