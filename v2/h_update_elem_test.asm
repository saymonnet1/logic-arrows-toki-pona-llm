; h update reading h from scratch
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
  ldi a, 4
  st a, 0x3E
  ldi a, 9
  ldi b, bank9_main
  ldi c, 0
  ldi d, 0
  jmp call_bank
.bank 9
bank9_main:
  ldi a, 19
  ldi b, h_update_elem
  ldi c, 19
  ldi d, 0
  jmp call_bank
hupd9_ret:
  st b, 0x3A
  ldi a, 0
  st a, 0x3B
  hlt
.bank 19
h_update_elem:
  st c, zn19
  mov b, d
  ldi a, 0xD0
  add b, a
  ldi a, 2
  ldi c, 19
  ldi d, hread19
  jmp read_byte_bank
hread19:
  st a, hsm19

  ld a, zn19
  ldi b, 0x07
  and a, b
  st a, z19

  ld a, zn19
  shr a
  shr a
  shr a
  ldi b, 4
  sub a, b
  st a, n19

  ld b, hsm19
  ldi a, h_table
  add b, a
  ld a, b
  st a, h19

  ld a, z19
  ldi b, 4
  sub b, a
  ld a, n19
  clr c
  test b
  jz done1
loop1:
  add c, a
  dec b
  jnz loop1
done1:
  st c, p19

  ld b, z19
  ld a, h19
  clr c
  test b
  jz done2
loop2:
  add c, a
  dec b
  jnz loop2
done2:
  ld a, p19
  add c, a
  ldi a, 2
  add c, a
  sar c
  sar c
  mov b, c
  test b
  jns pos19
  neg b
  ldi a, 8
  add b, a
pos19:
  ldi a, 9
  ldi d, hupd9_ret
  jmp return_bank

zn19 db 0
hsm19 db 0
z19 db 0
n19 db 0
h19 db 0
p19 db 0
h_table db 0,1,2,3,4,5,6,7,0,255,254,253,252,251,250,249
.bank 2
  hupd_elem_bank2_0 db 0,0,0,0,0,0,0,0,0,1,2,3,4,5,6,7,0,2,4,6,8,10,12,14,0,3,6,9,12,15,18,21
  hupd_elem_bank2_1 db 0,4,8,12,16,20,24,28,0,5,10,15,20,25,30,35,0,6,12,18,24,30,36,42,0,7,14,21,28,35,42,49
  hupd_elem_bank2_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  hupd_elem_bank2_3 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  wmag_s db 0
  sgn_s db 0
  acc_lo_s db 0
  acc_hi_s db 0
  abase_s db 0
  retaddr_s db 0
