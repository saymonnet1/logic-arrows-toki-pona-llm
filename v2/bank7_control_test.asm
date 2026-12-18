; bank7 control: copy + dot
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
  ldi a, 7
  ldi b, bank7_main
  ldi c, 0
  ldi d, 0
  jmp call_bank

.bank 7
bank7_main:
  ldi a, 4
  st a, 0x3E
  ldi a, 7
  st a, ret_bank

  ldi a, 0
  st a, idx7
copy7:
  ld a, idx7
  ldi b, 0xE0
  add b, a
  mov c, b
  ldi a, 3
  ldi d, copy7_ret
  jmp copy_byte
copy7_ret:
  ld a, idx7
  inc a
  st a, idx7
  ldi b, 16
  cmp a, b
  jnz copy7

  ldi a, 0xD0
  ldi c, after_dot7
  ldi d, 2
  jmp enter_dot
after_dot7:
  st b, 0x3A
  st c, 0x3B
  hlt

idx7 db 0
.bank 2
  bank7_test_bank2_0 db 0,0,0,0,0,0,0,0,0,1,2,3,4,5,6,7,0,2,4,6,8,10,12,14,0,3,6,9,12,15,18,21
  bank7_test_bank2_1 db 0,4,8,12,16,20,24,28,0,5,10,15,20,25,30,35,0,6,12,18,24,30,36,42,0,7,14,21,28,35,42,49
  bank7_test_bank2_2 db 13,10,1,0,0,2,1,0,14,9,5,13,9,0,0,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  bank7_test_bank2_3 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  wmag_s db 0
  sgn_s db 0
  acc_lo_s db 0
  acc_hi_s db 0
  abase_s db 0
  retaddr_s db 0
.bank 3
  bank7_test_bank3_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  bank7_test_bank3_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  bank7_test_bank3_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  bank7_test_bank3_3 db 1,0,10,13,11,4,11,9,10,9,3,10,10,0,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
