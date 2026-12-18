; dot-product microkernel test
jmp main

enter_dot:
  ld a, next_bank
  st a, 0x3F
  jmp dot

dot:
  ldi a, 0
  st a, acc_lo
  st a, acc_hi
  ldi d, 0
dot_loop:
  ldi b, 0xC0
  add b, d
  ld a, b
  st a, xb
  ldi c, 0xD0
  add c, d
  ld a, c
  st a, wb

  ld a, wb
  ldi b, 0x08
  and b, a
  ldi c, 0x07
  and c, a
  st b, sgn
  st c, wmag

  ld a, xb
  ldi b, 0x08
  and b, a
  ldi c, 0x07
  and c, a

  ld a, sgn
  xor b, a
  st b, sgn

  ld b, wmag
  mov a, c
  jmp dot_after_ports
port_pad db 0,0,0,0,0,0
dot_after_ports:
  shl a
  shl a
  shl a
  or a, b

  ldi b, 0x80
  add b, a
  ld a, b

  ld b, sgn
  test b
  jz dot_pos

  ld b, acc_lo
  sub b, a
  st b, acc_lo
  ld b, acc_hi
  ldi c, 0
  sbb b, c
  st b, acc_hi
  jmp dot_next

dot_pos:
  ld b, acc_lo
  add b, a
  st b, acc_lo
  ld b, acc_hi
  ldi c, 0
  adc b, c
  st b, acc_hi

dot_next:
  inc d
  ldi a, 16
  cmp d, a
  jnz dot_loop

  ld a, ret_bank
  st a, 0x3F
  ld a, ret_addr
  jmp a

next_bank db 0
ret_bank db 0
ret_addr db 0
xb db 0
wb db 0
wmag db 0
sgn db 0
acc_lo db 0
acc_hi db 0
.bank 1
main:
  ldi a, 5
  st a, 0x3E
  ldi a, 1
  st a, ret_bank
  ldi a, after_dot
  st a, ret_addr
  ldi a, 2
  st a, next_bank
  jmp enter_dot

after_dot:
  ld a, acc_lo
  st a, 0x3A
  ld a, acc_hi
  st a, 0x3B
  ldi a, 0x2E
  st a, 0x3C
  hlt
.bank 2
  dot_test_bank2_0 db 0,0,0,0,0,0,0,0,0,1,2,3,4,5,6,7,0,2,4,6,8,10,12,14,0,3,6,9,12,15,18,21
  dot_test_bank2_1 db 0,4,8,12,16,20,24,28,0,5,10,15,20,25,30,35,0,6,12,18,24,30,36,42,0,7,14,21,28,35,42,49
  dot_test_bank2_2 db 12,7,6,11,6,15,8,4,9,7,6,14,6,0,10,7,1,7,7,11,2,14,12,3,1,1,3,9,7,13,2,6
  dot_test_bank2_3 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
