; gate preactivation + sigmoid LUT test
; Вход: A=база активаций + 0x10 (0xD0=x, 0xE0=h), C=адрес возврата,
; D=scratch-банк (2). Банк возврата — переменная ret_bank.
; Результат после возврата: B=acc_lo, C=acc_hi (signed 16 bit).
jmp main

enter_dot:
  st d, 0x3F
  st a, abase_s
  st c, retaddr_s
  jmp dot

dot:
  clr a
  st a, acc_lo_s
  st a, acc_hi_s
  ldi d, 0xF0
dot_loop:
  ldi c, 0xF0
  add c, d
  ld a, c
  ldi b, 0x08
  and b, a
  ldi c, 0x07
  and c, a
  st b, sgn_s
  st c, wmag_s

  ld a, abase_s
  add a, d
  mov b, a
  ld a, b
  ldi b, 0x08
  and b, a
  ldi c, 0x07
  and c, a

  ld a, sgn_s
  xor b, a
  neg b
  sar b
  sar b
  sar b
  st b, sgn_s
  ld b, wmag_s
  mov a, c
  shl a
  shl a

  jmp dot_after_ports
port_pad db 0,0,0,0,0,0
dot_after_ports:
  shl a
  or a, b

  ldi b, 0x80
  add b, a
  ld a, b

  ld b, sgn_s
  test a
  jnz dot_nz
  clr b
dot_nz:
  xor a, b
  sub a, b
  ld c, acc_lo_s
  add c, a
  st c, acc_lo_s
  ld c, acc_hi_s
  adc c, b
  st c, acc_hi_s

  inc d
  jnz dot_loop

  ld a, ret_bank
  ld d, retaddr_s
  ld b, acc_lo_s
  ld c, acc_hi_s
  st a, 0x3F
  jmp d

; Копировать один байт: A=банк-источник, B=адрес источника,
; C=адрес в scratch-банке, D=адрес возврата. Банк возврата — ret_bank.
copy_byte:
  st a, 0x3F
  ld a, b
  ldi b, 2
  st b, 0x3F
  st a, c
  ld a, ret_bank
  st a, 0x3F
  jmp d

; Прочитать байт: A=банк, B=адрес, C=банк возврата, D=адрес возврата.
; Результат в A. C должен содержать банк возврата (обычно 1).
read_byte_bank:
  st a, 0x3F
  ld a, b
  st c, 0x3F
  jmp d

; Вызвать код в другом банке: A=банк, B=адрес; C,D остаются аргументами.
; Вызываемая процедура должна сама вернуться через read_byte_bank/return.
call_bank:
  st a, 0x3F
  jmp b

; Возврат в банк: A=банк, D=адрес; B/C сохраняются.
return_bank:
  st a, 0x3F
  jmp d

ret_bank db 1
.bank 1
main:
  ldi a, 5
  st a, 0x3E
  ldi a, 0
  st a, idx

copy_loop:
  ld a, idx
  ldi b, 0xE0
  add b, a
  mov c, b
  ldi a, 3
  ldi d, copy_ret
  jmp copy_byte
copy_ret:
  ld a, idx
  inc a
  st a, idx
  ldi b, 16
  cmp a, b
  jnz copy_loop

  ldi a, 0xD0
  ldi c, after_dot
  ldi d, 2
  jmp enter_dot

after_dot:
  ldi a, 1
  add b, a
  ldi a, 0
  adc c, a
  sar c
  rcr b

  st b, 0x3A
  st c, 0x3B

  ldi a, 0x80
  add b, a
  ldi a, 4
  ldi c, 1
  ldi d, lut_ret
  jmp read_byte_bank
lut_ret:
  ldi b, 0x30
  add a, b
  st a, 0x3C
  hlt

idx db 0
.bank 2
  gate_test_bank2_0 db 0,0,0,0,0,0,0,0,0,1,2,3,4,5,6,7,0,2,4,6,8,10,12,14,0,3,6,9,12,15,18,21
  gate_test_bank2_1 db 0,4,8,12,16,20,24,28,0,5,10,15,20,25,30,35,0,6,12,18,24,30,36,42,0,7,14,21,28,35,42,49
  gate_test_bank2_2 db 13,2,9,2,0,9,1,1,12,0,10,10,0,12,0,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  gate_test_bank2_3 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  wmag_s db 0
  sgn_s db 0
  acc_lo_s db 0
  acc_hi_s db 0
  abase_s db 0
  retaddr_s db 0
.bank 3
  gate_test_bank3_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  gate_test_bank3_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  gate_test_bank3_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  gate_test_bank3_3 db 2,4,10,9,1,10,10,7,9,1,2,11,0,9,9,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 4
  gate_test_bank4_0 db 2,2,2,2,2,3,3,3,3,3,3,3,3,3,3,3,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
  gate_test_bank4_1 db 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
  gate_test_bank4_2 db 4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  gate_test_bank4_3 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 5
  gate_test_bank5_0 db 0,0,1,1,2,2,3,3,3,3,3,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
  gate_test_bank5_1 db 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
  gate_test_bank5_2 db 4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  gate_test_bank5_3 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
